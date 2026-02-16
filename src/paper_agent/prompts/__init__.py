"""
Prompt 模板子包
===============

存放所有发送给 LLM 的 prompt 模板。

模块划分:
  - ``shared_prompts``:      通用 prompt（论文实体提取、领域检测、验证、修正）
  - ``math_prompts``:        数学推导策略 prompt（推论/推广/组合/对偶/类比/逆命题）
  - ``physics_prompts``:     物理推理策略 prompt（量纲/极限/对称/思想实验）
  - ``cs_prompts``:          CS 分析策略 prompt（复杂度/优化/规约/抽象）
  - ``literature_prompts``:  文献综述策略 prompt（综合/矛盾/脉络/空白）
  - ``methodology_prompts``: 方法论策略 prompt（评估/实验设计/迁移/分解）
  - ``writing_prompts``:     续写策略 prompt（预测/假说/论证/创新）

所有 prompt 均使用中文指令 + JSON 输出格式，
通过 ``str.format()`` 注入动态参数。
"""
