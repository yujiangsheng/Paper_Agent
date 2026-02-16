"""
自我演化子包
============

实现智能体的自我演化机制 — 随论文阅读量增长自动积累知识并优化推导策略。

三层演化架构::

    经验记录层 (ExperienceStore)
      · 记录每次推导的成败、置信度、失败原因
      · JSON 持久化，跨运行累积
          ↓
    策略自适应层 (SkillTracker)
      · 成功率 > 70% → 提升策略优先级
      · 成功率 < 30% → 降低策略优先级
          ↓
    知识提炼层 (KnowledgeBase)
      · LLM 从经验中提炼可复用知识
      · 注入后续推导的 prompt，形成反馈循环

演化引擎 (EvolutionEngine) 整合上述三层，提供统一接口。
"""

from .evolution_engine import EvolutionEngine

__all__ = ["EvolutionEngine"]
