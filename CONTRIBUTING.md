# 贡献指南

感谢你对 Paper Agent 的关注！本文档说明如何参与项目贡献。

---

## 开发环境搭建

```bash
# 1. 克隆仓库
git clone https://github.com/yujiangsheng/Paper_Agent.git
cd Paper_Agent

# 2. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # macOS / Linux
# .venv\Scripts\activate   # Windows

# 3. 安装开发依赖
pip install -e ".[dev]"

# 4. 确保 Ollama 已安装并运行
ollama serve &
ollama pull qwen3:30b
```

---

## 项目结构

```
Paper_Agent/
├── src/paper_agent/          # 核心源码
│   ├── agents/               # 6 个专业智能体
│   ├── evolution/            # 自演化系统
│   ├── prompts/              # LLM Prompt 模板
│   ├── config.py             # 配置数据类
│   ├── models.py             # 数据模型
│   ├── main.py               # 主入口
│   └── ...
├── docs/                     # 详细文档
├── examples/                 # 使用示例
├── pyproject.toml            # 项目元数据与依赖
```

---

## 编码规范

### Python 风格

- **Python 版本**: ≥ 3.10（使用新式类型标注 `X | None`）
- **格式化**: 遵循 PEP 8，行宽 88 字符（兼容 Black）
- **导入排序**: 标准库 → 第三方 → 本地，各组间空行分隔
- **类型标注**: 所有公开函数/方法必须有类型标注
- **文档字符串**: 使用中文文档字符串，格式为 Google 风格

### 文档字符串示例

```python
def calculate_score(trials: list[float], weights: list[float]) -> float:
    """计算加权平均分数。

    根据给定的试验结果和权重，计算最终加权平均分数。
    权重会自动归一化。

    Args:
        trials: 各次试验的原始分数，取值范围 [0, 1]。
        weights: 对应的权重列表，长度须与 trials 一致。

    Returns:
        加权平均分数，范围 [0.0, 1.0]。

    Raises:
        ValueError: 当 trials 和 weights 长度不一致时。
    """
    ...
```

### 命名规范

| 类型 | 格式 | 示例 |
|------|------|------|
| 模块 | `snake_case` | `math_derivation.py` |
| 类 | `PascalCase` | `MathAgent` |
| 函数/方法 | `snake_case` | `derive_candidates()` |
| 常量 | `UPPER_SNAKE` | `MAX_RETRIES` |
| 私有 | `_leading_underscore` | `_parse_response()` |

---

## 提交代码

### Git 提交规范

使用中文或英文均可，推荐格式：

```
<类型>: <简要描述>

<可选的详细说明>
```

类型包括：

| 类型 | 说明 |
|------|------|
| `feat` | 新功能 |
| `fix` | 修复 Bug |
| `docs` | 文档改进 |
| `refactor` | 重构（不改变功能） |
| `test` | 测试相关 |
| `chore` | 构建/工具/依赖变更 |

示例：

```
feat: 添加化学领域智能体
fix: 修复 PDF 解析时的编码问题
docs: 补充配置参数说明
```

### Pull Request 流程

1. 从 `main` 分支创建功能分支：`git checkout -b feat/chemistry-agent`
2. 开发并提交代码
3. 确保所有现有功能不受影响
4. 提交 Pull Request，描述清楚改动内容和原因
5. 等待代码审查

---

## 添加新智能体

Paper Agent 设计为可扩展。添加新智能体只需 3 步：

### 步骤 1: 创建 Prompt 模板

在 `src/paper_agent/prompts/` 下创建 `chemistry_prompts.py`：

```python
"""化学领域推导 Prompt 模板。"""

CHEMISTRY_DERIVATION = """你是一位化学领域专家...
给定以下化学实体:
{entities}
请执行 {strategy} 推导...
"""
```

### 步骤 2: 实现智能体类

在 `src/paper_agent/agents/` 下创建 `chemistry_reasoning.py`：

```python
from ..models import (
    AgentCapability, AgentSkill, DerivationCandidate,
    DerivationStrategy, EntityType, PaperDomain, ScientificEntity,
)
from ..knowledge_graph import KnowledgeGraph
from .base_agent import BaseAgent
from typing import Any

class ChemistryAgent(BaseAgent):
    def capability(self) -> AgentCapability:
        return AgentCapability(
            agent_id="chemistry",
            name="化学推理智能体",
            supported_domains=[PaperDomain.CHEMISTRY],
            skills=[
                AgentSkill(
                    name="反应分析",
                    description="分析化学反应机理和热力学",
                    strategies=[DerivationStrategy.PATTERN_RECOGNITION],
                    applicable_entity_types=[EntityType.EQUATION, EntityType.MODEL],
                ),
                # ...更多技能
            ],
        )

    def derive(
        self,
        graph: KnowledgeGraph,
        source_entities: list[ScientificEntity],
        depth: int = 1,
    ) -> list[DerivationCandidate]:
        # 按策略遍历 → 调用 LLM → 解析结果
        ...

    def _build_prompt(
        self,
        strategy: DerivationStrategy,
        entities: list[ScientificEntity],
        context: dict[str, Any] | None = None,
    ) -> str:
        # 构建推导 prompt
        ...
```

### 步骤 3: 注册到 AgentRegistry

在 `src/paper_agent/agents/agent_registry.py` 中添加导入和注册逻辑。

---

## 报告 Bug

请在 Issue 中提供以下信息：

1. **环境**: Python 版本、操作系统、Ollama 版本
2. **复现步骤**: 使用的命令和参数
3. **期望行为**: 你期望看到什么
4. **实际行为**: 实际发生了什么
5. **日志**: 使用 `--log-level DEBUG` 运行后的日志片段

---

## 许可证

本项目采用 MIT 许可证。提交代码即表示你同意以 MIT 许可证发布你的贡献。
