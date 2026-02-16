"""
数学推导智能体 — 从数学论文中提取定理并推导新结论

技能列表:
  1. 推论推导 (Corollary Derivation)
     · 对已知定理进行特殊化处理，通过限定参数/条件推出直接推论
  2. 定理推广 (Theorem Generalization)
     · 放松已知定理的前提条件或扩展适用范围
  3. 定理组合 (Theorem Combination)
     · 将两个已有定理的结论作为接口进行链式推导
  4. 对偶/对称 (Duality)
     · 探索定理的对偶形式（如正空间↔对偶空间）
  5. 类比迁移 (Analogy Transfer)
     · 将定理迁移到相近的数学结构中
  6. 逆命题探索 (Converse Exploration)
     · 分析逆命题和否命题的成立性
"""

from __future__ import annotations

import logging
from typing import Any

from .base_agent import BaseAgent, AgentCapability
from ..models import (
    AgentSkill,
    DerivationCandidate,
    DerivationStrategy,
    EntityType,
    PaperDomain,
    ScientificEntity,
)
from ..prompts.math_prompts import (
    STRATEGY_ANALOGY,
    STRATEGY_COROLLARY,
    STRATEGY_COMBINATION,
    STRATEGY_CONVERSE,
    STRATEGY_DUALITY,
    STRATEGY_GENERALIZATION,
)

logger = logging.getLogger(__name__)

__all__ = ["MathAgent"]


class MathAgent(BaseAgent):
    """数学推导智能体 — 六大推导策略"""

    def capability(self) -> AgentCapability:
        return AgentCapability(
            agent_id="math",
            name="数学推导智能体",
            description=(
                "专注于数学论文中的定理推导与证明。"
                "能处理代数、分析、拓扑、几何、概率论等数学分支，"
                "通过六种核心策略（推论、推广、组合、对偶、类比、逆命题）从已有定理推导新结论。"
                "擅长形式化推理，保持严格的逻辑推导链。"
            ),
            supported_domains=[PaperDomain.MATHEMATICS],
            skills=[
                AgentSkill(
                    name="推论推导",
                    description="对已知定理进行特殊化处理：令某些参数取特殊值、加强前提条件，从而推导出更具体但同样有价值的推论",
                    strategies=[DerivationStrategy.COROLLARY],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.LEMMA,
                        EntityType.PROPOSITION, EntityType.COROLLARY,
                    ],
                ),
                AgentSkill(
                    name="定理推广",
                    description="放松已知定理的前提条件或扩展适用范围：如将有限维推广到无穷维、将连续推广到可测、将交换推广到非交换",
                    strategies=[DerivationStrategy.GENERALIZATION],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.LEMMA,
                        EntityType.PROPOSITION,
                    ],
                ),
                AgentSkill(
                    name="定理组合",
                    description="寻找两个定理之间的可组合接口——一个的结论可作为另一个的前提——从而链式推导新结论",
                    strategies=[DerivationStrategy.COMBINATION],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.LEMMA,
                        EntityType.PROPOSITION, EntityType.COROLLARY,
                    ],
                ),
                AgentSkill(
                    name="对偶/对称发现",
                    description="探索定理的对偶形式：正空间↔对偶空间、交集↔并集、上界↔下界等自然对偶关系",
                    strategies=[DerivationStrategy.DUALITY],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.LEMMA,
                        EntityType.PROPOSITION,
                    ],
                ),
                AgentSkill(
                    name="类比迁移",
                    description="识别定理的核心数学结构，将其迁移到 '近亲' 结构中：群→半群、向量空间→模、度量空间→拟度量空间",
                    strategies=[DerivationStrategy.ANALOGY],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.LEMMA,
                        EntityType.PROPOSITION,
                    ],
                ),
                AgentSkill(
                    name="逆命题探索",
                    description="分析定理逆命题(Q→P)和否命题(¬P→¬Q)的成立性，判断定理是否给出了充要条件",
                    strategies=[DerivationStrategy.CONVERSE],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.LEMMA,
                        EntityType.PROPOSITION,
                    ],
                ),
            ],
        )

    def derive(
        self,
        graph,
        source_entities: list[ScientificEntity],
        depth: int = 1,
    ) -> list[DerivationCandidate]:
        """执行数学推导。"""
        candidates: list[DerivationCandidate] = []
        active = self.get_active_strategies()
        knowledge_hints = self.get_relevant_knowledge(source_entities)
        context = {"knowledge_hints": knowledge_hints}

        # 按策略优先级排序
        strategy_methods = [
            (DerivationStrategy.COROLLARY, self._apply_corollary),
            (DerivationStrategy.GENERALIZATION, self._apply_generalization),
            (DerivationStrategy.COMBINATION, self._apply_combination),
            (DerivationStrategy.DUALITY, self._apply_duality),
            (DerivationStrategy.ANALOGY, self._apply_analogy),
            (DerivationStrategy.CONVERSE, self._apply_converse),
        ]
        strategy_methods.sort(
            key=lambda x: -self.get_strategy_priority(x[0])
        )

        for strategy, method in strategy_methods:
            if strategy not in active:
                logger.info("[数学] 策略 %s 被跳过（低熟练度）", strategy.value)
                continue
            candidates.extend(method(source_entities, depth, graph, context))

        return candidates[:self.config.reasoning.max_candidates_per_round]

    def _build_prompt(
        self,
        strategy: DerivationStrategy,
        entities: list[ScientificEntity],
        context: dict[str, Any] | None = None,
    ) -> str:
        """构建数学策略 prompt。"""
        e = entities[0]
        knowledge_section = self._build_knowledge_section(context)

        if strategy == DerivationStrategy.COROLLARY:
            return STRATEGY_COROLLARY.format(
                theorem_statement=e.statement,
                conditions="; ".join(e.conditions) or "无显式条件",
                conclusions="; ".join(e.conclusions) or "见陈述",
            ) + knowledge_section
        elif strategy == DerivationStrategy.GENERALIZATION:
            return STRATEGY_GENERALIZATION.format(
                theorem_statement=e.statement,
                conditions="; ".join(e.conditions) or "无显式条件",
                conclusions="; ".join(e.conclusions) or "见陈述",
                proof_techniques=", ".join(e.proof_techniques) or "未知",
            ) + knowledge_section
        elif strategy == DerivationStrategy.DUALITY:
            return STRATEGY_DUALITY.format(
                theorem_statement=e.statement,
                conditions="; ".join(e.conditions) or "无显式条件",
                mathematical_objects=", ".join(e.key_objects) or "未指定",
            ) + knowledge_section
        elif strategy == DerivationStrategy.ANALOGY:
            return STRATEGY_ANALOGY.format(
                theorem_statement=e.statement,
                conditions="; ".join(e.conditions) or "无显式条件",
                mathematical_objects=", ".join(e.key_objects) or "未指定",
            ) + knowledge_section
        elif strategy == DerivationStrategy.CONVERSE:
            return STRATEGY_CONVERSE.format(
                theorem_statement=e.statement,
                conditions="; ".join(e.conditions),
                conclusions="; ".join(e.conclusions),
            ) + knowledge_section
        elif strategy == DerivationStrategy.COMBINATION and len(entities) >= 2:
            a, b = entities[0], entities[1]
            return STRATEGY_COMBINATION.format(
                theorem_a_name=a.name,
                theorem_a_statement=a.statement,
                theorem_a_conditions="; ".join(a.conditions) or "无",
                theorem_a_conclusions="; ".join(a.conclusions) or "见陈述",
                theorem_b_name=b.name,
                theorem_b_statement=b.statement,
                theorem_b_conditions="; ".join(b.conditions) or "无",
                theorem_b_conclusions="; ".join(b.conclusions) or "见陈述",
            ) + knowledge_section
        return ""

    # ── 各策略实现 ────────────────────────────────

    def _apply_corollary(self, entities: list[ScientificEntity], depth: int, graph: Any, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type in (EntityType.DEFINITION, EntityType.REMARK):
                continue
            logger.info("  [数学·推论] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.COROLLARY, [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.COROLLARY,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.COROLLARY,
                    domain=PaperDomain.MATHEMATICS,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_generalization(self, entities: list[ScientificEntity], depth: int, graph: Any, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type in (EntityType.DEFINITION, EntityType.REMARK):
                continue
            logger.info("  [数学·推广] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.GENERALIZATION, [e], context)
            for r in self._call_llm_strategy(prompt):
                if r.get("feasibility", "medium") == "low":
                    continue
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.GENERALIZATION,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.THEOREM,
                    domain=PaperDomain.MATHEMATICS,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_combination(self, entities: list[ScientificEntity], depth: int, graph: Any, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        pairs = graph.get_unused_pairs()[:self.config.reasoning.max_candidates_per_round]
        for a, b in pairs:
            logger.info("  [数学·组合] %s × %s", a.name, b.name)
            prompt = self._build_prompt(DerivationStrategy.COMBINATION, [a, b], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.COMBINATION,
                    source_ids=[a.id, b.id], depth=depth,
                    default_type=EntityType.THEOREM,
                    domain=PaperDomain.MATHEMATICS,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_duality(self, entities: list[ScientificEntity], depth: int, graph: Any, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type in (EntityType.DEFINITION, EntityType.REMARK):
                continue
            logger.info("  [数学·对偶] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.DUALITY, [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.DUALITY,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.THEOREM,
                    domain=PaperDomain.MATHEMATICS,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_analogy(self, entities: list[ScientificEntity], depth: int, graph: Any, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type in (EntityType.DEFINITION, EntityType.REMARK):
                continue
            logger.info("  [数学·类比] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.ANALOGY, [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.ANALOGY,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.THEOREM,
                    domain=PaperDomain.MATHEMATICS,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_converse(self, entities: list[ScientificEntity], depth: int, graph: Any, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type in (EntityType.DEFINITION, EntityType.REMARK):
                continue
            if not e.conditions or not e.conclusions:
                continue
            logger.info("  [数学·逆命题] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.CONVERSE, [e], context)
            for r in self._call_llm_strategy(prompt):
                if r.get("holds") is False:
                    continue
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.CONVERSE,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.THEOREM,
                    domain=PaperDomain.MATHEMATICS,
                )
                if cand:
                    candidates.append(cand)
        return candidates
