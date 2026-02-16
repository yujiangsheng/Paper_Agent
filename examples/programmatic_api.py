#!/usr/bin/env python3
"""
编程接口示例 — 将 Paper Agent 作为 Python 库使用

展示如何在 Python 代码中直接调用 Paper Agent 的各个模块，
实现更灵活的集成和定制。

Author: Jiangsheng Yu
"""

from __future__ import annotations

import logging
from pathlib import Path

# ---------------------------------------------------------------------------
# 0. 配置日志（可选）
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("example")


def example_full_pipeline(pdf_path: str) -> None:
    """完整五阶段管线 — 等价于命令行调用。"""

    from paper_agent.agents.agent_registry import AgentRegistry
    from paper_agent.config import (
        AgentConfig,
        AppConfig,
        EvolutionConfig,
        OllamaConfig,
        ReasoningConfig,
    )
    from paper_agent.evolution.evolution_engine import EvolutionEngine
    from paper_agent.knowledge_graph import KnowledgeGraph
    from paper_agent.llm_client import LLMClient
    from paper_agent.output_manager import OutputManager
    from paper_agent.paper_parser import PaperParser
    from paper_agent.verification import VerificationModule

    # ── 1. 构建配置 ──
    config = AppConfig(
        ollama=OllamaConfig(
            model="qwen3:30b",
            temperature=0.3,
        ),
        reasoning=ReasoningConfig(
            max_depth=2,
            max_candidates_per_round=5,
        ),
        evolution=EvolutionConfig(),
        agents=AgentConfig(
            enabled_agents=["math", "physics", "methodology"],
        ),
        output_dir="./output",
    )

    # ── 2. 初始化组件 ──
    llm = LLMClient(config.ollama)
    parser = PaperParser(llm, config)
    graph = KnowledgeGraph()
    evolution = EvolutionEngine(config.evolution, llm)
    registry = AgentRegistry(llm, config, evolution)
    verifier = VerificationModule(llm, config)

    try:
        # ── 3. 解析论文 ──
        logger.info("阶段 1: 解析论文...")
        entities, domain = parser.parse(pdf_path)
        logger.info("  检测到领域: %s, 提取 %d 个实体", domain.value, len(entities))

        # ── 4. 构建知识图谱 ──
        logger.info("阶段 2: 构建知识图谱...")
        graph.add_entities(entities)
        logger.info("  图谱节点: %d, 边: %d", graph.node_count, graph.edge_count)

        # ── 5. 多智能体推导 ──
        logger.info("阶段 3: 多智能体推导...")
        agents = registry.select_agents_for_domain(domain)
        all_candidates = []

        source_entities = entities  # 第 1 轮用论文实体
        for depth in range(config.reasoning.max_depth):
            logger.info("  推导第 %d 轮...", depth + 1)
            round_candidates = []
            for agent in agents:
                candidates = agent.derive(graph, source_entities, depth=depth + 1)
                round_candidates.extend(candidates)
            all_candidates.extend(round_candidates)
            # 后续轮用已推导的实体
            source_entities = [c.entity for c in round_candidates if c.entity]

        logger.info("  共生成 %d 个候选推导", len(all_candidates))

        # ── 6. 验证 ──
        logger.info("阶段 4: 验证...")
        confirmed = []
        for candidate in all_candidates:
            result = verifier.verify(candidate)
            if result.passed:
                graph.add_entity(candidate.entity)
                confirmed.append(candidate)
            # 记录验证结果到智能体技能追踪
            if candidate.agent_id:
                registry.record_verification_result(
                    candidate,
                    success=result.passed,
                    confidence=result.confidence,
                )

        logger.info("  确认 %d / %d 个推导", len(confirmed), len(all_candidates))

        # ── 7. 演化学习 ──
        logger.info("阶段 5: 演化学习...")
        paper_name = Path(pdf_path).stem
        evolution.extract_knowledge(paper_id=paper_name)
        evolution.save()

        # ── 8. 输出 ──
        output_mgr = OutputManager(config.output_dir)
        paths = output_mgr.export_all(
            graph,
            paper_name=paper_name,
            domain=domain,
            registry=registry,
            evolution=evolution,
        )
        logger.info("分析完成！生成 %d 份报告到 %s/", len(paths), config.output_dir)

    finally:
        llm.close()


def example_parse_only(pdf_path: str) -> None:
    """仅解析论文，不做推导 — 快速查看提取到的实体。"""

    from paper_agent.config import OllamaConfig
    from paper_agent.llm_client import LLMClient
    from paper_agent.paper_parser import PaperParser

    llm = LLMClient(OllamaConfig(model="qwen3:30b"))
    parser = PaperParser(llm)

    try:
        entities, domain = parser.parse(pdf_path)
        print(f"\n论文领域: {domain.value}")
        print(f"提取到 {len(entities)} 个实体:\n")

        for i, entity in enumerate(entities, 1):
            print(f"  {i}. [{entity.type.value}] {entity.name}")
            print(f"     描述: {entity.statement[:80]}...")
            print()
    finally:
        llm.close()


def example_knowledge_graph_query() -> None:
    """知识图谱查询示例 — 展示图谱的各种查询接口。"""

    from paper_agent.knowledge_graph import KnowledgeGraph
    from paper_agent.models import EntityType, PaperDomain, ScientificEntity

    graph = KnowledgeGraph()

    # 添加一些示例实体
    e1 = ScientificEntity(
        id="euler_formula",
        name="欧拉公式",
        type=EntityType.EQUATION,
        statement="e^{ix} = cos(x) + i*sin(x)，将指数函数与三角函数联系起来",
        domain=PaperDomain.MATHEMATICS,
        source="paper",
    )
    e2 = ScientificEntity(
        id="euler_identity",
        name="欧拉恒等式",
        type=EntityType.THEOREM,
        statement="e^{iπ} + 1 = 0，被誉为最美的数学公式，联系了五个基本常数",
        domain=PaperDomain.MATHEMATICS,
        source="derived",
        derived_from=["euler_formula"],
    )
    graph.add_entity(e1)
    graph.add_entity(e2)

    # 查询
    print("所有方程:", [e.name for e in graph.get_entities_by_type(EntityType.EQUATION)])
    print("数学实体:", [e.name for e in graph.get_entities_by_domain(PaperDomain.MATHEMATICS)])
    print("推导实体:", [e.name for e in graph.get_derived_entities()])
    print(f"图谱规模: {graph.node_count} 节点, {graph.edge_count} 边")


# ---------------------------------------------------------------------------
# 运行示例
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("用法:")
        print("  python programmatic_api.py <pdf_path>       # 完整管线")
        print("  python programmatic_api.py --parse <pdf>     # 仅解析")
        print("  python programmatic_api.py --graph           # 图谱演示")
        sys.exit(0)

    if sys.argv[1] == "--graph":
        example_knowledge_graph_query()
    elif sys.argv[1] == "--parse" and len(sys.argv) > 2:
        example_parse_only(sys.argv[2])
    else:
        example_full_pipeline(sys.argv[1])
