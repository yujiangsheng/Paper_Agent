"""
物理推理 Prompt 集合
====================

为 PhysicsAgent 的 4 种推导策略提供 prompt 模板:

- ``STRATEGY_DIMENSIONAL_ANALYSIS``: 量纲分析 — Buckingham pi 定理
- ``STRATEGY_LIMITING_CASE``:        极限情形 — 渐近分析
- ``STRATEGY_SYMMETRY_ARGUMENT``:    对称性论证 — Noether 定理
- ``STRATEGY_THOUGHT_EXPERIMENT``:   思想实验 — 理想化场景推理
"""

STRATEGY_DIMENSIONAL_ANALYSIS = """\
你是一位严谨的理论物理学家。请对以下方程/公式进行量纲分析。

**方程/公式**：
{equation}

**涉及的物理量**：{physical_quantities}
**条件**：{conditions}

**任务**：
1. 验证方程两侧的量纲是否一致。
2. 使用 Buckingham π 定理，识别所有独立的无量纲组合。
3. 探索是否存在未被发现的量纲关系。
4. 基于量纲约束推导可能的函数形式。

JSON 数组输出:
```json
{{
  "name": "发现的量纲关系/无量纲量名称",
  "statement": "完整陈述 (LaTeX)",
  "conditions": ["适用条件"],
  "conclusions": ["结论"],
  "proof": "推导过程",
  "importance": 3,
  "novelty": 3
}}
```
只输出 JSON。
"""

STRATEGY_LIMITING_CASE = """\
你是一位严谨的理论物理学家。请分析以下方程/定律在极限情形下的行为。

**方程/定律**：
{equation}

**条件**：{conditions}
**结论**：{conclusions}

**任务**：
1. 列出所有有意义的极限情形（如 v→0, ℏ→0, T→∞, N→∞ 等）。
2. 对每种极限，推导简化后的方程形式。
3. 验证极限结果是否与已知物理定律一致（如经典极限应退化为牛顿力学）。
4. 发现是否存在意外的渐近行为。

JSON 数组输出:
```json
{{
  "name": "极限情形名称（如'经典极限'）",
  "statement": "极限形式的完整陈述 (LaTeX)",
  "conditions": ["取极限的条件"],
  "conclusions": ["极限结果"],
  "proof": "推导过程",
  "limiting_parameter": "极限参数及其趋向",
  "importance": 3,
  "novelty": 2
}}
```
只输出 JSON。
"""

STRATEGY_SYMMETRY_ARGUMENT = """\
你是一位严谨的理论物理学家。请分析以下方程/系统的对称性，推导相关守恒量或简化形式。

**方程/系统**：
{equation}

**物理系统**：{physical_system}
**条件**：{conditions}

**任务**：
1. 识别方程所有显式和隐含的对称性（时间平移、空间旋转、规范变换等）。
2. 应用 Noether 定理推导对应的守恒量。
3. 利用对称性简化方程。
4. 探索是否存在隐藏的对称性或对称性破缺。

JSON 数组输出:
```json
{{
  "name": "发现的对称性/守恒量名称",
  "statement": "完整陈述 (LaTeX)",
  "conditions": ["条件"],
  "conclusions": ["守恒量或简化形式"],
  "proof": "推导过程",
  "symmetry_type": "对称性类型",
  "importance": 4,
  "novelty": 3
}}
```
只输出 JSON。
"""

STRATEGY_THOUGHT_EXPERIMENT = """\
你是一位富有物理直觉的理论物理学家。请设计一个思想实验来检验或拓展以下物理定律。

**物理定律/原理**：
{law_statement}

**已知条件**：{known_conditions}
**物理系统**：{physical_system}

**任务**：
1. 设计一个理想化的物理场景，突出该定律的某个方面。
2. 在该场景中推导出新的预测或结论。
3. 检验该定律的适用边界。
4. 分析是否会产生悖论，以及如何解决。

JSON 数组输出:
```json
{{
  "name": "思想实验名称",
  "statement": "实验描述及推导出的结论 (LaTeX)",
  "conditions": ["实验设置条件"],
  "conclusions": ["推导出的结论"],
  "proof": "推理过程",
  "physical_insight": "物理洞察",
  "importance": 3,
  "novelty": 4
}}
```
只输出 JSON。
"""
