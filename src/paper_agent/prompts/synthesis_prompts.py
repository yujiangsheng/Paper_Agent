"""
论文综合 Prompt 模板
====================

用于 "想法→论文" 工作流的 LLM 提示词。

Prompts:
    IDEA_ANALYSIS: 分析想法文本，提取关键词和搜索查询。
    MULTI_PAPER_SYNTHESIS: 基于多篇论文的实体和新想法，综合推导新结果。
    GENERATE_PAPER_STRUCTURE: 根据想法和推导结果，生成完整论文结构。
    GENERATE_SECTION: 生成论文的某一节内容。
    GENERATE_ABSTRACT: 生成论文摘要。
"""

from __future__ import annotations

__all__ = [
    "IDEA_ANALYSIS",
    "MULTI_PAPER_SYNTHESIS",
    "GENERATE_PAPER_STRUCTURE",
    "GENERATE_SECTION",
    "GENERATE_ABSTRACT",
    "GENERATE_INTRODUCTION",
    "GENERATE_RELATED_WORK",
    "GENERATE_METHOD",
    "GENERATE_CONCLUSION",
]


# ═══════════════════════════════════════════════════════
#  想法分析
# ═══════════════════════════════════════════════════════

IDEA_ANALYSIS = """\
你是一位科研助手。请分析以下研究想法，提取关键信息。

## 研究想法

{idea_text}

## 任务

请严格以 JSON 格式返回以下内容:

```json
{{
    "title": "为这个想法拟一个学术论文标题",
    "domain": "领域 (mathematics / physics / computer_science / chemistry / biology / engineering / interdisciplinary)",
    "keywords": ["关键词1", "关键词2", "关键词3", "关键词4", "关键词5"],
    "search_queries": [
        "用于 Google Scholar 搜索的英文查询1",
        "用于 Google Scholar 搜索的英文查询2",
        "用于 Google Scholar 搜索的英文查询3"
    ],
    "core_claim": "核心主张/假说 (一句话)",
    "methodology": "建议的研究方法",
    "expected_contributions": ["贡献点1", "贡献点2", "贡献点3"]
}}
```

注意:
- search_queries 应该是英文，用于在 Google Scholar 上搜索相关论文
- 查询应该覆盖想法的不同方面，以找到最相关的现有工作
- 关键词应该同时包含中英文（如果想法涉及中文语境）
"""


# ═══════════════════════════════════════════════════════
#  多论文综合推导
# ═══════════════════════════════════════════════════════

MULTI_PAPER_SYNTHESIS = """\
你是一位资深科研工作者。基于以下多篇论文中提取的科学实体和一个新的研究想法，\
请推导出新的结果。

## 新想法

{idea_summary}

## 已有论文的关键实体

{entities_summary}

## 任务

请推导出 **与新想法直接相关** 的新结果。新结果应:
1. 建立在已有论文结果之上（必须明确引用来源论文）
2. 围绕新想法的核心主张展开
3. 提供严谨的论证或证明

请以 JSON 格式返回 **1-3** 个新结果:

```json
{{
    "results": [
        {{
            "name": "新结果名称",
            "type": "theorem / proposition / corollary / observation / claim",
            "statement": "完整陈述",
            "conditions": ["条件1", "条件2"],
            "conclusions": ["结论1"],
            "proof": "证明或论证过程（引用已有实体时使用 [论文标题] 标注）",
            "derived_from": ["所引用的已有实体来源（格式: 论文标题::实体名称）"],
            "importance": 4,
            "novelty": 4,
            "relevance_to_idea": "与新想法的关联说明"
        }}
    ]
}}
```
"""


# ═══════════════════════════════════════════════════════
#  论文结构生成
# ═══════════════════════════════════════════════════════

GENERATE_PAPER_STRUCTURE = """\
你是一位学术论文写作专家。请为以下研究想法和推导结果设计一篇完整论文的章节结构。

## 研究想法

标题: {title}
核心主张: {core_claim}
领域: {domain}

## 推导出的主要结果

{results_summary}

## 引用的论文

{references_summary}

## 任务

请以 JSON 格式返回论文的章节结构:

```json
{{
    "sections": [
        {{
            "id": "abstract",
            "title": "Abstract",
            "description": "本节应包含的内容概述"
        }},
        {{
            "id": "introduction",
            "title": "Introduction",
            "description": "本节应包含的内容概述"
        }},
        {{
            "id": "related_work",
            "title": "Related Work",
            "description": "本节应包含的内容概述"
        }},
        {{
            "id": "methodology",
            "title": "Methodology / Main Results",
            "description": "本节应包含的内容概述"
        }},
        {{
            "id": "results",
            "title": "Results and Discussion",
            "description": "本节应包含的内容概述"
        }},
        {{
            "id": "conclusion",
            "title": "Conclusion",
            "description": "本节应包含的内容概述"
        }}
    ]
}}
```
"""


# ═══════════════════════════════════════════════════════
#  摘要生成
# ═══════════════════════════════════════════════════════

GENERATE_ABSTRACT = """\
你是一位学术论文写作专家。请为以下论文写一段学术摘要。

## 论文信息

标题: {title}
核心主张: {core_claim}
领域: {domain}

## 主要结果

{results_summary}

## 引用的相关论文

{references_summary}

## 要求

- 摘要长度: 150-300 词
- 结构: 背景 → 问题/动机 → 方法 → 主要结果 → 结论/意义
- 语言: 英文学术写作风格
- 直接返回摘要文本，不需要 JSON 格式
"""


# ═══════════════════════════════════════════════════════
#  引言生成
# ═══════════════════════════════════════════════════════

GENERATE_INTRODUCTION = """\
你是一位学术论文写作专家。请为以下论文撰写 Introduction（引言）部分。

## 论文信息

标题: {title}
核心主张: {core_claim}
领域: {domain}

## 主要结果

{results_summary}

## 引用的相关论文

{references_summary}

## 要求

- 结构: 领域背景 → 现有工作不足 → 本文动机 → 本文贡献 → 全文组织
- 引用相关论文时使用 \\cite{{cite_key}} 格式
- 明确列出本文的 2-3 个贡献点
- 语言: 英文学术写作风格
- 直接返回 LaTeX 格式的内容（不要包含 \\section 命令）
"""


# ═══════════════════════════════════════════════════════
#  相关工作生成
# ═══════════════════════════════════════════════════════

GENERATE_RELATED_WORK = """\
你是一位学术论文写作专家。请为以下论文撰写 Related Work（相关工作）部分。

## 论文信息

标题: {title}
领域: {domain}

## 引用的相关论文

{references_detail}

## 本文的核心贡献

{core_claim}

## 要求

- 按主题分组讨论相关工作（不要逐篇罗列）
- 说明每组相关工作与本文的关系（不足 / 启发 / 区别）
- 引用时使用 \\cite{{cite_key}} 格式
- 最后一段说明本文与现有工作的区别
- 语言: 英文学术写作风格
- 直接返回 LaTeX 格式的内容（不要包含 \\section 命令）
"""


# ═══════════════════════════════════════════════════════
#  方法/主要结果生成
# ═══════════════════════════════════════════════════════

GENERATE_METHOD = """\
你是一位学术论文写作专家。请为以下论文撰写核心方法与主要结果部分。

## 论文信息

标题: {title}
核心主张: {core_claim}

## 推导出的新结果

{results_detail}

## 引用的已有结果

{references_summary}

## 要求

- 先介绍方法/框架概述
- 然后逐一展示主要结果（使用 LaTeX theorem/proposition/corollary 环境）
- 每个结果后给出证明或论证（使用 proof 环境）
- 引用已有结果时使用 \\cite{{cite_key}} 格式
- 数学公式使用标准 LaTeX 语法
- 语言: 英文学术写作风格
- 直接返回 LaTeX 格式的内容（不要包含 \\section 命令）
"""


# ═══════════════════════════════════════════════════════
#  结论生成
# ═══════════════════════════════════════════════════════

GENERATE_CONCLUSION = """\
你是一位学术论文写作专家。请为以下论文撰写 Conclusion（结论）部分。

## 论文信息

标题: {title}
核心主张: {core_claim}

## 主要结果

{results_summary}

## 要求

- 简要总结本文的主要贡献
- 讨论结果的意义和局限性
- 提出 2-3 个未来研究方向
- 语言: 英文学术写作风格
- 直接返回 LaTeX 格式的内容（不要包含 \\section 命令）
"""
