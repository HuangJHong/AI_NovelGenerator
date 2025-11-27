# novel_generator/chapter.py
# -*- coding: utf-8 -*-
"""
章节草稿生成及获取历史章节文本、当前章节摘要等
"""
import os
import json
import logging
import re  # 添加re模块导入
from llm_adapters import create_llm_adapter
from prompt_definitions import (
    first_chapter_draft_prompt, 
    next_chapter_draft_prompt, 
    summarize_recent_chapters_prompt,
    knowledge_filter_prompt,
    knowledge_search_prompt
)
from chapter_directory_parser import get_chapter_info_from_blueprint
from novel_generator.common import invoke_with_cleaning
from utils import read_file, clear_file_content, save_string_to_txt
from novel_generator.vectorstore_utils import (
    get_relevant_context_from_vector_store,
    load_vector_store  # 添加导入
)
logging.basicConfig(
    filename='app.log',      # 日志文件名
    filemode='a',            # 追加模式（'w' 会覆盖）
    level=logging.INFO,      # 记录 INFO 及以上级别的日志
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

def get_last_n_chapters_text(chapters_dir: str, current_chapter_num: int, n: int = 3) -> list:
    """
    从目录 chapters_dir 中获取最近 n 章的文本内容，返回文本列表。
    """
    texts = []
    start_chap = max(1, current_chapter_num - n)
    for c in range(start_chap, current_chapter_num):
        chap_file = os.path.join(chapters_dir, f"chapter_{c}.txt")
        if os.path.exists(chap_file):
            text = read_file(chap_file).strip()
            texts.append(text)
        else:
            texts.append("")
    return texts

def summarize_recent_chapters(
    interface_format: str,
    api_key: str,
    base_url: str,
    model_name: str,
    temperature: float,
    max_tokens: int,
    chapters_text_list: list,
    novel_number: int,            # 新增参数
    chapter_info: dict,           # 新增参数
    next_chapter_info: dict,      # 新增参数
    timeout: int = 600
) -> str:  # 修改返回值类型为 str，不再是 tuple
    """
    根据前三章内容生成当前章节的精准摘要。
    如果解析失败，则返回空字符串。
    """
    try:
        combined_text = "\n".join(chapters_text_list).strip()
        if not combined_text:
            return ""
            
        # 限制组合文本长度
        max_combined_length = 4000
        if len(combined_text) > max_combined_length:
            combined_text = combined_text[-max_combined_length:]
            
        llm_adapter = create_llm_adapter(
            interface_format=interface_format,
            base_url=base_url,
            model_name=model_name,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout
        )
        
        # 确保所有参数都有默认值
        chapter_info = chapter_info or {}
        next_chapter_info = next_chapter_info or {}
        
        prompt = summarize_recent_chapters_prompt.format(
            combined_text=combined_text,
            novel_number=novel_number,
            chapter_title=chapter_info.get("chapter_title", "未命名"),
            chapter_role=chapter_info.get("chapter_role", "常规章节"),
            chapter_purpose=chapter_info.get("chapter_purpose", "内容推进"),
            suspense_level=chapter_info.get("suspense_level", "中等"),
            foreshadowing=chapter_info.get("foreshadowing", "无"),
            plot_twist_level=chapter_info.get("plot_twist_level", "★☆☆☆☆"),
            chapter_summary=chapter_info.get("chapter_summary", ""),
            next_chapter_number=novel_number + 1,
            next_chapter_title=next_chapter_info.get("chapter_title", "（未命名）"),
            next_chapter_role=next_chapter_info.get("chapter_role", "过渡章节"),
            next_chapter_purpose=next_chapter_info.get("chapter_purpose", "承上启下"),
            next_chapter_summary=next_chapter_info.get("chapter_summary", "衔接过渡内容"),
            next_chapter_suspense_level=next_chapter_info.get("suspense_level", "中等"),
            next_chapter_foreshadowing=next_chapter_info.get("foreshadowing", "无特殊伏笔"),
            next_chapter_plot_twist_level=next_chapter_info.get("plot_twist_level", "★☆☆☆☆")
        )
        
        response_text = invoke_with_cleaning(llm_adapter, prompt)
        summary = extract_summary_from_response(response_text)
        
        if not summary:
            logging.warning("Failed to extract summary, using full response")
            return response_text[:2000]  # 限制长度
            
        return summary[:2000]  # 限制摘要长度
        
    except Exception as e:
        logging.error(f"Error in summarize_recent_chapters: {str(e)}")
        return ""

def extract_summary_from_response(response_text: str) -> str:
    """从响应文本中提取摘要部分"""
    if not response_text:
        return ""
        
    # 查找摘要标记
    summary_markers = [
        "当前章节摘要:", 
        "章节摘要:",
        "摘要:",
        "本章摘要:"
    ]
    
    for marker in summary_markers:
        if (marker in response_text):
            parts = response_text.split(marker, 1)
            if len(parts) > 1:
                return parts[1].strip()
    
    return response_text.strip()

def format_chapter_info(chapter_info: dict) -> str:
    """将章节信息字典格式化为文本"""
    template = """
章节编号：第{number}章
章节标题：《{title}》
章节定位：{role}
核心作用：{purpose}
主要人物：{characters}
关键道具：{items}
场景地点：{location}
伏笔设计：{foreshadow}
悬念密度：{suspense}
转折程度：{twist}
章节简述：{summary}
"""
    return template.format(
        number=chapter_info.get('chapter_number', '未知'),
        title=chapter_info.get('chapter_title', '未知'),
        role=chapter_info.get('chapter_role', '未知'),
        purpose=chapter_info.get('chapter_purpose', '未知'),
        characters=chapter_info.get('characters_involved', '未指定'),
        items=chapter_info.get('key_items', '未指定'),
        location=chapter_info.get('scene_location', '未指定'),
        foreshadow=chapter_info.get('foreshadowing', '无'),
        suspense=chapter_info.get('suspense_level', '一般'),
        twist=chapter_info.get('plot_twist_level', '★☆☆☆☆'),
        summary=chapter_info.get('chapter_summary', '未提供')
    )

def parse_search_keywords(response_text: str) -> list:
    """
    解析关键词格式，支持多种分隔符
    支持格式：
    - 科技公司·数据泄露
    - 科技公司 数据泄露
    - 科技公司、数据泄露
    - 科技公司,数据泄露
    """
    if not response_text or not response_text.strip():
        return []
    
    keyword_groups = []
    lines = response_text.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # 移除行号、序号等前缀
        line = re.sub(r'^\d+[\.\)、]\s*', '', line)
        line = re.sub(r'^[-\*•]\s*', '', line)
        
        # 尝试多种分隔符
        if '·' in line:
            keywords = [kw.strip() for kw in line.split('·') if kw.strip()]
        elif '、' in line:
            keywords = [kw.strip() for kw in line.split('、') if kw.strip()]
        elif ',' in line:
            keywords = [kw.strip() for kw in line.split(',') if kw.strip()]
        elif ' ' in line:
            keywords = [kw.strip() for kw in line.split() if kw.strip() and len(kw.strip()) > 1]
        else:
            # 如果没有分隔符，整行作为一个关键词
            if len(line) > 2:
                keywords = [line]
            else:
                continue
        
        # 过滤太短的关键词，组合成检索词
        valid_keywords = [kw for kw in keywords if len(kw) >= 2]
        if valid_keywords:
            keyword_groups.append(' '.join(valid_keywords[:4]))  # 最多4个关键词组合
    
    return keyword_groups[:8]  # 最多返回8组

def apply_content_rules(texts: list, novel_number: int) -> list:
    """应用内容处理规则"""
    processed = []
    for text in texts:
        if re.search(r'第[\d]+章', text) or re.search(r'chapter_[\d]+', text):
            chap_nums = list(map(int, re.findall(r'\d+', text)))
            recent_chap = max(chap_nums) if chap_nums else 0
            time_distance = novel_number - recent_chap
            
            if time_distance <= 2:
                processed.append(f"[SKIP] 跳过近章内容：{text[:120]}...")
            elif 3 <= time_distance <= 5:
                processed.append(f"[MOD40%] {text}（需修改≥40%）")
            else:
                processed.append(f"[OK] {text}（可引用核心）")
        else:
            processed.append(f"[PRIOR] {text}（优先使用）")
    return processed

def apply_knowledge_rules(contexts: list, chapter_num: int) -> list:
    """应用知识库使用规则"""
    processed = []
    for text in contexts:
        # 检测历史章节内容
        if "第" in text and "章" in text:
            # 提取章节号判断时间远近
            chap_nums = [int(s) for s in text.split() if s.isdigit()]
            recent_chap = max(chap_nums) if chap_nums else 0
            time_distance = chapter_num - recent_chap
            
            # 相似度处理规则
            if time_distance <= 3:  # 近三章内容
                processed.append(f"[历史章节限制] 跳过近期内容: {text[:50]}...")
                continue
                
            # 允许引用但需要转换
            processed.append(f"[历史参考] {text} (需进行30%以上改写)")
        else:
            # 第三方知识优先处理
            processed.append(f"[外部知识] {text}")
    return processed

def get_filtered_knowledge_context(
    api_key: str,
    base_url: str,
    model_name: str,
    interface_format: str,
    embedding_adapter,
    filepath: str,
    chapter_info: dict,
    retrieved_texts: list,
    max_tokens: int = 2048,
    timeout: int = 600
) -> str:
    """
    优化后的知识过滤处理
    改进：保留更多有用信息，减少过度过滤
    """
    if not retrieved_texts:
        return "（无相关知识库内容）"

    try:
        # 先进行简单预处理，保留更多内容
        processed_texts = []
        for text in retrieved_texts:
            # 跳过明确标记为跳过的内容
            if text.startswith("[SKIP]") or text.startswith("[历史章节限制]"):
                continue
            processed_texts.append(text)
        
        if not processed_texts:
            return "（无相关知识库内容）"
        
        # 限制总长度，但保留更多条目
        max_total_length = 3000  # 增加总长度限制
        formatted_texts = []
        current_length = 0
        
        for i, text in enumerate(processed_texts, 1):
            # 移除预处理标记，保留原始内容
            clean_text = text
            for prefix in ["[PRIOR]", "[OK]", "[MOD40%]", "[TECHNIQUE", "[SETTING", "[GENERAL", "[知识库", "[历史章节", "[写作技法", "[设定资料", "[参考内容"]:
                if text.startswith(prefix):
                    # 保留标签但提取内容
                    parts = text.split("] ", 1)
                    if len(parts) > 1:
                        clean_text = parts[1]
                    break
            
            text_length = len(clean_text)
            if current_length + text_length > max_total_length and formatted_texts:
                # 如果超过限制，截断当前文本
                remaining = max_total_length - current_length
                if remaining > 100:  # 至少保留100字符
                    clean_text = clean_text[:remaining] + "..."
                    formatted_texts.append(f"[知识{i}]\n{clean_text}")
                break
            
            formatted_texts.append(f"[知识{i}]\n{clean_text}")
            current_length += text_length
        
        # 使用格式化函数处理章节信息
        formatted_chapter_info = (
            f"当前章节：第{chapter_info.get('chapter_number', '?')}章《{chapter_info.get('chapter_title', '')}》\n"
            f"章节定位：{chapter_info.get('chapter_role', '')}\n"
            f"核心目标：{chapter_info.get('chapter_purpose', '')}\n"
            f"关键要素：{chapter_info.get('characters_involved', '')} | "
            f"{chapter_info.get('key_items', '')} | "
            f"{chapter_info.get('scene_location', '')}\n"
            f"伏笔设计：{chapter_info.get('foreshadowing', '无')}"
        )

        # 使用改进的过滤提示词
        prompt = knowledge_filter_prompt.format(
            chapter_info=formatted_chapter_info,
            retrieved_texts="\n\n".join(formatted_texts) if formatted_texts else "（无检索结果）"
        )
        
        llm_adapter = create_llm_adapter(
            interface_format=interface_format,
            base_url=base_url,
            model_name=model_name,
            api_key=api_key,
            temperature=0.4,  # 稍微提高温度以保留更多创意
            max_tokens=max_tokens,
            timeout=timeout
        )
        
        filtered_content = invoke_with_cleaning(llm_adapter, prompt)
        
        # 如果过滤后内容为空或太短，返回原始内容的简化版本
        if not filtered_content or len(filtered_content.strip()) < 50:
            # 返回前3条知识，简单格式化
            simplified = "\n\n".join([f"• {text.split('] ', 1)[-1][:200]}..." if '] ' in text else f"• {text[:200]}..." 
                                     for text in processed_texts[:3]])
            return f"（知识库参考内容）\n{simplified}" if simplified else "（无相关知识库内容）"
        
        return filtered_content
        
    except Exception as e:
        logging.error(f"Error in knowledge filtering: {str(e)}")
        # 出错时返回原始内容的简化版本
        if retrieved_texts:
            simplified = "\n\n".join([f"• {text.split('] ', 1)[-1][:200]}..." if '] ' in text else f"• {text[:200]}..." 
                                     for text in retrieved_texts[:3]])
            return f"（知识库参考内容-未过滤）\n{simplified}"
        return "（内容过滤过程出错）"

def build_chapter_prompt(
    api_key: str,
    base_url: str,
    model_name: str,
    filepath: str,
    novel_number: int,
    word_number: int,
    temperature: float,
    user_guidance: str,
    characters_involved: str,
    key_items: str,
    scene_location: str,
    time_constraint: str,
    embedding_api_key: str,
    embedding_url: str,
    embedding_interface_format: str,
    embedding_model_name: str,
    embedding_retrieval_k: int = 2,
    interface_format: str = "openai",
    max_tokens: int = 2048,
    timeout: int = 600
) -> str:
    """
    构造当前章节的请求提示词（完整实现版）
    修改重点：
    1. 优化知识库检索流程
    2. 新增内容重复检测机制
    3. 集成提示词应用规则
    """
    # 读取基础文件
    arch_file = os.path.join(filepath, "Novel_architecture.txt")
    novel_architecture_text = read_file(arch_file)
    directory_file = os.path.join(filepath, "Novel_directory.txt")
    blueprint_text = read_file(directory_file)
    global_summary_file = os.path.join(filepath, "global_summary.txt")
    global_summary_text = read_file(global_summary_file)
    character_state_file = os.path.join(filepath, "character_state.txt")
    character_state_text = read_file(character_state_file)
    
    # 获取章节信息
    chapter_info = get_chapter_info_from_blueprint(blueprint_text, novel_number)
    chapter_title = chapter_info["chapter_title"]
    chapter_role = chapter_info["chapter_role"]
    chapter_purpose = chapter_info["chapter_purpose"]
    suspense_level = chapter_info["suspense_level"]
    foreshadowing = chapter_info["foreshadowing"]
    plot_twist_level = chapter_info["plot_twist_level"]
    chapter_summary = chapter_info["chapter_summary"]

    # 获取下一章节信息
    next_chapter_number = novel_number + 1
    next_chapter_info = get_chapter_info_from_blueprint(blueprint_text, next_chapter_number)
    next_chapter_title = next_chapter_info.get("chapter_title", "（未命名）")
    next_chapter_role = next_chapter_info.get("chapter_role", "过渡章节")
    next_chapter_purpose = next_chapter_info.get("chapter_purpose", "承上启下")
    next_chapter_suspense = next_chapter_info.get("suspense_level", "中等")
    next_chapter_foreshadow = next_chapter_info.get("foreshadowing", "无特殊伏笔")
    next_chapter_twist = next_chapter_info.get("plot_twist_level", "★☆☆☆☆")
    next_chapter_summary = next_chapter_info.get("chapter_summary", "衔接过渡内容")

    # 创建章节目录
    chapters_dir = os.path.join(filepath, "chapters")
    os.makedirs(chapters_dir, exist_ok=True)

    # 知识库检索函数（统一处理）
    def retrieve_knowledge_context(summary_text=""):
        """检索知识库内容"""
        try:
            # 生成检索关键词（结合主题和设定）
            llm_adapter = create_llm_adapter(
                interface_format=interface_format,
                base_url=base_url,
                model_name=model_name,
                api_key=api_key,
                temperature=0.3,
                max_tokens=max_tokens,
                timeout=timeout
            )
            
            # 从小说设定中提取主题关键词
            topic_keywords = ""
            if novel_architecture_text:
                # 提取前300字符作为主题参考
                topic_keywords = novel_architecture_text[:300]
            
            search_prompt = knowledge_search_prompt.format(
                chapter_number=novel_number,
                chapter_title=chapter_title,
                characters_involved=characters_involved,
                key_items=key_items,
                scene_location=scene_location,
                chapter_role=chapter_role,
                chapter_purpose=chapter_purpose,
                foreshadowing=foreshadowing,
                short_summary=summary_text or chapter_summary,
                user_guidance=user_guidance,
                time_constraint=time_constraint
            )
            
            # 添加主题信息到检索提示
            if topic_keywords:
                search_prompt += f"\n\n小说主题参考：\n{topic_keywords}\n\n请结合上述主题信息生成检索关键词，确保能检索到与主题相关的知识库内容。"
            
            search_response = invoke_with_cleaning(llm_adapter, search_prompt)
            keyword_groups = parse_search_keywords(search_response)
            
            # 如果没有生成关键词，使用默认关键词（基于主题和章节信息）
            if not keyword_groups:
                # 从章节标题、角色、道具等提取关键词
                default_keywords = []
                if chapter_title:
                    default_keywords.append(chapter_title)
                if characters_involved:
                    default_keywords.extend([c.strip() for c in characters_involved.split(',')[:2]])
                if key_items:
                    default_keywords.append(key_items)
                if scene_location:
                    default_keywords.append(scene_location)
                if topic_keywords:
                    # 从主题中提取关键词
                    words = re.findall(r'[\u4e00-\u9fa5]{2,}', topic_keywords)
                    default_keywords.extend(words[:5])  # 增加关键词数量
                
                keyword_groups = [' '.join(default_keywords[:4])] if default_keywords else []

            # 执行向量检索（使用改进的检索接口）
            all_contexts = []
            from embedding_adapters import create_embedding_adapter
            embedding_adapter = create_embedding_adapter(
                embedding_interface_format,
                embedding_api_key,
                embedding_url,
                embedding_model_name
            )
            
            store = load_vector_store(embedding_adapter, filepath)
            if store:
                collection_size = store._collection.count()
                # 增加检索数量，确保获取足够的知识库内容
                actual_k = min(embedding_retrieval_k * 2, max(4, collection_size))  # 增加检索数量
                
                # 使用新的检索接口，优先外部知识
                for group in keyword_groups:
                    doc_list = get_relevant_context_from_vector_store(
                        embedding_adapter=embedding_adapter,
                        query=group,
                        filepath=filepath,
                        k=actual_k,
                        current_chapter_num=novel_number,
                        prefer_external=True  # 优先外部知识
                    )
                    
                    if doc_list:
                        for doc_info in doc_list:
                            content = doc_info.get('content', '')
                            metadata = doc_info.get('metadata', {})
                            source_type = metadata.get('source_type', 'unknown')
                            source_name = metadata.get('source_name', 'unknown')
                            
                            # 根据来源类型和关键词类型添加标签
                            if source_type == 'knowledge':
                                if any(kw in group.lower() for kw in ["技法", "手法", "模板", "技巧", "方法"]):
                                    all_contexts.append(f"[写作技法-{source_name}] {content}")
                                elif any(kw in group.lower() for kw in ["设定", "技术", "世界观", "背景"]):
                                    all_contexts.append(f"[设定资料-{source_name}] {content}")
                                else:
                                    all_contexts.append(f"[知识库-{source_name}] {content}")
                            elif source_type == 'chapter':
                                chapter_num = metadata.get('chapter_num', '?')
                                all_contexts.append(f"[历史章节-第{chapter_num}章] {content}")
                            else:
                                all_contexts.append(f"[参考内容] {content}")

            # 应用内容规则（改进版）
            processed_contexts = apply_content_rules(all_contexts, novel_number)
            
            # 执行知识过滤
            chapter_info_for_filter = {
                "chapter_number": novel_number,
                "chapter_title": chapter_title,
                "chapter_role": chapter_role,
                "chapter_purpose": chapter_purpose,
                "characters_involved": characters_involved,
                "key_items": key_items,
                "scene_location": scene_location,
                "foreshadowing": foreshadowing,
                "suspense_level": suspense_level,
                "plot_twist_level": plot_twist_level,
                "chapter_summary": summary_text or chapter_summary,
                "time_constraint": time_constraint
            }
            
            filtered_context = get_filtered_knowledge_context(
                api_key=api_key,
                base_url=base_url,
                model_name=model_name,
                interface_format=interface_format,
                embedding_adapter=embedding_adapter,
                filepath=filepath,
                chapter_info=chapter_info_for_filter,
                retrieved_texts=processed_contexts,
                max_tokens=max_tokens,
                timeout=timeout
            )
            
            return filtered_context
            
        except Exception as e:
            logging.error(f"知识处理流程异常：{str(e)}")
            return "（知识库处理失败）"
    
    # 第一章：直接检索知识库
    if novel_number == 1:
        filtered_context = retrieve_knowledge_context()
        return first_chapter_draft_prompt.format(
            novel_number=novel_number,
            word_number=word_number,
            chapter_title=chapter_title,
            chapter_role=chapter_role,
            chapter_purpose=chapter_purpose,
            suspense_level=suspense_level,
            foreshadowing=foreshadowing,
            plot_twist_level=plot_twist_level,
            chapter_summary=chapter_summary,
            characters_involved=characters_involved,
            key_items=key_items,
            scene_location=scene_location,
            time_constraint=time_constraint,
            user_guidance=user_guidance,
            novel_setting=novel_architecture_text,
            filtered_context=filtered_context  # 添加知识库内容
        )

    # 获取前文内容和摘要（仅后续章节需要）
    recent_texts = get_last_n_chapters_text(chapters_dir, novel_number, n=3)
    
    try:
        logging.info("Attempting to generate summary")
        short_summary = summarize_recent_chapters(
            interface_format=interface_format,
            api_key=api_key,
            base_url=base_url,
            model_name=model_name,
            temperature=temperature,
            max_tokens=max_tokens,
            chapters_text_list=recent_texts,
            novel_number=novel_number,
            chapter_info=chapter_info,
            next_chapter_info=next_chapter_info,
            timeout=timeout
        )
        logging.info("Summary generated successfully")
    except Exception as e:
        logging.error(f"Error in summarize_recent_chapters: {str(e)}")
        short_summary = "（摘要生成失败）"

    # 获取前一章结尾
    previous_excerpt = ""
    for text in reversed(recent_texts):
        if text.strip():
            previous_excerpt = text[-800:] if len(text) > 800 else text
            break

    # 后续章节：在生成摘要后检索知识库
    filtered_context = retrieve_knowledge_context(short_summary)

    # 返回最终提示词
    return next_chapter_draft_prompt.format(
        user_guidance=user_guidance if user_guidance else "无特殊指导",
        global_summary=global_summary_text,
        previous_chapter_excerpt=previous_excerpt,
        character_state=character_state_text,
        short_summary=short_summary,
        novel_number=novel_number,
        chapter_title=chapter_title,
        chapter_role=chapter_role,
        chapter_purpose=chapter_purpose,
        suspense_level=suspense_level,
        foreshadowing=foreshadowing,
        plot_twist_level=plot_twist_level,
        chapter_summary=chapter_summary,
        word_number=word_number,
        characters_involved=characters_involved,
        key_items=key_items,
        scene_location=scene_location,
        time_constraint=time_constraint,
        next_chapter_number=next_chapter_number,
        next_chapter_title=next_chapter_title,
        next_chapter_role=next_chapter_role,
        next_chapter_purpose=next_chapter_purpose,
        next_chapter_suspense_level=next_chapter_suspense,
        next_chapter_foreshadowing=next_chapter_foreshadow,
        next_chapter_plot_twist_level=next_chapter_twist,
        next_chapter_summary=next_chapter_summary,
        filtered_context=filtered_context
    )

def generate_chapter_draft(
    api_key: str,
    base_url: str,
    model_name: str, 
    filepath: str,
    novel_number: int,
    word_number: int,
    temperature: float,
    user_guidance: str,
    characters_involved: str,
    key_items: str,
    scene_location: str,
    time_constraint: str,
    embedding_api_key: str,
    embedding_url: str,
    embedding_interface_format: str,
    embedding_model_name: str,
    embedding_retrieval_k: int = 2,
    interface_format: str = "openai",
    max_tokens: int = 2048,
    timeout: int = 600,
    custom_prompt_text: str = None,
    memori_config: dict = None
) -> str:
    """
    生成章节草稿，支持自定义提示词和 Memori 记忆引擎
    
    参数:
        memori_config: Memori 配置字典，如果提供则启用 Memori 上下文记忆
    """
    # 如果启用了 Memori，在生成前设置
    memori_manager = None
    if memori_config and memori_config.get("enabled", False):
        try:
            from memori_manager import setup_memori_for_novel
            memori_manager = setup_memori_for_novel(filepath, memori_config)
            if memori_manager:
                logging.info(f"🧠 Memori 已启用，将为第 {novel_number} 章注入上下文记忆")
        except Exception as e:
            logging.warning(f"启用 Memori 失败: {e}，将使用常规模式生成")
    
    if custom_prompt_text is None:
        prompt_text = build_chapter_prompt(
            api_key=api_key,
            base_url=base_url,
            model_name=model_name,
            filepath=filepath,
            novel_number=novel_number,
            word_number=word_number,
            temperature=temperature,
            user_guidance=user_guidance,
            characters_involved=characters_involved,
            key_items=key_items,
            scene_location=scene_location,
            time_constraint=time_constraint,
            embedding_api_key=embedding_api_key,
            embedding_url=embedding_url,
            embedding_interface_format=embedding_interface_format,
            embedding_model_name=embedding_model_name,
            embedding_retrieval_k=embedding_retrieval_k,
            interface_format=interface_format,
            max_tokens=max_tokens,
            timeout=timeout
        )
    else:
        prompt_text = custom_prompt_text

    chapters_dir = os.path.join(filepath, "chapters")
    os.makedirs(chapters_dir, exist_ok=True)

    llm_adapter = create_llm_adapter(
        interface_format=interface_format,
        base_url=base_url,
        model_name=model_name,
        api_key=api_key,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=timeout
    )

    # Memori 会自动拦截 OpenAI 兼容的调用并注入上下文
    # 对于支持 OpenAI 接口的适配器，Memori 会自动工作
    chapter_content = invoke_with_cleaning(llm_adapter, prompt_text)
    if not chapter_content.strip():
        logging.warning("Generated chapter draft is empty.")
    chapter_file = os.path.join(chapters_dir, f"chapter_{novel_number}.txt")
    clear_file_content(chapter_file)
    save_string_to_txt(chapter_content, chapter_file)
    logging.info(f"[Draft] Chapter {novel_number} generated as a draft.")
    
    if memori_manager:
        logging.info(f"✅ 第 {novel_number} 章已生成，相关内容已记录到 Memori 记忆库")
    
    return chapter_content
