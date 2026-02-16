"""
数学推导 Prompt 集合
====================

为 MathAgent 的 6 种推导策略提供 prompt 模板:

- ``STRATEGY_COROLLARY``:       推论推导 — 特殊化已知定理
- ``STRATEGY_GENERALIZATION``:  定理推广 — 放松前提条件
- ``STRATEGY_COMBINATION``:     定理组合 — 链式推导
- ``STRATEGY_DUALITY``:         对偶发现 — 探索对偶形式
- ``STRATEGY_ANALOGY``:         类比迁移 — 迁移到近亲结构
- ``STRATEGY_CONVERSE``:        逆命题探索 — 分析逆命题成立性
"""

STRATEGY_COROLLARY = """\
你是一位严谨的数学家。请基于以下已知定理，通过**特殊化**来推导新的推论。

**已知定理**：
{theorem_statement}

**条件**：{conditions}
**结论**：{conclusions}

**任务**：
1. 列出至少 2 个有意义的特殊情况。
2. 对每个特殊情况，给出完整推论的陈述和简要推导。
3. 评估重要性 (1-5) 和新颖度 (1-5)。

JSON 数组输出，每元素:
```json
{{
  "name": "推论名称",
  "statement": "完整陈述 (LaTeX)",
  "conditions": ["前提条件"],
  "conclusions": ["结论"],
  "proof": "推导过程",
  "importance": 3,
  "novelty": 2
}}
```
只输出 JSON。
"""

STRATEGY_GENERALIZATION = """\
你是一位严谨的数学家。请基于以下已知定理，尝试**推广**。

**已知定理**：
{theorem_statement}

**条件**：{conditions}
**结论**：{conclusions}
**证明技巧**：{proof_techniques}

**任务**：
1. 分析哪些条件可以放松。
2. 判断原始证明是否仍适用。
3. 给出推广后的陈述和证明概要。

JSON 数组输出:
```json
{{
  "name": "推广后定理名称",
  "statement": "完整陈述 (LaTeX)",
  "conditions": ["放松后的条件"],
  "conclusions": ["结论"],
  "proof": "证明概要",
  "importance": 4,
  "novelty": 3,
  "feasibility": "high | medium | low"
}}
```
只输出 JSON。
"""

STRATEGY_COMBINATION = """\
你是一位严谨的数学家。请基于以下两个已知结果推导新结论。

**结果 1**：{theorem_a_name}
陈述：{theorem_a_statement}
条件：{theorem_a_conditions}
结论：{theorem_a_conclusions}

**结果 2**：{theorem_b_name}
陈述：{theorem_b_statement}
条件：{theorem_b_conditions}
结论：{theorem_b_conclusions}

**任务**：分析组合接口，严格推导新定理。

JSON 数组输出:
```json
{{
  "name": "新定理名称",
  "statement": "完整陈述 (LaTeX)",
  "conditions": ["条件"],
  "conclusions": ["结论"],
  "proof": "完整证明",
  "importance": 4,
  "novelty": 3
}}
```
只输出 JSON。
"""

STRATEGY_DUALITY = """\
你是一位严谨的数学家。请探索以下定理的**对偶形式**。

**已知定理**：
{theorem_statement}
**条件**：{conditions}
**数学对象**：{mathematical_objects}

**任务**：分析自然对偶原理，给出对偶定理并验证。

JSON 数组输出:
```json
{{
  "name": "对偶定理名称",
  "statement": "完整陈述 (LaTeX)",
  "conditions": ["条件"],
  "conclusions": ["结论"],
  "proof": "证明",
  "duality_principle": "对偶原理描述",
  "importance": 3,
  "novelty": 3
}}
```
只输出 JSON。
"""

STRATEGY_ANALOGY = """\
你是一位严谨的数学家。请将以下定理迁移到**类似但不同的数学结构**中。

**已知定理**：
{theorem_statement}
**条件**：{conditions}
**数学对象**：{mathematical_objects}

**任务**：识别核心结构，列出近亲结构，逐一分析迁移可能性。

JSON 数组输出:
```json
{{
  "name": "类比定理名称",
  "target_structure": "目标结构",
  "statement": "完整陈述 (LaTeX)",
  "conditions": ["条件"],
  "conclusions": ["结论"],
  "proof": "证明或反例",
  "importance": 3,
  "novelty": 4
}}
```
只输出 JSON。
"""

STRATEGY_CONVERSE = """\
你是一位严谨的数学家。请探索以下定理的**逆命题**和**否命题**。

**已知定理**：
{theorem_statement}
**条件 (P)**：{conditions}
**结论 (Q)**：{conclusions}

**任务**：
1. 逆命题 (Q→P) 是否成立？
2. 否命题 (¬P→¬Q) 是否成立？
3. 是否存在更弱的充分条件或更强的必要条件？

JSON 数组输出:
```json
{{
  "name": "逆命题 / 否命题 / 充要条件版本",
  "type": "converse | contrapositive | equivalent_condition",
  "statement": "完整陈述 (LaTeX)",
  "conditions": ["条件"],
  "conclusions": ["结论"],
  "proof": "证明或反例",
  "holds": true,
  "importance": 3,
  "novelty": 2
}}
```
只输出 JSON。
"""
