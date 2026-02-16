#!/usr/bin/env python3
"""
基础用法示例 — 命令行方式分析论文

展示 Paper Agent 最常见的使用方式：通过命令行调用。

Author: Jiangsheng Yu
"""

# =============================================================================
# 1. 最简用法
# =============================================================================
#
# 确保 Ollama 已启动并安装了模型后，直接运行:
#
#   python -m paper_agent /path/to/paper.pdf
#
# 系统将自动:
#   1) 解析 PDF
#   2) 检测论文领域
#   3) 根据领域选择智能体
#   4) 执行多轮推导
#   5) 验证推导结果
#   6) 生成分析报告到 output/ 目录

# =============================================================================
# 2. 指定模型与温度
# =============================================================================
#
#   python -m paper_agent paper.pdf --model qwen3:30b --temperature 0.3
#
# 较低温度 (如 0.3) 使推导更确定性，适合数学/物理领域
# 较高温度 (如 0.8) 适合文献综述或头脑风暴

# =============================================================================
# 3. 手动指定领域
# =============================================================================
#
# 如果自动检测不准确，可以手动指定:
#
#   python -m paper_agent paper.pdf --domain mathematics
#   python -m paper_agent paper.pdf --domain physics
#   python -m paper_agent paper.pdf --domain computer_science
#
# 可选领域: mathematics, physics, computer_science, engineering,
#           biology, chemistry, interdisciplinary

# =============================================================================
# 4. 选择性启用智能体
# =============================================================================
#
# 只启用数学推导:
#   python -m paper_agent paper.pdf --agents math
#
# 数学 + 方法论批评:
#   python -m paper_agent paper.pdf --agents math methodology
#
# 全部智能体:
#   python -m paper_agent paper.pdf --agents math physics cs literature methodology writing
#
# 可选智能体: math, physics, cs, literature, methodology, writing

# =============================================================================
# 5. 控制推导深度与候选数
# =============================================================================
#
# 快速粗略分析 (1 轮推导, 最多 3 个候选):
#   python -m paper_agent paper.pdf --depth 1 --max-candidates 3
#
# 深度分析 (5 轮推导, 最多 20 个候选):
#   python -m paper_agent paper.pdf --depth 5 --max-candidates 20

# =============================================================================
# 6. 输出控制
# =============================================================================
#
# 指定输出目录:
#   python -m paper_agent paper.pdf --output ./results
#
# 调试模式 (详细日志):
#   python -m paper_agent paper.pdf --log-level DEBUG

# =============================================================================
# 7. 跳过验证或演化
# =============================================================================
#
# 跳过验证 (加速但降低可靠性):
#   python -m paper_agent paper.pdf --no-verify
#
# 禁用演化 (不保存经验/知识):
#   python -m paper_agent paper.pdf --no-evolution
#
# 两者都跳过:
#   python -m paper_agent paper.pdf --no-verify --no-evolution

# =============================================================================
# 8. 完整示例
# =============================================================================
#
#   python -m paper_agent \
#       ./papers/attention_is_all_you_need.pdf \
#       --model qwen3:30b \
#       --temperature 0.3 \
#       --domain computer_science \
#       --agents cs math methodology writing \
#       --depth 3 \
#       --max-candidates 10 \
#       --output ./results/transformer \
#       --log-level INFO

if __name__ == "__main__":
    import subprocess
    import sys

    # 示例：调用 Paper Agent 分析一篇论文
    # 请将下面的路径替换为实际的 PDF 文件路径
    pdf_path = "example_paper.pdf"

    cmd = [
        sys.executable, "-m", "paper_agent",
        pdf_path,
        "--model", "qwen3:30b",
        "--depth", "2",
        "--output", "./output",
    ]

    print(f"执行命令: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=False)
    sys.exit(result.returncode)
