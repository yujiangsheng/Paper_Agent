"""
论文续写智能体 — 基于已有成果自动续写新的学术内容

技能列表:
  1. 后续工作预测 (Future Work Prediction)
     · 分析研究成果的发展方向，预测并详细描述可行的后续工作
  2. 假说生成 (Hypothesis Generation)
     · 基于已有结论和知识空白，生成可检验的新假说
  3. 综合论证写作 (Argumentative Writing)
     · 将多个结论编织为连贯的论证链条，生成学术论文段落
  4. 关联发现与创新点提炼 (Innovation Extraction)
     · 发现已有工作中隐含的创新点或未被充分挖掘的价值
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
from ..prompts.writing_prompts import (
    STRATEGY_FUTURE_WORK,
    STRATEGY_HYPOTHESIS_GENERATION,
    STRATEGY_ARGUMENTATIVE_WRITING,
    STRATEGY_INNOVATION_EXTRACTION,
)

logger = logging.getLogger(__name__)

__all__ = ["WritingAgent"]


class WritingAgent(BaseAgent):
    """论文续写智能体"""

    def capability(self) -> AgentCapability:
        return AgentCapability(
            agent_id="writing",
            name="论文续写智能体",
            description=(
                "专注于论文续写与学术内容生成。"
                "能基于已有研究成果预测后续工作方向、生成可检验的新假说、"
                "将分散的结论编织为连贯的学术论证、并提炼隐含的创新价值。"
                "擅长将技术性结论转化为清晰的学术叙事。"
            ),
            supported_domains=[
                PaperDomain.MATHEMATICS, PaperDomain.PHYSICS,
                PaperDomain.COMPUTER_SCIENCE, PaperDomain.CHEMISTRY,
                PaperDomain.BIOLOGY, PaperDomain.ENGINEERING,
                PaperDomain.INTERDISCIPLINARY,
            ],
            skills=[
                AgentSkill(
                    name="后续工作预测",
                    description=(
                        "分析当前研究成果的局限性和未解决问题，"
                        "预测最有价值的后续研究方向并给出具体的实施路径"
                    ),
                    strategies=[DerivationStrategy.PATTERN_RECOGNITION],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.RESULT,
                        EntityType.FINDING, EntityType.ALGORITHM,
                        EntityType.METHOD,
                    ],
                ),
                AgentSkill(
                    name="假说生成",
                    description=(
                        "基于已有结论和知识空白，生成有理论基础、边界清晰、"
                        "可通过实验/计算/证明来检验的新假说"
                    ),
                    strategies=[DerivationStrategy.SYNTHESIS],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.RESULT,
                        EntityType.FINDING, EntityType.OBSERVATION,
                    ],
                ),
                AgentSkill(
                    name="综合论证写作",
                    description=(
                        "将多个分散的技术结论组织为连贯的论证链条，"
                        "生成可直接用于学术论文的段落，包含必要的引用和过渡"
                    ),
                    strategies=[DerivationStrategy.SYNTHESIS],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.RESULT,
                        EntityType.FINDING, EntityType.CLAIM,
                        EntityType.OBSERVATION,
                    ],
                ),
                AgentSkill(
                    name="创新点提炼",
                    description=(
                        "发现已有工作中隐含的创新价值——可能是方法的新应用、"
                        "结论的新解读、或不同成果组合产生的新洞察"
                    ),
                    strategies=[DerivationStrategy.CROSS_DOMAIN_TRANSFER],
                    applicable_entity_types=[
                        EntityType.THEOREM, EntityType.RESULT,
                        EntityType.METHOD, EntityType.ALGORITHM,
                        EntityType.FINDING,
                    ],
                ),
            ],
        )

    def derive(
        self, graph: Any, source_entities: list[ScientificEntity], depth: int = 1,
    ) -> list[DerivationCandidate]:
        candidates: list[DerivationCandidate] = []
        if not source_entities:
            return candidates
        active = self.get_active_strategies()
        knowledge_hints = self.get_relevant_knowledge(source_entities)
        context = {"knowledge_hints": knowledge_hints}

        if DerivationStrategy.PATTERN_RECOGNITION in active:
            candidates.extend(self._apply_future_work(source_entities, depth, context))
        if DerivationStrategy.SYNTHESIS in active:
            candidates.extend(self._apply_hypothesis(source_entities, depth, context))
            candidates.extend(self._apply_argumentative(source_entities, depth, context))
        if DerivationStrategy.CROSS_DOMAIN_TRANSFER in active:
            candidates.extend(self._apply_innovation(source_entities, depth, context))

        return candidates[:self.config.reasoning.max_candidates_per_round]

    def _build_prompt(self, strategy: DerivationStrategy | str, entities: list[ScientificEntity], context: dict[str, Any] | None = None) -> str:
        knowledge_section = self._build_knowledge_section(context)

        entity_summaries = "\n".join(
            f"- [{e.id}] {e.name} ({e.type.value}): {e.statement[:300]}"
            for e in entities[:10]
        )

        if strategy == "future_work":
            return STRATEGY_FUTURE_WORK.format(
                entity_summaries=entity_summaries,
                num_results=len(entities),
                limitations="; ".join(
                    lim for e in entities for lim in e.limitations
                ) or "未提及",
            ) + knowledge_section
        elif strategy == "hypothesis":
            return STRATEGY_HYPOTHESIS_GENERATION.format(
                entity_summaries=entity_summaries,
                num_results=len(entities),
                domain=entities[0].domain.value if entities else "unknown",
            ) + knowledge_section
        elif strategy == "argumentative":
            return STRATEGY_ARGUMENTATIVE_WRITING.format(
                entity_summaries=entity_summaries,
                num_results=len(entities),
                domain=entities[0].domain.value if entities else "unknown",
            ) + knowledge_section
        elif strategy == "innovation":
            return STRATEGY_INNOVATION_EXTRACTION.format(
                entity_summaries=entity_summaries,
                num_results=len(entities),
            ) + knowledge_section
        return ""

    def _apply_future_work(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        logger.info("  [续写·后续工作] %d 个实体", len(entities))
        prompt = self._build_prompt("future_work", entities, context)
        for r in self._call_llm_strategy(prompt):
            cand = self._result_to_candidate(
                r, strategy=DerivationStrategy.PATTERN_RECOGNITION,
                source_ids=[e.id for e in entities[:5]],
                depth=depth, default_type=EntityType.CLAIM,
                domain=entities[0].domain if entities else PaperDomain.UNKNOWN,
            )
            if cand:
                candidates.append(cand)
        return candidates

    def _apply_hypothesis(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        logger.info("  [续写·假说生成] %d 个实体", len(entities))
        prompt = self._build_prompt("hypothesis", entities, context)
        for r in self._call_llm_strategy(prompt):
            cand = self._result_to_candidate(
                r, strategy=DerivationStrategy.SYNTHESIS,
                source_ids=[e.id for e in entities[:5]],
                depth=depth, default_type=EntityType.HYPOTHESIS,
                domain=entities[0].domain if entities else PaperDomain.UNKNOWN,
            )
            if cand:
                candidates.append(cand)
        return candidates

    def _apply_argumentative(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        if len(entities) < 2:
            return candidates
        logger.info("  [续写·论证写作] %d 个实体", len(entities))
        prompt = self._build_prompt("argumentative", entities, context)
        for r in self._call_llm_strategy(prompt):
            cand = self._result_to_candidate(
                r, strategy=DerivationStrategy.SYNTHESIS,
                source_ids=[e.id for e in entities[:5]],
                depth=depth, default_type=EntityType.FINDING,
                domain=entities[0].domain if entities else PaperDomain.UNKNOWN,
            )
            if cand:
                candidates.append(cand)
        return candidates

    def _apply_innovation(self, entities: list[ScientificEntity], depth: int, context: dict[str, Any]) -> list[DerivationCandidate]:
        candidates = []
        logger.info("  [续写·创新点提炼] %d 个实体", len(entities))
        prompt = self._build_prompt("innovation", entities, context)
        for r in self._call_llm_strategy(prompt):
            cand = self._result_to_candidate(
                r, strategy=DerivationStrategy.CROSS_DOMAIN_TRANSFER,
                source_ids=[e.id for e in entities[:5]],
                depth=depth, default_type=EntityType.FINDING,
                domain=entities[0].domain if entities else PaperDomain.UNKNOWN,
            )
            if cand:
                candidates.append(cand)
        return candidates
