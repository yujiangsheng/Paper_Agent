"""
演化引擎 — 智能体自我演化的核心模块
====================================

整合经验存储、技能追踪、知识库，实现:
  1. **经验记录**: 每次推导的结果（成功/失败/原因/教训），持久化到 JSON
  2. **策略自适应**: 根据历史成功率动态调整各策略的优先级和熟练度
  3. **知识提炼**: 通过 LLM 从积累的经验中自动提炼可复用的跨论文知识
  4. **反馈循环**: 将提炼出的知识注入后续推导的 prompt，提升推导质量

典型调用流程::

    # 推导完成后记录经验
    engine.record_experience(agent_id="math", skill_name="推论推导", ...)

    # 推导前检索相关知识
    hints = engine.retrieve_relevant_knowledge(domain="mathematics", tags=[...])

    # 论文处理完毕后提炼知识
    new_count = engine.extract_knowledge(paper_id="paper_name")

    # 保存所有演化数据
    engine.save()
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, TYPE_CHECKING

from ..config import EvolutionConfig
from ..models import AgentSkill, ExperienceRecord
from .experience_store import ExperienceStore
from .knowledge_base import KnowledgeBase
from .skill_tracker import SkillTracker

if TYPE_CHECKING:
    from ..llm_client import LLMClient

logger = logging.getLogger(__name__)

__all__ = ["EvolutionEngine"]

# 知识提炼 prompt
KNOWLEDGE_EXTRACTION_PROMPT = """\
你是一位经验丰富的科研导师。请根据以下推导经验记录，提炼出可复用的知识。

**最近的经验记录**:
{experience_summary}

**任务**:
1. 识别反复出现的成功/失败模式
2. 提炼出通用的推理规则或注意事项
3. 发现不同结论/方法之间的意外联系

请输出 JSON 数组，每个元素:
```json
{{
  "category": "pattern | insight | method | connection",
  "content": "知识描述（具体、可操作的）",
  "domain": "该知识适用的领域",
  "confidence": 0.7
}}
```
只输出 JSON。
"""


class EvolutionEngine:
    """智能体自我演化引擎。

    Args:
        config: 演化配置（路径、阈值等）。
        llm: LLM 客户端（可选，不提供则无法提炼知识）。
    """

    def __init__(
        self,
        config: EvolutionConfig,
        llm: LLMClient | None = None,
    ):
        self.config = config
        self.llm = llm
        self.experience_store = ExperienceStore(config.experience_db_path)
        self.skill_tracker = SkillTracker(config)
        self.knowledge_base = KnowledgeBase(
            config.knowledge_db_path,
            similarity_threshold=config.knowledge_similarity_threshold,
        )

    # ═══════════════════════════════════════════════════
    #  经验记录
    # ═══════════════════════════════════════════════════

    def record_experience(
        self,
        agent_id: str,
        skill_name: str,
        strategy: str,
        source_entity_types: list[str],
        source_domain: str,
        success: bool,
        confidence: float,
        entity_summary: str = "",
        failure_reason: str = "",
        paper_id: str = "",
        lessons_learned: str = "",
    ) -> None:
        """记录一次推导经验。"""
        record = ExperienceRecord(
            timestamp=datetime.now().isoformat(),
            agent_id=agent_id,
            skill_name=skill_name,
            strategy=strategy,
            source_entity_types=source_entity_types,
            source_domain=source_domain,
            success=success,
            confidence=confidence,
            entity_statement_summary=entity_summary,
            failure_reason=failure_reason,
            paper_id=paper_id,
            lessons_learned=lessons_learned,
        )
        self.experience_store.add(record)
        self.skill_tracker.update_skill_stats(
            agent_id, strategy, success, confidence
        )

        logger.debug(
            "[演化] 记录经验: %s/%s %s (置信度=%.2f)",
            agent_id, strategy,
            "✓" if success else "✗",
            confidence,
        )

    # ═══════════════════════════════════════════════════
    #  策略自适应
    # ═══════════════════════════════════════════════════

    def get_strategy_priority(
        self, agent_id: str, strategy: str
    ) -> float:
        """获取某策略的当前优先级（已根据历史自适应）。"""
        return self.skill_tracker.get_priority(agent_id, strategy)

    def get_updated_skills(
        self, agent_id: str, base_skills: list[AgentSkill]
    ) -> list[AgentSkill]:
        """根据演化数据更新技能的熟练度。"""
        return self.skill_tracker.update_skills(agent_id, base_skills)

    # ═══════════════════════════════════════════════════
    #  知识检索与注入
    # ═══════════════════════════════════════════════════

    def retrieve_relevant_knowledge(
        self,
        domain: str,
        tags: list[str],
        limit: int = 5,
    ) -> list[str]:
        """检索与当前推导相关的历史知识。"""
        entries = self.knowledge_base.search_by_tags(tags, domain)
        if not entries:
            entries = self.knowledge_base.get_top_knowledge(domain, limit)
        results: list[str] = []
        for entry in entries[:limit]:
            results.append(entry.content)
            self.knowledge_base.mark_used(entry.id)
        return results

    # ═══════════════════════════════════════════════════
    #  知识提炼
    # ═══════════════════════════════════════════════════

    def extract_knowledge(self, paper_id: str = "") -> int:
        """
        从最近的经验中提炼可复用知识。
        通常在每篇论文处理完成后调用。
        返回新增知识条数。
        """
        if not self.llm:
            logger.warning("未配置 LLM，跳过知识提炼")
            return 0

        recent = self.experience_store.get_recent(50)
        if len(recent) < 3:
            logger.info("经验太少（%d 条），跳过知识提炼", len(recent))
            return 0

        # 构建经验摘要
        summary_lines: list[str] = []
        for r in recent[-20:]:
            status = "成功" if r.success else f"失败({r.failure_reason or '未知'})"
            summary_lines.append(
                f"  [{r.agent_id}/{r.strategy}] {status} "
                f"(置信度={r.confidence:.2f}) {r.entity_statement_summary[:100]}"
            )
        experience_summary = "\n".join(summary_lines)

        prompt = KNOWLEDGE_EXTRACTION_PROMPT.format(
            experience_summary=experience_summary
        )

        try:
            results = self.llm.generate_json(prompt, temperature=0.4)
        except (ValueError, RuntimeError) as e:
            logger.warning("知识提炼 LLM 调用失败: %s", e)
            return 0

        if isinstance(results, dict):
            results = [results]
        if not isinstance(results, list):
            return 0

        added = 0
        for item in results:
            content = item.get("content", "")
            if not content:
                continue
            self.knowledge_base.add_or_update(
                domain=item.get("domain", "unknown"),
                category=item.get("category", "insight"),
                content=content,
                paper_id=paper_id,
                confidence=float(item.get("confidence", 0.5)),
            )
            added += 1

        logger.info("[演化] 从经验中提炼了 %d 条知识", added)
        return added

    # ═══════════════════════════════════════════════════
    #  摘要与报告
    # ═══════════════════════════════════════════════════

    def get_agent_summary(self, agent_id: str) -> dict[str, Any]:
        """获取某智能体的演化状态摘要。"""
        exp_count = len(self.experience_store.get_by_agent(agent_id))
        return {
            "agent_id": agent_id,
            "total_experiences": exp_count,
            "success_rate": self.experience_store.success_rate(agent_id),
            "avg_confidence": self.experience_store.average_confidence(agent_id),
            "strategy_stats": self.experience_store.strategy_stats(agent_id),
            "skill_stats": self.skill_tracker.get_agent_stats(agent_id),
            "lessons_learned": self.experience_store.get_lessons(agent_id, 5),
        }

    # ═══════════════════════════════════════════════════
    #  持久化
    # ═══════════════════════════════════════════════════

    def save(self) -> None:
        """保存所有演化数据。"""
        self.experience_store.trim(self.config.max_experience_entries)
        self.experience_store.save()
        self.skill_tracker.save()
        self.knowledge_base.save()
        logger.info("[演化] 所有演化数据已保存")
