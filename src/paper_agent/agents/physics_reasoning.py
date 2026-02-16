"""
物理推理智能体 — 从物理学论文中推导新数学描述与物理预测

技能列表:
  1. 量纲分析 (Dimensional Analysis)
     · 通过量纲一致性检验公式，发现新的量纲关系或无量纲量
  2. 极限情形分析 (Limiting Case Analysis)
     · 对已知方程/定律取极端参数值，推导简化形式或渐近行为
  3. 对称性论证 (Symmetry Argument)
     · 利用物理系统的对称性（时间反演、空间反射、规范对称等）推导守恒量或简化方程
  4. 思想实验 (Thought Experiment)
     · 构造理想化场景，检验物理定律的边界适用性或推导新结论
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
from ..prompts.physics_prompts import (
    STRATEGY_DIMENSIONAL_ANALYSIS,
    STRATEGY_LIMITING_CASE,
    STRATEGY_SYMMETRY_ARGUMENT,
    STRATEGY_THOUGHT_EXPERIMENT,
)

logger = logging.getLogger(__name__)

__all__ = ["PhysicsAgent"]


class PhysicsAgent(BaseAgent):
    """物理推理智能体"""

    def capability(self) -> AgentCapability:
        return AgentCapability(
            agent_id="physics",
            name="物理推理智能体",
            description=(
                "专注于物理学论文的理论推导与物理直觉验证。"
                "能处理经典力学、电磁学、量子力学、统计物理、相对论等领域，"
                "通过量纲分析、极限情形、对称性论证、思想实验等策略推导新的物理结论。"
                "擅长将抽象数学与物理直觉结合，检验理论预测的合理性。"
            ),
            supported_domains=[PaperDomain.PHYSICS, PaperDomain.ENGINEERING],
            skills=[
                AgentSkill(
                    name="量纲分析",
                    description=(
                        "检验公式的量纲一致性，通过 Buckingham π 定理发现新的无量纲组合。"
                        "能识别隐含的物理量关系，并基于量纲约束推导可能的函数形式"
                    ),
                    strategies=[DerivationStrategy.DIMENSIONAL_ANALYSIS],
                    applicable_entity_types=[
                        EntityType.EQUATION, EntityType.LAW,
                        EntityType.MODEL, EntityType.RESULT,
                    ],
                ),
                AgentSkill(
                    name="极限情形分析",
                    description=(
                        "对已知方程取极端参数值（v→0 非相对论极限、ℏ→0 经典极限、"
                        "T→0 绝对零度极限等），推导简化形式或发现新的渐近规律"
                    ),
                    strategies=[DerivationStrategy.LIMITING_CASE],
                    applicable_entity_types=[
                        EntityType.EQUATION, EntityType.LAW,
                        EntityType.THEOREM, EntityType.MODEL,
                    ],
                ),
                AgentSkill(
                    name="对称性论证",
                    description=(
                        "利用系统的对称性推导守恒量（Noether 定理）、简化方程、"
                        "或发现新的物理关系。涵盖时间平移、空间旋转、规范变换等对称性"
                    ),
                    strategies=[DerivationStrategy.SYMMETRY_ARGUMENT],
                    applicable_entity_types=[
                        EntityType.EQUATION, EntityType.LAW,
                        EntityType.MODEL, EntityType.PRINCIPLE,
                    ],
                ),
                AgentSkill(
                    name="思想实验",
                    description=(
                        "构造理想化的物理场景来检验定律的适用边界、推导新结论、"
                        "或揭示理论间的矛盾。如 Einstein 升降机实验、Maxwell 妖等"
                    ),
                    strategies=[DerivationStrategy.THOUGHT_EXPERIMENT],
                    applicable_entity_types=[
                        EntityType.LAW, EntityType.PRINCIPLE,
                        EntityType.HYPOTHESIS, EntityType.MODEL,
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
        candidates: list[DerivationCandidate] = []
        active = self.get_active_strategies()
        knowledge_hints = self.get_relevant_knowledge(source_entities)
        context = {"knowledge_hints": knowledge_hints}

        strategy_methods = [
            (DerivationStrategy.DIMENSIONAL_ANALYSIS, self._apply_dimensional),
            (DerivationStrategy.LIMITING_CASE, self._apply_limiting_case),
            (DerivationStrategy.SYMMETRY_ARGUMENT, self._apply_symmetry),
            (DerivationStrategy.THOUGHT_EXPERIMENT, self._apply_thought_experiment),
        ]
        strategy_methods.sort(key=lambda x: -self.get_strategy_priority(x[0]))

        for strategy, method in strategy_methods:
            if strategy not in active:
                continue
            candidates.extend(method(source_entities, depth, context))

        return candidates[:self.config.reasoning.max_candidates_per_round]

    def _build_prompt(
        self,
        strategy: DerivationStrategy,
        entities: list[ScientificEntity],
        context: dict[str, Any] | None = None,
    ) -> str:
        e = entities[0]
        knowledge_section = self._build_knowledge_section(context)

        if strategy == DerivationStrategy.DIMENSIONAL_ANALYSIS:
            return STRATEGY_DIMENSIONAL_ANALYSIS.format(
                equation=e.statement,
                physical_quantities=", ".join(e.key_objects) or "见方程",
                conditions="; ".join(e.conditions) or "无显式条件",
            ) + knowledge_section
        elif strategy == DerivationStrategy.LIMITING_CASE:
            return STRATEGY_LIMITING_CASE.format(
                equation=e.statement,
                conditions="; ".join(e.conditions) or "无显式条件",
                conclusions="; ".join(e.conclusions) or "见方程",
            ) + knowledge_section
        elif strategy == DerivationStrategy.SYMMETRY_ARGUMENT:
            return STRATEGY_SYMMETRY_ARGUMENT.format(
                equation=e.statement,
                physical_system=", ".join(e.key_objects) or "见方程描述",
                conditions="; ".join(e.conditions) or "无显式条件",
            ) + knowledge_section
        elif strategy == DerivationStrategy.THOUGHT_EXPERIMENT:
            return STRATEGY_THOUGHT_EXPERIMENT.format(
                law_statement=e.statement,
                known_conditions="; ".join(e.conditions) or "无显式条件",
                physical_system=", ".join(e.key_objects) or "见描述",
            ) + knowledge_section
        return ""

    def _apply_dimensional(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type not in (EntityType.EQUATION, EntityType.LAW, EntityType.MODEL, EntityType.RESULT):
                continue
            logger.info("  [物理·量纲分析] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.DIMENSIONAL_ANALYSIS, [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.DIMENSIONAL_ANALYSIS,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.EQUATION,
                    domain=PaperDomain.PHYSICS,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_limiting_case(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            logger.info("  [物理·极限情形] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.LIMITING_CASE, [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.LIMITING_CASE,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.EQUATION,
                    domain=PaperDomain.PHYSICS,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_symmetry(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            logger.info("  [物理·对称性] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.SYMMETRY_ARGUMENT, [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.SYMMETRY_ARGUMENT,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.LAW,
                    domain=PaperDomain.PHYSICS,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_thought_experiment(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type not in (EntityType.LAW, EntityType.PRINCIPLE, EntityType.HYPOTHESIS, EntityType.MODEL):
                continue
            logger.info("  [物理·思想实验] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.THOUGHT_EXPERIMENT, [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.THOUGHT_EXPERIMENT,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.RESULT,
                    domain=PaperDomain.PHYSICS,
                )
                if cand:
                    candidates.append(cand)
        return candidates
