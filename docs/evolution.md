# 自演化机制

> Paper Agent 的自适应学习与知识积累系统
>
> Author: Jiangsheng Yu

---

## 设计理念

Paper Agent 每分析一篇论文，都会从中提炼经验与可复用知识。当分析更多论文时，系统在以下三个维度持续进化：

1. **技能层** — 调整各智能体各策略的优先级和熟练度
2. **经验层** — 积累跨论文的推导经验
3. **知识层** — 构建可检索的领域知识库

```
┌─────────────────────────────────────────┐
│           EvolutionEngine               │
│  (演化引擎 — 三层协调与驱动)             │
│                                         │
│  ┌─────────────┐  ┌──────────────────┐  │
│  │ SkillTracker │  │ ExperienceStore  │  │
│  │ (技能追踪)   │  │ (经验存储)       │  │
│  └──────┬──────┘  └────────┬─────────┘  │
│         │                  │            │
│         │    ┌─────────────┘            │
│         ▼    ▼                          │
│  ┌──────────────┐                       │
│  │ KnowledgeBase │                      │
│  │ (知识库)      │                      │
│  └──────────────┘                       │
└─────────────────────────────────────────┘
```

---

## 三层组件详解

### 1. SkillTracker — 技能追踪器

**文件**: `src/paper_agent/evolution/skill_tracker.py`
**职责**: 跟踪每个智能体每项策略的历史表现

#### 数据结构

```json
{
  "math": {
    "COROLLARY": {
      "total": 15,
      "success": 12,
      "cumulative_confidence": 9.84,
      "priority": 0.85,
      "proficiency": 0.72
    }
  }
}
```

#### 核心方法

- **记录**: `update_skill_stats(agent_id, strategy, success, confidence)` — 记录每次推导结果
- **查询**: `get_agent_stats(agent_id)` — 返回某智能体的全部策略统计
- **优先级**: `get_priority(agent_id, strategy)` — 获取策略的当前优先级
- **熟练度**: `get_proficiency(agent_id, strategy)` — 获取策略的当前熟练度

#### 自适应规则

策略优先级根据使用结果动态调整（需满足最少使用次数 ≥ `min_experience_for_adaptation`，默认 5）：

| 条件 | 调整方向 | 说明 |
|------|----------|------|
| 成功率 ≥ 70% (`strategy_promotion_threshold`) | ↑ 提升 | 优势策略获得更高优先级 |
| 成功率 ≤ 30% (`strategy_demotion_threshold`) | ↓ 降低 | 劣势策略降低使用优先级 |
| 其他情况 | → 保持 | 等待更多数据再做调整 |

### 2. ExperienceStore — 经验存储

**文件**: `src/paper_agent/evolution/experience_store.py`
**职责**: 保存每次推导的完整经验记录

#### 经验记录结构 (`ExperienceRecord`)

| 字段 | 类型 | 说明 |
|------|------|------|
| `agent_id` | `str` | 执行推导的智能体 ID |
| `skill_name` | `str` | 使用的技能名称 |
| `strategy` | `str` | 所用推导策略（枚举值） |
| `source_entity_types` | `list[str]` | 源实体的类型列表 |
| `source_domain` | `str` | 源实体所属领域 |
| `success` | `bool` | 是否通过验证 |
| `confidence` | `float` | 验证置信度分数 |
| `entity_statement_summary` | `str` | 推导结果摘要 |
| `failure_reason` | `str` | 失败原因（如有） |
| `paper_id` | `str` | 论文标识符 |
| `lessons_learned` | `str` | 学到的经验教训 |
| `timestamp` | `str` | ISO 格式时间戳 |

#### 查询方法

- **按智能体**: `get_by_agent(agent_id)` — 获取某智能体的所有经验
- **最近 N 条**: `get_recent(n)` — 获取最新 N 条经验
- **成功率**: `success_rate(agent_id, strategy)` — 按智能体和/或策略筛选
- **平均置信度**: `average_confidence(agent_id, strategy)` — 按维度筛选
- **策略统计**: `strategy_stats(agent_id)` — 获取某智能体各策略的详细统计
- **经验教训**: `get_lessons(agent_id, limit)` — 提取最近的教训总结

#### 容量管理

当记录超过 `max_experience_entries`（默认 10000）时，调用 `trim()` 方法裁剪旧记录，仅保留最近的条目。

#### 去重机制

同一论文中，相同智能体、相同策略且实体摘要 Jaccard 相似度 > 0.80 的记录会被自动跳过，
避免重复经验污染统计数据。

### 3. KnowledgeBase — 知识库

**文件**: `src/paper_agent/evolution/knowledge_base.py`
**职责**: 积累跨论文可复用的高质量知识

#### 知识条目结构 (`KnowledgeEntry`)

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | `str` | 唯一标识符 |
| `domain` | `str` | 所属学科领域 |
| `category` | `str` | 知识类型分类 |
| `content` | `str` | 知识文本（如定理、公式、技巧） |
| `source_papers` | `list[str]` | 来源论文列表 |
| `related_entities` | `list[str]` | 相关实体 ID 列表 |
| `confidence` | `float` | 知识可信度 |
| `usage_count` | `int` | 使用次数 |
| `usefulness_score` | `float` | 有用性评分 |

#### 去重策略

使用词袋模型 (Bag-of-Words) 的 Jaccard 相似度去重：

```
similarity(A, B) = |words_A ∩ words_B| / |words_A ∪ words_B|
```

当相似度 > `knowledge_similarity_threshold`（默认 0.85）时，判定为重复：
- 新条目置信度更高 → 通过 `add_or_update()` 更新旧条目
- 否则 → 丢弃新条目

#### 检索机制

- **标签检索**: `search_by_tags(tags, domain)` — 将 tags 与知识内容进行匹配
- **领域检索**: `get_top_knowledge(domain, limit)` — 获取某领域评分最高的知识

---

## 演化引擎工作流

`EvolutionEngine` (`evolution_engine.py`) 在每次论文分析结束后被调用：

```
1. 记录推导经验
   └→ record_experience(agent_id, skill_name, strategy, ...)
   └→ ExperienceStore 存储 + SkillTracker 更新统计

2. 提炼知识
   └→ extract_knowledge(paper_id)
   └→ 对确认的推导调用 LLM 提炼可复用知识
   └→ KnowledgeBase.add_or_update() (带自动去重)

3. 持久化
   └→ save()
   └→ 保存到 data/ 目录下的 JSON 文件
```

**注意**：`EvolutionEngine` 没有 `evolve()` 方法，演化通过 `record_experience()` + `extract_knowledge()` + `save()` 组合实现。

---

## 知识注入

在推导阶段（阶段 3），智能体通过 `get_relevant_knowledge()` 从知识库检索相关知识注入 prompt：

```python
# BaseAgent.get_relevant_knowledge() 的实际流程:
tags = []
for entity in entities:
    tags.extend(entity.tags)
    tags.extend(entity.key_objects)
relevant = self.evolution.retrieve_relevant_knowledge(
    domain=domain_str, tags=tags, limit=5
)
# relevant 被注入到 _build_prompt() 的 context 中
```

这使得系统在分析多篇论文后逐渐"学到"领域知识，从而在后续分析中产生更高质量的推导。

---

## 持久化文件

所有演化数据存储在 `data/` 目录（默认路径可通过配置更改）：

| 文件 | 内容 | 格式 |
|------|------|------|
| `experience.json` | 推导经验记录 | JSON 数组 |
| `skill_stats.json` | 策略使用统计 | 嵌套 JSON 对象 |
| `knowledge_base.json` | 可复用知识条目 | JSON 数组 |

所有文件均为人类可读格式 (`indent=2`)，可手动编辑或导入。

---

## 配置参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `experience_db_path` | `"data/experience.json"` | 经验库持久化路径 |
| `knowledge_db_path` | `"data/knowledge_base.json"` | 知识库持久化路径 |
| `skill_stats_path` | `"data/skill_stats.json"` | 技能统计持久化路径 |
| `min_experience_for_adaptation` | `5` | 触发策略调整的最少使用次数 |
| `strategy_demotion_threshold` | `0.3` | 策略降级成功率阈值 |
| `strategy_promotion_threshold` | `0.7` | 策略升级成功率阈值 |
| `knowledge_similarity_threshold` | `0.85` | 知识去重相似度阈值 |
| `max_experience_entries` | `10000` | 最大经验条目数 |

命令行覆盖示例：

```bash
python -m paper_agent paper.pdf --data-dir ./my_data
```
