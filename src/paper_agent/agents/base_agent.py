"""
基础智能体 — 所有领域智能体的抽象基类
======================================

每个智能体拥有:
  - **明确的技能列表** (``skills``): 每种技能绑定一组推导策略和适用实体类型
  - **自我演化能力**: 通过 ``EvolutionEngine`` 记录经验 → 分析成败 → 动态调整策略优先级
  - **知识积累**: 从知识库检索历史知识，注入推导 prompt 以提高质量

子类实现清单:
  1. ``capability()``     — 声明智能体的 ID、名称、支持领域和技能列表
  2. ``derive()``         — 基于源实体执行推导，返回候选结果
  3. ``_build_prompt()``  — 构建特定策略的 LLM prompt

基类提供的通用能力:
  - LLM 调用辅助（``_call_llm_strategy``、``_get_temperature``）
  - 候选构建（``_result_to_candidate``、``_next_id``）
  - 经验记录与知识检索（``record_experience``、``get_relevant_knowledge``）
  - 策略优先级查询（``get_strategy_priority``、``get_active_strategies``）
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, TYPE_CHECKING

from ..models import (
    AgentSkill,
    DerivationCandidate,
    DerivationStrategy,
    EntityType,
    PaperDomain,
    ScientificEntity,
)
from ..utils import ensure_list

if TYPE_CHECKING:
    from ..config import AppConfig
    from ..evolution.evolution_engine import EvolutionEngine
    from ..knowledge_graph import KnowledgeGraph
    from ..llm_client import LLMClient

logger = logging.getLogger(__name__)


@dataclass
class AgentCapability:
    """智能体能力描述 — 用于注册与展示"""
    agent_id: str
    name: str
    description: str
    supported_domains: list[PaperDomain]
    skills: list[AgentSkill]

    def to_dict(self) -> dict:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "description": self.description,
            "supported_domains": [d.value for d in self.supported_domains],
            "skills": [s.to_dict() for s in self.skills],
        }


class BaseAgent(ABC):
    """
    所有智能体的抽象基类。

    子类需要实现:
      1. capability()   — 声明自身能力
      2. derive()       — 执行推导
      3. _build_prompt() — 构建策略 prompt
    """

    def __init__(
        self,
        llm: LLMClient,
        config: AppConfig,
        evolution_engine: EvolutionEngine | None = None,
    ):
        self.llm = llm
        self.config = config
        self.evolution = evolution_engine
        self._id_counter = 0
        self._cached_capability: AgentCapability | None = None

    # ═════════════════════════════════════════════════
    #  能力描述缓存
    # ═════════════════════════════════════════════════

    def _get_capability(self) -> AgentCapability:
        """获取缓存的能力描述，避免每次重建。"""
        if self._cached_capability is None:
            self._cached_capability = self.capability()
        return self._cached_capability

    # ═══════════════════════════════════════════════════
    #  抽象接口
    # ═══════════════════════════════════════════════════

    @abstractmethod
    def capability(self) -> AgentCapability:
        """返回该智能体的能力描述。"""
        ...

    @abstractmethod
    def derive(
        self,
        graph: KnowledgeGraph,
        source_entities: list[ScientificEntity],
        depth: int = 1,
    ) -> list[DerivationCandidate]:
        """
        基于源实体执行推导，返回候选结果列表。

        子类实现具体的推导逻辑，对每种技能/策略调用 LLM。
        """
        ...

    @abstractmethod
    def _build_prompt(
        self,
        strategy: DerivationStrategy,
        entities: list[ScientificEntity],
        context: dict[str, Any] | None = None,
    ) -> str:
        """构建特定策略的 LLM prompt。"""
        ...

    # ═══════════════════════════════════════════════════
    #  通用方法
    # ═══════════════════════════════════════════════════

    @property
    def agent_id(self) -> str:
        return self._get_capability().agent_id

    @property
    def name(self) -> str:
        return self._get_capability().name

    def get_skills(self) -> list[AgentSkill]:
        """获取当前技能列表（可能已被演化调整）。"""
        cap = self._get_capability()
        if self.evolution:
            # 从演化引擎获取最新技能状态
            return self.evolution.get_updated_skills(self.agent_id, cap.skills)
        return cap.skills

    def get_active_strategies(self) -> list[DerivationStrategy]:
        """获取当前活跃的推导策略（排除表现差的）。"""
        skills = self.get_skills()
        strategies: list[DerivationStrategy] = []
        for skill in skills:
            if skill.proficiency > 0.1:  # 过低的熟练度策略会被跳过
                strategies.extend(skill.strategies)
        return list(set(strategies))

    def get_strategy_priority(self, strategy: DerivationStrategy) -> float:
        """获取某策略的优先级分数，由经验决定。"""
        if self.evolution:
            return self.evolution.get_strategy_priority(
                self.agent_id, strategy.value
            )
        return 0.5  # 默认中等优先级

    # ── LLM 调用辅助 ──────────────────────────────────

    def _call_llm_strategy(self, prompt: str) -> list[dict[str, Any]]:
        """调用 LLM 执行策略 prompt，返回解析后的 JSON 列表。"""
        try:
            raw = self.llm.generate_json(
                prompt,
                temperature=self._get_temperature(),
            )
        except (ValueError, RuntimeError) as e:
            logger.warning("[%s] LLM 策略调用失败: %s", self.agent_id, e)
            return []

        if isinstance(raw, dict):
            return [raw]
        if isinstance(raw, list):
            return raw
        return []

    def _get_temperature(self) -> float:
        """获取该智能体的 LLM 温度。"""
        temps = self.config.agents.agent_temperatures
        return temps.get(self.agent_id, self.config.ollama.temperature)

    # ── Prompt 辅助 ──────────────────────────────────

    @staticmethod
    def _build_knowledge_section(context: dict[str, Any] | None) -> str:
        """将知识库检索结果格式化为可拼接到 prompt 尾部的文本段。"""
        if context and context.get("knowledge_hints"):
            return "\n\n**历史知识参考**:\n" + "\n".join(
                f"- {h}" for h in context["knowledge_hints"]
            )
        return ""

    # ── 候选构建 ────────────────────────────────────

    def _next_id(self, prefix: str) -> str:
        self._id_counter += 1
        return f"{self.agent_id}_{prefix}_{self._id_counter}"

    def _result_to_candidate(
        self,
        result: dict[str, Any],
        *,
        strategy: DerivationStrategy,
        source_ids: list[str],
        depth: int,
        default_type: EntityType,
        domain: PaperDomain = PaperDomain.UNKNOWN,
    ) -> DerivationCandidate | None:
        """将 LLM 返回的 dict 转为 DerivationCandidate。

        Args:
            result: LLM 返回的单条结果字典。
            strategy: 使用的推导策略。
            source_ids: 源实体 ID 列表。
            depth: 当前推导深度。
            default_type: 当 LLM 未指定类型时使用的默认实体类型。
            domain: 目标领域。

        Returns:
            候选对象；若 ``statement`` 为空则返回 ``None``。
        """
        statement = result.get("statement", "").strip()
        if not statement:
            return None

        entity = ScientificEntity(
            id=self._next_id(strategy.value),
            type=default_type,
            name=result.get("name", f"Derived {strategy.value}"),
            statement=statement,
            domain=domain,
            conditions=ensure_list(result.get("conditions")),
            conclusions=ensure_list(result.get("conclusions")),
            proof_sketch=result.get("proof", result.get("reasoning", "")),
            proof_techniques=[],
            dependencies=[],
            key_objects=ensure_list(
                result.get("key_objects", result.get("mathematical_objects",
                           result.get("target_structure")))
            ),
            tags=[strategy.value, self.agent_id],
            methodology=result.get("methodology"),
            limitations=ensure_list(result.get("limitations")),
            source="derived",
            derivation_strategy=strategy,
            derived_from=source_ids,
            produced_by_agent=self.agent_id,
            confidence=0.0,
            importance=float(result.get("importance", 0)),
            novelty=float(result.get("novelty", 0)),
            derivation_depth=depth,
        )

        return DerivationCandidate(
            entity=entity,
            raw_response=str(result),
            strategy=strategy,
            source_entities=source_ids,
            proof=result.get("proof", result.get("reasoning", "")),
            agent_id=self.agent_id,
        )

    # ── 经验记录 ────────────────────────────────────

    def record_experience(
        self,
        candidate: DerivationCandidate,
        success: bool,
        confidence: float,
        failure_reason: str = "",
    ) -> None:
        """记录一次推导经验至演化引擎。"""
        if not self.evolution:
            return
        self.evolution.record_experience(
            agent_id=self.agent_id,
            skill_name=candidate.strategy.value,
            strategy=candidate.strategy.value,
            source_entity_types=[],
            source_domain=candidate.entity.domain.value,
            success=success,
            confidence=confidence,
            entity_summary=candidate.entity.statement[:200],
            failure_reason=failure_reason,
            paper_id=candidate.entity.paper_id,
        )

    def get_relevant_knowledge(
        self, entities: list[ScientificEntity]
    ) -> list[str]:
        """从知识库中检索与当前实体相关的知识。"""
        if not self.evolution:
            return []
        domain = entities[0].domain.value if entities else "unknown"
        tags = set()
        for e in entities:
            tags.update(e.tags)
            tags.update(e.key_objects)
        return self.evolution.retrieve_relevant_knowledge(
            domain=domain, tags=list(tags), limit=5
        )

    def __repr__(self) -> str:
        cap = self._get_capability()
        return f"{cap.name}(id={cap.agent_id}, skills={len(cap.skills)})"

