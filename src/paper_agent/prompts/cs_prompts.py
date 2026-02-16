"""
计算机科学 Prompt 集合
======================

为 CSAgent 的 4 种推导策略提供 prompt 模板:

- ``STRATEGY_COMPLEXITY_ANALYSIS``:      复杂度分析 — 时间/空间界
- ``STRATEGY_ALGORITHM_OPTIMIZATION``:   算法优化 — 瓶颈识别与改进
- ``STRATEGY_PROBLEM_REDUCTION``:        问题规约 — 难度关系证明
- ``STRATEGY_ABSTRACTION``:              抽象泛化 — 通用框架提取
"""

STRATEGY_COMPLEXITY_ANALYSIS = """\
你是一位理论计算机科学家。请对以下算法/方法进行复杂度分析。

**算法/方法**：{method_name}
**描述**：
{algorithm_description}

**已知复杂度**：{known_complexity}

**任务**：
1. 分析时间复杂度（最好/平均/最坏情况）。
2. 分析空间复杂度。
3. 尝试推导更紧的上界或下界。
4. 与同问题的已知最优算法比较。
5. 分析是否存在自适应复杂度（对特定输入更高效）。

JSON 数组输出:
```json
{{
  "name": "复杂度分析结论名称",
  "statement": "完整的复杂度陈述 (LaTeX，如 $O(n \\\\log n)$)",
  "conditions": ["成立条件（如输入分布假设）"],
  "conclusions": ["具体的复杂度界"],
  "proof": "分析过程",
  "importance": 3,
  "novelty": 2
}}
```
只输出 JSON。
"""

STRATEGY_ALGORITHM_OPTIMIZATION = """\
你是一位算法工程专家。请对以下算法提出优化方案。

**算法**：{method_name}
**描述**：
{algorithm_description}

**当前复杂度**：{current_complexity}
**约束条件**：{constraints}

**任务**：
1. 分析当前算法的瓶颈。
2. 提出至少 2 种优化方案:
   - 数据结构替换（如线性搜索→哈希表/平衡树）
   - 算法范式转换（如穷举→动态规划→贪心）
   - 并行化/分布式化策略
   - 近似/随机化算法转换
3. 对每种优化方案，分析新的复杂度和正确性。

JSON 数组输出:
```json
{{
  "name": "优化方案名称",
  "statement": "优化后算法的完整描述",
  "conditions": ["适用条件"],
  "conclusions": ["新的复杂度界"],
  "proof": "正确性论证和复杂度分析",
  "optimization_type": "优化类型",
  "importance": 4,
  "novelty": 3
}}
```
只输出 JSON。
"""

STRATEGY_PROBLEM_REDUCTION = """\
你是一位理论计算机科学家。请分析以下问题与已知问题之间的规约关系。

**问题**：{problem_name}
**描述**：
{problem_description}

**已知结果**：{known_results}

**任务**：
1. 该问题是否可以规约到某个已知问题？（利用已有解法）
2. 是否存在从已知难问题到该问题的规约？（证明计算不可行性）
3. 该问题与哪些问题等价？
4. 是否存在保持近似比的规约？

JSON 数组输出:
```json
{{
  "name": "规约关系描述",
  "statement": "完整的规约陈述",
  "conditions": ["规约条件"],
  "conclusions": ["规约结论（如 NP-hard 证明）"],
  "proof": "规约构造和正确性证明",
  "importance": 4,
  "novelty": 3
}}
```
只输出 JSON。
"""

STRATEGY_ABSTRACTION = """\
你是一位软件架构和算法设计专家。请将以下具体方法/算法抽象为更通用的框架。

**方法/算法**：{method_name}
**描述**：
{method_description}

**适用场景**：{applicable_context}

**任务**：
1. 识别方法中的核心计算原语和不变量。
2. 将具体的数据类型和操作抽象为接口/协议。
3. 给出抽象框架的形式化描述。
4. 列举至少 2 个该框架可应用的新领域/新问题。

JSON 数组输出:
```json
{{
  "name": "抽象框架名称",
  "statement": "框架的形式化描述",
  "conditions": ["框架适用条件"],
  "conclusions": ["框架的性质和保证"],
  "proof": "抽象过程和正确性论证",
  "applications": ["可能的应用场景"],
  "importance": 4,
  "novelty": 4
}}
```
只输出 JSON。
"""
