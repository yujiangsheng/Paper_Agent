"""
知识库
======

跨论文积累的可复用知识存储，是自我演化系统的核心资产。

每次分析论文后，演化引擎通过 LLM 从经验中提炼出四类知识:
  - **pattern** (模式): 反复出现的推理/结构模式
  - **insight** (洞察): 对某领域的元级别理解
  - **method** (方法): 被多次成功使用的推导方法
  - **connection** (联系): 不同领域/概念间的意外联系

去重策略:
  使用 Jaccard 相似度（词袋模型）检测内容重叠，
  相似度 > 80% 的新知识会增强已有条目的置信度而非创建新条目。

检索机制:
  - 基于标签关键词模糊匹配（任一标签出现在知识内容中即命中）
  - 按有用性评分 (``usefulness_score``) 排序返回
  - 被使用时自动更新有用性评分

持久化: JSON 文件（默认 ``data/knowledge_base.json``）
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from ..models import KnowledgeEntry
from ..utils import text_similarity

logger = logging.getLogger(__name__)

__all__ = ["KnowledgeBase"]


class KnowledgeBase:
    """持久化知识库。

    Args:
        db_path: JSON 文件路径，不存在时自动创建。
        similarity_threshold: 去重相似度阈值（默认 0.8）。
    """

    def __init__(self, db_path: str = "data/knowledge_base.json", similarity_threshold: float = 0.8):
        self.db_path = Path(db_path)
        self.similarity_threshold = similarity_threshold
        self._entries: dict[str, KnowledgeEntry] = {}
        self._id_counter = 0
        self._load()

    @property
    def entries(self) -> dict[str, KnowledgeEntry]:
        return self._entries

    def _load(self) -> None:
        if self.db_path.exists():
            try:
                data = json.loads(self.db_path.read_text(encoding="utf-8"))
                for d in data:
                    entry = KnowledgeEntry.from_dict(d)
                    self._entries[entry.id] = entry
                self._id_counter = len(self._entries)
                logger.info("加载 %d 条知识", len(self._entries))
            except (json.JSONDecodeError, KeyError) as e:
                logger.warning("知识库文件损坏: %s", e)

    def save(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        data = [e.to_dict() for e in self._entries.values()]
        self.db_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # ── 增删查 ──────────────────────────────────────

    def add_entry(self, entry: KnowledgeEntry) -> str:
        if not entry.id:
            self._id_counter += 1
            entry.id = f"k_{self._id_counter}"
        self._entries[entry.id] = entry
        return entry.id

    def total_count(self) -> int:
        return len(self._entries)

    # ── 检索 ────────────────────────────────────────

    def search_by_tags(
        self, tags: list[str], domain: str | None = None
    ) -> list[KnowledgeEntry]:
        """
        基于标签关键词模糊匹配搜索知识。
        简单实现: 任一 tag 出现在知识内容中即匹配。
        """
        results: list[KnowledgeEntry] = []
        for entry in self._entries.values():
            if domain and entry.domain != domain:
                continue
            content_lower = entry.content.lower()
            for tag in tags:
                if tag.lower() in content_lower:
                    results.append(entry)
                    break
        # 按 usefulness 排序
        results.sort(key=lambda e: -e.usefulness_score)
        return results

    def get_top_knowledge(
        self, domain: str | None = None, limit: int = 10
    ) -> list[KnowledgeEntry]:
        """获取最有用的知识条目。"""
        entries = list(self._entries.values())
        if domain:
            entries = [e for e in entries if e.domain == domain]
        entries.sort(key=lambda e: -e.usefulness_score)
        return entries[:limit]

    def mark_used(self, entry_id: str, useful: bool = True) -> None:
        """标记知识被使用，更新有用性评分。"""
        entry = self._entries.get(entry_id)
        if entry:
            entry.usage_count += 1
            if useful:
                entry.usefulness_score += 0.1
            else:
                entry.usefulness_score = max(0, entry.usefulness_score - 0.05)

    def add_or_update(
        self,
        domain: str,
        category: str,
        content: str,
        paper_id: str = "",
        confidence: float = 0.5,
    ) -> str:
        """
        添加新知识或更新已有知识。
        如果已有非常相似的知识，则增强其置信度而非创建新条目。
        """
        # 简单的去重: 检查内容是否高度重叠（支持中英文混合）
        for entry in self._entries.values():
            if (
                entry.domain == domain
                and entry.category == category
                and text_similarity(entry.content, content)
                > self.similarity_threshold
            ):
                # 增强已有知识
                entry.confidence = min(1.0, entry.confidence + 0.05)
                if paper_id and paper_id not in entry.source_papers:
                    entry.source_papers.append(paper_id)
                logger.info("增强已有知识 %s (置信度 → %.2f)", entry.id, entry.confidence)
                return entry.id

        # 创建新知识
        entry = KnowledgeEntry(
            id="",
            domain=domain,
            category=category,
            content=content,
            source_papers=[paper_id] if paper_id else [],
            confidence=confidence,
        )
        entry_id = self.add_entry(entry)
        logger.info("添加新知识 %s [%s/%s]", entry_id, domain, category)
        return entry_id

    def summary(self) -> dict[str, Any]:
        domain_counts: dict[str, int] = {}
        category_counts: dict[str, int] = {}
        for e in self._entries.values():
            domain_counts[e.domain] = domain_counts.get(e.domain, 0) + 1
            category_counts[e.category] = category_counts.get(e.category, 0) + 1
        return {
            "total_entries": len(self._entries),
            "by_domain": domain_counts,
            "by_category": category_counts,
        }
