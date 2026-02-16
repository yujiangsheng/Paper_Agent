# 配置参考

> Paper Agent 全部配置项及其默认值、说明
>
> Author: Jiangsheng Yu

---

## 命令行参数

```bash
python -m paper_agent [OPTIONS] <pdf_path>
```

### 必选参数

| 参数 | 说明 |
|------|------|
| `pdf_path` | 待分析的 PDF 论文路径 |

### LLM 配置

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--model` | `qwen3:30b` | Ollama 模型名称 |
| `--ollama-url` | `http://localhost:11434` | Ollama 服务地址 |
| `--temperature` | `0.3` | LLM 采样温度 (0.0–2.0) |

### 推理配置

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--depth` | `2` | 最大推导深度（轮数） |
| `--max-candidates` | `10` | 每轮最大候选推导数 |

### 验证与演化

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--no-verify` | `False` | 跳过验证步骤（加速但降低可靠性） |
| `--no-evolution` | `False` | 禁用自我演化（不保存经验与知识） |
| `--data-dir` | `data` | 演化数据持久化目录 |

### 输出与日志

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--output` / `-o` | `output` | 输出文件目录 |
| `--log-level` | `INFO` | 日志级别 (`DEBUG` / `INFO` / `WARNING` / `ERROR`) |

### 并发

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--max-workers` | `4` | 最大并发线程数（设为 1 则顺序执行） |

### 领域与智能体

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--domain` | 自动检测 | 手动指定论文领域（如 `mathematics`、`computer_science`） |
| `--agents` | 根据领域自动选择 | 只启用指定的智能体，空格分隔，如 `--agents math physics cs` |

可选领域值: `mathematics`、`physics`、`computer_science`、`engineering`、`biology`、`chemistry`、`interdisciplinary`

可选智能体值: `math`、`physics`、`cs`、`literature`、`methodology`、`writing`

---

## 配置数据类

系统使用 Python `dataclass` 管理配置。以下是各类的详细说明。

### `OllamaConfig`

LLM 后端配置。

```python
@dataclass
class OllamaConfig:
    base_url: str = "http://localhost:11434"   # Ollama 服务地址
    model: str = "qwen3:30b"                   # 模型名称
    temperature: float = 0.3                    # 采样温度
    top_p: float = 0.9                          # 核采样概率
    num_ctx: int = 32768                        # 上下文窗口 (tokens)
    timeout: int = 600                          # 请求超时 (秒)
    max_retries: int = 3                        # 最大重试次数
```

### `ReasoningConfig`

推理与推导参数。

```python
@dataclass
class ReasoningConfig:
    max_depth: int = 3                         # 推导最大深度
    max_candidates_per_round: int = 10         # 每轮候选数上限
    max_combination_size: int = 2              # 实体组合的最大规模
    confidence_threshold_accept: float = 0.70  # 通过验证最低置信度
    confidence_threshold_conjecture: float = 0.40  # 猜想阈值
    max_fix_iterations: int = 3                # 修正最大迭代次数
```

### `VerificationConfig`

多层验证参数。

```python
@dataclass
class VerificationConfig:
    self_consistency_trials: int = 3           # 自洽性判定重复次数
    enable_counterexample_search: bool = True  # 启用反例搜索
```

### `EvolutionConfig`

自演化系统参数。

```python
@dataclass
class EvolutionConfig:
    experience_db_path: str = "data/experience.json"       # 经验库路径
    knowledge_db_path: str = "data/knowledge_base.json"    # 知识库路径
    skill_stats_path: str = "data/skill_stats.json"        # 技能统计路径
    min_experience_for_adaptation: int = 5                  # 技能调整最少使用次数
    strategy_demotion_threshold: float = 0.3                # 策略降级阈值（成功率低于此值）
    strategy_promotion_threshold: float = 0.7               # 策略升级阈值（成功率高于此值）
    knowledge_similarity_threshold: float = 0.85            # 知识去重相似度阈值
    max_experience_entries: int = 10000                      # 最大经验条目数
```

### `AgentConfig`

智能体调度参数。

```python
@dataclass
class AgentConfig:
    enabled_agents: list[str]                  # 启用的智能体 ID 列表
    agent_temperatures: dict[str, float]       # 各智能体独立温度
```

默认启用全部 6 个智能体 (`math`, `physics`, `cs`, `literature`, `methodology`, `writing`)，
默认温度: `math=0.2`, `physics=0.3`, `cs=0.3`, `literature=0.5`, `methodology=0.4`, `writing=0.6`。

### `AppConfig`

顶层应用配置，聚合所有子配置。

```python
@dataclass
class AppConfig:
    ollama: OllamaConfig = OllamaConfig()
    reasoning: ReasoningConfig = ReasoningConfig()
    verification: VerificationConfig = VerificationConfig()
    evolution: EvolutionConfig = EvolutionConfig()
    agents: AgentConfig = AgentConfig()
    output_dir: str = "output"                 # 输出目录
    log_level: str = "INFO"                    # 日志级别
```

---

## 环境要求

| 依赖 | 版本要求 | 用途 |
|------|----------|------|
| Python | ≥ 3.10 | 类型标注新语法 (`X \| None`) |
| Ollama | 最新 | 本地 LLM 推理服务 |
| httpx | ≥ 0.27, < 1.0 | HTTP 客户端 |
| PyMuPDF (fitz) | ≥ 1.24, < 2.0 | PDF 文本提取 |
| NetworkX | ≥ 3.2, < 4.0 | 知识图谱 |

---

## 常用配置场景

### 快速测试（低精度、高速度）

```bash
python -m paper_agent paper.pdf \
  --model qwen3:8b \
  --temperature 0.5 \
  --depth 1 \
  --max-candidates 3 \
  --no-verify
```

### 深度分析（高精度、慢速度）

```bash
python -m paper_agent paper.pdf \
  --model qwen3:30b \
  --temperature 0.3 \
  --depth 5 \
  --max-candidates 20
```

### 仅数学推导

```bash
python -m paper_agent paper.pdf --agents math
```

### 数学 + 方法论 + 写作

```bash
python -m paper_agent paper.pdf --agents math methodology writing
```

### 自定义输出

```bash
python -m paper_agent paper.pdf \
  --output ./results
```
