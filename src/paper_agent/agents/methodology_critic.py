"""
研究方法论智能体 — 评估和改进论文的研究方法

技能列表:
  1. 方法论评估 (Methodology Evaluation)
     · 评估论文所用方法的严谨性、适用性和潜在改进空间
  2. 实验设计建议 (Experimental Design Suggestion)
     · 基于论文结论，提出进一步验证的实验方案
  3. 方法迁移 (Method Transfer)
     · 将论文中的方法迁移至其他问题领域
  4. 分解与重构 (Decomposition & Restructuring)
     · 将复杂方法分解为独立模块，识别可替换组件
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
from ..prompts.methodology_prompts import (
    STRATEGY_METHODOLOGY_EVALUATION,
    STRATEGY_EXPERIMENTAL_DESIGN,
    STRATEGY_METHOD_TRANSFER,
    STRATEGY_DECOMPOSITION,
)

logger = logging.getLogger(__name__)

__all__ = ["MethodologyAgent"]


class MethodologyAgent(BaseAgent):
    """研究方法论智能体"""

    def capability(self) -> AgentCapability:
        return AgentCapability(
            agent_id="methodology",
            name="研究方法论智能体",
            description=(
                "专注于研究方法的评估、改进与迁移。"
                "能对论文所用方法进行严谨性审查，提出改进建议，"
                "设计后续验证实验，并将有效方法迁移到新问题中。"
                "擅长从方法论角度提供 meta-research 级别的洞察。"
            ),
            supported_domains=[
                PaperDomain.MATHEMATICS, PaperDomain.PHYSICS,
                PaperDomain.COMPUTER_SCIENCE, PaperDomain.CHEMISTRY,
                PaperDomain.BIOLOGY, PaperDomain.ENGINEERING,
                PaperDomain.INTERDISCIPLINARY,
            ],
            skills=[
                AgentSkill(
                    name="方法论评估",
                    description=(
                        "从内部一致性、外部有效性、统计严谨性、可复现性等维度"
                        "全面评估论文所用的研究方法，识别方法论弱点并提出改进方向"
                    ),
                    strategies=[DerivationStrategy.PATTERN_RECOGNITION],
                    applicable_entity_types=[
                        EntityType.METHOD, EntityType.EXPERIMENT,
                        EntityType.RESULT, EntityType.MODEL,
                    ],
                ),
                AgentSkill(
                    name="实验设计建议",
                    description=(
                        "基于论文结论和方法局限性，设计进一步的验证实验或对照实验，"
                        "明确变量控制、样本需求和预期结果"
                    ),
                    strategies=[DerivationStrategy.DECOMPOSITION],
                    applicable_entity_types=[
                        EntityType.RESULT, EntityType.FINDING,
                        EntityType.CLAIM, EntityType.HYPOTHESIS,
                    ],
                ),
                AgentSkill(
                    name="方法迁移",
                    description=(
                        "将论文提出的方法适配到新的问题领域，"
                        "分析迁移条件、所需修改和预期效果"
                    ),
                    strategies=[DerivationStrategy.CROSS_DOMAIN_TRANSFER],
                    applicable_entity_types=[
                        EntityType.METHOD, EntityType.ALGORITHM,
                        EntityType.MODEL,
                    ],
                ),
                AgentSkill(
                    name="方法分解与重构",
                    description=(
                        "将复杂的研究方法分解为独立功能模块，"
                        "识别可替换组件并探索重新组合的可能性"
                    ),
                    strategies=[DerivationStrategy.DECOMPOSITION],
                    applicable_entity_types=[
                        EntityType.METHOD, EntityType.ALGORITHM,
                        EntityType.MODEL,
                    ],
                ),
            ],
        )

    def derive(
        self,
        graph: Any,
        source_entities: list[ScientificEntity],
        depth: int = 1,
    ) -> list[DerivationCandidate]:
        candidates: list[DerivationCandidate] = []
        if not source_entities:
            return candidates
        active = self.get_active_strategies()
        knowledge_hints = self.get_relevant_knowledge(source_entities)
        context = {"knowledge_hints": knowledge_hints}

        if DerivationStrategy.PATTERN_RECOGNITION in active:
            candidates.extend(self._apply_evaluation(source_entities, depth, context))
        if DerivationStrategy.DECOMPOSITION in active:
            candidates.extend(self._apply_experiment_design(source_entities, depth, context))
        if DerivationStrategy.CROSS_DOMAIN_TRANSFER in active:
            candidates.extend(self._apply_method_transfer(source_entities, depth, context))
        if DerivationStrategy.DECOMPOSITION in active:
            candidates.extend(self._apply_decomposition(source_entities, depth, context))

        return candidates[:self.config.reasoning.max_candidates_per_round]

    def _build_prompt(
        self,
        strategy: DerivationStrategy | str,
        entities: list[ScientificEntity],
        context: dict[str, Any] | None = None,
    ) -> str:
        if not entities:
            return ""
        e = entities[0]
        knowledge_section = self._build_knowledge_section(context)

        if strategy == "evaluation":
            return STRATEGY_METHODOLOGY_EVALUATION.format(
                method_description=e.statement,
                method_name=e.name,
                conditions="; ".join(e.conditions) or "无显式条件",
                results="; ".join(e.conclusions) or "见描述",
                limitations="; ".join(e.limitations) or "未提及",
            ) + knowledge_section
        elif strategy == "experiment":
            return STRATEGY_EXPERIMENTAL_DESIGN.format(
                finding=e.statement,
                finding_name=e.name,
                methodology=e.methodology or "见论文原文",
                limitations="; ".join(e.limitations) or "未提及",
            ) + knowledge_section
        elif strategy == "transfer":
            return STRATEGY_METHOD_TRANSFER.format(
                method_description=e.statement,
                method_name=e.name,
                original_domain=e.domain.value,
                key_objects=", ".join(e.key_objects) or "见描述",
            ) + knowledge_section
        elif strategy == "decompose":
            return STRATEGY_DECOMPOSITION.format(
                method_description=e.statement,
                method_name=e.name,
                components=", ".join(e.key_objects) or "见描述",
            ) + knowledge_section
        return ""

    def _apply_evaluation(
        self,
        entities: list[ScientificEntity],
        depth: int,
        context: dict[str, Any],
    ) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type not in (EntityType.METHOD, EntityType.EXPERIMENT, EntityType.RESULT, EntityType.MODEL):
                continue
            logger.info("  [方法论·评估] %s", e.name)
            prompt = self._build_prompt("evaluation", [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.PATTERN_RECOGNITION,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.OBSERVATION,
                    domain=e.domain,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_experiment_design(
        self,
        entities: list[ScientificEntity],
        depth: int,
        context: dict[str, Any],
    ) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type not in (EntityType.RESULT, EntityType.FINDING, EntityType.CLAIM, EntityType.HYPOTHESIS):
                continue
            logger.info("  [方法论·实验设计] %s", e.name)
            prompt = self._build_prompt("experiment", [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.DECOMPOSITION,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.EXPERIMENT,
                    domain=e.domain,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_method_transfer(
        self,
        entities: list[ScientificEntity],
        depth: int,
        context: dict[str, Any],
    ) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type not in (EntityType.METHOD, EntityType.ALGORITHM, EntityType.MODEL):
                continue
            logger.info("  [方法论·方法迁移] %s", e.name)
            prompt = self._build_prompt("transfer", [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.CROSS_DOMAIN_TRANSFER,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.METHOD,
                    domain=e.domain,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_decomposition(
        self,
        entities: list[ScientificEntity],
        depth: int,
        context: dict[str, Any],
    ) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type not in (EntityType.METHOD, EntityType.ALGORITHM, EntityType.MODEL):
                continue
            logger.info("  [方法论·分解重构] %s", e.name)
            prompt = self._build_prompt("decompose", [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.DECOMPOSITION,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.METHOD,
                    domain=e.domain,
                )
                if cand:
                    candidates.append(cand)
        return candidates
