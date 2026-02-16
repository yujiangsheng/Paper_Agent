"""
智能体子包
==========

本包包含所有专业化智能体及其注册/协调机制。

模块结构:
  - ``base_agent``:         抽象基类 — 定义所有智能体的公共接口和辅助方法
  - ``agent_registry``:     注册表与协调器 — 管理注册、领域路由和协同工作
  - ``math_derivation``:    数学推导智能体 — 6 种策略
  - ``physics_reasoning``:  物理推理智能体 — 4 种策略
  - ``cs_analysis``:        计算机科学智能体 — 4 种策略
  - ``literature_review``:  文献综述智能体 — 4 种策略（跨领域）
  - ``methodology_critic``: 研究方法论智能体 — 4 种策略（跨领域）
  - ``writing_synthesis``:  论文续写智能体 — 4 种策略（跨领域）
"""

from .base_agent import BaseAgent, AgentCapability
from .agent_registry import AgentRegistry

__all__ = ["BaseAgent", "AgentCapability", "AgentRegistry"]
