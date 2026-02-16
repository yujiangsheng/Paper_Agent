# 智能体详解

> 6 个专业智能体，共 26 项技能 — 详细说明
>
> Author: Jiangsheng Yu

---

## 概览

| 智能体 | 类名 | ID | 默认领域 | 技能数 |
|--------|------|----|----------|--------|
| 数学推导 | `MathAgent` | `math` | MATHEMATICS | 6 |
| 物理推理 | `PhysicsAgent` | `physics` | PHYSICS, ENGINEERING | 4 |
| 计算机分析 | `CSAgent` | `cs` | COMPUTER_SCIENCE | 4 |
| 文献综述 | `LiteratureAgent` | `literature` | 全领域 | 4 |
| 方法论批评 | `MethodologyAgent` | `methodology` | 全领域 | 4 |
| 论文续写 | `WritingAgent` | `writing` | 全领域 | 4 |

---

## 1. 数学推导智能体 (`MathAgent`)

**文件**: `src/paper_agent/agents/math_derivation.py`
**ID**: `math`
**名称**: 数学推导智能体
**优先领域**: `MATHEMATICS`

### 技能与策略

| 技能 | 策略 | 适用实体类型 | 说明 |
|------|------|-------------|------|
| 推论推导 | `COROLLARY` | THEOREM, LEMMA, PROPOSITION, COROLLARY | 对已知定理令参数取特殊值、加强前提条件，推导更具体的推论 |
| 定理推广 | `GENERALIZATION` | THEOREM, LEMMA, PROPOSITION | 放松前提条件或扩展适用范围（如有限维→无穷维） |
| 定理组合 | `COMBINATION` | THEOREM, LEMMA, PROPOSITION, COROLLARY | 寻找两个定理的可组合接口，链式推导新结论 |
| 对偶/对称发现 | `DUALITY` | THEOREM, LEMMA, PROPOSITION | 探索对偶形式（正空间↔对偶空间、上界↔下界等） |
| 类比迁移 | `ANALOGY` | THEOREM, LEMMA, PROPOSITION | 识别核心结构，迁移到"近亲"结构（群→半群等） |
| 逆命题探索 | `CONVERSE` | THEOREM, LEMMA, PROPOSITION | 分析逆命题和否命题是否成立，判断充要条件 |

---

## 2. 物理推理智能体 (`PhysicsAgent`)

**文件**: `src/paper_agent/agents/physics_reasoning.py`
**ID**: `physics`
**名称**: 物理推理智能体
**优先领域**: `PHYSICS`, `ENGINEERING`

### 技能与策略

| 技能 | 策略 | 适用实体类型 | 说明 |
|------|------|-------------|------|
| 量纲分析 | `DIMENSIONAL_ANALYSIS` | EQUATION, LAW, MODEL, RESULT | 检验量纲一致性，利用 Buckingham π 定理发现无量纲组合 |
| 极限情形分析 | `LIMITING_CASE` | EQUATION, LAW, THEOREM, MODEL | 取极端参数值（v→0、ℏ→0、T→0 等）推导简化形式 |
| 对称性论证 | `SYMMETRY_ARGUMENT` | EQUATION, LAW, MODEL, PRINCIPLE | 利用系统对称性推导守恒量（Noether 定理）和新物理关系 |
| 思想实验 | `THOUGHT_EXPERIMENT` | LAW, PRINCIPLE, HYPOTHESIS, MODEL | 构造理想化场景检验定律边界、揭示理论间矛盾 |

---

## 3. 计算机科学分析智能体 (`CSAgent`)

**文件**: `src/paper_agent/agents/cs_analysis.py`
**ID**: `cs`
**名称**: 计算机科学智能体
**优先领域**: `COMPUTER_SCIENCE`

### 技能与策略

| 技能 | 策略 | 适用实体类型 | 说明 |
|------|------|-------------|------|
| 复杂度分析 | `COMPLEXITY_ANALYSIS` | ALGORITHM, METHOD, THEOREM, RESULT | 推导时间/空间复杂度上下界，使用主定理、摊还分析等工具 |
| 算法优化 | `ALGORITHM_OPTIMIZATION` | ALGORITHM, METHOD | 通过更高效数据结构、并行化、近似算法等改进性能 |
| 问题规约 | `REDUCTION` | ALGORITHM, THEOREM, RESULT, METHOD | 多项式时间规约到已知问题，或从已知难问题规约以证明困难性 |
| 抽象泛化 | `ABSTRACTION` | ALGORITHM, METHOD, MODEL | 将具体算法抽象为通用框架、设计模式或接口 |

---

## 4. 文献综述智能体 (`LiteratureAgent`)

**文件**: `src/paper_agent/agents/literature_review.py`
**ID**: `literature`
**名称**: 文献综述智能体
**优先领域**: 全领域（MATHEMATICS, PHYSICS, COMPUTER_SCIENCE, CHEMISTRY, BIOLOGY, ENGINEERING, INTERDISCIPLINARY）

### 技能与策略

| 技能 | 策略 | 适用实体类型 | 说明 |
|------|------|-------------|------|
| 跨论文综合 | `SYNTHESIS` | THEOREM, RESULT, FINDING, CLAIM, OBSERVATION, HYPOTHESIS | 识别多篇论文间的共同主题和隐含联系，形成综合性结论 |
| 矛盾发现 | `PATTERN_RECOGNITION` | THEOREM, RESULT, FINDING, CLAIM, HYPOTHESIS | 对比不同结论/假说，发现潜在矛盾并分析原因 |
| 研究脉络梳理 | `DECOMPOSITION` | CONCEPT, METHOD, THEOREM, RESULT | 追踪研究主题的发展脉络，识别关键里程碑 |
| 知识空白识别 | `CROSS_DOMAIN_TRANSFER` | THEOREM, RESULT, FINDING, CONCEPT, METHOD | 系统性寻找未被探索的区域和缺失的理论环节 |

---

## 5. 研究方法论智能体 (`MethodologyAgent`)

**文件**: `src/paper_agent/agents/methodology_critic.py`
**ID**: `methodology`
**名称**: 研究方法论智能体
**优先领域**: 全领域

### 技能与策略

| 技能 | 策略 | 适用实体类型 | 说明 |
|------|------|-------------|------|
| 方法论评估 | `PATTERN_RECOGNITION` | METHOD, EXPERIMENT, RESULT, MODEL | 从内部一致性、统计严谨性、可复现性等维度评估研究方法 |
| 实验设计建议 | `DECOMPOSITION` | RESULT, FINDING, CLAIM, HYPOTHESIS | 基于结论和方法局限性，设计进一步的验证实验或对照实验 |
| 方法迁移 | `CROSS_DOMAIN_TRANSFER` | METHOD, ALGORITHM, MODEL | 将方法适配到新领域，分析迁移条件和预期效果 |
| 方法分解与重构 | `DECOMPOSITION` | METHOD, ALGORITHM, MODEL | 将复杂方法分解为独立模块，探索重新组合的可能性 |

---

## 6. 论文续写智能体 (`WritingAgent`)

**文件**: `src/paper_agent/agents/writing_synthesis.py`
**ID**: `writing`
**名称**: 论文续写智能体
**优先领域**: 全领域

### 技能与策略

| 技能 | 策略 | 适用实体类型 | 说明 |
|------|------|-------------|------|
| 后续工作预测 | `PATTERN_RECOGNITION` | THEOREM, RESULT, FINDING, ALGORITHM, METHOD | 分析局限性和未解决问题，预测最有价值的后续研究方向 |
| 假说生成 | `SYNTHESIS` | THEOREM, RESULT, FINDING, OBSERVATION | 基于已有结论和知识空白，生成可检验的新假说 |
| 综合论证写作 | `SYNTHESIS` | THEOREM, RESULT, FINDING, CLAIM, OBSERVATION | 组织分散结论为连贯论证链条，生成学术论文段落 |
| 创新点提炼 | `CROSS_DOMAIN_TRANSFER` | THEOREM, RESULT, METHOD, ALGORITHM, FINDING | 发现隐含的创新价值和不同成果组合产生的新洞察 |

---

## 智能体调度机制

### 领域路由

`AgentRegistry` 根据论文领域通过 `select_agents_for_domain(domain)` 决定调度：

```python
# MATHEMATICS       → MathAgent 优先, + 通用智能体
# PHYSICS/ENGINEERING → PhysicsAgent 优先, + 通用智能体
# COMPUTER_SCIENCE  → CSAgent 优先, + 通用智能体
# 其他领域          → LiteratureAgent, MethodologyAgent, WritingAgent
```

通用智能体（LiteratureAgent、MethodologyAgent、WritingAgent）支持所有领域，总会被选中。

### 技能追踪与演化

- 每次推导后通过 `record_verification_result()` 记录成功/失败
- 演化引擎动态调整策略优先级和技能熟练度
- 成功率低于 30% 的策略降级，高于 70% 的策略升级
- 详见 [演化机制](evolution.md)

---

## BaseAgent 抽象基类

所有智能体继承自 `BaseAgent` (`agents/base_agent.py`)，必须实现：

| 抽象方法 | 签名 | 说明 |
|---------|------|------|
| `capability()` | `→ AgentCapability` | 返回智能体能力描述（ID、名称、领域、技能列表） |
| `derive()` | `(graph, source_entities, depth) → list[DerivationCandidate]` | 完整推导流程 |
| `_build_prompt()` | `(strategy, entities, context) → str` | 构建推导 prompt |

基类提供的公共方法：

| 方法 | 说明 |
|------|------|
| `agent_id` / `name` | 属性，从 `capability()` 缓存获取 |
| `get_skills()` | 获取当前技能列表（含演化后的熟练度） |
| `get_active_strategies()` | 获取当前激活的策略列表 |
| `get_strategy_priority()` | 获取策略的动态优先级 |
| `record_experience()` | 记录推导经验到演化引擎 |
| `get_relevant_knowledge()` | 从知识库检索相关知识注入 prompt |
