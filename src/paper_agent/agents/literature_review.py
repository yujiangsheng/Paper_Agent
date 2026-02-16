"""
文献综述智能体 — 提炼论文间的联系、矛盾与综合观点

技能列表:
  1. 跨论文综合 (Cross-Paper Synthesis)
     · 识别多篇论文间的共同主题和互补观点，形成综合性结论
  2. 矛盾发现 (Contradiction Detection)
     · 发现不同论文/结论间的矛盾，分析可能原因并提出解决方向
  3. 研究脉络梳理 (Research Lineage Mapping)
     · 追踪研究主题的发展脉络，识别关键突破节点和未来趋势
  4. 知识空白识别 (Knowledge Gap Identification)
     · 在已有研究成果间发现尚未被探索的空白区域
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
from ..prompts.literature_prompts import (
    STRATEGY_CROSS_PAPER_SYNTHESIS,
    STRATEGY_CONTRADICTION_DETECTION,
    STRATEGY_RESEARCH_LINEAGE,
    STRATEGY_KNOWLEDGE_GAP,
)

logger = logging.getLogger(__name__)

__all__ = ["LiteratureAgent"]


class LiteratureAgent(BaseAgent):
    """文献综述智能体"""

    def capability(self) -> AgentCapability:
        return AgentCapability(
            agent_id="literature",
            name="文献综述智能体",
            description=(
                "专注于跨论文的知识综合与研究脉络分析。"
                "能识别论文间的联系、矛盾关系、研究趋势和知识空白，"
                "通过跨论文综合、矛盾发现、脉络梳理、空白识别等策略形成综述性洞察。"
                "擅长从大量独立结论中提炼元级别 (meta-level) 的认知。"
            ),
            supported_domains=[
                PaperDomain.MATHEMATICS, PaperDomain.PHYSICS,
                PaperDomain.COMPUTER_SCIENCE, PaperDomain.CHEMISTRY,
                PaperDomain.BIOLOGY, PaperDomain.ENGINEERING,
                PaperDomain.INTERDISCIPLINARY,
            ],
            skills=[
                AgentSkill(
                    name="跨论文综合",
                    description=(
                        "识别多篇论文/多个结论间的共同主题、互补观点和隐含联系，"
                        "形成比单篇论文更高层次的综合性结论"
                    ),
                    strategies=[DerivationStrategy.SYNTHESIS],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.RESULT,
                        EntityType.FINDING, EntityType.CLAIM,
                        EntityType.OBSERVATION, EntityType.HYPOTHESIS,
                    ],
                ),
                AgentSkill(
                    name="矛盾发现",
                    description=(
                        "对比不同论文中的结论/假说/实验结果，"
                        "发现潜在矛盾并分析是否源于条件差异、定义不同或真正的理论冲突"
                    ),
                    strategies=[DerivationStrategy.PATTERN_RECOGNITION],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.RESULT,
                        EntityType.FINDING, EntityType.CLAIM,
                        EntityType.HYPOTHESIS,
                    ],
                ),
                AgentSkill(
                    name="研究脉络梳理",
                    description=(
                        "追踪某一研究主题从早期工作到当前进展的发展脉络，"
                        "识别关键里程碑和技术路线的分化"
                    ),
                    strategies=[DerivationStrategy.DECOMPOSITION],
                    applicable_entity_types=[
                        EntityType.CONCEPT, EntityType.METHOD,
                        EntityType.THEOREM, EntityType.RESULT,
                    ],
                ),
                AgentSkill(
                    name="知识空白识别",
                    description=(
                        "在已有研究成果间系统性地寻找尚未被探索的区域、"
                        "未被验证的假设、缺失的理论环节"
                    ),
                    strategies=[DerivationStrategy.CROSS_DOMAIN_TRANSFER],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.RESULT,
                        EntityType.FINDING, EntityType.CONCEPT,
                        EntityType.METHOD,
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

        if DerivationStrategy.SYNTHESIS in active:
            candidates.extend(self._apply_synthesis(source_entities, depth, context))
        if DerivationStrategy.PATTERN_RECOGNITION in active:
            candidates.extend(self._apply_contradiction(source_entities, depth, context))
        if DerivationStrategy.DECOMPOSITION in active:
            candidates.extend(self._apply_lineage(source_entities, depth, context))
        if DerivationStrategy.CROSS_DOMAIN_TRANSFER in active:
            candidates.extend(self._apply_gap(source_entities, depth, context))

        return candidates[:self.config.reasoning.max_candidates_per_round]

    def _build_prompt(self, strategy: DerivationStrategy | str, entities: list[ScientificEntity], context: dict[str, Any] | None = None) -> str:
        knowledge_section = self._build_knowledge_section(context)

        # 构建实体摘要
        entity_summaries = "\n".join(
            f"- [{e.id}] {e.name} ({e.type.value}): {e.statement[:300]}"
            for e in entities[:10]
        )

        if strategy == DerivationStrategy.SYNTHESIS:
            return STRATEGY_CROSS_PAPER_SYNTHESIS.format(
                entity_summaries=entity_summaries,
                num_entities=len(entities),
            ) + knowledge_section
        elif strategy == DerivationStrategy.PATTERN_RECOGNITION:
            return STRATEGY_CONTRADICTION_DETECTION.format(
                entity_summaries=entity_summaries,
                num_entities=len(entities),
            ) + knowledge_section
        elif strategy == DerivationStrategy.DECOMPOSITION:
            return STRATEGY_RESEARCH_LINEAGE.format(
                entity_summaries=entity_summaries,
                num_entities=len(entities),
            ) + knowledge_section
        elif strategy == DerivationStrategy.CROSS_DOMAIN_TRANSFER:
            return STRATEGY_KNOWLEDGE_GAP.format(
                entity_summaries=entity_summaries,
                num_entities=len(entities),
            ) + knowledge_section
        return ""

    def _apply_synthesis(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        if len(entities) < 2:
            return candidates
        logger.info("  [文献·跨论文综合] %d 个实体", len(entities))
        prompt = self._build_prompt(DerivationStrategy.SYNTHESIS, entities, context)
        for r in self._call_llm_strategy(prompt):
            cand = self._result_to_candidate(
                r, strategy=DerivationStrategy.SYNTHESIS,
                source_ids=[e.id for e in entities[:5]],
                depth=depth, default_type=EntityType.FINDING,
                domain=entities[0].domain,
            )
            if cand:
                candidates.append(cand)
        return candidates

    def _apply_contradiction(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        if len(entities) < 2:
            return candidates
        logger.info("  [文献·矛盾发现] %d 个实体", len(entities))
        prompt = self._build_prompt(DerivationStrategy.PATTERN_RECOGNITION, entities, context)
        for r in self._call_llm_strategy(prompt):
            cand = self._result_to_candidate(
                r, strategy=DerivationStrategy.PATTERN_RECOGNITION,
                source_ids=[e.id for e in entities[:5]],
                depth=depth, default_type=EntityType.OBSERVATION,
                domain=entities[0].domain,
            )
            if cand:
                candidates.append(cand)
        return candidates

    def _apply_lineage(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        if not entities:
            return candidates
        logger.info("  [文献·脉络梳理] %d 个实体", len(entities))
        prompt = self._build_prompt(DerivationStrategy.DECOMPOSITION, entities, context)
        for r in self._call_llm_strategy(prompt):
            cand = self._result_to_candidate(
                r, strategy=DerivationStrategy.DECOMPOSITION,
                source_ids=[e.id for e in entities[:5]],
                depth=depth, default_type=EntityType.FINDING,
                domain=entities[0].domain,
            )
            if cand:
                candidates.append(cand)
        return candidates

    def _apply_gap(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        if not entities:
            return candidates
        logger.info("  [文献·知识空白] %d 个实体", len(entities))
        prompt = self._build_prompt(DerivationStrategy.CROSS_DOMAIN_TRANSFER, entities, context)
        for r in self._call_llm_strategy(prompt):
            cand = self._result_to_candidate(
                r, strategy=DerivationStrategy.CROSS_DOMAIN_TRANSFER,
                source_ids=[e.id for e in entities[:5]],
                depth=depth, default_type=EntityType.CONJECTURE,
                domain=entities[0].domain,
            )
            if cand:
                candidates.append(cand)
        return candidates
