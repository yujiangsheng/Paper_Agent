"""
计算机科学智能体 — 从 CS 论文中推导算法改进与理论结论

技能列表:
  1. 复杂度分析 (Complexity Analysis)
     · 分析算法的时间/空间复杂度，推导紧界或下界
  2. 算法优化 (Algorithm Optimization)
     · 通过数据结构替换、缓存策略、并行化等方式改进算法效率
  3. 问题规约 (Problem Reduction)
     · 将新问题规约到已知问题，借助已有解法或证明计算不可行性
  4. 抽象泛化 (Abstraction)
     · 将具体算法/方法抽象为更一般的框架或设计模式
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
from ..prompts.cs_prompts import (
    STRATEGY_COMPLEXITY_ANALYSIS,
    STRATEGY_ALGORITHM_OPTIMIZATION,
    STRATEGY_PROBLEM_REDUCTION,
    STRATEGY_ABSTRACTION,
)

logger = logging.getLogger(__name__)

__all__ = ["CSAgent"]


class CSAgent(BaseAgent):
    """计算机科学智能体"""

    def capability(self) -> AgentCapability:
        return AgentCapability(
            agent_id="cs",
            name="计算机科学智能体",
            description=(
                "专注于计算机科学论文的算法分析、复杂度推理与方法创新。"
                "能处理算法设计、数据结构、机器学习、分布式系统、密码学等 CS 领域，"
                "通过复杂度分析、算法优化、问题规约、抽象泛化等策略推导改进方案。"
                "擅长形式化地分析计算问题的本质难度和算法的渐近行为。"
            ),
            supported_domains=[PaperDomain.COMPUTER_SCIENCE],
            skills=[
                AgentSkill(
                    name="复杂度分析",
                    description=(
                        "分析算法/方法的时间和空间复杂度，推导上界、下界和紧界。"
                        "能使用主定理、势能法、摊还分析等高级复杂度分析工具"
                    ),
                    strategies=[DerivationStrategy.COMPLEXITY_ANALYSIS],
                    applicable_entity_types=[
                        EntityType.ALGORITHM, EntityType.METHOD,
                        EntityType.THEOREM, EntityType.RESULT,
                    ],
                ),
                AgentSkill(
                    name="算法优化",
                    description=(
                        "通过更高效的数据结构、缓存友好性设计、并行化策略、"
                        "近似算法转换等方式改进已有算法的实际或理论性能"
                    ),
                    strategies=[DerivationStrategy.ALGORITHM_OPTIMIZATION],
                    applicable_entity_types=[
                        EntityType.ALGORITHM, EntityType.METHOD,
                    ],
                ),
                AgentSkill(
                    name="问题规约",
                    description=(
                        "将新问题多项式时间规约到已知问题以借助已有解，"
                        "或从已知难问题规约以证明 NP-困难性等计算不可行性"
                    ),
                    strategies=[DerivationStrategy.REDUCTION],
                    applicable_entity_types=[
                        EntityType.ALGORITHM, EntityType.THEOREM,
                        EntityType.RESULT, EntityType.METHOD,
                    ],
                ),
                AgentSkill(
                    name="抽象泛化",
                    description=(
                        "将具体算法或方法抽象为更通用的计算框架、设计模式或接口，"
                        "使其适用于更广泛的问题类别"
                    ),
                    strategies=[DerivationStrategy.ABSTRACTION],
                    applicable_entity_types=[
                        EntityType.ALGORITHM, EntityType.METHOD,
                        EntityType.MODEL,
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
            (DerivationStrategy.COMPLEXITY_ANALYSIS, self._apply_complexity),
            (DerivationStrategy.ALGORITHM_OPTIMIZATION, self._apply_optimization),
            (DerivationStrategy.REDUCTION, self._apply_reduction),
            (DerivationStrategy.ABSTRACTION, self._apply_abstraction),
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

        if strategy == DerivationStrategy.COMPLEXITY_ANALYSIS:
            return STRATEGY_COMPLEXITY_ANALYSIS.format(
                algorithm_description=e.statement,
                method_name=e.name,
                known_complexity="; ".join(e.conclusions) or "未知",
            ) + knowledge_section
        elif strategy == DerivationStrategy.ALGORITHM_OPTIMIZATION:
            return STRATEGY_ALGORITHM_OPTIMIZATION.format(
                algorithm_description=e.statement,
                method_name=e.name,
                current_complexity="; ".join(e.conclusions) or "见描述",
                constraints="; ".join(e.conditions) or "无特殊约束",
            ) + knowledge_section
        elif strategy == DerivationStrategy.REDUCTION:
            return STRATEGY_PROBLEM_REDUCTION.format(
                problem_description=e.statement,
                problem_name=e.name,
                known_results="; ".join(e.conclusions) or "见描述",
            ) + knowledge_section
        elif strategy == DerivationStrategy.ABSTRACTION:
            return STRATEGY_ABSTRACTION.format(
                method_description=e.statement,
                method_name=e.name,
                applicable_context="; ".join(e.conditions) or "见描述",
            ) + knowledge_section
        return ""

    def _apply_complexity(
        self,
        entities: list[ScientificEntity],
        depth: int,
        context: dict[str, Any],
    ) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type not in (EntityType.ALGORITHM, EntityType.METHOD, EntityType.THEOREM, EntityType.RESULT):
                continue
            logger.info("  [CS·复杂度分析] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.COMPLEXITY_ANALYSIS, [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.COMPLEXITY_ANALYSIS,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.THEOREM,
                    domain=PaperDomain.COMPUTER_SCIENCE,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_optimization(
        self,
        entities: list[ScientificEntity],
        depth: int,
        context: dict[str, Any],
    ) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type not in (EntityType.ALGORITHM, EntityType.METHOD):
                continue
            logger.info("  [CS·算法优化] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.ALGORITHM_OPTIMIZATION, [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.ALGORITHM_OPTIMIZATION,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.ALGORITHM,
                    domain=PaperDomain.COMPUTER_SCIENCE,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_reduction(
        self,
        entities: list[ScientificEntity],
        depth: int,
        context: dict[str, Any],
    ) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            logger.info("  [CS·规约] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.REDUCTION, [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.REDUCTION,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.THEOREM,
                    domain=PaperDomain.COMPUTER_SCIENCE,
                )
                if cand:
                    candidates.append(cand)
        return candidates

    def _apply_abstraction(
        self,
        entities: list[ScientificEntity],
        depth: int,
        context: dict[str, Any],
    ) -> list[DerivationCandidate]:
        candidates = []
        for e in entities:
            if e.type not in (EntityType.ALGORITHM, EntityType.METHOD, EntityType.MODEL):
                continue
            logger.info("  [CS·抽象泛化] %s", e.name)
            prompt = self._build_prompt(DerivationStrategy.ABSTRACTION, [e], context)
            for r in self._call_llm_strategy(prompt):
                cand = self._result_to_candidate(
                    r, strategy=DerivationStrategy.ABSTRACTION,
                    source_ids=[e.id], depth=depth,
                    default_type=EntityType.METHOD,
                    domain=PaperDomain.COMPUTER_SCIENCE,
                )
                if cand:
                    candidates.append(cand)
        return candidates
