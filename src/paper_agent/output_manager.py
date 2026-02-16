"""
输出管理器
==========

将多智能体推导结果整理并导出为多种格式。

输出文件列表::

    output/<paper_name>_<timestamp>/
    ├── knowledge_graph.json     # 知识图谱（实体 + 边 + 统计）
    ├── report.md                # Markdown 推导报告
    ├── derived_results.tex      # LaTeX 推导结果文档
    ├── derived_results.pdf      # 编译后的 PDF（需安装 LaTeX 编译器）
    ├── derivation_log.json      # 推导日志（逐条记录）
    ├── agent_capabilities.md    # 智能体能力报告
    └── evolution_stats.json     # 演化统计数据

Markdown 报告结构:
  1. 概要（领域、实体数、推导深度）
  2. 参与智能体及其技能
  3. 论文原始实体
  4. 推导新结果（按置信度分层: 高/猜想/低）
  5. 演化统计表格

LaTeX 文档:
  - 自动映射实体类型到 LaTeX 环境（theorem / corollary 等）
  - 包含证明块（proof 环境）
  - 使用 xelatex 模式 + xeCJK，支持中英文混排

PDF 编译:
  - 自动检测 ``tectonic`` → ``xelatex`` → ``pdflatex``
  - 编译失败仅发出警告，不影响其它输出
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from .knowledge_graph import KnowledgeGraph
from .models import EntityType, PaperDomain, ScientificEntity
from .utils import clean_latex, latex_escape, latex_preamble

if TYPE_CHECKING:
    from .agents.agent_registry import AgentRegistry
    from .evolution.evolution_engine import EvolutionEngine

logger = logging.getLogger(__name__)

__all__ = ["OutputManager"]


class OutputManager:
    """负责将推导成果输出为可读文档。

    Args:
        output_dir: 输出根目录路径，默认 ``"output"``。
            实际输出会创建子目录 ``<paper_name>_<timestamp>/``。
    """

    def __init__(self, output_dir: str | Path = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    # ── 主入口 ──────────────────────────────────────────

    def export_all(
        self,
        graph: KnowledgeGraph,
        paper_name: str = "paper",
        domain: PaperDomain = PaperDomain.UNKNOWN,
        registry: AgentRegistry | None = None,
        evolution: EvolutionEngine | None = None,
    ) -> dict[str, Path]:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        base = self.output_dir / f"{paper_name}_{ts}"
        base.mkdir(parents=True, exist_ok=True)

        paths: dict[str, Path] = {}

        # 1) JSON 知识图谱
        json_path = base / "knowledge_graph.json"
        graph.to_json(json_path)
        paths["json"] = json_path

        # 2) Markdown 报告
        md_path = base / "report.md"
        md_path.write_text(
            self._generate_markdown(graph, domain, registry, evolution),
            encoding="utf-8",
        )
        paths["markdown"] = md_path
        logger.info("Markdown 报告: %s", md_path)

        # 3) LaTeX 文档
        tex_path = base / "derived_results.tex"
        tex_path.write_text(self._generate_latex(graph, domain), encoding="utf-8")
        paths["latex"] = tex_path
        logger.info("LaTeX 文档: %s", tex_path)

        # 3b) 编译 PDF
        pdf_path = self._compile_latex(tex_path)
        if pdf_path is not None:
            paths["pdf"] = pdf_path
            logger.info("PDF 文档: %s", pdf_path)

        # 4) 推导日志
        log_path = base / "derivation_log.json"
        self._write_derivation_log(graph, log_path)
        paths["log"] = log_path

        # 5) 智能体能力报告
        if registry:
            cap_path = base / "agent_capabilities.md"
            cap_path.write_text(registry.capabilities_report(), encoding="utf-8")
            paths["capabilities"] = cap_path

        # 6) 演化统计
        if evolution:
            evo_path = base / "evolution_stats.json"
            evo_path.write_text(
                json.dumps(self._evolution_summary(evolution), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            paths["evolution"] = evo_path

        logger.info("所有输出已保存至 %s/", base)
        return paths

    # ── Markdown ───────────────────────────────────────

    def _generate_markdown(
        self,
        graph: KnowledgeGraph,
        domain: PaperDomain,
        registry: AgentRegistry | None,
        evolution: EvolutionEngine | None,
    ) -> str:
        summary = graph.summary()
        paper_entities = graph.get_paper_entities()
        derived_entities = sorted(
            graph.get_derived_entities(),
            key=lambda e: (-e.confidence, -e.importance),
        )

        lines: list[str] = []
        domain_label = domain.value if domain != PaperDomain.UNKNOWN else "科技"
        lines.append(f"# {domain_label}论文推导报告\n")
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        # 概要
        lines.append("## 概要\n")
        lines.append(f"- 论文领域: **{domain_label}**")
        lines.append(f"- 论文原始实体数: **{summary['paper_entities']}**")
        lines.append(f"- 推导产生新实体数: **{summary['derived_entities']}**")
        lines.append(f"- 最大推导深度: **{summary['max_derivation_depth']}**")
        if summary.get("proof_techniques"):
            lines.append(f"- 使用的证明/推理技巧: {', '.join(summary['proof_techniques'])}")
        lines.append("")

        # 参与的智能体
        if registry:
            lines.append("## 参与智能体\n")
            for agent_id, agent in registry.agents.items():
                cap = agent.capability()
                lines.append(f"### {cap.name}\n")
                lines.append(f"{cap.description}\n")
                lines.append("**技能列表:**\n")
                for skill in agent.get_skills():
                    lines.append(
                        f"- **{skill.name}** (熟练度 {skill.proficiency:.0%}): "
                        f"{skill.description}"
                    )
                lines.append("")

        # 论文中的实体
        lines.append("## 一、论文中提取的实体\n")
        for e in paper_entities:
            lines.append(f"### {e.id}: {e.name} ({e.type.value})\n")
            lines.append(f"**陈述**: {e.statement}\n")
            if e.conditions:
                lines.append(f"**条件**: {'; '.join(e.conditions)}\n")
            if e.conclusions:
                lines.append(f"**结论**: {'; '.join(e.conclusions)}\n")
            if e.domain:
                lines.append(f"**领域**: {e.domain.value}\n")
            lines.append("---\n")

        # 推导的新结果
        if derived_entities:
            lines.append("## 二、推导出的新结果\n")
            accepted = [e for e in derived_entities if e.confidence >= 0.70]
            conjectures = [e for e in derived_entities if 0.40 <= e.confidence < 0.70]
            low_conf = [e for e in derived_entities if e.confidence < 0.40]

            if accepted:
                lines.append("### 🟢 高置信度结果（已验证）\n")
                for e in accepted:
                    lines.extend(self._format_derived_entity(e))
            if conjectures:
                lines.append("### 🟡 猜想（需进一步验证）\n")
                for e in conjectures:
                    lines.extend(self._format_derived_entity(e))
            if low_conf:
                lines.append("### 🔴 低置信度（仅供参考）\n")
                for e in low_conf:
                    lines.extend(self._format_derived_entity(e))

        # 演化统计
        if evolution:
            lines.append("## 三、智能体演化统计\n")
            stats = self._evolution_summary(evolution)
            lines.append(f"- 累计经验记录: **{stats['total_experiences']}**")
            lines.append(f"- 知识库条目: **{stats['total_knowledge']}**")
            lines.append("")
            if stats.get("agent_stats"):
                lines.append("| 智能体 | 经验数 | 成功率 |\n|--------|--------|--------|")
                for a_id, a_stat in stats["agent_stats"].items():
                    lines.append(
                        f"| {a_id} | {a_stat['count']} | {a_stat['success_rate']:.0%} |"
                    )
                lines.append("")

        return "\n".join(lines)

    @staticmethod
    def _format_derived_entity(e: ScientificEntity) -> list[str]:
        lines: list[str] = []
        strategy = e.derivation_strategy.value if e.derivation_strategy else "unknown"
        agent_label = f", 智能体: {e.produced_by_agent}" if e.produced_by_agent else ""
        lines.append(
            f"#### {e.name} "
            f"(策略: {strategy}, 置信度: {e.confidence:.0%}, "
            f"重要性: {e.importance}/5, 新颖度: {e.novelty}/5{agent_label})\n"
        )
        lines.append(f"**陈述**: {e.statement}\n")
        if e.conditions:
            lines.append(f"**条件**: {'; '.join(e.conditions)}\n")
        if e.conclusions:
            lines.append(f"**结论**: {'; '.join(e.conclusions)}\n")
        if e.proof_sketch:
            lines.append(f"<details><summary>论证/证明</summary>\n\n{e.proof_sketch}\n\n</details>\n")
        if e.derived_from:
            lines.append(f"**来源**: {', '.join(e.derived_from)}\n")
        lines.append("---\n")
        return lines

    # ── LaTeX ──────────────────────────────────────────

    def _generate_latex(self, graph: KnowledgeGraph, domain: PaperDomain) -> str:
        derived = sorted(
            graph.get_derived_entities(),
            key=lambda e: (-e.confidence, -e.importance),
        )
        accepted = [e for e in derived if e.confidence >= 0.40]

        lines: list[str] = latex_preamble(doc_options="11pt")
        domain_label = domain.value if domain != PaperDomain.UNKNOWN else "Scientific"
        lines.append(f"\\title{{Derived {latex_escape(domain_label.title())} Results}}")
        lines.append(r"\author{Paper Agent (Multi-Agent System)}")
        lines.append(f"\\date{{{datetime.now().strftime('%B %d, %Y')}}}")
        lines.append("")
        lines.append(r"\begin{document}")
        lines.append(r"\maketitle")
        lines.append("")
        lines.append(
            r"\begin{abstract}"
            "\nThis document contains results automatically derived from the source paper "
            "using a multi-agent reasoning system with specialized scientific agents. "
            "Results are ordered by confidence level."
            r"\end{abstract}"
        )
        lines.append("")

        type_to_env = {
            EntityType.THEOREM: "theorem",
            EntityType.COROLLARY: "corollary",
            EntityType.LEMMA: "lemma",
            EntityType.PROPOSITION: "proposition",
            EntityType.CONJECTURE: "conjecture",
            EntityType.DEFINITION: "definition",
            EntityType.HYPOTHESIS: "hypothesis",
            EntityType.OBSERVATION: "observation",
            EntityType.CLAIM: "claim",
        }

        for e in accepted:
            env = type_to_env.get(e.type, "theorem")
            strategy = e.derivation_strategy.value if e.derivation_strategy else "unknown"
            label = e.name.replace("_", " ") if e.name else "Derived Result"
            agent = getattr(e, "produced_by_agent", None) or "unknown"

            lines.append(f"% Strategy: {strategy}, Confidence: {e.confidence:.0%}, Agent: {agent}")
            lines.append(f"\\begin{{{env}}}[{latex_escape(label)}]")
            lines.append(clean_latex(e.statement))
            lines.append(f"\\end{{{env}}}")
            lines.append("")

            if e.proof_sketch:
                lines.append(r"\begin{proof}")
                lines.append(clean_latex(e.proof_sketch))
                lines.append(r"\end{proof}")
                lines.append("")

        lines.append(r"\end{document}")
        return "\n".join(lines)

    # ── PDF 编译 ──────────────────────────────────────

    @staticmethod
    def _compile_latex(tex_path: Path) -> Path | None:
        """尝试将 ``.tex`` 编译为 PDF。

        依次尝试 ``tectonic`` → ``xelatex`` → ``pdflatex``，
        取第一个可用的编译器执行。编译失败时仅记录警告，不抛出异常。

        Args:
            tex_path: ``.tex`` 文件的路径。

        Returns:
            编译成功时返回 PDF 路径，否则返回 ``None``。
        """
        tex_path = tex_path.resolve()
        pdf_path = tex_path.with_suffix(".pdf")

        # 按优先级尝试各编译器
        compilers: list[tuple[str, list[str]]] = [
            ("tectonic", ["tectonic", str(tex_path)]),
            ("xelatex", [
                "xelatex", "-interaction=nonstopmode",
                "-output-directory", str(tex_path.parent), str(tex_path),
            ]),
            ("pdflatex", [
                "pdflatex", "-interaction=nonstopmode",
                "-output-directory", str(tex_path.parent), str(tex_path),
            ]),
        ]

        for name, cmd in compilers:
            if shutil.which(cmd[0]) is None:
                continue
            logger.info("使用 %s 编译 PDF ...", name)
            try:
                result = subprocess.run(
                    cmd,
                    cwd=str(tex_path.parent),
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                if pdf_path.exists():
                    logger.info("PDF 编译成功: %s", pdf_path.name)
                    return pdf_path
                # 编译返回但无 PDF — 记录 stderr 并继续尝试下一个
                logger.warning(
                    "%s 编译完成但未生成 PDF (exit=%d):\n%s",
                    name, result.returncode,
                    (result.stderr or result.stdout)[-500:],
                )
            except subprocess.TimeoutExpired:
                logger.warning("%s 编译超时 (>120s)，跳过", name)
            except OSError as e:
                logger.warning("%s 执行失败: %s", name, e)

        logger.warning(
            "未找到可用的 LaTeX 编译器 (tectonic / xelatex / pdflatex)，跳过 PDF 生成。\n"
            "安装建议: brew install tectonic"
        )
        return None

    # ── 推导日志 ───────────────────────────────────────

    @staticmethod
    def _write_derivation_log(graph: KnowledgeGraph, path: Path) -> None:
        derived = graph.get_derived_entities()
        log_entries = []
        for e in derived:
            entry = {
                "id": e.id,
                "name": e.name,
                "type": e.type.value,
                "strategy": e.derivation_strategy.value if e.derivation_strategy else None,
                "derived_from": e.derived_from,
                "confidence": e.confidence,
                "importance": e.importance,
                "novelty": e.novelty,
                "depth": e.derivation_depth,
                "statement": e.statement,
                "proof": e.proof_sketch,
                "agent": e.produced_by_agent,
                "domain": e.domain.value if e.domain else None,
            }
            log_entries.append(entry)
        path.write_text(
            json.dumps(log_entries, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # ── 演化统计 ───────────────────────────────────────

    @staticmethod
    def _evolution_summary(evolution: EvolutionEngine) -> dict:
        exp_store = evolution.experience_store
        kb = evolution.knowledge_base

        all_exp = exp_store.records
        total = len(all_exp)
        success = sum(1 for r in all_exp if r.success)

        agent_stats: dict[str, dict] = {}
        for r in all_exp:
            if r.agent_id not in agent_stats:
                agent_stats[r.agent_id] = {"count": 0, "success": 0}
            agent_stats[r.agent_id]["count"] += 1
            if r.success:
                agent_stats[r.agent_id]["success"] += 1
        for v in agent_stats.values():
            v["success_rate"] = v["success"] / v["count"] if v["count"] else 0

        return {
            "total_experiences": total,
            "overall_success_rate": success / total if total else 0,
            "total_knowledge": len(kb.entries),
            "agent_stats": agent_stats,
        }

