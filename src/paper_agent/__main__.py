"""
Paper Agent 命令行入口模块
==========================

支持通过 ``python -m paper_agent`` 直接调用论文分析主流程。

用法示例::

    # 分析单篇 PDF 论文
    python -m paper_agent /path/to/paper.pdf

    # 指定模型和领域
    python -m paper_agent paper.pdf --model qwen3:30b --domain mathematics

    # 查看全部选项
    python -m paper_agent --help

等效于在命令行执行 ``paper-agent`` 命令（由 pyproject.toml 注册的入口点）。

另一条工作流 "想法 → 论文" 请使用::

    python -m paper_agent.idea_to_paper idea.txt

或直接调用 ``idea-to-paper idea.txt``。
"""
from .main import main

if __name__ == "__main__":
    raise SystemExit(main())
