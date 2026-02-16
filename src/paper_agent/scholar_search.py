"""
学术搜索与 PDF 下载
====================

通过 Google Scholar 搜索与新想法相关的论文，并尝试下载 PDF。

功能流程::

    想法关键词 ──→ Google Scholar 搜索
                         ↓
                  筛选 & 排序（相关度 / 引用数）
                         ↓
                  尝试下载 PDF（多来源回退）
                         ↓
                  返回 PaperInfo 列表

依赖: ``scholarly``, ``httpx``
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)

__all__ = ["ScholarSearch", "PaperInfo"]


# ═══════════════════════════════════════════════════════
#  数据模型
# ═══════════════════════════════════════════════════════

@dataclass
class PaperInfo:
    """从 Google Scholar 检索到的论文信息。

    Attributes:
        title: 论文标题。
        authors: 作者列表。
        year: 发表年份。
        abstract: 摘要（Scholar 通常只提供片段）。
        citation_count: 引用数。
        url: 论文页面 URL。
        pdf_url: PDF 直链（可能为空）。
        pdf_path: 本地 PDF 文件路径（下载后填充）。
        bibtex: BibTeX 引用字符串。
        scholar_id: Google Scholar 内部 ID。
    """
    title: str = ""
    authors: list[str] = field(default_factory=list)
    year: int = 0
    abstract: str = ""
    citation_count: int = 0
    url: str = ""
    pdf_url: str = ""
    pdf_path: Path | None = None
    bibtex: str = ""
    scholar_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "authors": self.authors,
            "year": self.year,
            "abstract": self.abstract,
            "citation_count": self.citation_count,
            "url": self.url,
            "pdf_url": self.pdf_url,
            "pdf_path": str(self.pdf_path) if self.pdf_path else None,
            "bibtex": self.bibtex,
        }

    @property
    def cite_key(self) -> str:
        """生成引用键，如 ``vaswani2017attention``。"""
        first = self.authors[0].split()[-1].lower() if self.authors else "unknown"
        first = re.sub(r"[^a-z]", "", first)
        word = re.sub(r"[^a-z\s]", "", self.title.lower()).split()
        title_word = word[0] if word else "paper"
        return f"{first}{self.year}{title_word}"


# ═══════════════════════════════════════════════════════
#  搜索器
# ═══════════════════════════════════════════════════════

class ScholarSearch:
    """Google Scholar 搜索与 PDF 下载。

    Args:
        download_dir: PDF 下载保存目录。
        max_results: 每次搜索最多返回的论文数。
        min_citations: 最低引用数过滤（0 = 不过滤）。
        delay: 请求间隔秒数（避免被 Scholar 限流）。
    """

    def __init__(
        self,
        download_dir: str | Path = "papers",
        max_results: int = 5,
        min_citations: int = 0,
        delay: float = 2.0,
    ):
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.max_results = max_results
        self.min_citations = min_citations
        self.delay = delay

    # ── 主入口 ──────────────────────────────────────

    def search(self, query: str) -> list[PaperInfo]:
        """在 Google Scholar 上搜索论文。

        Args:
            query: 搜索关键词（可以是英文或中文）。

        Returns:
            按引用数降序排列的 PaperInfo 列表。
        """
        logger.info("Google Scholar 搜索: %s", query)

        try:
            from scholarly import scholarly
        except ImportError:
            logger.error("未安装 scholarly 库，请运行: pip install scholarly")
            return []

        papers: list[PaperInfo] = []
        try:
            results = scholarly.search_pubs(query)
            count = 0
            for result in results:
                if count >= self.max_results:
                    break

                info = self._parse_result(result)
                if info is None:
                    continue

                # 引用数过滤
                if self.min_citations > 0 and info.citation_count < self.min_citations:
                    logger.debug("跳过低引用论文: %s (%d 引用)", info.title, info.citation_count)
                    continue

                papers.append(info)
                count += 1
                logger.info(
                    "  [%d] %s (%d, 引用: %d)",
                    count, info.title[:60], info.year, info.citation_count,
                )

                if self.delay > 0:
                    time.sleep(self.delay)

        except Exception as e:
            logger.error("Google Scholar 搜索失败: %s", e)

        # 按引用数降序
        papers.sort(key=lambda p: p.citation_count, reverse=True)
        logger.info("共找到 %d 篇相关论文", len(papers))
        return papers

    def search_and_download(self, query: str) -> list[PaperInfo]:
        """搜索论文并尝试下载 PDF。

        Args:
            query: 搜索关键词。

        Returns:
            PaperInfo 列表（成功下载的 pdf_path 不为 None）。
        """
        papers = self.search(query)
        downloaded = 0
        for paper in papers:
            if self._download_pdf(paper):
                downloaded += 1
            if self.delay > 0:
                time.sleep(self.delay)

        logger.info("成功下载 %d / %d 篇 PDF", downloaded, len(papers))
        return papers

    # ── 结果解析 ────────────────────────────────────

    @staticmethod
    def _parse_result(result: Any) -> PaperInfo | None:
        """将 scholarly 返回的结果解析为 PaperInfo。"""
        try:
            bib = result.get("bib", {})
            title = bib.get("title", "")
            if not title:
                return None

            authors = bib.get("author", [])
            if isinstance(authors, str):
                authors = [a.strip() for a in authors.split(" and ")]

            year = 0
            raw_year = bib.get("pub_year", bib.get("year", "0"))
            try:
                year = int(raw_year)
            except (ValueError, TypeError):
                pass

            abstract = bib.get("abstract", "")
            citation_count = int(result.get("num_citations", 0))
            url = result.get("pub_url", result.get("eprint_url", ""))
            pdf_url = result.get("eprint_url", "")

            return PaperInfo(
                title=title,
                authors=authors,
                year=year,
                abstract=abstract,
                citation_count=citation_count,
                url=url,
                pdf_url=pdf_url,
                scholar_id=result.get("author_pub_id", ""),
            )
        except Exception as e:
            logger.warning("解析 Scholar 结果失败: %s", e)
            return None

    # ── PDF 下载 ────────────────────────────────────

    def _download_pdf(self, paper: PaperInfo) -> bool:
        """尝试下载论文 PDF。

        按优先级尝试:
          1. ``eprint_url`` (Scholar 直链)
          2. arXiv PDF（根据 URL 推断）
          3. Semantic Scholar API

        Args:
            paper: 论文信息。

        Returns:
            下载成功返回 True。
        """
        if not paper.pdf_url and not paper.url:
            logger.debug("无可用 URL: %s", paper.title)
            return False

        # 构造安全文件名
        safe_name = re.sub(r'[^\w\s-]', '', paper.title[:80]).strip()
        safe_name = re.sub(r'[\s]+', '_', safe_name)
        pdf_path = self.download_dir / f"{safe_name}.pdf"

        # 如果已存在
        if pdf_path.exists() and pdf_path.stat().st_size > 1000:
            logger.info("  PDF 已存在: %s", pdf_path.name)
            paper.pdf_path = pdf_path
            return True

        # 候选 URL 列表
        urls_to_try: list[str] = []
        if paper.pdf_url:
            urls_to_try.append(paper.pdf_url)

        # 尝试从 URL 推断 arXiv PDF
        arxiv_pdf = self._try_arxiv_url(paper.url)
        if arxiv_pdf:
            urls_to_try.append(arxiv_pdf)

        for url in urls_to_try:
            if self._download_url(url, pdf_path):
                paper.pdf_path = pdf_path
                logger.info("  ✓ PDF 已下载: %s", pdf_path.name)
                return True

        logger.warning("  ✗ 无法下载 PDF: %s", paper.title[:60])
        return False

    @staticmethod
    def _try_arxiv_url(url: str) -> str:
        """从 URL 推断 arXiv PDF 链接。"""
        if not url:
            return ""
        # https://arxiv.org/abs/1706.03762 → https://arxiv.org/pdf/1706.03762.pdf
        m = re.search(r"arxiv\.org/abs/(\d+\.\d+)", url)
        if m:
            return f"https://arxiv.org/pdf/{m.group(1)}.pdf"
        return ""

    @staticmethod
    def _download_url(url: str, save_path: Path) -> bool:
        """下载 URL 到本地文件。"""
        try:
            with httpx.Client(
                timeout=60,
                follow_redirects=True,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    )
                },
            ) as client:
                resp = client.get(url)
                resp.raise_for_status()

                content_type = resp.headers.get("content-type", "")
                if "pdf" not in content_type and not resp.content[:5] == b"%PDF-":
                    return False

                save_path.write_bytes(resp.content)
                return save_path.stat().st_size > 5000  # 至少 5KB
        except Exception as e:
            logger.debug("下载失败 %s: %s", url, e)
            return False

    # ── BibTeX 获取 ────────────────────────────────

    @staticmethod
    def fetch_bibtex(paper: PaperInfo) -> str:
        """尝试从 scholarly 获取 BibTeX 引用。"""
        try:
            from scholarly import scholarly
            # scholarly.bibtex() 需要完整填充的 result
            # 这里用简单模板生成
            authors_str = " and ".join(paper.authors) if paper.authors else "Unknown"
            bib_type = "article"
            bibtex = (
                f"@{bib_type}{{{paper.cite_key},\n"
                f"  title={{{paper.title}}},\n"
                f"  author={{{authors_str}}},\n"
                f"  year={{{paper.year}}},\n"
                f"}}"
            )
            paper.bibtex = bibtex
            return bibtex
        except Exception:
            return ""
