"""
数据模型定义
============

本模块定义系统中所有核心的数据结构，包括:

- **枚举类**: 论文领域、实体类型、关系类型、推导策略
- **科学实体**: 统一表示定义/定理/假说/算法等各类科学对象
- **推导候选**: 尚未验证的推导结果
- **验证结果**: 验证模块对候选的评价
- **技能定义**: 智能体的推导技能及其元信息
- **经验记录**: 每次推导的成败记录（供自我演化使用）
- **知识条目**: 跨论文积累的可复用知识

所有 dataclass 均提供 ``to_dict()`` 方法以便序列化为 JSON。
"""

from __future__ import annotations

__all__ = [
    "PaperDomain",
    "EntityType",
    "ENTITY_TYPE_MAP",
    "RelationType",
    "DerivationStrategy",
    "ScientificEntity",
    "DerivationCandidate",
    "VerificationResult",
    "AgentSkill",
    "ExperienceRecord",
    "KnowledgeEntry",
]

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# ═══════════════════════════════════════════════════════
#  论文领域
# ═══════════════════════════════════════════════════════

class PaperDomain(str, Enum):
    """论文所属学科领域。

    用于领域检测（``PaperParser._detect_domain``）和智能体路由
    （``AgentRegistry.select_agents_for_domain``）。
    """
    MATHEMATICS = "mathematics"          # 纯数学与应用数学
    PHYSICS = "physics"                  # 理论物理与实验物理
    COMPUTER_SCIENCE = "computer_science"  # 算法、AI、系统等
    CHEMISTRY = "chemistry"              # 化学
    BIOLOGY = "biology"                  # 生物学
    ENGINEERING = "engineering"          # 工程学
    INTERDISCIPLINARY = "interdisciplinary"  # 跨学科
    UNKNOWN = "unknown"                  # 未识别


# ═══════════════════════════════════════════════════════
#  实体类型（扩展至多领域）
# ═══════════════════════════════════════════════════════

class EntityType(str, Enum):
    """科学实体类型 — 论文中可提取的各类结构化对象。

    分为三大类:
      - **数学类**: 定义、公理、定理、引理、推论、命题、猜想、注记
      - **科学类**: 假说、定律、原理、模型、方程
      - **通用类**: 概念、方法、算法、结果、观察、实验、发现、断言
    """
    # ── 数学类 ──
    DEFINITION = "definition"      # 数学定义
    AXIOM = "axiom"                # 公理
    THEOREM = "theorem"            # 定理 — 经证明的重要命题
    LEMMA = "lemma"                # 引理 — 辅助性小定理
    COROLLARY = "corollary"        # 推论 — 直接由定理推出
    PROPOSITION = "proposition"    # 命题 — 已证明但重要性略低于定理
    CONJECTURE = "conjecture"      # 猜想 — 尚未证明的命题
    REMARK = "remark"              # 注记 — 补充说明
    # ── 科学类 ──
    HYPOTHESIS = "hypothesis"      # 科学假说 — 待验证的主张
    LAW = "law"                    # 自然定律 — 经大量实验验证
    PRINCIPLE = "principle"        # 基本原理 — 理论基础
    MODEL = "model"                # 数学/物理模型
    EQUATION = "equation"          # 方程/公式
    # ── 通用类 ──
    CONCEPT = "concept"            # 概念
    METHOD = "method"              # 研究方法
    ALGORITHM = "algorithm"        # 算法
    RESULT = "result"              # 实验/研究结果
    OBSERVATION = "observation"    # 观察
    EXPERIMENT = "experiment"      # 实验
    FINDING = "finding"            # 发现
    CLAIM = "claim"                # 断言/主张


# 字符串 → EntityType 的解析映射（共用）
ENTITY_TYPE_MAP: dict[str, EntityType] = {
    "definition": EntityType.DEFINITION,
    "axiom": EntityType.AXIOM,
    "theorem": EntityType.THEOREM,
    "lemma": EntityType.LEMMA,
    "corollary": EntityType.COROLLARY,
    "proposition": EntityType.PROPOSITION,
    "conjecture": EntityType.CONJECTURE,
    "remark": EntityType.REMARK,
    "hypothesis": EntityType.HYPOTHESIS,
    "law": EntityType.LAW,
    "principle": EntityType.PRINCIPLE,
    "model": EntityType.MODEL,
    "equation": EntityType.EQUATION,
    "concept": EntityType.CONCEPT,
    "method": EntityType.METHOD,
    "algorithm": EntityType.ALGORITHM,
    "result": EntityType.RESULT,
    "observation": EntityType.OBSERVATION,
    "experiment": EntityType.EXPERIMENT,
    "finding": EntityType.FINDING,
    "claim": EntityType.CLAIM,
}


class RelationType(str, Enum):
    """实体间的关系类型 — 用于知识图谱的边标签。"""
    DEPENDS_ON = "depends_on"        # A 依赖于 B（A 的证明使用了 B）
    GENERALIZES = "generalizes"      # A 是 B 的推广
    SPECIALIZES = "specializes"      # A 是 B 的特殊情况
    ANALOGOUS_TO = "analogous_to"    # A 与 B 类比
    DERIVED_FROM = "derived_from"    # A 从 B 推导而来
    CONTRADICTS = "contradicts"      # A 与 B 矛盾
    EXTENDS = "extends"              # A 扩展了 B
    APPLIES_TO = "applies_to"        # A 适用于 B（方法→问题）
    VALIDATES = "validates"          # A 验证了 B
    CITES = "cites"                  # A 引用了 B
    INSPIRES = "inspires"            # A 启发了 B


class DerivationStrategy(str, Enum):
    """推导策略枚举 — 每种策略对应一种推理方法。

    分为四大类:
      - **数学策略**: 推论、推广、组合、对偶、类比、逆命题
      - **物理策略**: 量纲分析、极限情形、对称性论证、思想实验
      - **CS 策略**: 规约、算法优化、复杂度分析、抽象泛化
      - **通用策略**: 跨域迁移、综合、分解、模式识别
    """
    # ── 数学策略 ──
    COROLLARY = "corollary"                          # 推论推导
    GENERALIZATION = "generalization"                # 定理推广
    COMBINATION = "combination"                      # 定理组合
    DUALITY = "duality"                              # 对偶/对称发现
    ANALOGY = "analogy"                              # 类比迁移
    CONVERSE = "converse"                            # 逆命题探索
    # ── 物理策略 ──
    DIMENSIONAL_ANALYSIS = "dimensional_analysis"    # 量纲分析
    LIMITING_CASE = "limiting_case"                  # 极限情形
    SYMMETRY_ARGUMENT = "symmetry_argument"          # 对称性论证
    THOUGHT_EXPERIMENT = "thought_experiment"        # 思想实验
    # ── 计算机科学策略 ──
    REDUCTION = "reduction"                          # 问题规约
    ALGORITHM_OPTIMIZATION = "algorithm_optimization"  # 算法优化
    COMPLEXITY_ANALYSIS = "complexity_analysis"      # 复杂度分析
    ABSTRACTION = "abstraction"                      # 抽象泛化
    # ── 通用策略 ──
    CROSS_DOMAIN_TRANSFER = "cross_domain_transfer"  # 跨域迁移
    SYNTHESIS = "synthesis"                          # 综合
    DECOMPOSITION = "decomposition"                  # 分解
    PATTERN_RECOGNITION = "pattern_recognition"      # 模式识别


# ═══════════════════════════════════════════════════════
#  科技论文实体（通用）
# ═══════════════════════════════════════════════════════

@dataclass
class ScientificEntity:
    """一个科技论文实体 — 统一表示定义/定理/假说/模型/算法等。

    来源分为两种:
      - ``source="paper"``: 从 PDF 论文中解析提取
      - ``source="derived"``: 由智能体推导产生

    Attributes:
        id: 全局唯一标识符。
        type: 实体类型（见 ``EntityType``）。
        name: 人类可读的实体名称。
        statement: 实体完整陈述，保留 LaTeX 公式。
        domain: 所属学科领域。
        conditions: 前提条件列表。
        conclusions: 结论列表。
        proof_sketch: 证明/推导概要（若有）。
        proof_techniques: 使用的推理/证明方法。
        dependencies: 该实体依赖的其他实体 ID 列表。
        key_objects: 涉及的核心数学/科学概念。
        tags: 学科分支标签。
        methodology: 研究方法描述（适用于实验/方法类实体）。
        experimental_setup: 实验设置描述。
        results_summary: 结果摘要。
        limitations: 已知局限性列表。
        source: 来源标识，``"paper"`` 或 ``"derived"``。
        derivation_strategy: 产生该实体所用的推导策略（仅限推导实体）。
        derived_from: 推导来源实体 ID 列表。
        produced_by_agent: 产生该实体的智能体 ID。
        confidence: 置信度 (0.0–1.0)，论文实体默认 1.0。
        importance: 重要性评分 (0–5)。
        novelty: 新颖度评分 (0–5)。
        derivation_depth: 推导深度（0 表示论文原始实体）。
        paper_id: 来源论文标识（通常为文件名不含扩展名）。
        section: 实体所在论文章节。
    """

    id: str
    type: EntityType
    name: str
    statement: str
    domain: PaperDomain = PaperDomain.UNKNOWN
    conditions: list[str] = field(default_factory=list)
    conclusions: list[str] = field(default_factory=list)
    proof_sketch: str | None = None
    proof_techniques: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    key_objects: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    # 实验/方法特有
    methodology: str | None = None
    experimental_setup: str | None = None
    results_summary: str | None = None
    limitations: list[str] = field(default_factory=list)

    # 推导元信息
    source: str = "paper"
    derivation_strategy: DerivationStrategy | None = None
    derived_from: list[str] = field(default_factory=list)
    produced_by_agent: str = ""
    confidence: float = 1.0
    importance: float = 0.0
    novelty: float = 0.0
    derivation_depth: int = 0

    # 论文来源信息
    paper_id: str = ""
    section: str = ""

    def to_dict(self) -> dict:
        d = {
            "id": self.id,
            "type": self.type.value,
            "name": self.name,
            "statement": self.statement,
            "domain": self.domain.value,
            "conditions": self.conditions,
            "conclusions": self.conclusions,
            "proof_sketch": self.proof_sketch,
            "proof_techniques": self.proof_techniques,
            "dependencies": self.dependencies,
            "key_objects": self.key_objects,
            "tags": self.tags,
            "methodology": self.methodology,
            "experimental_setup": self.experimental_setup,
            "results_summary": self.results_summary,
            "limitations": self.limitations,
            "source": self.source,
            "confidence": self.confidence,
            "importance": self.importance,
            "novelty": self.novelty,
            "derivation_depth": self.derivation_depth,
            "produced_by_agent": self.produced_by_agent,
            "paper_id": self.paper_id,
            "section": self.section,
        }
        if self.derivation_strategy:
            d["derivation_strategy"] = self.derivation_strategy.value
        if self.derived_from:
            d["derived_from"] = self.derived_from
        return d


# ═══════════════════════════════════════════════════════
#  推导候选
# ═══════════════════════════════════════════════════════

@dataclass
class DerivationCandidate:
    """一个待验证的推导候选结果。

    由智能体生成，尚未经过验证模块审核。
    验证通过后其中的 ``entity`` 会被加入知识图谱。

    Attributes:
        entity: 推导出的科学实体。
        raw_response: LLM 原始返回文本（用于调试）。
        strategy: 使用的推导策略。
        source_entities: 推导来源实体 ID 列表。
        proof: 推导的论证/证明文本。
        agent_id: 产生该候选的智能体 ID。
        verification_log: 验证过程中的日志消息。
    """
    entity: ScientificEntity
    raw_response: str
    strategy: DerivationStrategy
    source_entities: list[str]
    proof: str = ""
    agent_id: str = ""
    verification_log: list[str] = field(default_factory=list)


@dataclass
class VerificationResult:
    """验证模块的综合评价结果。

    包含自洽性、反例搜索、论证有效性等多层验证的分项评分。

    Attributes:
        candidate_id: 对应候选实体的 ID。
        passed: 是否通过验证（综合置信度 ≥ accept 阈值）。
        confidence: 综合置信度 (0.0–1.0)。
        self_consistency_score: 自洽性多轮投票评分。
        counterexample_found: 是否发现反例。
        counterexample_detail: 反例的详细描述。
        proof_validity_score: 论证有效性评分。
        boundary_check_score: 边界情况检查评分。
        details: 验证过程的文本日志列表。
    """
    candidate_id: str
    passed: bool
    confidence: float
    self_consistency_score: float = 0.0
    counterexample_found: bool = False
    counterexample_detail: str = ""
    proof_validity_score: float = 0.0
    boundary_check_score: float = 0.0
    details: list[str] = field(default_factory=list)


# ═══════════════════════════════════════════════════════
#  技能定义
# ═══════════════════════════════════════════════════════

@dataclass
class AgentSkill:
    """智能体的技能定义。

    每个智能体拥有若干技能，每个技能绑定一组推导策略。
    技能的熟练度和成功率会随着演化引擎的反馈动态调整。

    Attributes:
        name: 技能名称（中文，如 "推论推导"）。
        description: 技能的详细描述（用于展示和 prompt 构建）。
        strategies: 该技能支持的推导策略列表。
        applicable_entity_types: 该技能适用的实体类型列表。
        proficiency: 熟练度 (0.0–1.0)，由演化引擎动态调整。
        success_count: 累计成功次数。
        total_count: 累计使用总次数。
    """
    name: str                          # 技能名称
    description: str                   # 技能的详细描述
    strategies: list[DerivationStrategy]  # 支持的推导策略
    applicable_entity_types: list[EntityType]  # 适用的实体类型
    proficiency: float = 0.5           # 熟练度 (0-1)，随经验演化
    success_count: int = 0             # 成功次数
    total_count: int = 0               # 总使用次数

    @property
    def success_rate(self) -> float:
        return self.success_count / self.total_count if self.total_count > 0 else 0.0

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "strategies": [s.value for s in self.strategies],
            "applicable_entity_types": [t.value for t in self.applicable_entity_types],
            "proficiency": self.proficiency,
            "success_count": self.success_count,
            "total_count": self.total_count,
            "success_rate": self.success_rate,
        }


# ═══════════════════════════════════════════════════════
#  经验记录
# ═══════════════════════════════════════════════════════

@dataclass
class ExperienceRecord:
    """一次推导经验的记录 — 供演化引擎分析。

    每次推导（无论成功或失败）都会生成一条经验记录，
    持久化到 ``data/experience.json``。

    Attributes:
        timestamp: ISO 格式的记录时间。
        agent_id: 执行推导的智能体 ID。
        skill_name: 使用的技能名称。
        strategy: 使用的推导策略值。
        source_entity_types: 来源实体的类型列表。
        source_domain: 来源实体的学科领域。
        success: 推导是否成功通过验证。
        confidence: 验证置信度。
        entity_statement_summary: 推导实体陈述的摘要（前 200 字符）。
        failure_reason: 失败原因描述。
        paper_id: 来源论文标识。
        lessons_learned: 总结的经验教训。
    """
    timestamp: str
    agent_id: str
    skill_name: str
    strategy: str
    source_entity_types: list[str]
    source_domain: str
    success: bool
    confidence: float
    entity_statement_summary: str = ""
    failure_reason: str = ""
    paper_id: str = ""
    lessons_learned: str = ""

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "agent_id": self.agent_id,
            "skill_name": self.skill_name,
            "strategy": self.strategy,
            "source_entity_types": self.source_entity_types,
            "source_domain": self.source_domain,
            "success": self.success,
            "confidence": self.confidence,
            "entity_statement_summary": self.entity_statement_summary,
            "failure_reason": self.failure_reason,
            "paper_id": self.paper_id,
            "lessons_learned": self.lessons_learned,
        }

    @classmethod
    def from_dict(cls, d: dict) -> ExperienceRecord:
        return cls(
            timestamp=d.get("timestamp", ""),
            agent_id=d.get("agent_id", ""),
            skill_name=d.get("skill_name", ""),
            strategy=d.get("strategy", ""),
            source_entity_types=d.get("source_entity_types", []),
            source_domain=d.get("source_domain", "unknown"),
            success=d.get("success", False),
            confidence=d.get("confidence", 0.0),
            entity_statement_summary=d.get("entity_statement_summary", ""),
            failure_reason=d.get("failure_reason", ""),
            paper_id=d.get("paper_id", ""),
            lessons_learned=d.get("lessons_learned", ""),
        )


@dataclass
class KnowledgeEntry:
    """跨论文积累的知识条目。

    由演化引擎从经验中提炼产生，持久化到 ``data/knowledge_base.json``。
    分为四类: pattern(模式) / insight(洞察) / method(方法) / connection(联系)。

    Attributes:
        id: 知识条目唯一标识。
        domain: 适用领域。
        category: 知识类别（``"pattern"`` / ``"insight"`` / ``"method"`` / ``"connection"``）。
        content: 知识描述文本。
        source_papers: 来源论文列表。
        related_entities: 相关实体 ID 列表。
        confidence: 置信度 (0.0–1.0)。
        usage_count: 被引用使用的次数。
        usefulness_score: 有用性评分（被使用时递增）。
    """
    id: str
    domain: str
    category: str                   # "pattern" | "insight" | "method" | "connection"
    content: str                    # 知识描述
    source_papers: list[str] = field(default_factory=list)
    related_entities: list[str] = field(default_factory=list)
    confidence: float = 0.5
    usage_count: int = 0
    usefulness_score: float = 0.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "domain": self.domain,
            "category": self.category,
            "content": self.content,
            "source_papers": self.source_papers,
            "related_entities": self.related_entities,
            "confidence": self.confidence,
            "usage_count": self.usage_count,
            "usefulness_score": self.usefulness_score,
        }

    @classmethod
    def from_dict(cls, d: dict) -> KnowledgeEntry:
        return cls(
            id=d.get("id", ""),
            domain=d.get("domain", "unknown"),
            category=d.get("category", "insight"),
            content=d.get("content", ""),
            source_papers=d.get("source_papers", []),
            related_entities=d.get("related_entities", []),
            confidence=d.get("confidence", 0.5),
            usage_count=d.get("usage_count", 0),
            usefulness_score=d.get("usefulness_score", 0.0),
        )
