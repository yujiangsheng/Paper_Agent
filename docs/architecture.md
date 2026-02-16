# 系统架构

> Paper Agent 多智能体科技论文分析与推导系统 — 架构设计文档
>
> Author: Jiangsheng Yu

---

## 总体架构

系统采用 **五阶段管线** (pipeline) 架构，每个阶段职责清晰、可独立测试。

```
┌─────────────────────────────────────────────────────────────┐
│                     Paper Agent 系统架构                      │
│                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────────────────┐   │
│  │  阶段 1   │ →  │  阶段 2   │ →  │      阶段 3          │   │
│  │ 论文解析  │    │ 图谱构建  │    │  多智能体推导         │   │
│  │          │    │          │    │  (6 智能体 × 26 技能)  │   │
│  └──────────┘    └──────────┘    └──────────────────────┘   │
│                                            │                │
│                                            ▼                │
│  ┌──────────────┐              ┌──────────────────────┐     │
│  │    阶段 5     │ ←            │      阶段 4          │     │
│  │ 演化学习+输出 │              │  多层验证 & 修正      │     │
│  └──────────────┘              └──────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

---

## 各阶段详解

### 阶段 1: 论文解析 & 领域检测

**模块**: `PaperParser` (`paper_parser.py`)

1. 使用 PyMuPDF (fitz) 从 PDF 提取纯文本
2. 将文本按章节/长度分段（单段上限 24,000 字符）
3. 调用 LLM 检测论文学科领域（`DOMAIN_DETECTION` prompt）
4. 逐段调用 LLM 提取结构化科学实体（`PAPER_EXTRACTION` prompt）
5. 实体去重（ID 冲突时自动追加后缀）

**输入**: PDF 文件路径  
**输出**: `list[ScientificEntity]` + `PaperDomain`

### 阶段 2: 知识图谱构建

**模块**: `KnowledgeGraph` (`knowledge_graph.py`)

1. 将每个实体作为节点添加到 NetworkX 有向图
2. 根据实体的 `dependencies` 和 `derived_from` 自动创建边
3. 提供多维度查询接口（按领域、类型、来源、智能体等）

**输入**: `list[ScientificEntity]`  
**输出**: 填充完毕的 `KnowledgeGraph` 实例

### 阶段 3: 多智能体推导

**模块**: `AgentRegistry` + 6 个智能体类

1. `AgentRegistry` 根据论文领域路由到合适的智能体
2. 每个智能体按策略优先级顺序调用 LLM 执行推导
3. 推导前从知识库检索历史知识注入 prompt
4. 支持多轮推导（第 1 轮基于论文实体，后续轮基于已推导实体）

**输入**: `KnowledgeGraph` + 源实体列表  
**输出**: `list[DerivationCandidate]`

### 阶段 4: 多层验证与修正

**模块**: `VerificationModule` (`verification.py`)

1. **自洽性检查**: 多次独立 LLM 判定，取多数投票
2. **反例搜索**: 尝试构造反例推翻候选
3. **论证有效性**: 逐步检查论证链
4. **综合评分**: 加权融合各层分数
5. **自动修正**: 对未通过验证的候选尝试修正（最多 3 轮）

**输入**: `list[DerivationCandidate]`  
**输出**: 验证通过的实体加入知识图谱

### 阶段 5: 演化学习与输出

**模块**: `EvolutionEngine` + `OutputManager`

1. 从本次推导经验中提炼可复用知识
2. 持久化所有演化数据（经验、技能统计、知识库）
3. 生成多格式输出（Markdown / LaTeX / JSON）

**输入**: `KnowledgeGraph` + 演化数据  
**输出**: 文件系统中的报告和数据文件

---

## 核心模块关系

```
main.py (主流程)
    ├── PaperParser       →  LLMClient, config, models
    ├── KnowledgeGraph    →  models (ScientificEntity)
    ├── AgentRegistry     →  6 × BaseAgent 子类
    │   ├── MathAgent         →  math_prompts
    │   ├── PhysicsAgent      →  physics_prompts
    │   ├── CSAgent           →  cs_prompts
    │   ├── LiteratureAgent   →  literature_prompts
    │   ├── MethodologyAgent  →  methodology_prompts
    │   └── WritingAgent      →  writing_prompts
    ├── VerificationModule →  shared_prompts
    ├── EvolutionEngine   →  ExperienceStore, SkillTracker, KnowledgeBase
    └── OutputManager     →  export_all(graph, registry, evolution)
```

---

## 数据流

```
PDF 论文
  │
  ▼
raw_text (str)
  │
  ├─→ PaperDomain (枚举)
  │
  ▼
list[ScientificEntity]  ←── 论文原始实体 (source="paper")
  │
  ▼
KnowledgeGraph (NetworkX DiGraph)
  │
  ├─→ list[DerivationCandidate]  ←── 智能体推导候选
  │       │
  │       ▼
  │   VerificationResult
  │       │
  │       ├─ passed → 加入图谱 (source="derived")
  │       ├─ 猜想 → 标记为 CONJECTURE 后加入
  │       └─ 失败 → try_fix → 再验证 / 丢弃
  │
  ▼
OutputManager → Markdown / LaTeX / JSON 文件

EvolutionEngine (并行数据流)
  │
  ├── ExperienceStore → data/experience.json
  ├── SkillTracker    → data/skill_stats.json
  └── KnowledgeBase   → data/knowledge_base.json
```

---

## 配置层级

```
AppConfig
├── OllamaConfig    (LLM: 模型、温度、上下文窗口、超时、重试)
├── ReasoningConfig (推理: 深度、候选数、置信阈值、修正轮数)
├── VerificationConfig (验证: 试验次数、反例搜索开关)
├── EvolutionConfig (演化: 持久化路径、衰减系数、升降级阈值、去重阈值)
└── AgentConfig     (智能体: 启用列表、各智能体独立温度)
```

所有配置通过命令行参数覆盖，见 `python -m paper_agent --help`。
