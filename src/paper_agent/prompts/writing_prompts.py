"""
论文续写 Prompt 集合
====================

为 WritingAgent 的 4 种推导策略提供 prompt 模板:

- ``STRATEGY_FUTURE_WORK``:            后续工作预测 — 方向与路径
- ``STRATEGY_HYPOTHESIS_GENERATION``:  假说生成 — 可检验的新假说
- ``STRATEGY_ARGUMENTATIVE_WRITING``:  论证写作 — 学术论证段落
- ``STRATEGY_INNOVATION_EXTRACTION``:  创新提炼 — 隐含价值发现
"""

STRATEGY_FUTURE_WORK = """\
你是一位资深科研导师。请基于以下 {num_results} 个研究成果，预测最有价值的后续工作方向。

**研究成果摘要**:
{entity_summaries}

**已知局限**: {limitations}

**任务**:
1. 分析当前成果的天花板和未解决问题。
2. 提出至少 3 个有具体操作路径的后续研究方向。
3. 对每个方向评估:
   - 学术价值（能产生什么新知识）
   - 实际影响（能解决什么实际问题）
   - 可行性（需要什么资源和时间）
   - 风险（可能失败的原因）

JSON 数组输出:
```json
{{
  "name": "后续工作方向名称",
  "statement": "方向的详细描述和预期成果",
  "conditions": ["所需前提和资源"],
  "conclusions": ["预期贡献"],
  "proof": "可行性论证",
  "limitations": ["潜在风险"],
  "importance": 4,
  "novelty": 4
}}
```
只输出 JSON。
"""

STRATEGY_HYPOTHESIS_GENERATION = """\
你是一位擅长提出假说的科学家。请基于以下 {num_results} 个研究成果，生成新的可检验假说。

**研究成果摘要**:
{entity_summaries}

**领域**: {domain}

**任务**:
1. 分析已有结论暗示但未明确表述的规律。
2. 生成至少 2 个新假说，每个假说需要:
   - 清晰的陈述（可证明/伪证）
   - 理论基础（为什么合理）
   - 检验方法（如何验证/推翻）
   - 若成立的影响

JSON 数组输出:
```json
{{
  "name": "假说名称",
  "statement": "假说的精确陈述",
  "conditions": ["假说成立的前提"],
  "conclusions": ["假说的推论"],
  "proof": "假说的理论基础和检验方案",
  "importance": 4,
  "novelty": 5
}}
```
只输出 JSON。
"""

STRATEGY_ARGUMENTATIVE_WRITING = """\
你是一位优秀的学术写作专家。请将以下 {num_results} 个分散的研究结论编织为连贯的学术论证。

**研究结论摘要**:
{entity_summaries}

**领域**: {domain}

**任务**:
1. 找出这些结论之间的逻辑线索。
2. 组织为连贯的论证结构:
   - 引入（为什么这些结论重要）
   - 主体（结论如何相互支撑）
   - 综合（整体说明了什么）
3. 提出该论证链引出的新观点。

JSON 数组输出:
```json
{{
  "name": "论证主题",
  "statement": "完整的论证段落（学术写作风格）",
  "conditions": ["论证的前提"],
  "conclusions": ["论证的核心观点"],
  "proof": "论证结构的设计逻辑",
  "importance": 3,
  "novelty": 3
}}
```
只输出 JSON。
"""

STRATEGY_INNOVATION_EXTRACTION = """\
你是一位擅长发现创新价值的科技咨询专家。请从以下 {num_results} 个研究成果中提炼隐含的创新点。

**研究成果摘要**:
{entity_summaries}

**任务**:
1. 发现**单个成果中未被充分挖掘的创新价值**:
   - 方法可以应用到完全不同的问题
   - 理论可以用全新的视角解读
   - 技术路线可以解决看似无关的挑战
2. 发现**多个成果组合产生的涌现创新**:
   - A 的方法 + B 的问题 = 全新解法
   - 不同领域结论的意外汇合
3. 评估每个创新点的原创性和影响力。

JSON 数组输出:
```json
{{
  "name": "创新点名称",
  "statement": "创新点的详细描述",
  "conditions": ["实现条件"],
  "conclusions": ["预期影响"],
  "proof": "创新性论证",
  "innovation_type": "新应用 | 新视角 | 组合创新 | 跨域迁移",
  "importance": 5,
  "novelty": 5
}}
```
只输出 JSON。
"""
