"""
想法到论文 — 端到端工作流
===========================

从一个描述新想法的 ``.txt`` 文件出发, 自动完成:

1. **解析想法**: LLM 分析 → 关键词 + 搜索查询
2. **搜索论文**: Google Scholar → 相关论文列表
3. **下载 PDF**: 自动下载可获取的论文
4. **解析论文**: 复用已有 PaperParser → 提取科学实体
5. **合并图谱**: 多论文实体 → 统一知识图谱
6. **综合推导**: 基于已有实体 + 新想法 → 新结果
7. **生成论文**: LaTeX 论文 → 编译 PDF

用法::

    python -m paper_agent.idea_to_paper idea.txt --model qwen3:30b
    python -m paper_agent.idea_to_paper idea.txt --max-papers 5 --output output

其中 ``idea.txt`` 是描述新研究想法的纯文本文件。
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import AppConfig, OllamaConfig, ReasoningConfig
from .knowledge_graph import KnowledgeGraph
from .llm_client import LLMClient
from .models import (
    DerivationStrategy,
    ENTITY_TYPE_MAP,
    EntityType,
    PaperDomain,
    ScientificEntity,
)
from .output_manager import OutputManager
from .paper_parser import PaperParser
from .prompts.synthesis_prompts import (
    IDEA_ANALYSIS,
    MULTI_PAPER_SYNTHESIS,
    GENERATE_ABSTRACT,
    GENERATE_INTRODUCTION,
    GENERATE_RELATED_WORK,
    GENERATE_METHOD,
    GENERATE_CONCLUSION,
)
from .scholar_search import PaperInfo, ScholarSearch
from .utils import clean_latex, latex_escape, latex_preamble, setup_logging

logger = logging.getLogger(__name__)

__all__ = ["IdeaToPaper"]


class IdeaToPaper:
    """从想法到论文的端到端流水线。

    Args:
        llm: LLM 客户端。
        config: 应用配置。
        max_papers: 最多搜索/下载的论文数。
        min_citations: 最低引用数过滤。
    """

    def __init__(
        self,
        llm: LLMClient,
        config: AppConfig,
        max_papers: int = 5,
        min_citations: int = 0,
    ):
        self.llm = llm
        self.config = config
        self.max_papers = max_papers
        self.min_citations = min_citations

    # ════════════════════════════════════════════════════
    #  主入口
    # ════════════════════════════════════════════════════

    def run(
        self,
        idea_path: Path,
        output_dir: Path | None = None,
        skip_search: bool = False,
        extra_pdfs: list[Path] | None = None,
    ) -> dict[str, Path]:
        """执行完整的 想法→论文 流水线。

        Args:
            idea_path: 想法文本文件路径。
            output_dir: 输出目录。
            skip_search: 跳过 Scholar 搜索（仅使用 extra_pdfs）。
            extra_pdfs: 额外的本地 PDF 文件列表。

        Returns:
            输出文件路径字典。
        """
        start = time.time()
        out_dir = Path(output_dir or self.config.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        # ── 阶段 1: 解析想法 ──
        logger.info("")
        logger.info("=" * 60)
        logger.info("  想法→论文 工作流")
        logger.info("=" * 60)
        logger.info("")
        logger.info("▶ 阶段 1/7: 解析想法")
        logger.info("-" * 40)

        idea_text = idea_path.read_text(encoding="utf-8").strip()
        if not idea_text:
            logger.error("想法文件为空: %s", idea_path)
            return {}

        idea_info = self._analyze_idea(idea_text)
        if not idea_info:
            logger.error("想法分析失败")
            return {}

        title = idea_info.get("title", "New Research")
        domain = idea_info.get("domain", "unknown")
        keywords = idea_info.get("keywords", [])
        queries = idea_info.get("search_queries", [])
        core_claim = idea_info.get("core_claim", idea_text[:200])

        logger.info("  标题: %s", title)
        logger.info("  领域: %s", domain)
        logger.info("  关键词: %s", ", ".join(keywords))
        logger.info("  搜索查询: %d 条", len(queries))
        logger.info("  核心主张: %s", core_claim[:80])

        # ── 阶段 2: 搜索相关论文 ──
        logger.info("")
        logger.info("▶ 阶段 2/7: 搜索相关论文")
        logger.info("-" * 40)

        all_papers: list[PaperInfo] = []
        download_dir = out_dir / "downloaded_papers"

        if not skip_search and queries:
            searcher = ScholarSearch(
                download_dir=download_dir,
                max_results=max(2, self.max_papers // len(queries)),
                min_citations=self.min_citations,
            )
            seen_titles: set[str] = set()
            for q in queries:
                papers = searcher.search_and_download(q)
                for p in papers:
                    norm = p.title.lower().strip()
                    if norm not in seen_titles:
                        seen_titles.add(norm)
                        all_papers.append(p)
                # 如果已有足够论文，停止搜索
                if len(all_papers) >= self.max_papers:
                    break

            # 按引用数排序，取前 max_papers
            all_papers.sort(key=lambda p: p.citation_count, reverse=True)
            all_papers = all_papers[:self.max_papers]
        else:
            logger.info("  跳过 Scholar 搜索")

        # 合入额外 PDF
        if extra_pdfs:
            for pdf_p in extra_pdfs:
                if pdf_p.exists():
                    info = PaperInfo(
                        title=pdf_p.stem.replace("_", " "),
                        pdf_path=pdf_p,
                    )
                    all_papers.append(info)
                    logger.info("  额外 PDF: %s", pdf_p.name)

        downloaded = [p for p in all_papers if p.pdf_path and p.pdf_path.exists()]
        logger.info("  总计: %d 篇, 可用 PDF: %d 篇", len(all_papers), len(downloaded))

        if not downloaded:
            logger.warning("未获取到任何可用 PDF，将仅基于想法本身生成论文")

        # ── 阶段 3: 解析论文 ──
        logger.info("")
        logger.info("▶ 阶段 3/7: 解析论文 & 提取实体")
        logger.info("-" * 40)

        parser = PaperParser(self.llm, self.config)
        graph = KnowledgeGraph()
        paper_entities_map: dict[str, list[ScientificEntity]] = {}

        for i, paper in enumerate(downloaded):
            assert paper.pdf_path is not None
            logger.info("  解析 [%d/%d]: %s", i + 1, len(downloaded), paper.title[:50])
            try:
                entities, detected_domain = parser.parse(paper.pdf_path)
                # 标记 paper_id 以区分来源
                paper_id = paper.pdf_path.stem
                for e in entities:
                    e.paper_id = paper_id
                graph.add_entities(entities)
                paper_entities_map[paper.title] = entities
                logger.info("    提取 %d 个实体", len(entities))

                # 获取 BibTeX
                ScholarSearch.fetch_bibtex(paper)
            except Exception as e:
                logger.error("    解析失败: %s", e)

        logger.info("  知识图谱: %d 实体, %d 关系",
                     graph.node_count, graph.edge_count)

        # ── 阶段 4: 综合推导 ──
        logger.info("")
        logger.info("▶ 阶段 4/7: 基于已有结果综合推导")
        logger.info("-" * 40)

        new_results = self._synthesize_results(
            idea_text=idea_text,
            idea_info=idea_info,
            graph=graph,
            papers=downloaded,
            paper_entities_map=paper_entities_map,
        )
        logger.info("  综合推导出 %d 个新结果", len(new_results))

        # 将新结果加入图谱
        for entity in new_results:
            graph.add_entity(entity)

        # ── 阶段 5: 多智能体深度推导 ──
        logger.info("")
        logger.info("▶ 阶段 5/7: 多智能体深度推导")
        logger.info("-" * 40)

        from .agents.agent_registry import AgentRegistry
        from .verification import VerificationModule

        try:
            paper_domain = PaperDomain(domain)
        except ValueError:
            paper_domain = PaperDomain.UNKNOWN

        registry = AgentRegistry(self.llm, self.config)
        all_source = graph.get_paper_entities() + new_results
        agent_candidates = registry.run_all_agents(
            graph=graph,
            source_entities=all_source,
            depth=1,
            domain=paper_domain,
        )
        logger.info("  智能体产生 %d 个候选推导", len(agent_candidates))

        # 简化验证（降低阈值，加速）
        verifier = VerificationModule(self.llm, self.config)
        accepted_entities: list[ScientificEntity] = []
        for cand in agent_candidates:
            if self.config.reasoning.max_candidates_per_round \
               and len(accepted_entities) >= self.config.reasoning.max_candidates_per_round:
                break
            result = verifier.verify(cand)
            cand.entity.confidence = result.confidence
            if result.confidence >= 0.40:
                graph.add_entity(cand.entity)
                accepted_entities.append(cand.entity)

        logger.info("  验证通过 %d 个推导", len(accepted_entities))

        # 合并所有新结果
        all_new_results = new_results + accepted_entities

        # ── 阶段 6: 生成论文 ──
        logger.info("")
        logger.info("▶ 阶段 6/7: 生成论文")
        logger.info("-" * 40)

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        paper_dir = out_dir / f"new_paper_{ts}"
        paper_dir.mkdir(parents=True, exist_ok=True)

        tex_content = self._generate_full_paper(
            title=title,
            core_claim=core_claim,
            domain=domain,
            idea_text=idea_text,
            new_results=all_new_results,
            papers=all_papers,
            downloaded=downloaded,
        )

        tex_path = paper_dir / "paper.tex"
        tex_path.write_text(tex_content, encoding="utf-8")
        logger.info("  LaTeX: %s", tex_path)

        # 编译 PDF
        pdf_path = OutputManager._compile_latex(tex_path)

        # ── 阶段 7: 保存其它输出 ──
        logger.info("")
        logger.info("▶ 阶段 7/7: 保存输出")
        logger.info("-" * 40)

        paths: dict[str, Path] = {"latex": tex_path}
        if pdf_path:
            paths["pdf"] = pdf_path

        # 保存知识图谱
        kg_path = paper_dir / "knowledge_graph.json"
        graph.to_json(kg_path)
        paths["knowledge_graph"] = kg_path

        # 保存论文信息
        refs_path = paper_dir / "references.json"
        refs_data = [p.to_dict() for p in all_papers]
        refs_path.write_text(
            json.dumps(refs_data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        paths["references"] = refs_path

        # 保存想法分析
        idea_out = paper_dir / "idea_analysis.json"
        idea_out.write_text(
            json.dumps(idea_info, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        paths["idea_analysis"] = idea_out

        elapsed = time.time() - start
        logger.info("")
        logger.info("=" * 60)
        logger.info("  论文生成完成!")
        logger.info("  耗时: %.1f 秒", elapsed)
        logger.info("  参考论文: %d 篇", len(downloaded))
        logger.info("  新推导: %d 个", len(all_new_results))
        logger.info("=" * 60)
        logger.info("")
        logger.info("输出文件:")
        for fmt, p in paths.items():
            logger.info("  [%s] %s", fmt, p)

        return paths

    # ════════════════════════════════════════════════════
    #  阶段实现
    # ════════════════════════════════════════════════════

    def _analyze_idea(self, idea_text: str) -> dict[str, Any]:
        """使用 LLM 分析想法文本"""
        prompt = IDEA_ANALYSIS.format(idea_text=idea_text)
        try:
            return self.llm.generate_json(prompt, temperature=0.3)
        except (ValueError, RuntimeError) as e:
            logger.error("想法分析 LLM 调用失败: %s", e)
            # 回退: 用前几个词作为关键词
            words = idea_text.split()[:5]
            return {
                "title": " ".join(words),
                "domain": "unknown",
                "keywords": words,
                "search_queries": [" ".join(words)],
                "core_claim": idea_text[:200],
            }

    def _synthesize_results(
        self,
        idea_text: str,
        idea_info: dict[str, Any],
        graph: KnowledgeGraph,
        papers: list[PaperInfo],
        paper_entities_map: dict[str, list[ScientificEntity]],
    ) -> list[ScientificEntity]:
        """基于已有实体和新想法综合推导新结果。"""
        if not paper_entities_map:
            logger.warning("无已解析的论文实体，跳过综合推导")
            return []

        # 构建实体摘要
        entities_summary_parts: list[str] = []
        for paper_title, entities in paper_entities_map.items():
            parts = [f"\n### 论文: {paper_title}\n"]
            for e in entities[:10]:  # 每篇论文最多 10 个实体
                parts.append(
                    f"- **{e.name}** ({e.type.value}): {e.statement[:150]}"
                )
            entities_summary_parts.append("\n".join(parts))

        entities_summary = "\n".join(entities_summary_parts)

        idea_summary = (
            f"标题: {idea_info.get('title', '')}\n"
            f"核心主张: {idea_info.get('core_claim', '')}\n"
            f"方法: {idea_info.get('methodology', '')}\n"
            f"原始描述: {idea_text[:500]}"
        )

        prompt = MULTI_PAPER_SYNTHESIS.format(
            idea_summary=idea_summary,
            entities_summary=entities_summary[:6000],  # 控制 prompt 长度
        )

        try:
            result = self.llm.generate_json(prompt, temperature=0.4)
        except (ValueError, RuntimeError) as e:
            logger.error("综合推导 LLM 调用失败: %s", e)
            return []

        raw_results = result.get("results", [])
        entities: list[ScientificEntity] = []

        for i, r in enumerate(raw_results):
            # 映射类型
            type_str = r.get("type", "claim").lower()
            entity_type = ENTITY_TYPE_MAP.get(type_str, EntityType.CLAIM)

            entity = ScientificEntity(
                id=f"synthesis_{i+1}",
                type=entity_type,
                name=r.get("name", f"New Result {i+1}"),
                statement=r.get("statement", ""),
                domain=PaperDomain(idea_info.get("domain", "unknown"))
                       if idea_info.get("domain") in [d.value for d in PaperDomain]
                       else PaperDomain.UNKNOWN,
                conditions=r.get("conditions", []),
                conclusions=r.get("conclusions", []),
                proof_sketch=r.get("proof", ""),
                derived_from=r.get("derived_from", []),
                source="synthesis",
                confidence=0.6,
                importance=int(r.get("importance", 3)),
                novelty=int(r.get("novelty", 3)),
                derivation_depth=1,
                derivation_strategy=DerivationStrategy.SYNTHESIS,
                produced_by_agent="synthesis",
            )
            entities.append(entity)

        return entities

    def _generate_full_paper(
        self,
        title: str,
        core_claim: str,
        domain: str,
        idea_text: str,
        new_results: list[ScientificEntity],
        papers: list[PaperInfo],
        downloaded: list[PaperInfo],
    ) -> str:
        """生成完整的 LaTeX 论文。"""

        # 准备共用摘要
        results_summary = "\n".join(
            f"- {e.name} ({e.type.value}): {e.statement[:200]}"
            for e in new_results
        ) or "（尚无推导结果）"

        references_summary = "\n".join(
            f"- [{p.cite_key}] {p.title} ({p.year}), by {', '.join(p.authors[:3])}"
            for p in papers if p.title
        ) or "（无引用论文）"

        # ── 生成各节 ──
        logger.info("  生成摘要 ...")
        abstract = self._gen_section(GENERATE_ABSTRACT, {
            "title": title, "core_claim": core_claim,
            "domain": domain, "results_summary": results_summary,
            "references_summary": references_summary,
        })

        logger.info("  生成引言 ...")
        introduction = self._gen_section(GENERATE_INTRODUCTION, {
            "title": title, "core_claim": core_claim,
            "domain": domain, "results_summary": results_summary,
            "references_summary": references_summary,
        })

        logger.info("  生成相关工作 ...")
        refs_detail = "\n\n".join(
            f"**[{p.cite_key}]** {p.title} ({p.year})\n"
            f"Authors: {', '.join(p.authors[:5])}\n"
            f"Abstract: {p.abstract[:300] if p.abstract else '(not available)'}\n"
            f"Citations: {p.citation_count}"
            for p in papers if p.title
        ) or "（无引用论文）"

        related_work = self._gen_section(GENERATE_RELATED_WORK, {
            "title": title, "domain": domain,
            "references_detail": refs_detail,
            "core_claim": core_claim,
        })

        logger.info("  生成方法与结果 ...")
        results_detail = "\n\n".join(
            f"### {e.name} ({e.type.value})\n"
            f"Statement: {e.statement}\n"
            f"Conditions: {'; '.join(e.conditions) if e.conditions else 'None'}\n"
            f"Proof: {e.proof_sketch[:500] if e.proof_sketch else 'N/A'}\n"
            f"Derived from: {', '.join(e.derived_from) if e.derived_from else 'Original'}"
            for e in new_results
        ) or "（尚无推导结果）"

        method_section = self._gen_section(GENERATE_METHOD, {
            "title": title, "core_claim": core_claim,
            "results_detail": results_detail,
            "references_summary": references_summary,
        })

        logger.info("  生成结论 ...")
        conclusion = self._gen_section(GENERATE_CONCLUSION, {
            "title": title, "core_claim": core_claim,
            "results_summary": results_summary,
        })

        # ── 组装 LaTeX ──
        return self._assemble_latex(
            title=title,
            abstract=abstract,
            introduction=introduction,
            related_work=related_work,
            method=method_section,
            conclusion=conclusion,
            new_results=new_results,
            papers=papers,
        )

    def _gen_section(self, prompt_template: str, params: dict[str, str]) -> str:
        """调用 LLM 生成某一节内容。"""
        prompt = prompt_template.format(**params)
        try:
            text = self.llm.generate(prompt, temperature=0.4)
            return clean_latex(text)
        except (ValueError, RuntimeError) as e:
            logger.warning("章节生成失败: %s", e)
            return "(Content generation failed.)"

    @staticmethod
    def _assemble_latex(
        title: str,
        abstract: str,
        introduction: str,
        related_work: str,
        method: str,
        conclusion: str,
        new_results: list[ScientificEntity],
        papers: list[PaperInfo],
    ) -> str:
        """组装完整的 LaTeX 论文文档。"""
        lines: list[str] = latex_preamble(
            doc_options="11pt,a4paper",
            extra_packages=[
                r"\usepackage{hyperref}",
                r"\usepackage{natbib}",
                r"\usepackage{booktabs}",
                r"\usepackage{graphicx}",
            ],
            section_numbered=True,
        )
        lines.append(f"\\title{{{latex_escape(title)}}}")
        lines.append(r"\author{Paper Agent (Multi-Agent Synthesis System)}")
        lines.append(f"\\date{{{datetime.now().strftime('%B %d, %Y')}}}")
        lines.append("")
        lines.append(r"\begin{document}")
        lines.append(r"\maketitle")
        lines.append("")

        # ── 摘要 ──
        lines.append(r"\begin{abstract}")
        lines.append(abstract)
        lines.append(r"\end{abstract}")
        lines.append("")

        # ── 引言 ──
        lines.append(r"\section{Introduction}")
        lines.append(introduction)
        lines.append("")

        # ── 相关工作 ──
        lines.append(r"\section{Related Work}")
        lines.append(related_work)
        lines.append("")

        # ── 方法与主要结果 ──
        lines.append(r"\section{Main Results}")
        lines.append(method)
        lines.append("")

        # ── 结论 ──
        lines.append(r"\section{Conclusion}")
        lines.append(conclusion)
        lines.append("")

        # ── 参考文献 ──
        lines.append(r"\begin{thebibliography}{99}")
        lines.append("")
        for p in papers:
            if not p.title:
                continue
            authors_str = ", ".join(p.authors[:3]) if p.authors else "Unknown"
            if len(p.authors) > 3:
                authors_str += " et al."
            lines.append(f"\\bibitem{{{p.cite_key}}}")
            lines.append(
                f"{latex_escape(authors_str)}. "
                f"\\textit{{{latex_escape(p.title)}}}. "
                f"{p.year}."
            )
            lines.append("")
        lines.append(r"\end{thebibliography}")
        lines.append("")
        lines.append(r"\end{document}")

        return "\n".join(lines)


# ═══════════════════════════════════════════════════════
#  CLI 入口
# ═══════════════════════════════════════════════════════

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="idea_to_paper",
        description="从研究想法自动生成论文: 想法 → Scholar 搜索 → 解析 → 推导 → 论文",
    )
    p.add_argument(
        "idea", type=str,
        help="描述新想法的 .txt 文件路径",
    )
    p.add_argument(
        "--model", type=str, default="qwen3:30b",
        help="Ollama 模型名称 (默认: qwen3:30b)",
    )
    p.add_argument(
        "--ollama-url", type=str, default="http://localhost:11434",
        help="Ollama 服务地址",
    )
    p.add_argument(
        "--max-papers", type=int, default=5,
        help="最多搜索的论文数 (默认: 5)",
    )
    p.add_argument(
        "--min-citations", type=int, default=0,
        help="最低引用数过滤 (默认: 0)",
    )
    p.add_argument(
        "--depth", type=int, default=1,
        help="多智能体推导深度 (默认: 1)",
    )
    p.add_argument(
        "--max-candidates", type=int, default=5,
        help="每轮最大候选数 (默认: 5)",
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
        "--log-level", type=str, default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    p.add_argument(
        "--skip-search", action="store_true",
        help="跳过 Google Scholar 搜索（需配合 --pdfs 使用）",
    )
    p.add_argument(
        "--pdfs", type=str, nargs="*", default=None,
        help="额外的本地 PDF 文件路径",
    )
    p.add_argument(
        "--max-workers", type=int, default=4,
        help="最大并发线程数 (默认: 4)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    """idea_to_paper CLI 入口。"""
    args = build_parser().parse_args(argv)
    setup_logging(args.log_level)

    idea_path = Path(args.idea)
    if not idea_path.exists():
        logger.error("想法文件不存在: %s", idea_path)
        return 1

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
        output_dir=args.output,
        max_workers=args.max_workers,
    )

    llm = LLMClient(config.ollama)

    try:
        if not llm.is_available():
            logger.error(
                "无法连接到 Ollama 服务 (%s)。\n"
                "请确保 Ollama 已启动: ollama serve",
                config.ollama.base_url,
            )
            return 1

        pipeline = IdeaToPaper(
            llm=llm,
            config=config,
            max_papers=args.max_papers,
            min_citations=args.min_citations,
        )

        extra_pdfs = [Path(p) for p in args.pdfs] if args.pdfs else None

        paths = pipeline.run(
            idea_path=idea_path,
            output_dir=Path(args.output),
            skip_search=args.skip_search,
            extra_pdfs=extra_pdfs,
        )

        return 0 if paths else 1
    finally:
        llm.close()


if __name__ == "__main__":
    sys.exit(main())
