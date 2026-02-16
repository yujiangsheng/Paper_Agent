"""
知识图谱
========

基于 NetworkX 有向图（``DiGraph``）管理科技论文中的实体及其关系。

功能:
  - 添加/查询实体（按领域、类型、来源、智能体等维度筛选）
  - 自动建立依赖和推导关系边
  - 检测主导领域
  - 查找叶节点定理、未使用的定理对（供组合策略使用）
  - 序列化为 JSON 文件（含实体、边、统计摘要）

节点 = 实体 ID，边 = 关系（``depends_on`` / ``derived_from``）。

依赖: ``networkx``
"""

from __future__ import annotations

import json
import logging
from itertools import combinations
from pathlib import Path

import networkx as nx

from .models import EntityType, PaperDomain, RelationType, ScientificEntity

logger = logging.getLogger(__name__)

__all__ = ["KnowledgeGraph"]


class KnowledgeGraph:
    """基于 NetworkX 的科技论文知识图谱。

    内部维护两个数据结构:
      - ``_entities``: ``{entity_id: ScientificEntity}`` 字典，存储实体详情
      - ``_graph``: NetworkX ``DiGraph``，存储实体间的拓扑关系
    """

    def __init__(self):
        self._graph = nx.DiGraph()
        self._entities: dict[str, ScientificEntity] = {}

    # ── 增删查 ──────────────────────────────────────

    def add_entity(self, entity: ScientificEntity) -> None:
        self._entities[entity.id] = entity
        self._graph.add_node(
            entity.id,
            type=entity.type.value,
            source=entity.source,
            domain=entity.domain.value,
        )
        for dep_id in entity.dependencies:
            if dep_id in self._entities:
                self._graph.add_edge(
                    entity.id, dep_id,
                    relation=RelationType.DEPENDS_ON.value,
                )
        for src_id in entity.derived_from:
            if src_id in self._entities:
                self._graph.add_edge(
                    entity.id, src_id,
                    relation=RelationType.DERIVED_FROM.value,
                )

    def add_entities(self, entities: list[ScientificEntity]) -> None:
        for e in entities:
            self.add_entity(e)

    def get_entity(self, entity_id: str) -> ScientificEntity | None:
        return self._entities.get(entity_id)

    def all_entities(self) -> list[ScientificEntity]:
        return list(self._entities.values())

    @property
    def node_count(self) -> int:
        """图谱节点（实体）数量。"""
        return len(self._entities)

    @property
    def edge_count(self) -> int:
        """图谱边（关系）数量。"""
        return self._graph.number_of_edges()

    # ── 图查询 ──────────────────────────────────────

    def get_paper_entities(self) -> list[ScientificEntity]:
        return [e for e in self._entities.values() if e.source == "paper"]

    def get_derived_entities(self) -> list[ScientificEntity]:
        return [e for e in self._entities.values() if e.source == "derived"]

    def get_entities_by_domain(self, domain: PaperDomain) -> list[ScientificEntity]:
        return [e for e in self._entities.values() if e.domain == domain]

    def get_entities_by_type(self, entity_type: EntityType) -> list[ScientificEntity]:
        return [e for e in self._entities.values() if e.type == entity_type]

    def get_entities_by_agent(self, agent_id: str) -> list[ScientificEntity]:
        return [e for e in self._entities.values() if e.produced_by_agent == agent_id]

    def get_theorems_and_lemmas(self) -> list[ScientificEntity]:
        target_types = {
            EntityType.THEOREM, EntityType.LEMMA,
            EntityType.PROPOSITION, EntityType.COROLLARY,
            EntityType.LAW, EntityType.PRINCIPLE,
        }
        return [e for e in self._entities.values() if e.type in target_types]

    def get_definitions(self) -> list[ScientificEntity]:
        return [
            e for e in self._entities.values()
            if e.type in (EntityType.DEFINITION, EntityType.CONCEPT)
        ]

    def get_methods_and_algorithms(self) -> list[ScientificEntity]:
        return [
            e for e in self._entities.values()
            if e.type in (EntityType.METHOD, EntityType.ALGORITHM)
        ]

    def get_results_and_findings(self) -> list[ScientificEntity]:
        return [
            e for e in self._entities.values()
            if e.type in (
                EntityType.RESULT, EntityType.FINDING,
                EntityType.OBSERVATION, EntityType.CLAIM,
            )
        ]

    def get_leaf_theorems(self) -> list[ScientificEntity]:
        thms = self.get_theorems_and_lemmas()
        thm_ids = {t.id for t in thms}
        depended = set()
        for t in thms:
            for d in t.dependencies:
                if d in thm_ids:
                    depended.add(d)
        return [t for t in thms if t.id not in depended]

    def get_unused_pairs(self) -> list[tuple[ScientificEntity, ScientificEntity]]:
        thms = self.get_theorems_and_lemmas()
        used_pairs: set[frozenset[str]] = set()
        for e in self._entities.values():
            deps = set(e.dependencies) | set(e.derived_from)
            for a, b in combinations(deps, 2):
                used_pairs.add(frozenset({a, b}))
        pairs: list[tuple[ScientificEntity, ScientificEntity]] = []
        for a, b in combinations(thms, 2):
            if frozenset({a.id, b.id}) not in used_pairs:
                pairs.append((a, b))
        return pairs

    def get_proof_techniques(self) -> list[str]:
        techniques: set[str] = set()
        for e in self._entities.values():
            techniques.update(e.proof_techniques)
        return sorted(techniques)

    def get_dependents(self, entity_id: str) -> list[ScientificEntity]:
        result: list[ScientificEntity] = []
        for e in self._entities.values():
            if entity_id in e.dependencies or entity_id in e.derived_from:
                result.append(e)
        return result

    def entities_at_depth(self, depth: int) -> list[ScientificEntity]:
        return [e for e in self._entities.values() if e.derivation_depth == depth]

    def detect_dominant_domain(self) -> PaperDomain:
        """检测知识图谱中占主导地位的领域。"""
        domain_counts: dict[PaperDomain, int] = {}
        for e in self.get_paper_entities():
            domain_counts[e.domain] = domain_counts.get(e.domain, 0) + 1
        if not domain_counts:
            return PaperDomain.UNKNOWN
        return max(domain_counts, key=lambda k: domain_counts[k])

    # ── 统计 ────────────────────────────────────────

    def summary(self) -> dict:
        paper = self.get_paper_entities()
        derived = self.get_derived_entities()
        domain_counts: dict[str, int] = {}
        agent_counts: dict[str, int] = {}
        for e in self._entities.values():
            domain_counts[e.domain.value] = domain_counts.get(e.domain.value, 0) + 1
            if e.produced_by_agent:
                agent_counts[e.produced_by_agent] = agent_counts.get(e.produced_by_agent, 0) + 1

        return {
            "total_entities": self.node_count,
            "paper_entities": len(paper),
            "derived_entities": len(derived),
            "domains": domain_counts,
            "by_agent": agent_counts,
            "definitions": sum(1 for e in self._entities.values() if e.type == EntityType.DEFINITION),
            "theorems": sum(1 for e in self._entities.values() if e.type == EntityType.THEOREM),
            "lemmas": sum(1 for e in self._entities.values() if e.type == EntityType.LEMMA),
            "corollaries": sum(1 for e in self._entities.values() if e.type == EntityType.COROLLARY),
            "conjectures": sum(1 for e in self._entities.values() if e.type == EntityType.CONJECTURE),
            "algorithms": sum(1 for e in self._entities.values() if e.type == EntityType.ALGORITHM),
            "methods": sum(1 for e in self._entities.values() if e.type == EntityType.METHOD),
            "results": sum(1 for e in self._entities.values() if e.type == EntityType.RESULT),
            "proof_techniques": self.get_proof_techniques(),
            "max_derivation_depth": max(
                (e.derivation_depth for e in self._entities.values()), default=0
            ),
        }

    # ── 序列化 ──────────────────────────────────────

    def to_json(self, path: str | Path) -> None:
        data = {
            "entities": [e.to_dict() for e in self._entities.values()],
            "edges": [
                {
                    "source": u,
                    "target": v,
                    "relation": d.get("relation", "unknown"),
                }
                for u, v, d in self._graph.edges(data=True)
            ],
            "summary": self.summary(),
        }
        Path(path).write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        logger.info("知识图谱已保存至 %s", path)

    def __repr__(self) -> str:
        s = self.summary()
        return (
            f"KnowledgeGraph("
            f"entities={s['total_entities']}, "
            f"paper={s['paper_entities']}, "
            f"derived={s['derived_entities']}, "
            f"domains={s['domains']})"
        )
