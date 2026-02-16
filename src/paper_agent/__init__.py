"""
Paper Agent — 多智能体科技论文分析与推导系统
=============================================

本系统面向科技论文（数学、物理、计算机科学等领域），提供自动化的:
  - **论文解析**: 从 PDF 提取结构化科学实体（定理、假说、算法等）
  - **知识图谱**: 构建实体间的依赖与推导关系图（基于 NetworkX）
  - **多智能体推导**: 6 个专业化智能体协同工作，共 26 种推导技能
  - **多层验证**: 自洽性检查、反例搜索、论证有效性评估
  - **自我演化**: 随论文阅读量增长，智能体自动积累知识并优化策略

架构概览::

    PDF → PaperParser → KnowledgeGraph
                            ↓
                      AgentRegistry (路由 & 协调)
                      ┌──┬──┬──┬──┬──┐
                      数学 物理 CS 文献 方法 续写
                      └──┴──┴──┴──┴──┘
                            ↓
                    VerificationModule (多层验证)
                            ↓
                    EvolutionEngine (经验→知识→策略优化)
                            ↓
                    OutputManager (Markdown / LaTeX / JSON)

Author: Jiangsheng Yu
License: MIT
LLM 后端: Ollama (默认 Qwen3-30B)
"""

__version__ = "1.0.0"
__author__ = "Jiangsheng Yu"

# 公共 API 再导出
from .config import AppConfig, OllamaConfig, ReasoningConfig, VerificationConfig, EvolutionConfig, AgentConfig
from .llm_client import LLMClient
from .paper_parser import PaperParser
from .knowledge_graph import KnowledgeGraph
from .verification import VerificationModule
from .output_manager import OutputManager
from .models import (
    PaperDomain,
    EntityType,
    RelationType,
    DerivationStrategy,
    ScientificEntity,
    DerivationCandidate,
    VerificationResult,
    AgentSkill,
    ExperienceRecord,
    KnowledgeEntry,
)
from .scholar_search import ScholarSearch, PaperInfo
from .idea_to_paper import IdeaToPaper

__all__ = [
    "__version__",
    "__author__",
    # 配置
    "AppConfig",
    "OllamaConfig",
    "ReasoningConfig",
    "VerificationConfig",
    "EvolutionConfig",
    "AgentConfig",
    # 核心组件
    "LLMClient",
    "PaperParser",
    "KnowledgeGraph",
    "VerificationModule",
    "OutputManager",
    # 数据模型
    "PaperDomain",
    "EntityType",
    "RelationType",
    "DerivationStrategy",
    "ScientificEntity",
    "DerivationCandidate",
    "VerificationResult",
    "AgentSkill",
    "ExperienceRecord",
    "KnowledgeEntry",
    # 想法到论文
    "ScholarSearch",
    "PaperInfo",
    "IdeaToPaper",
]
