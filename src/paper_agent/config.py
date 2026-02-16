"""
全局配置模块
============

以 dataclass 形式定义系统各组件的配置参数。
所有配置均有合理的默认值，可通过命令行参数覆盖（见 ``main.py``）。

配置层级::

    AppConfig                  ← 应用总配置
    ├── OllamaConfig           ← LLM 后端（模型、温度、上下文窗口等）
    ├── ReasoningConfig        ← 推理引擎（推导深度、候选数、置信阈值等）
    ├── VerificationConfig     ← 验证模块（自洽试验次数、反例搜索开关等）
    ├── EvolutionConfig        ← 自我演化（经验衰减、策略晋升/降级阈值等）
    └── AgentConfig            ← 智能体（启用列表、各智能体独立温度等）
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = [
    "OllamaConfig",
    "ReasoningConfig",
    "VerificationConfig",
    "EvolutionConfig",
    "AgentConfig",
    "AppConfig",
]


# ═══════════════════════════════════════════════════════
#  LLM 配置
# ═══════════════════════════════════════════════════════

@dataclass
class OllamaConfig:
    """Ollama LLM 后端配置。

    Attributes:
        base_url: Ollama 服务地址，默认本地 ``http://localhost:11434``。
        model: 使用的模型名称，默认 ``qwen3:30b``。
        temperature: 生成温度，越低越确定性，越高越多样性。
        top_p: 核采样参数，与 temperature 配合控制多样性。
        num_ctx: 上下文窗口大小（token 数），需与模型匹配。
        timeout: 单次请求超时（秒），大模型推理较慢时需调大。
        max_retries: 请求失败时的最大重试次数。
    """
    base_url: str = "http://localhost:11434"
    model: str = "qwen3:30b"
    temperature: float = 0.3
    top_p: float = 0.9
    num_ctx: int = 32768
    timeout: int = 600
    max_retries: int = 3


# ═══════════════════════════════════════════════════════
#  推理引擎配置
# ═══════════════════════════════════════════════════════

@dataclass
class ReasoningConfig:
    """推理引擎配置 — 控制推导过程的深度与质量。

    Attributes:
        max_depth: 推导轮数（深度），第 1 轮基于论文原始实体，后续轮基于已推导实体。
        max_candidates_per_round: 每轮每个智能体最多产生的候选推导数量。
        max_combination_size: 定理组合策略中同时考虑的最大实体数。
        confidence_threshold_accept: 验证置信度 ≥ 此阈值则直接接受为新结果。
        confidence_threshold_conjecture: 验证置信度 ≥ 此阈值但不够接受时，标记为猜想。
        max_fix_iterations: 验证不通过时最多尝试修正的轮数。
    """
    max_depth: int = 3
    max_candidates_per_round: int = 10
    max_combination_size: int = 2
    confidence_threshold_accept: float = 0.70
    confidence_threshold_conjecture: float = 0.40
    max_fix_iterations: int = 3


# ═══════════════════════════════════════════════════════
#  验证模块配置
# ═══════════════════════════════════════════════════════

@dataclass
class VerificationConfig:
    """验证模块配置 — 控制多层验证的行为。

    Attributes:
        self_consistency_trials: 自洽性检查的独立试验次数，取多数投票。
        enable_counterexample_search: 是否启用反例搜索（耗时但能发现错误）。
    """
    self_consistency_trials: int = 3
    enable_counterexample_search: bool = True


# ═══════════════════════════════════════════════════════
#  自我演化配置
# ═══════════════════════════════════════════════════════

@dataclass
class EvolutionConfig:
    """自我演化配置 — 控制经验积累与策略自适应。

    演化数据默认保存在 ``data/`` 目录，跨运行持久化。

    Attributes:
        experience_db_path: 经验记录 JSON 文件路径。
        knowledge_db_path: 知识库 JSON 文件路径。
        skill_stats_path: 技能统计 JSON 文件路径。
        min_experience_for_adaptation: 至少积累多少次经验后才开始自适应调整策略。
        strategy_demotion_threshold: 策略成功率低于此值时降低其优先级。
        strategy_promotion_threshold: 策略成功率高于此值时提升其优先级。
        knowledge_similarity_threshold: 知识去重的 Jaccard 相似度阈值。
        max_experience_entries: 经验条目上限，超出后修剪最旧的记录。
    """
    experience_db_path: str = "data/experience.json"
    knowledge_db_path: str = "data/knowledge_base.json"
    skill_stats_path: str = "data/skill_stats.json"
    # 最少需要多少次经验才开始调整策略
    min_experience_for_adaptation: int = 5
    # 策略成功率低于此阈值则降低优先级
    strategy_demotion_threshold: float = 0.3
    # 策略成功率高于此阈值则提升优先级
    strategy_promotion_threshold: float = 0.7
    # 知识相似度阈值，高于此值则认为是已知知识
    knowledge_similarity_threshold: float = 0.85
    # 最大经验条目数（防止无限膨胀）
    max_experience_entries: int = 10000


# ═══════════════════════════════════════════════════════
#  智能体配置
# ═══════════════════════════════════════════════════════

@dataclass
class AgentConfig:
    """智能体总配置。

    Attributes:
        enabled_agents: 启用的智能体 ID 列表，可通过 ``--agents`` 参数覆盖。
        agent_temperatures: 各智能体的独立 LLM 温度设置。
            数学类建议偏低（更严格），续写类建议偏高（更有创造性）。
    """
    enabled_agents: list[str] = field(default_factory=lambda: [
        "math", "physics", "cs", "literature", "methodology", "writing"
    ])
    # 各智能体独立温度：数学偏低（严谨）、续写偏高（创意）
    agent_temperatures: dict[str, float] = field(default_factory=lambda: {
        "math": 0.2,
        "physics": 0.3,
        "cs": 0.3,
        "literature": 0.4,
        "methodology": 0.3,
        "writing": 0.5,
    })


# ═══════════════════════════════════════════════════════
#  应用总配置
# ═══════════════════════════════════════════════════════

@dataclass
class AppConfig:
    """应用总配置 — 聚合所有子配置。

    Attributes:
        ollama: LLM 后端配置。
        reasoning: 推理引擎配置。
        verification: 验证模块配置。
        evolution: 自我演化配置。
        agents: 智能体配置。
        output_dir: 输出目录路径。
        log_level: 日志级别（DEBUG / INFO / WARNING / ERROR）。
        max_workers: 最大并发线程数，用于智能体并行推导和验证并行检查。
            设为 1 则退化为顺序执行。推荐值 = ``min(CPU 核心数, 4)``。
    """
    ollama: OllamaConfig = field(default_factory=OllamaConfig)
    reasoning: ReasoningConfig = field(default_factory=ReasoningConfig)
    verification: VerificationConfig = field(default_factory=VerificationConfig)
    evolution: EvolutionConfig = field(default_factory=EvolutionConfig)
    agents: AgentConfig = field(default_factory=AgentConfig)
    output_dir: str = "output"
    log_level: str = "INFO"
    max_workers: int = 4
