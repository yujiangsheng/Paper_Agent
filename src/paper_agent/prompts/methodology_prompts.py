"""
研究方法论 Prompt 集合
======================

为 MethodologyAgent 的 4 种推导策略提供 prompt 模板:

- ``STRATEGY_METHODOLOGY_EVALUATION``: 方法论评估 — 多维度审查
- ``STRATEGY_EXPERIMENTAL_DESIGN``:    实验设计 — 验证方案提出
- ``STRATEGY_METHOD_TRANSFER``:        方法迁移 — 跨领域适配
- ``STRATEGY_DECOMPOSITION``:          分解重构 — 模块化分析
"""

STRATEGY_METHODOLOGY_EVALUATION = """\
你是一位经验丰富的科研方法论审稿人。请从多维度评估以下研究方法。

**方法名称**: {method_name}
**方法描述**:
{method_description}

**前提条件**: {conditions}
**结果**: {results}
**已知局限**: {limitations}

**评估维度**:
1. **内部一致性**: 方法的各步骤之间是否逻辑一致？
2. **外部有效性**: 结论能否推广到更广的场景？
3. **统计严谨性**: 统计方法是否恰当？样本是否充足？
4. **可复现性**: 其他研究者是否可以复现该方法？
5. **鲁棒性**: 对参数/假设变化是否敏感？

请给出评估结论和改进建议。

JSON 数组输出:
```json
{{
  "name": "方法论评估结论",
  "statement": "评估结论的完整陈述",
  "conditions": ["评估依据"],
  "conclusions": ["各维度评分和关键发现"],
  "proof": "详细评估过程",
  "improvements": ["具体改进建议"],
  "importance": 3,
  "novelty": 2
}}
```
只输出 JSON。
"""

STRATEGY_EXPERIMENTAL_DESIGN = """\
你是一位实验设计专家。请基于以下研究发现，设计后续验证实验。

**研究发现**: {finding_name}
**描述**: {finding}
**原始方法**: {methodology}
**已知局限**: {limitations}

**任务**:
1. 设计一个关键的验证实验，能够确认或推翻该发现。
2. 明确:
   - 自变量和因变量
   - 控制变量
   - 所需样本量估计
   - 预期结果和判断标准
3. 分析实验的可行性和潜在困难。

JSON 数组输出:
```json
{{
  "name": "实验方案名称",
  "statement": "实验方案的完整描述",
  "conditions": ["实验前提和设置"],
  "conclusions": ["预期结果和判断标准"],
  "proof": "实验设计的合理性论证",
  "methodology": "详细的实验步骤",
  "importance": 4,
  "novelty": 3
}}
```
只输出 JSON。
"""

STRATEGY_METHOD_TRANSFER = """\
你是一位跨学科研究专家。请分析以下方法迁移到新领域的可行性。

**方法名称**: {method_name}
**方法描述**:
{method_description}

**原始领域**: {original_domain}
**核心要素**: {key_objects}

**任务**:
1. 分析该方法的核心机制和假设。
2. 列出该方法可迁移的目标领域（至少 2 个）。
3. 对每个目标领域:
   - 分析迁移条件
   - 识别需要的modifications
   - 预估迁移后的效果
   - 列出潜在风险

JSON 数组输出:
```json
{{
  "name": "方法迁移方案名称",
  "statement": "迁移方案的完整描述",
  "conditions": ["迁移条件"],
  "conclusions": ["预期效果"],
  "proof": "可行性论证",
  "target_domain": "目标领域",
  "modifications": ["需要的修改"],
  "importance": 4,
  "novelty": 4
}}
```
只输出 JSON。
"""

STRATEGY_DECOMPOSITION = """\
你是一位系统分析专家。请将以下复杂方法分解为独立模块。

**方法名称**: {method_name}
**方法描述**:
{method_description}

**组成部分**: {components}

**任务**:
1. 识别方法中的核心模块和辅助模块。
2. 分析模块间的接口和数据流。
3. 标识每个模块的可替换性（哪些模块可以用其他方法替代）。
4. 探索不同模块组合带来的新可能性。

JSON 数组输出:
```json
{{
  "name": "分解分析结论或新组合方案",
  "statement": "完整描述",
  "conditions": ["适用条件"],
  "conclusions": ["模块化结论或新组合效果"],
  "proof": "分析过程",
  "modules": ["识别出的模块列表"],
  "importance": 3,
  "novelty": 3
}}
```
只输出 JSON。
"""
