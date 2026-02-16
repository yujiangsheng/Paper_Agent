"""
文献综述 Prompt 集合
====================

为 LiteratureAgent 的 4 种推导策略提供 prompt 模板:

- ``STRATEGY_CROSS_PAPER_SYNTHESIS``:  跨论文综合 — 提炼元级别结论
- ``STRATEGY_CONTRADICTION_DETECTION``: 矛盾发现 — 分析结论冲突
- ``STRATEGY_RESEARCH_LINEAGE``:       脉络梳理 — 追踪发展路径
- ``STRATEGY_KNOWLEDGE_GAP``:          空白识别 — 发现未探索区域
"""

STRATEGY_CROSS_PAPER_SYNTHESIS = """\
你是一位资深科研综述专家。请综合以下 {num_entities} 个研究结论/实体，提炼出更高层次的综合性认识。

**研究实体摘要**:
{entity_summaries}

**任务**:
1. 识别这些结论之间的共同主题和关联。
2. 发现互补的观点——一个结论补充了另一个的不足。
3. 提出综合后的元级别 (meta-level) 结论。
4. 评估综合结论的可靠性和覆盖范围。

JSON 数组输出:
```json
{{
  "name": "综合结论名称",
  "statement": "综合后的元级别结论",
  "conditions": ["综合结论成立的前提"],
  "conclusions": ["核心要点"],
  "proof": "综合推理过程",
  "importance": 4,
  "novelty": 3
}}
```
只输出 JSON。
"""

STRATEGY_CONTRADICTION_DETECTION = """\
你是一位严格的科研批评者。请仔细对比以下 {num_entities} 个研究结论，发现潜在矛盾。

**研究实体摘要**:
{entity_summaries}

**任务**:
1. 逐对比较结论，检查是否存在直接矛盾。
2. 分析表面矛盾是否源于:
   - 前提条件的差异
   - 术语/定义的不同
   - 适用范围的不同
   - 真正的理论冲突
3. 对每个矛盾，提出可能的解决方向。

JSON 数组输出:
```json
{{
  "name": "矛盾描述",
  "statement": "矛盾的详细说明",
  "conditions": ["矛盾产生的条件"],
  "conclusions": ["解决方向建议"],
  "proof": "矛盾分析过程",
  "contradiction_type": "条件差异 | 定义差异 | 范围差异 | 理论冲突",
  "importance": 4,
  "novelty": 3
}}
```
只输出 JSON。
"""

STRATEGY_RESEARCH_LINEAGE = """\
你是一位科学史专家。请基于以下 {num_entities} 个研究实体，梳理研究发展脉络。

**研究实体摘要**:
{entity_summaries}

**任务**:
1. 按逻辑/时间顺序排列这些结论。
2. 识别关键的里程碑节点（哪些结论开启了新方向）。
3. 标记技术路线的分化点。
4. 预测可能的未来发展方向。

JSON 数组输出:
```json
{{
  "name": "脉络分析结论",
  "statement": "研究发展脉络的描述",
  "conditions": ["分析依据"],
  "conclusions": ["关键发现——里程碑/分化/趋势"],
  "proof": "脉络分析推理",
  "importance": 3,
  "novelty": 2
}}
```
只输出 JSON。
"""

STRATEGY_KNOWLEDGE_GAP = """\
你是一位善于发现研究空白的科研导师。请分析以下 {num_entities} 个研究实体之间的知识空白。

**研究实体摘要**:
{entity_summaries}

**任务**:
1. 系统检查已有结论覆盖了哪些方面，遗漏了哪些方面。
2. 识别:
   - 未被验证的隐含假设
   - 条件范围间的空白区域
   - 缺失的理论环节
   - 需要但尚未存在的实验验证
3. 对每个空白，评估填补的可行性和价值。

JSON 数组输出:
```json
{{
  "name": "知识空白名称",
  "statement": "空白的详细描述",
  "conditions": ["相关的已知条件"],
  "conclusions": ["填补建议"],
  "proof": "分析推理过程",
  "gap_type": "假设未验证 | 条件空白 | 理论缺环 | 实验缺失",
  "importance": 5,
  "novelty": 4
}}
```
只输出 JSON。
"""
