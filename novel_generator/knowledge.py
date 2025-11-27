#novel_generator/knowledge.py
# -*- coding: utf-8 -*-
"""
知识文件导入至向量库（advanced_split_content、import_knowledge_file）
"""
import os
import logging
import re
import traceback
import nltk
import warnings
from utils import read_file
from novel_generator.vectorstore_utils import load_vector_store, init_vector_store
from langchain.docstore.document import Document

# 禁用特定的Torch警告
warnings.filterwarnings('ignore', message='.*Torch was not compiled with flash attention.*')
os.environ["TOKENIZERS_PARALLELISM"] = "false"
logging.basicConfig(
    filename='app.log',      # 日志文件名
    filemode='a',            # 追加模式（'w' 会覆盖）
    level=logging.INFO,      # 记录 INFO 及以上级别的日志
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
def advanced_split_content(content: str, similarity_threshold: float = 0.7, max_length: int = 1200) -> list:
    """
    通用智能文本切分策略，适用于各种文本格式
    - 自动识别文本结构（标题、段落、列表等）
    - 保持语义完整性，避免过度切分
    - 智能合并相关段落
    - 支持Markdown、纯文本、带编号文档等多种格式
    
    Args:
        content: 要切分的文本内容
        similarity_threshold: 相似度阈值（暂未使用，保留接口兼容性）
        max_length: 最大段落长度（字符数），默认1200以保持更大语义单元
    
    Returns:
        切分后的文本段落列表
    """
    if not content.strip():
        return []
    
    # 按行分割，保留换行符信息
    lines = content.split('\n')
    
    def is_title_line(line):
        """检测各种格式的标题行"""
        line = line.strip()
        if not line:
            return False, 0
        
        # Markdown标题 (# ## ### 等)
        md_match = re.match(r'^(#{1,6})\s+', line)
        if md_match:
            return True, len(md_match.group(1))
        
        # 数字编号标题 (1. 2. 3. 或 1、2、3、)
        num_match = re.match(r'^(\d+)[\.、]\s+', line)
        if num_match:
            return True, 1
        
        # 中文编号标题 (一、二、三、 或 第一章、第一节 等)
        cn_num_match = re.match(r'^[一二三四五六七八九十]+[、\.]\s*', line)
        if cn_num_match:
            return True, 1
        
        # 字母编号标题 (A. B. C. 或 a) b) c) 等)
        letter_match = re.match(r'^[A-Za-z][\.\)、]\s+', line)
        if letter_match:
            return True, 1
        
        # 罗马数字标题 (I. II. III. 等)
        roman_match = re.match(r'^[IVX]+[\.\)、]\s+', line)
        if roman_match:
            return True, 1
        
        # 特殊格式：全大写短行可能是标题
        if line.isupper() and len(line) < 100 and not line.endswith('。'):
            return True, 1
        
        return False, 0
    
    def is_list_item(line):
        """检测列表项"""
        line = line.strip()
        if not line:
            return False
        
        # 各种列表标记
        list_patterns = [
            r'^[*\-•]\s+',           # * - • 
            r'^\d+[\.\)、]\s+',      # 1. 1) 1、
            r'^[a-z][\.\)、]\s+',    # a. a) a、
            r'^[A-Z][\.\)、]\s+',    # A. A) A、
            r'^[○●■□]\s+',          # 各种符号
            r'^[（(]\d+[）)]\s+',    # (1) （1）
        ]
        
        for pattern in list_patterns:
            if re.match(pattern, line):
                return True
        
        return False
    
    # 第一步：识别文本结构并合并相关段落
    merged_blocks = []
    current_block = []
    current_block_length = 0
    current_title_level = 0
    
    i = 0
    while i < len(lines):
        line = lines[i]
        line_stripped = line.strip()
        
        # 处理空行
        if not line_stripped:
            # 如果当前块较短，空行可能只是分隔，继续收集
            if current_block and current_block_length < max_length * 0.3:
                # 检查下一行是否是标题或列表
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    is_next_title, _ = is_title_line(next_line)
                    is_next_list = is_list_item(next_line)
                    
                    # 如果下一行是标题或列表，且当前块较短，继续合并
                    if (is_next_title or is_next_list) and current_block_length < max_length * 0.5:
                        current_block.append('')
                        i += 1
                        continue
            
            # 否则，空行表示段落分隔
            if current_block:
                merged_blocks.append('\n'.join(current_block))
                current_block = []
                current_block_length = 0
                current_title_level = 0
            i += 1
            continue
        
        # 检测标题
        is_title, title_level = is_title_line(line_stripped)
        
        if is_title:
            # 如果遇到新标题，先保存当前块
            if current_block:
                merged_blocks.append('\n'.join(current_block))
                current_block = []
                current_block_length = 0
            
            # 开始新块，包含标题
            current_block.append(line)
            current_block_length += len(line_stripped)
            current_title_level = title_level
            
            # 收集标题后的内容，直到下一个同级或更高级标题
            i += 1
            while i < len(lines):
                next_line = lines[i]
                next_line_stripped = next_line.strip()
                
                if not next_line_stripped:
                    # 空行：如果当前块较短，继续收集
                    if current_block_length < max_length * 0.7:
                        current_block.append('')
                        i += 1
                        continue
                    else:
                        break
                
                # 检查是否是同级或更高级标题
                is_next_title, next_title_level = is_title_line(next_line_stripped)
                if is_next_title:
                    # 如果是同级或更高级标题，停止收集
                    if next_title_level <= current_title_level:
                        break
                
                # 如果当前块太长，停止收集
                if current_block_length + len(next_line_stripped) > max_length * 1.3:
                    break
                
                current_block.append(next_line)
                current_block_length += len(next_line_stripped)
                i += 1
            
            # 保存当前块
            if current_block:
                merged_blocks.append('\n'.join(current_block))
                current_block = []
                current_block_length = 0
                current_title_level = 0
            continue
        
        # 普通行：添加到当前块
        line_length = len(line_stripped)
        
        # 如果添加这行会超过限制，先保存当前块
        if current_block and current_block_length + line_length > max_length * 1.1:
            merged_blocks.append('\n'.join(current_block))
            current_block = []
            current_block_length = 0
            current_title_level = 0
        
        current_block.append(line)
        current_block_length += line_length
        i += 1
    
    # 保存最后一个块
    if current_block:
        merged_blocks.append('\n'.join(current_block))
    
    # 第二步：处理过长的块（按语义切分）
    final_segments = []
    min_segment_length = 50  # 最小段落长度
    
    for block in merged_blocks:
        block = block.strip()
        if not block:
            continue
        
        # 如果块长度合适，直接使用
        if len(block) <= max_length:
            if len(block) >= min_segment_length:
                final_segments.append(block)
            continue
        
        # 如果块太长，尝试按子标题或列表项切分
        # 尝试按各种格式的标题切分
        title_patterns = [
            r'\n(?=#{2,6}\s+)',           # Markdown子标题
            r'\n(?=\d+[\.、]\s+)',        # 数字编号
            r'\n(?=[一二三四五六七八九十]+[、\.]\s*)',  # 中文编号
        ]
        
        sub_blocks = None
        for pattern in title_patterns:
            sub_blocks = re.split(pattern, block)
            if len(sub_blocks) > 1:
                break
        
        if sub_blocks and len(sub_blocks) > 1:
            # 有子标题，按子标题切分
            for sub_block in sub_blocks:
                sub_block = sub_block.strip()
                if not sub_block:
                    continue
                
                if len(sub_block) <= max_length:
                    if len(sub_block) >= min_segment_length:
                        final_segments.append(sub_block)
                else:
                    # 子块仍然太长，按列表项或句子切分
                    # 尝试按各种格式的列表项切分
                    list_patterns = [
                        r'\n(?=[*\-•]\s+)',           # * - •
                        r'\n(?=\d+[\.\)、]\s+)',      # 1. 1) 1、
                        r'\n(?=[a-z][\.\)、]\s+)',    # a. a) a、
                        r'\n(?=[A-Z][\.\)、]\s+)',    # A. A) A、
                        r'\n(?=[○●■□]\s+)',          # 各种符号
                    ]
                    
                    list_items = None
                    for pattern in list_patterns:
                        list_items = re.split(pattern, sub_block)
                        if len(list_items) > 1:
                            break
                    
                    if not list_items:
                        list_items = [sub_block]
                    
                    if len(list_items) > 1:
                        # 有列表项，合并列表项直到达到长度
                        current_seg = []
                        current_len = 0
                        
                        for item in list_items:
                            item = item.strip()
                            if not item:
                                continue
                            
                            item_len = len(item)
                            
                            if current_len + item_len > max_length and current_seg:
                                final_segments.append('\n'.join(current_seg))
                                current_seg = [item]
                                current_len = item_len
                            else:
                                current_seg.append(item)
                                current_len += item_len
                        
                        if current_seg:
                            seg_text = '\n'.join(current_seg)
                            if len(seg_text) >= min_segment_length:
                                final_segments.append(seg_text)
                    else:
                        # 没有列表项，按句子切分
                        try:
                            sentences = nltk.sent_tokenize(sub_block)
                        except:
                            sentences = re.split(r'[。！？.!?]\s+', sub_block)
                        
                        current_seg = []
                        current_len = 0
                        
                        for sentence in sentences:
                            sentence = sentence.strip()
                            if not sentence:
                                continue
                            
                            sent_len = len(sentence)
                            
                            if current_len + sent_len > max_length and current_seg:
                                seg_text = ' '.join(current_seg)
                                if len(seg_text) >= min_segment_length:
                                    final_segments.append(seg_text)
                                current_seg = [sentence]
                                current_len = sent_len
                            else:
                                current_seg.append(sentence)
                                current_len += sent_len
                        
                        if current_seg:
                            seg_text = ' '.join(current_seg)
                            if len(seg_text) >= min_segment_length:
                                final_segments.append(seg_text)
        else:
            # 没有子标题，直接按列表项或句子切分
            # 尝试按各种格式的列表项切分
            list_patterns = [
                r'\n(?=[*\-•]\s+)',           # * - •
                r'\n(?=\d+[\.\)、]\s+)',      # 1. 1) 1、
                r'\n(?=[a-z][\.\)、]\s+)',    # a. a) a、
                r'\n(?=[A-Z][\.\)、]\s+)',    # A. A) A、
                r'\n(?=[○●■□]\s+)',          # 各种符号
            ]
            
            list_items = None
            for pattern in list_patterns:
                list_items = re.split(pattern, block)
                if len(list_items) > 1:
                    break
            
            if not list_items:
                list_items = [block]
            
            if len(list_items) > 1:
                current_seg = []
                current_len = 0
                
                for item in list_items:
                    item = item.strip()
                    if not item:
                        continue
                    
                    item_len = len(item)
                    
                    if current_len + item_len > max_length and current_seg:
                        final_segments.append('\n'.join(current_seg))
                        current_seg = [item]
                        current_len = item_len
                    else:
                        current_seg.append(item)
                        current_len += item_len
                
                if current_seg:
                    seg_text = '\n'.join(current_seg)
                    if len(seg_text) >= min_segment_length:
                        final_segments.append(seg_text)
            else:
                # 按句子切分
                try:
                    sentences = nltk.sent_tokenize(block)
                except:
                    sentences = re.split(r'[。！？.!?]\s+', block)
                
                current_seg = []
                current_len = 0
                
                for sentence in sentences:
                    sentence = sentence.strip()
                    if not sentence:
                        continue
                    
                    sent_len = len(sentence)
                    
                    if current_len + sent_len > max_length and current_seg:
                        seg_text = ' '.join(current_seg)
                        if len(seg_text) >= min_segment_length:
                            final_segments.append(seg_text)
                        current_seg = [sentence]
                        current_len = sent_len
                    else:
                        current_seg.append(sentence)
                        current_len += sent_len
                
                if current_seg:
                    seg_text = ' '.join(current_seg)
                    if len(seg_text) >= min_segment_length:
                        final_segments.append(seg_text)
    
    # 第三步：智能合并过短的相邻段落
    if len(final_segments) > 1:
        merged_final = []
        i = 0
        while i < len(final_segments):
            current = final_segments[i]
            
            # 如果当前段落较短，尝试与下一个合并
            if len(current) < min_segment_length * 2 and i + 1 < len(final_segments):
                next_seg = final_segments[i + 1]
                combined = current + '\n\n' + next_seg
                
                # 如果合并后不超过限制，则合并
                if len(combined) <= max_length:
                    merged_final.append(combined)
                    i += 2
                    continue
            
            merged_final.append(current)
            i += 1
        
        final_segments = merged_final
    
    # 最终过滤：移除过短的段落
    final_segments = [seg for seg in final_segments if len(seg.strip()) >= min_segment_length]
    
    return final_segments

def import_knowledge_file(
    embedding_api_key: str,
    embedding_url: str,
    embedding_interface_format: str,
    embedding_model_name: str,
    file_path: str,
    filepath: str,
    knowledge_name: str = None,
    original_file_path: str = None
):
    """
    导入知识库文件到向量库
    
    Args:
        embedding_api_key: Embedding API密钥
        embedding_url: Embedding API地址
        embedding_interface_format: Embedding接口格式
        embedding_model_name: Embedding模型名称
        file_path: 要导入的文件路径（可能是临时文件）
        filepath: 项目文件路径
        knowledge_name: 知识库名称（用于元数据标记），如果为None则使用文件名
        original_file_path: 原始文件路径（用于显示，如果提供则使用此路径）
    """
    logging.info(f"开始导入知识库文件: {file_path}, 接口格式: {embedding_interface_format}, 模型: {embedding_model_name}")
    if not os.path.exists(file_path):
        logging.warning(f"知识库文件不存在: {file_path}")
        return False
    
    content = read_file(file_path)
    if not content.strip():
        logging.warning("知识库文件内容为空。")
        return False
    
    # 使用智能文本切分（针对Markdown格式优化）
    paragraphs = advanced_split_content(content, max_length=1200)  # 使用更大的语义单元以提高质量
    
    # 确定知识库名称
    if not knowledge_name:
        knowledge_name = os.path.splitext(os.path.basename(file_path))[0]
    
    # 确定显示的文件路径（优先使用原始路径）
    display_file_path = original_file_path if original_file_path else file_path
    
    # 为每个段落添加元数据，标记为外部知识
    metadata_list = [
        {
            "source_type": "knowledge",
            "source_name": knowledge_name,
            "file_path": display_file_path,  # 使用原始文件路径
            "original_file_path": display_file_path  # 保存原始路径用于显示
        }
        for _ in paragraphs
    ]
    
    from embedding_adapters import create_embedding_adapter
    embedding_adapter = create_embedding_adapter(
        embedding_interface_format,
        embedding_api_key,
        embedding_url if embedding_url else "http://localhost:11434/api",
        embedding_model_name
    )
    
    # 显示向量库存储路径信息
    from novel_generator.vectorstore_utils import get_vectorstore_dir
    vectorstore_path = get_vectorstore_dir(filepath)
    logging.info(f"知识库将导入到向量库路径: {vectorstore_path}")
    
    store = load_vector_store(embedding_adapter, filepath)
    if not store:
        logging.info("Vector store does not exist or load failed. Initializing a new one for knowledge import...")
        store = init_vector_store(embedding_adapter, paragraphs, filepath, metadata_list)
        if store:
            logging.info(f"知识库文件 '{knowledge_name}' 已成功导入至向量库(新初始化)，共 {len(paragraphs)} 个段落。")
            logging.info(f"向量库位置: {vectorstore_path}")
            return True
        else:
            logging.warning("知识库导入失败，跳过。")
            return False
    else:
        try:
            from langchain.docstore.document import Document
            docs = [Document(page_content=str(p), metadata=metadata_list[i]) for i, p in enumerate(paragraphs)]
            store.add_documents(docs)
            logging.info(f"知识库文件 '{knowledge_name}' 已成功导入至向量库(追加模式)，共 {len(paragraphs)} 个段落。")
            logging.info(f"向量库位置: {vectorstore_path}")
            return True
        except Exception as e:
            logging.warning(f"知识库导入失败: {e}")
            traceback.print_exc()
            return False
