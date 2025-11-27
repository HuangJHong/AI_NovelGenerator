#novel_generator/vectorstore_utils.py
# -*- coding: utf-8 -*-
"""
向量库相关操作（初始化、更新、检索、清空、文本切分等）
"""
import os
import logging
import traceback
import nltk
import numpy as np
import re
import ssl
import requests
import warnings
from langchain_chroma import Chroma
logging.basicConfig(
    filename='app.log',      # 日志文件名
    filemode='a',            # 追加模式（'w' 会覆盖）
    level=logging.INFO,      # 记录 INFO 及以上级别的日志
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
# 禁用特定的Torch警告
warnings.filterwarnings('ignore', message='.*Torch was not compiled with flash attention.*')
os.environ["TOKENIZERS_PARALLELISM"] = "false"  # 禁用tokenizer并行警告

from chromadb.config import Settings
from langchain.docstore.document import Document
from sklearn.metrics.pairwise import cosine_similarity
from .common import call_with_retry

def get_vectorstore_dir(filepath: str) -> str:
    """
    获取 vectorstore 路径
    向量库将存储在 {filepath}/vectorstore 目录下
    
    Args:
        filepath: 项目文件保存路径（如：E:/PythonProject/AI_NovelGenerator-main/files）
    
    Returns:
        向量库目录的完整路径（如：E:/PythonProject/AI_NovelGenerator-main/files/vectorstore）
    """
    # 规范化路径，处理不同的路径格式
    normalized_path = os.path.normpath(filepath)
    vectorstore_path = os.path.join(normalized_path, "vectorstore")
    logging.info(f"向量库存储路径: {vectorstore_path}")
    return vectorstore_path

def clear_vector_store(filepath: str) -> bool:
    """清空 清空向量库"""
    import shutil
    store_dir = get_vectorstore_dir(filepath)
    if not os.path.exists(store_dir):
        logging.info("No vector store found to clear.")
        return False
    try:
        shutil.rmtree(store_dir)
        logging.info(f"Vector store directory '{store_dir}' removed.")
        return True
    except Exception as e:
        logging.error(f"无法删除向量库文件夹，请关闭程序后手动删除 {store_dir}。\n {str(e)}")
        traceback.print_exc()
        return False

def init_vector_store(embedding_adapter, texts, filepath: str, metadata_list: list = None):
    """
    在 filepath 下创建/加载一个 Chroma 向量库并插入 texts。
    如果Embedding失败，则返回 None，不中断任务。
    
    Args:
        embedding_adapter: 嵌入适配器
        texts: 文本列表
        filepath: 文件路径
        metadata_list: 元数据列表，每个元素对应一个文本的元数据字典
    """
    from langchain.embeddings.base import Embeddings as LCEmbeddings

    store_dir = get_vectorstore_dir(filepath)
    os.makedirs(store_dir, exist_ok=True)
    
    # 创建带元数据的文档
    if metadata_list and len(metadata_list) == len(texts):
        documents = [Document(page_content=str(t), metadata=metadata_list[i]) for i, t in enumerate(texts)]
    else:
        # 如果没有提供元数据，使用默认元数据
        default_metadata = {"source_type": "unknown", "source_name": "unknown"}
        documents = [Document(page_content=str(t), metadata=default_metadata) for t in texts]

    try:
        class LCEmbeddingWrapper(LCEmbeddings):
            def embed_documents(self, texts):
                return call_with_retry(
                    func=embedding_adapter.embed_documents,
                    max_retries=3,
                    fallback_return=[],
                    texts=texts
                )
            def embed_query(self, query: str):
                res = call_with_retry(
                    func=embedding_adapter.embed_query,
                    max_retries=3,
                    fallback_return=[],
                    query=query
                )
                return res

        chroma_embedding = LCEmbeddingWrapper()
        vectorstore = Chroma.from_documents(
            documents,
            embedding=chroma_embedding,
            persist_directory=store_dir,
            client_settings=Settings(anonymized_telemetry=False),
            collection_name="novel_collection"
        )
        return vectorstore
    except Exception as e:
        logging.warning(f"Init vector store failed: {e}")
        traceback.print_exc()
        return None

def load_vector_store(embedding_adapter, filepath: str):
    """
    读取已存在的 Chroma 向量库。若不存在则返回 None。
    如果加载失败（embedding 或IO问题），则返回 None。
    """
    from langchain.embeddings.base import Embeddings as LCEmbeddings
    store_dir = get_vectorstore_dir(filepath)
    if not os.path.exists(store_dir):
        logging.info("Vector store not found. Will return None.")
        return None

    try:
        class LCEmbeddingWrapper(LCEmbeddings):
            def embed_documents(self, texts):
                return call_with_retry(
                    func=embedding_adapter.embed_documents,
                    max_retries=3,
                    fallback_return=[],
                    texts=texts
                )
            def embed_query(self, query: str):
                res = call_with_retry(
                    func=embedding_adapter.embed_query,
                    max_retries=3,
                    fallback_return=[],
                    query=query
                )
                return res

        chroma_embedding = LCEmbeddingWrapper()
        return Chroma(
            persist_directory=store_dir,
            embedding_function=chroma_embedding,
            client_settings=Settings(anonymized_telemetry=False),
            collection_name="novel_collection"
        )
    except Exception as e:
        logging.warning(f"Failed to load vector store: {e}")
        traceback.print_exc()
        return None

def split_by_length(text: str, max_length: int = 500):
    """按照 max_length 切分文本"""
    segments = []
    start_idx = 0
    while start_idx < len(text):
        end_idx = min(start_idx + max_length, len(text))
        segment = text[start_idx:end_idx]
        segments.append(segment.strip())
        start_idx = end_idx
    return segments

def split_text_for_vectorstore(chapter_text: str, max_length: int = 500, similarity_threshold: float = 0.7):
    """
    对新的章节文本进行分段后,再用于存入向量库。
    使用 embedding 进行文本相似度计算。
    """
    if not chapter_text.strip():
        return []
    
    # nltk.download('punkt', quiet=True)
    # nltk.download('punkt_tab', quiet=True)
    sentences = nltk.sent_tokenize(chapter_text)
    if not sentences:
        return []
    
    # 直接按长度分段,不做相似度合并
    final_segments = []
    current_segment = []
    current_length = 0
    
    for sentence in sentences:
        sentence_length = len(sentence)
        if current_length + sentence_length > max_length:
            if current_segment:
                final_segments.append(" ".join(current_segment))
            current_segment = [sentence]
            current_length = sentence_length
        else:
            current_segment.append(sentence)
            current_length += sentence_length
    
    if current_segment:
        final_segments.append(" ".join(current_segment))
    
    return final_segments

def update_vector_store(embedding_adapter, new_chapter: str, filepath: str, chapter_num: int = None):
    """
    将最新章节文本插入到向量库中。
    若库不存在则初始化；若初始化/更新失败，则跳过。
    
    Args:
        embedding_adapter: 嵌入适配器
        new_chapter: 新章节文本
        filepath: 文件路径
        chapter_num: 章节号，用于元数据标记
    """
    from utils import read_file, clear_file_content, save_string_to_txt
    splitted_texts = split_text_for_vectorstore(new_chapter)
    if not splitted_texts:
        logging.warning("No valid text to insert into vector store. Skipping.")
        return

    store = load_vector_store(embedding_adapter, filepath)
    if not store:
        logging.info("Vector store does not exist or failed to load. Initializing a new one for new chapter...")
        # 为历史章节添加元数据
        metadata_list = [{"source_type": "chapter", "source_name": f"chapter_{chapter_num}", "chapter_num": chapter_num} 
                        for _ in splitted_texts] if chapter_num else None
        store = init_vector_store(embedding_adapter, splitted_texts, filepath, metadata_list)
        if not store:
            logging.warning("Init vector store failed, skip embedding.")
        else:
            logging.info("New vector store created successfully.")
        return

    try:
        # 为历史章节添加元数据
        if chapter_num:
            docs = [Document(
                page_content=str(t), 
                metadata={"source_type": "chapter", "source_name": f"chapter_{chapter_num}", "chapter_num": chapter_num}
            ) for t in splitted_texts]
        else:
            docs = [Document(page_content=str(t)) for t in splitted_texts]
        store.add_documents(docs)
        logging.info(f"Vector store updated with chapter {chapter_num} splitted segments.")
    except Exception as e:
        logging.warning(f"Failed to update vector store: {e}")
        traceback.print_exc()

def get_relevant_context_from_vector_store(embedding_adapter, query: str, filepath: str, k: int = 2, 
                                          current_chapter_num: int = None, prefer_external: bool = True) -> list:
    """
    从向量库中检索与 query 最相关的 k 条文本，返回文档列表（包含内容和元数据）。
    如果向量库加载/检索失败，则返回空列表。
    
    Args:
        embedding_adapter: 嵌入适配器
        query: 查询文本
        filepath: 文件路径
        k: 返回的文档数量
        current_chapter_num: 当前章节号，用于过滤近期章节
        prefer_external: 是否优先外部知识（非章节内容）
    
    Returns:
        文档列表，每个元素包含 page_content 和 metadata
    """
    store = load_vector_store(embedding_adapter, filepath)
    if not store:
        logging.info("No vector store found or load failed. Returning empty context.")
        return []

    try:
        # 检索更多文档以便后续过滤
        search_k = k * 3 if prefer_external else k
        docs = store.similarity_search_with_score(query, k=min(search_k, 20))
        
        if not docs:
            logging.info(f"No relevant documents found for query '{query}'. Returning empty context.")
            return []
        
        # 过滤和排序逻辑
        filtered_docs = []
        external_docs = []
        chapter_docs = []
        
        for doc, score in docs:
            metadata = doc.metadata if hasattr(doc, 'metadata') and doc.metadata else {}
            source_type = metadata.get('source_type', 'unknown')
            chapter_num = metadata.get('chapter_num')
            
            # 过滤近期章节（避免重复）
            if current_chapter_num and chapter_num:
                if current_chapter_num - chapter_num <= 2:
                    continue  # 跳过近3章内容
            
            doc_info = {
                'content': doc.page_content,
                'metadata': metadata,
                'score': score
            }
            
            if source_type == 'knowledge' or source_type == 'external':
                external_docs.append(doc_info)
            elif source_type == 'chapter':
                chapter_docs.append(doc_info)
            else:
                # 未知类型，根据内容判断
                if '第' in doc.page_content and '章' in doc.page_content:
                    chapter_docs.append(doc_info)
                else:
                    external_docs.append(doc_info)
        
        # 优先外部知识，然后补充章节内容
        if prefer_external:
            filtered_docs = external_docs[:k] + chapter_docs[:max(0, k - len(external_docs))]
        else:
            filtered_docs = (external_docs + chapter_docs)[:k]
        
        # 如果还不够，从原始结果中补充
        if len(filtered_docs) < k:
            remaining = k - len(filtered_docs)
            for doc, score in docs:
                if len(filtered_docs) >= k:
                    break
                # 检查是否已包含
                content = doc.page_content
                if not any(d['content'] == content for d in filtered_docs):
                    filtered_docs.append({
                        'content': content,
                        'metadata': doc.metadata if hasattr(doc, 'metadata') else {},
                        'score': score
                    })
        
        logging.info(f"Retrieved {len(filtered_docs)} documents for query: {query[:50]}...")
        return filtered_docs[:k]
        
    except Exception as e:
        logging.warning(f"Similarity search failed: {e}")
        traceback.print_exc()
        return []

def _get_sentence_transformer(model_name: str = 'paraphrase-MiniLM-L6-v2'):
    """获取sentence transformer模型，处理SSL问题"""
    try:
        # 设置torch环境变量
        os.environ["TORCH_ALLOW_TF32_CUBLAS_OVERRIDE"] = "0"
        os.environ["TORCH_CUDNN_V8_API_ENABLED"] = "0"
        
        # 禁用SSL验证
        ssl._create_default_https_context = ssl._create_unverified_context
        
        # ...existing code...
    except Exception as e:
        logging.error(f"Failed to load sentence transformer model: {e}")
        traceback.print_exc()
        return None
