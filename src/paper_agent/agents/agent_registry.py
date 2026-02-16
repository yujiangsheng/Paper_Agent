"""
智能体注册与协调器
==================

管理所有智能体的注册、领域路由与协同工作。

核心功能:
  - **自动注册**: 根据 ``AgentConfig.enabled_agents`` 实例化指定的智能体
  - **领域路由**: 根据论文领域自动选择匹配的智能体（领域专用 + 通用）
  - **协调推导**: 按顺序驱动各智能体执行推导，汇总所有候选结果
  - **验证反馈**: 将验证结果转发给对应智能体以记录经验
  - **能力报告**: 生成所有智能体技能的人类可读报告

路由策略:
  领域专用智能体（数学/物理/CS）仅在对应领域激活，
  通用智能体（文献/方法论/续写）始终参与所有领域。
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, TYPE_CHECKING

from .base_agent import BaseAgent, AgentCapability
from .math_derivation import MathAgent
from .physics_reasoning import PhysicsAgent
from .cs_analysis import CSAgent
from .literature_review import LiteratureAgent
from .methodology_critic import MethodologyAgent
from .writing_synthesis import WritingAgent
from ..models import (
    DerivationCandidate,
    PaperDomain,
    ScientificEntity,
)

if TYPE_CHECKING:
    from ..config import AppConfig
    from ..evolution.evolution_engine import EvolutionEngine
    from ..knowledge_graph import KnowledgeGraph
    from ..llm_client import LLMClient

logger = logging.getLogger(__name__)

# 所有可用智能体类的映射
AGENT_CLASSES: dict[str, type[BaseAgent]] = {
    "math": MathAgent,
    "physics": PhysicsAgent,
    "cs": CSAgent,
    "literature": LiteratureAgent,
    "methodology": MethodologyAgent,
    "writing": WritingAgent,
}


class AgentRegistry:
    """智能体注册表与协调器。

    Args:
        llm: LLM 客户端，传递给每个智能体。
        config: 应用配置，包含启用列表和温度设置。
        evolution: 演化引擎（可选），传递给每个智能体以支持自我演化。
    """

    def __init__(
        self,
        llm: LLMClient,
        config: AppConfig,
        evolution: EvolutionEngine | None = None,
    ):
        self.llm = llm
        self.config = config
        self.evolution = evolution
        self._agents: dict[str, BaseAgent] = {}
        self._register_agents()

    def _register_agents(self) -> None:
        """根据配置注册启用的智能体。"""
        for agent_id in self.config.agents.enabled_agents:
            cls = AGENT_CLASSES.get(agent_id)
            if cls is None:
                logger.warning("未知的智能体 ID: %s，跳过", agent_id)
                continue
            agent = cls(
                llm=self.llm,
                config=self.config,
                evolution_engine=self.evolution,
            )
            self._agents[agent_id] = agent
            logger.info("注册智能体: %s", agent)

    # ── 查询 ────────────────────────────────────────

    @property
    def agents(self) -> dict[str, BaseAgent]:
        return self._agents


    # ── 领域路由 ────────────────────────────────────

    def select_agents_for_domain(
        self, domain: PaperDomain
    ) -> list[BaseAgent]:
        """
        根据论文领域选择合适的智能体。
        领域特定智能体 + 通用智能体（文献/方法论/续写）。
        """
        selected: list[BaseAgent] = []
        for agent in self._agents.values():
            cap = agent.capability()
            if domain in cap.supported_domains:
                selected.append(agent)
        # 确保通用智能体总是被包含
        for generic_id in ("literature", "methodology", "writing"):
            if generic_id in self._agents and self._agents[generic_id] not in selected:
                selected.append(self._agents[generic_id])
        return selected

    # ── 协调推导 ────────────────────────────────────

    def run_all_agents(
        self,
        graph: KnowledgeGraph,
        source_entities: list[ScientificEntity],
        depth: int = 1,
        domain: PaperDomain = PaperDomain.UNKNOWN,
    ) -> list[DerivationCandidate]:
        """
        协调所有相关智能体执行推导。
        使用线程池并行运行各智能体，返回所有候选结果。
        """
        agents = self.select_agents_for_domain(domain)

        logger.info(
            "领域 [%s] 选择了 %d 个智能体: %s",
            domain.value,
            len(agents),
            ", ".join(a.agent_id for a in agents),
        )

        all_candidates: list[DerivationCandidate] = []
        max_w = getattr(self.config, "max_workers", 4)

        if max_w <= 1 or len(agents) <= 1:
            # 顺序执行
            for agent in agents:
                logger.info("═══ 智能体 [%s] 开始推导 ═══", agent.name)
                try:
                    candidates = agent.derive(graph, source_entities, depth)
                    all_candidates.extend(candidates)
                    logger.info(
                        "  [%s] 产生 %d 个候选",
                        agent.agent_id, len(candidates),
                    )
                except Exception as e:
                    logger.error(
                        "智能体 [%s] 推导出错: %s",
                        agent.agent_id, e, exc_info=True,
                    )
        else:
            # 并行执行
            logger.info("使用 %d 线程并行推导", min(len(agents), max_w))

            def _run_one(agent: BaseAgent) -> tuple[str, list[DerivationCandidate]]:
                candidates = agent.derive(graph, source_entities, depth)
                return agent.agent_id, candidates

            with ThreadPoolExecutor(max_workers=min(len(agents), max_w)) as pool:
                future_map = {
                    pool.submit(_run_one, agent): agent for agent in agents
                }
                for future in as_completed(future_map):
                    agent = future_map[future]
                    try:
                        aid, candidates = future.result()
                        all_candidates.extend(candidates)
                        logger.info(
                            "  [%s] 产生 %d 个候选",
                            aid, len(candidates),
                        )
                    except Exception as e:
                        logger.error(
                            "智能体 [%s] 推导出错: %s",
                            agent.agent_id, e, exc_info=True,
                        )

        logger.info(
            "所有智能体共产生 %d 个候选推导",
            len(all_candidates),
        )
        return all_candidates

    def record_verification_result(
        self,
        candidate: DerivationCandidate,
        success: bool,
        confidence: float,
        failure_reason: str = "",
    ) -> None:
        """将验证结果反馈给对应的智能体以记录经验。"""
        agent = self._agents.get(candidate.agent_id)
        if agent:
            agent.record_experience(
                candidate, success, confidence, failure_reason
            )

    # ── 报告 ────────────────────────────────────────

    def capabilities_report(self) -> str:
        """生成所有智能体能力的可读报告。"""
        lines: list[str] = []
        lines.append("=" * 60)
        lines.append("  注册智能体能力报告")
        lines.append("=" * 60)

        for agent in self._agents.values():
            cap = agent.capability()
            lines.append(f"\n▶ {cap.name} (id: {cap.agent_id})")
            lines.append(f"  {cap.description}")
            lines.append(f"  支持领域: {', '.join(d.value for d in cap.supported_domains)}")
            lines.append(f"  技能数: {len(cap.skills)}")
            for skill in cap.skills:
                lines.append(f"    • {skill.name} (熟练度: {skill.proficiency:.0%})")
                lines.append(f"      {skill.description}")
                lines.append(f"      策略: {', '.join(s.value for s in skill.strategies)}")
            lines.append("")

        return "\n".join(lines)
