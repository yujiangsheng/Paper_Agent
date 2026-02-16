"""
通用 Prompt 模板
================

包含系统公共的 LLM prompt 模板，被多个模块共用:

- ``PAPER_EXTRACTION``:       论文实体提取（PaperParser 使用）
- ``DOMAIN_DETECTION``:       学科领域检测（PaperParser 使用）
- ``VERIFY_SELF_CONSISTENCY``: 自洽性验证（VerificationModule 使用）
- ``VERIFY_COUNTEREXAMPLE``:  反例搜索（VerificationModule 使用）
- ``VERIFY_PROOF_STEP``:      论证步骤检查（VerificationModule 使用）
- ``FIX_DERIVATION``:         推导修正（VerificationModule 使用）

所有 prompt 的输出格式均为 JSON，通过 LLMClient.generate_json() 自动解析。
"""

# ═══════════════════════════════════════════════════════
#  论文解析 — 通用科技论文实体提取
# ═══════════════════════════════════════════════════════

PAPER_EXTRACTION = """\
你是一位资深的科技论文分析专家。请仔细阅读以下论文内容，**提取所有关键科学实体**。

实体类型包括：
- 数学类: definition, axiom, theorem, lemma, corollary, proposition, conjecture
- 科学类: hypothesis, law, principle, model, equation
- 通用类: concept, method, algorithm, result, observation, experiment, finding, claim

对每个实体，以 **JSON 数组** 格式输出，每个元素包含：

```json
{{
  "id": "实体编号，如 thm_1, alg_1, hyp_1, result_1",
  "type": "上述类型之一",
  "name": "实体名称",
  "statement": "完整的陈述，保留 LaTeX 公式",
  "domain": "mathematics | physics | computer_science | chemistry | biology | engineering | interdisciplinary",
  "conditions": ["前提条件"],
  "conclusions": ["结论"],
  "proof_sketch": "证明/推导概要（若有）",
  "proof_techniques": ["使用的推理/证明方法"],
  "dependencies": ["依赖的其他实体 id"],
  "key_objects": ["涉及的核心科学概念/对象"],
  "tags": ["学科分支标签"],
  "methodology": "所用研究方法（若适用）",
  "limitations": ["已知局限性"],
  "section": "所在章节"
}}
```

**规则**：
1. 保留 LaTeX 公式。
2. 条件和结论要分离清楚。
3. 依赖关系只填论文中明确引用的实体。
4. 请输出**纯 JSON 数组**。

────────────────────────────────
论文内容：

{paper_text}
"""

# ═══════════════════════════════════════════════════════
#  领域检测
# ═══════════════════════════════════════════════════════

DOMAIN_DETECTION = """\
请判断以下论文属于哪个学科领域。

**论文开头内容**:
{paper_head}

请从以下选项中选择最合适的一个:
- mathematics: 纯数学或应用数学
- physics: 物理学（含理论物理、实验物理）
- computer_science: 计算机科学（含 AI、算法、系统）
- chemistry: 化学
- biology: 生物学
- engineering: 工程学
- interdisciplinary: 跨学科

输出 JSON:
```json
{{
  "domain": "选择的领域",
  "confidence": 0.9,
  "sub_fields": ["子领域标签"],
  "reasoning": "判断依据"
}}
```
只输出 JSON。
"""

# ═══════════════════════════════════════════════════════
#  验证 Prompt
# ═══════════════════════════════════════════════════════

VERIFY_SELF_CONSISTENCY = """\
你是一位严谨的科学审稿人。请**独立地**验证以下命题/结论是否正确。
不要参考之前的任何论证，从头开始推理。

**命题/结论**：
{statement}

**前提条件**：{conditions}

输出 JSON：
```json
{{
  "verdict": "correct | incorrect | uncertain",
  "proof_or_counterexample": "你的独立论证或反例",
  "confidence": 0.85,
  "issues": ["发现的任何问题"]
}}
```
只输出 JSON。
"""

VERIFY_COUNTEREXAMPLE = """\
你是一位严格的科学批评者。你的任务是**尝试推翻**以下命题/结论。

**命题/结论**：
{statement}

**前提条件**：{conditions}

**已有论证**：
{proof}

**你的任务**：
1. 构造具体的反例（利用特殊值、边界情况、退化场景等）。
2. 检查论证中是否有逻辑跳跃、循环论证或隐含假设。
3. 检查是否所有条件都被充分利用。
4. 评估结论的鲁棒性。

输出 JSON：
```json
{{
  "counterexample_found": false,
  "counterexample_detail": "若找到反例，详细描述",
  "proof_issues": ["论证中发现的问题"],
  "boundary_issues": ["边界情况问题"],
  "overall_assessment": "sound | has_gaps | flawed",
  "confidence_in_correctness": 0.8
}}
```
只输出 JSON。
"""

VERIFY_PROOF_STEP = """\
你是一位严谨的科学审稿人。请逐步检查以下论证的每一步。

**命题/结论**：
{statement}

**论证**：
{proof}

对每一步，判断其逻辑正确性。

输出 JSON：
```json
{{
  "steps": [
    {{
      "step_description": "步骤描述",
      "is_valid": true,
      "justification": "该步为何成立",
      "used_rules": ["使用的规则/定理/原理"]
    }}
  ],
  "overall_valid": true,
  "score": 0.9
}}
```
只输出 JSON。
"""

FIX_DERIVATION = """\
以下推导在验证中发现了问题，请尝试修正。

**命题/结论**：
{statement}

**原始论证**：
{proof}

**发现的问题**：
{issues}

请：
1. 修正命题/结论的陈述（若需要增加条件或削弱结论）。
2. 给出修正后的完整论证。
3. 如果无法修正，明确说明。

输出 JSON：
```json
{{
  "fixable": true,
  "fixed_statement": "修正后的陈述",
  "fixed_conditions": ["修正后的条件"],
  "fixed_conclusions": ["修正后的结论"],
  "fixed_proof": "修正后的论证",
  "explanation": "修正说明"
}}
```
只输出 JSON。
"""
