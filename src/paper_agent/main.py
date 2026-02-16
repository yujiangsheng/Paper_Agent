"""
Paper Agent — 多智能体科技论文推导系统 主入口

用法:
    python -m paper_agent /path/to/paper.pdf [options]

示例:
    python -m paper_agent paper.pdf
    python -m paper_agent paper.pdf --depth 2 --output ./results
    python -m paper_agent paper.pdf --model qwen3:30b --domain physics
    python -m paper_agent paper.pdf --agents math physics methodology
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from collections import Counter
from pathlib import Path

from .agents.agent_registry import AgentRegistry
from .config import (
    AgentConfig,
    AppConfig,
    EvolutionConfig,
    OllamaConfig,
    ReasoningConfig,
)
from .evolution.evolution_engine import EvolutionEngine
from .knowledge_graph import KnowledgeGraph
from .llm_client import LLMClient
from .models import EntityType, PaperDomain
from .output_manager import OutputManager
from .paper_parser import PaperParser
from .utils import setup_logging
from .verification import VerificationModule


DOMAIN_CHOICES = [d.value for d in PaperDomain if d != PaperDomain.UNKNOWN]
AGENT_CHOICES = ["math", "physics", "cs", "literature", "methodology", "writing"]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="paper_agent",
        description="基于多智能体的科技论文推导系统",
    )
    p.add_argument("pdf", type=str, help="输入 PDF 论文路径")
    p.add_argument(
        "--model", type=str, default="qwen3:30b",
        help="Ollama 模型名称 (默认: qwen3:30b)",
    )
    p.add_argument(
        "--ollama-url", type=str, default="http://localhost:11434",
        help="Ollama 服务地址 (默认: http://localhost:11434)",
    )
    p.add_argument(
        "--depth", type=int, default=2,
        help="最大推导深度/轮数 (默认: 2)",
    )
    p.add_argument(
        "--max-candidates", type=int, default=10,
        help="每轮最大候选推导数 (默认: 10)",
    )
    p.add_argument(
        "--temperature", type=float, default=0.3,
        help="LLM 温度 (默认: 0.3)",
    )
    p.add_argument(
        "--output", "-o", type=str, default="output",
        help="输出目录 (默认: output)",
    )
    p.add_argument(
        "--data-dir", type=str, default="data",
        help="演化数据目录 (默认: data)",
    )
    p.add_argument(
        "--log-level", type=str, default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="日志级别 (默认: INFO)",
    )
    p.add_argument(
        "--no-verify", action="store_true",
        help="跳过验证步骤（加速但降低可靠性）",
    )
    p.add_argument(
        "--domain", type=str, default=None, choices=DOMAIN_CHOICES,
        help="指定论文领域（默认自动检测）",
    )
    p.add_argument(
        "--agents", type=str, nargs="+", default=None, choices=AGENT_CHOICES,
        help="只启用指定智能体 (默认: 根据领域自动选择)",
    )
    p.add_argument(
        "--no-evolution", action="store_true",
        help="禁用自我演化（不保存经验与知识）",
    )
    p.add_argument(
        "--max-workers", type=int, default=4,
        help="最大并发线程数 (默认: 4，设为 1 则顺序执行)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    setup_logging(args.log_level)
    logger = logging.getLogger("paper_agent")

    # ── 构建配置 ──
    agent_cfg = AgentConfig(
        enabled_agents=args.agents or AGENT_CHOICES,
    )
    config = AppConfig(
        ollama=OllamaConfig(
            base_url=args.ollama_url,
            model=args.model,
            temperature=args.temperature,
        ),
        reasoning=ReasoningConfig(
            max_depth=args.depth,
            max_candidates_per_round=args.max_candidates,
        ),
        evolution=EvolutionConfig(),
        agents=agent_cfg,
        output_dir=args.output,
        max_workers=args.max_workers,
    )

    # ── 检查 PDF ──
    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        logger.error("PDF 文件不存在: %s", pdf_path)
        return 1

    # ── 初始化 LLM ──
    logger.info("=" * 60)
    logger.info("  Paper Agent — 多智能体科技论文推导系统 v1.0")
    logger.info("  模型: %s", config.ollama.model)
    logger.info("  论文: %s", pdf_path.name)
    logger.info("  推导深度: %d", config.reasoning.max_depth)
    logger.info("  并发线程: %d", config.max_workers)
    logger.info("  演化: %s", "关闭" if args.no_evolution else "开启")
    logger.info("=" * 60)

    llm = LLMClient(config.ollama)

    try:
        return _run_pipeline(args, config, llm, pdf_path, logger)
    finally:
        llm.close()


def _run_pipeline(
    args: argparse.Namespace,
    config: AppConfig,
    llm: LLMClient,
    pdf_path: Path,
    logger: logging.Logger,
) -> int:
    """5 阶段管线实现。"""
    if not llm.is_available():
        logger.error(
            "无法连接到 Ollama 服务 (%s)。\n"
            "请确保 Ollama 已启动: ollama serve\n"
            "并已安装模型: ollama pull %s",
            config.ollama.base_url,
            config.ollama.model,
        )
        return 1

    models = llm.list_models()
    logger.info("可用模型: %s", ", ".join(models) if models else "未知")

    start_time = time.time()

    # ── 初始化演化引擎 ──
    evolution: EvolutionEngine | None = None
    if not args.no_evolution:
        evo_config = config.evolution
        # 如果指定了 data_dir，更新路径
        if args.data_dir != "data":
            evo_config.experience_db_path = f"{args.data_dir}/experience.json"
            evo_config.knowledge_db_path = f"{args.data_dir}/knowledge_base.json"
            evo_config.skill_stats_path = f"{args.data_dir}/skill_stats.json"
        evolution = EvolutionEngine(evo_config, llm)
        logger.info("演化引擎已加载 (经验: %d, 知识: %d)",
                     len(evolution.experience_store.records),
                     len(evolution.knowledge_base.entries))

    # ════════════════════════════════════════════════════
    #  阶段 1: 论文解析 & 领域检测
    # ════════════════════════════════════════════════════
    logger.info("")
    logger.info("▶ 阶段 1/5: 论文解析 & 领域检测")
    logger.info("-" * 40)

    parser = PaperParser(llm, config)
    entities, detected_domain = parser.parse(pdf_path)

    if args.domain:
        domain = PaperDomain(args.domain)
        logger.info("使用用户指定领域: %s", domain.value)
    else:
        domain = detected_domain
        logger.info("自动检测领域: %s", domain.value)

    if not entities:
        logger.error("未能从论文中提取任何实体，请检查 PDF 内容")
        return 1

    type_counts = Counter(e.type.value for e in entities)
    logger.info("提取结果:")
    for t, c in sorted(type_counts.items()):
        logger.info("  %s: %d", t, c)

    # ════════════════════════════════════════════════════
    #  阶段 2: 知识图谱构建
    # ════════════════════════════════════════════════════
    logger.info("")
    logger.info("▶ 阶段 2/5: 知识图谱构建")
    logger.info("-" * 40)

    graph = KnowledgeGraph()
    graph.add_entities(entities)
    logger.info("知识图谱: %s", graph)

    # ════════════════════════════════════════════════════
    #  阶段 3: 多智能体推导
    # ════════════════════════════════════════════════════
    logger.info("")
    logger.info("▶ 阶段 3/5: 多智能体推导")
    logger.info("-" * 40)

    registry = AgentRegistry(llm, config, evolution)
    active_agents = registry.select_agents_for_domain(domain)
    logger.info("激活的智能体: %s", ", ".join(a.agent_id for a in active_agents))

    # 按深度迭代推导
    all_candidates = []
    for depth in range(1, config.reasoning.max_depth + 1):
        logger.info("")
        logger.info("── 第 %d/%d 轮推导 ──", depth, config.reasoning.max_depth)

        source_entities = graph.get_paper_entities() if depth == 1 else list(graph.get_derived_entities())
        candidates = registry.run_all_agents(
            graph=graph,
            source_entities=source_entities,
            depth=depth,
            domain=domain,
        )
        if not candidates:
            logger.info("本轮无新候选推导，提前结束")
            break
        logger.info("本轮产生 %d 个候选推导", len(candidates))
        all_candidates.extend(candidates)

    if not all_candidates:
        logger.warning("未产生任何候选推导")
    else:
        logger.info("共产生 %d 个候选推导", len(all_candidates))

    # ════════════════════════════════════════════════════
    #  阶段 4: 验证 & 加入图谱
    # ════════════════════════════════════════════════════
    logger.info("")
    logger.info("▶ 阶段 4/5: 验证与评审")
    logger.info("-" * 40)

    verifier = VerificationModule(llm, config)
    accepted = 0
    conjectures = 0
    rejected = 0

    for i, cand in enumerate(all_candidates):
        logger.info(
            "验证 %d/%d: %s (by %s)",
            i + 1, len(all_candidates), cand.entity.name, cand.agent_id,
        )

        if args.no_verify:
            cand.entity.confidence = 0.50
            cand.entity.type = EntityType.CONJECTURE
            graph.add_entity(cand.entity)
            conjectures += 1
            # 记录演化经验
            if evolution:
                registry.record_verification_result(
                    cand, success=True, confidence=0.5
                )
            continue

        result = verifier.verify(cand)
        cand.entity.confidence = result.confidence

        if result.passed:
            graph.add_entity(cand.entity)
            accepted += 1
            logger.info("  ✓ 接受 (置信度 %.0f%%)", result.confidence * 100)
            if evolution:
                registry.record_verification_result(
                    cand, success=True, confidence=result.confidence
                )
        elif result.confidence >= config.reasoning.confidence_threshold_conjecture:
            cand.entity.type = EntityType.CONJECTURE
            graph.add_entity(cand.entity)
            conjectures += 1
            logger.info("  ? 标记为猜想 (置信度 %.0f%%)", result.confidence * 100)
            if evolution:
                registry.record_verification_result(
                    cand, success=True, confidence=result.confidence
                )
        else:
            # 尝试修正
            fixed_ok = False
            issues = result.details
            for fix_round in range(config.reasoning.max_fix_iterations):
                fixed = verifier.try_fix(cand, issues)
                if fixed is None:
                    break
                re_result = verifier.verify(fixed)
                if re_result.passed:
                    fixed.entity.confidence = re_result.confidence
                    graph.add_entity(fixed.entity)
                    accepted += 1
                    fixed_ok = True
                    logger.info("  ✓ 修正后接受 (第 %d 轮)", fix_round + 1)
                    if evolution:
                        registry.record_verification_result(
                            fixed, success=True, confidence=re_result.confidence
                        )
                    break
                issues = re_result.details

            if not fixed_ok:
                rejected += 1
                logger.info("  ✗ 拒绝 (置信度 %.0f%%)", result.confidence * 100)
                if evolution:
                    registry.record_verification_result(
                        cand, success=False, confidence=result.confidence
                    )

    # ════════════════════════════════════════════════════
    #  阶段 5: 演化学习 & 输出
    # ════════════════════════════════════════════════════
    logger.info("")
    logger.info("▶ 阶段 5/5: 演化学习 & 输出")
    logger.info("-" * 40)

    if evolution:
        # 从本次经验中提炼知识
        new_count = evolution.extract_knowledge(paper_id=pdf_path.stem)
        if new_count:
            logger.info("新提炼知识条目: %d", new_count)
        evolution.save()
        logger.info("演化数据已保存")

    # 输出
    logger.info("")
    logger.info("=" * 60)
    logger.info("  推导完成!")
    logger.info("  接受: %d, 猜想: %d, 拒绝: %d", accepted, conjectures, rejected)
    logger.info("  耗时: %.1f 秒", time.time() - start_time)
    logger.info("=" * 60)

    output_mgr = OutputManager(config.output_dir)
    paper_name = pdf_path.stem
    paths = output_mgr.export_all(
        graph,
        paper_name=paper_name,
        domain=domain,
        registry=registry,
        evolution=evolution,
    )

    logger.info("")
    logger.info("输出文件:")
    for fmt, p in paths.items():
        logger.info("  [%s] %s", fmt, p)

    return 0


if __name__ == "__main__":
    sys.exit(main())
