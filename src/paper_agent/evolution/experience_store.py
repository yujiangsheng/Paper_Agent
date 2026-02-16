"""
经验存储
========

持久化保存智能体的推导经验记录。

每次推导（无论成功或失败）都会生成一条 ``ExperienceRecord``，
序列化为 JSON 文件（默认 ``data/experience.json``）。

支持的查询维度:
  - 按智能体 (``agent_id``)
  - 按策略 (``strategy``)
  - 按领域 (``source_domain``)
  - 按时间（最近 N 条）

统计功能:
  - 成功率计算（可按 agent/strategy 筛选）
  - 平均置信度计算
  - 各策略的详细统计
  - 失败模式分析
  - 经验教训提取

数据管理:
  - ``trim()`` 方法防止经验条目无限膨胀（默认上限 10,000）
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from ..models import ExperienceRecord
from ..utils import text_similarity

logger = logging.getLogger(__name__)

# 经验去重相似度阈值（相同智能体+策略+论文下，实体摘要 Jaccard > 此值即判为重复）
_EXPERIENCE_DEDUP_THRESHOLD = 0.80

__all__ = ["ExperienceStore"]


class ExperienceStore:
    """JSON 文件持久化的经验存储。

    Args:
        db_path: JSON 文件路径，不存在时自动创建。
    """

    def __init__(self, db_path: str = "data/experience.json"):
        self.db_path = Path(db_path)
        self._records: list[ExperienceRecord] = []
        self._load()

    # ── 持久化 ──────────────────────────────────────

    def _load(self) -> None:
        if self.db_path.exists():
            try:
                data = json.loads(self.db_path.read_text(encoding="utf-8"))
                self._records = [
                    ExperienceRecord.from_dict(d) for d in data
                ]
                logger.info("加载 %d 条经验记录", len(self._records))
            except (json.JSONDecodeError, KeyError) as e:
                logger.warning("经验文件损坏，重新初始化: %s", e)
                self._records = []
        else:
            logger.info("经验文件不存在，将创建: %s", self.db_path)

    def save(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        data = [r.to_dict() for r in self._records]
        self.db_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        logger.debug("保存 %d 条经验记录", len(self._records))

    @property
    def records(self) -> list[ExperienceRecord]:
        return self._records

    # ── 增删查 ──────────────────────────────────────

    def add(self, record: ExperienceRecord) -> bool:
        """添加经验记录（自动去重）。

        若同一论文中已存在相同智能体、相同策略且实体摘要高度相似的记录，
        则跳过添加并返回 ``False``。

        Returns:
            是否成功添加（``True`` = 新增, ``False`` = 跳过重复）。
        """
        if self._is_duplicate(record):
            logger.debug(
                "跳过重复经验: %s/%s (paper=%s)",
                record.agent_id, record.strategy, record.paper_id,
            )
            return False
        self._records.append(record)
        return True

    def _is_duplicate(self, record: ExperienceRecord) -> bool:
        """检测是否存在高度相似的经验记录。

        仅在 ``paper_id`` 非空时执行去重，避免跨论文误判。
        只检查最近 200 条记录以保持 O(1) 级查询性能。
        """
        if not record.paper_id:
            return False
        summary = record.entity_statement_summary
        if not summary:
            return False
        # 反向遍历最近 200 条，快速剪枝
        for existing in reversed(self._records[-200:]):
            if (
                existing.agent_id != record.agent_id
                or existing.strategy != record.strategy
                or existing.paper_id != record.paper_id
            ):
                continue
            if text_similarity(
                existing.entity_statement_summary, summary
            ) > _EXPERIENCE_DEDUP_THRESHOLD:
                return True
        return False

    def total_count(self) -> int:
        return len(self._records)

    def get_by_agent(self, agent_id: str) -> list[ExperienceRecord]:
        return [r for r in self._records if r.agent_id == agent_id]

    def get_recent(self, n: int = 100) -> list[ExperienceRecord]:
        return self._records[-n:]

    # ── 统计 ────────────────────────────────────────

    def success_rate(
        self,
        agent_id: str | None = None,
        strategy: str | None = None,
    ) -> float:
        """计算成功率。"""
        records = self._records
        if agent_id:
            records = [r for r in records if r.agent_id == agent_id]
        if strategy:
            records = [r for r in records if r.strategy == strategy]
        if not records:
            return 0.0
        return sum(1 for r in records if r.success) / len(records)

    def average_confidence(
        self,
        agent_id: str | None = None,
        strategy: str | None = None,
    ) -> float:
        records = self._records
        if agent_id:
            records = [r for r in records if r.agent_id == agent_id]
        if strategy:
            records = [r for r in records if r.strategy == strategy]
        if not records:
            return 0.0
        return sum(r.confidence for r in records) / len(records)

    def strategy_stats(self, agent_id: str) -> dict[str, dict[str, Any]]:
        """获取某智能体各策略的统计数据。"""
        records = self.get_by_agent(agent_id)
        stats: dict[str, dict[str, Any]] = {}
        for r in records:
            if r.strategy not in stats:
                stats[r.strategy] = {
                    "total": 0, "success": 0, "avg_confidence": 0.0,
                    "confidences": [],
                }
            stats[r.strategy]["total"] += 1
            if r.success:
                stats[r.strategy]["success"] += 1
            stats[r.strategy]["confidences"].append(r.confidence)
        # 计算平均
        for s in stats.values():
            s["success_rate"] = s["success"] / s["total"] if s["total"] > 0 else 0
            s["avg_confidence"] = (
                sum(s["confidences"]) / len(s["confidences"])
                if s["confidences"] else 0
            )
            del s["confidences"]
        return stats

    def get_lessons(
        self, agent_id: str, limit: int = 10
    ) -> list[str]:
        """获取最近的经验教训。"""
        records = [
            r for r in self.get_by_agent(agent_id)
            if r.lessons_learned
        ]
        return [r.lessons_learned for r in records[-limit:]]

    def trim(self, max_entries: int = 10000) -> None:
        """修剪过多的记录，保留最近的。"""
        if len(self._records) > max_entries:
            trimmed = len(self._records) - max_entries
            self._records = self._records[-max_entries:]
            logger.info("修剪了 %d 条旧经验记录", trimmed)
