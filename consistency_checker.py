# consistency_checker.py
# -*- coding: utf-8 -*-
from llm_adapters import create_llm_adapter

# ============== 增加对"剧情要点/未解决冲突"进行检查的可选引导 ==============
CONSISTENCY_PROMPT = """\
请检查下面的小说设定与最新章节是否存在明显冲突或不一致之处，如有请列出：
- 小说设定：
{novel_setting}

- 角色状态（可能包含重要信息）：
{character_state}

- 前文摘要：
{global_summary}

- 已记录的未解决冲突或剧情要点：
{plot_arcs}

- 最新章节内容：
{chapter_text}

请仔细检查以下方面：
1. 人物性格、身份、关系是否前后一致
2. 时间线和事件顺序是否合理
3. 场景描述和世界观设定是否矛盾
4. 剧情发展是否忽略了重要的伏笔或未解决冲突
5. 关键道具、能力等设定是否前后矛盾

如果存在冲突或不一致，请在开头明确标注【发现冲突】，然后详细列出所有问题；
如果没有发现问题，请返回"【无冲突】经过检查，未发现明显冲突或不一致之处。"
"""

# 自动修复冲突的提示词
FIX_CONFLICT_PROMPT = """\
检测到以下章节存在冲突或不一致问题：

【冲突分析】
{conflict_analysis}

【需要修复的章节内容】
{chapter_text}

【参考信息】
- 小说设定：
{novel_setting}

- 角色状态：
{character_state}

- 前文摘要：
{global_summary}

- 剧情要点：
{plot_arcs}

请根据上述冲突分析和参考信息，对章节内容进行修复，确保：
1. 解决所有指出的冲突和不一致之处
2. 保持故事的连贯性和逻辑性
3. 尽可能保留原文的风格和精彩片段
4. 确保修复后的内容与前文设定完全一致

请直接输出修复后的完整章节内容，不要添加任何解释或说明：
"""

def check_consistency(
    novel_setting: str,
    character_state: str,
    global_summary: str,
    chapter_text: str,
    api_key: str,
    base_url: str,
    model_name: str,
    temperature: float = 0.3,
    plot_arcs: str = "",
    interface_format: str = "OpenAI",
    max_tokens: int = 2048,
    timeout: int = 600
) -> tuple[str, bool]:
    """
    调用模型做简单的一致性检查。可扩展更多提示或校验规则。
    新增: 会额外检查对"未解决冲突或剧情要点"（plot_arcs）的衔接情况。
    
    返回: (检查结果文本, 是否存在冲突)
    """
    prompt = CONSISTENCY_PROMPT.format(
        novel_setting=novel_setting if novel_setting else "暂无设定",
        character_state=character_state if character_state else "暂无角色状态",
        global_summary=global_summary if global_summary else "暂无前文摘要",
        plot_arcs=plot_arcs if plot_arcs else "暂无记录的剧情要点",
        chapter_text=chapter_text
    )

    llm_adapter = create_llm_adapter(
        interface_format=interface_format,
        base_url=base_url,
        model_name=model_name,
        api_key=api_key,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=timeout
    )

    # 调试日志
    print("\n[ConsistencyChecker] Prompt >>>", prompt)

    response = llm_adapter.invoke(prompt)
    if not response:
        return "审校Agent无回复", False
    
    # 调试日志
    print("[ConsistencyChecker] Response <<<", response)
    
    # 判断是否存在冲突
    has_conflict = "【发现冲突】" in response or ("【无冲突】" not in response and "无明显冲突" not in response)

    return response, has_conflict


def fix_conflict_chapter(
    conflict_analysis: str,
    chapter_text: str,
    novel_setting: str,
    character_state: str,
    global_summary: str,
    plot_arcs: str,
    api_key: str,
    base_url: str,
    model_name: str,
    temperature: float = 0.7,
    interface_format: str = "OpenAI",
    max_tokens: int = 4096,
    timeout: int = 600
) -> str:
    """
    自动修复存在冲突的章节内容
    
    参数:
        conflict_analysis: 冲突分析结果
        chapter_text: 原始章节文本
        其他参数: 用于提供上下文信息
    
    返回: 修复后的章节文本
    """
    prompt = FIX_CONFLICT_PROMPT.format(
        conflict_analysis=conflict_analysis,
        chapter_text=chapter_text,
        novel_setting=novel_setting if novel_setting else "暂无设定",
        character_state=character_state if character_state else "暂无角色状态",
        global_summary=global_summary if global_summary else "暂无前文摘要",
        plot_arcs=plot_arcs if plot_arcs else "暂无记录的剧情要点"
    )
    
    llm_adapter = create_llm_adapter(
        interface_format=interface_format,
        base_url=base_url,
        model_name=model_name,
        api_key=api_key,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=timeout
    )
    
    print("\n[ConflictFixer] 开始修复章节冲突...")
    
    response = llm_adapter.invoke(prompt)
    if not response:
        return chapter_text  # 如果修复失败，返回原文
    
    print("[ConflictFixer] 修复完成")
    
    return response.strip()
