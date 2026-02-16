"""
技能追踪器
==========

跟踪每个智能体各策略的历史表现，并基于统计数据动态调整优先级。

自适应规则（需满足 ``min_experience_for_adaptation`` 次经验后生效）:
  - 策略成功率 ≥ 70% → 优先级 + 0.05, 熟练度 + 0.03
  - 策略成功率 ≤ 30% → 优先级 - 0.05, 熟练度 - 0.02
  - 优先级区间: [0.05, 1.0]，熟练度区间: [0.1, 1.0]

持久化: JSON 文件（默认 ``data/skill_stats.json``）

数据结构::

    {
        "math": {
            "corollary": {
                "total": 15, "success": 12,
                "cumulative_confidence": 10.5,
                "priority": 0.7, "proficiency": 0.65
            },
            ...
        },
        ...
    }
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from ..config import EvolutionConfig
from ..models import AgentSkill

logger = logging.getLogger(__name__)

__all__ = ["SkillTracker"]


class SkillTracker:
    """技能表现追踪与动态调整。

    Args:
        config: 演化配置（包含阈值、路径等参数）。
    """

    def __init__(self, config: EvolutionConfig):
        self.config = config
        self.db_path = Path(config.skill_stats_path)
        self._stats: dict[str, dict[str, Any]] = {}  # agent_id -> strategy -> stats
        self._load()

    def _load(self) -> None:
        if self.db_path.exists():
            try:
                self._stats = json.loads(
                    self.db_path.read_text(encoding="utf-8")
                )
                logger.info("加载技能统计数据")
            except (json.JSONDecodeError, KeyError):
                self._stats = {}

    def save(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path.write_text(
            json.dumps(self._stats, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def update_skill_stats(
        self,
        agent_id: str,
        strategy: str,
        success: bool,
        confidence: float,
    ) -> None:
        """更新某技能的统计信息。"""
        if agent_id not in self._stats:
            self._stats[agent_id] = {}
        if strategy not in self._stats[agent_id]:
            self._stats[agent_id][strategy] = {
                "total": 0,
                "success": 0,
                "cumulative_confidence": 0.0,
                "priority": 0.5,
                "proficiency": 0.5,
            }

        s = self._stats[agent_id][strategy]
        s["total"] += 1
        if success:
            s["success"] += 1
        s["cumulative_confidence"] += confidence

        # 动态调整优先级
        success_rate = s["success"] / s["total"]
        if s["total"] >= self.config.min_experience_for_adaptation:
            if success_rate >= self.config.strategy_promotion_threshold:
                s["priority"] = min(1.0, s["priority"] + 0.05)
                s["proficiency"] = min(1.0, s["proficiency"] + 0.03)
                logger.info(
                    "[演化] %s/%s 表现优异 (成功率 %.0f%%)，提升优先级至 %.2f",
                    agent_id, strategy, success_rate * 100, s["priority"],
                )
            elif success_rate <= self.config.strategy_demotion_threshold:
                s["priority"] = max(0.05, s["priority"] - 0.05)
                s["proficiency"] = max(0.1, s["proficiency"] - 0.02)
                logger.info(
                    "[演化] %s/%s 表现不佳 (成功率 %.0f%%)，降低优先级至 %.2f",
                    agent_id, strategy, success_rate * 100, s["priority"],
                )

    def get_priority(self, agent_id: str, strategy: str) -> float:
        """获取某策略的优先级。"""
        return (
            self._stats.get(agent_id, {})
            .get(strategy, {})
            .get("priority", 0.5)
        )

    def get_agent_stats(self, agent_id: str) -> dict[str, Any]:
        """获取某智能体的完整统计。"""
        return self._stats.get(agent_id, {})

    def update_skills(
        self, agent_id: str, skills: list[AgentSkill]
    ) -> list[AgentSkill]:
        """根据追踪数据更新技能列表的熟练度。"""
        for skill in skills:
            for strategy in skill.strategies:
                stats = (
                    self._stats.get(agent_id, {})
                    .get(strategy.value, {})
                )
                if stats:
                    skill.proficiency = stats.get("proficiency", skill.proficiency)
                    skill.total_count = stats.get("total", 0)
                    skill.success_count = stats.get("success", 0)
        return skills
