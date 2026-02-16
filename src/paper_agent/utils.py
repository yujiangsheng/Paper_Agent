"""
共用工具函数
============

提供多个模块共用的辅助函数，避免重复实现。

Functions:
    ensure_list: 将任意类型的值规范化为 ``list[str]``。
    latex_escape: 转义 LaTeX 特殊字符。
    clean_latex: 清理 LLM 生成的 LaTeX 文本。
    text_similarity: 基于 Jaccard 的文本相似度（支持中英文）。
    latex_preamble: 生成共用的 LaTeX 导言区。
"""

from __future__ import annotations

import logging
from typing import Any

__all__ = [
    "ensure_list",
    "latex_escape",
    "clean_latex",
    "text_similarity",
    "setup_logging",
    "latex_preamble",
]


def ensure_list(val: Any) -> list[str]:
    """将任意类型的值规范化为 ``list[str]``。

    Args:
        val: 输入值，可以是 ``None``、字符串、列表或其他类型。

    Returns:
        规范化后的字符串列表。

    Examples:
        >>> ensure_list(None)
        []
        >>> ensure_list("hello")
        ['hello']
        >>> ensure_list([1, 2, 3])
        ['1', '2', '3']
    """
    if val is None:
        return []
    if isinstance(val, list):
        return [str(v) for v in val]
    if isinstance(val, str):
        return [val]
    return [str(val)]


def latex_escape(text: str) -> str:
    """转义 LaTeX 特殊字符，保留数学模式的 ``$`` 和命令前缀 ``\\``。

    Args:
        text: 需要转义的原始文本。

    Returns:
        转义后的 LaTeX 安全文本。
    """
    for ch in ("&", "%", "#", "_", "{", "}", "^", "~"):
        text = text.replace(ch, f"\\{ch}")
    return text


def clean_latex(text: str) -> str:
    """清理 LLM 生成的 LaTeX 文本。

    移除 Markdown 代码块标记（````）等非 LaTeX 格式，
    确保输出可以直接嵌入 ``.tex`` 文件。

    Args:
        text: LLM 返回的原始 LaTeX 文本。

    Returns:
        清理后的 LaTeX 文本。
    """
    if text.startswith("```"):
        lines = text.split("\n")
        lines = [ln for ln in lines if not ln.strip().startswith("```")]
        text = "\n".join(lines)
    return text.strip()


# ═══════════════════════════════════════════════════════
#  文本相似度（中英文混合支持）
# ═══════════════════════════════════════════════════════

def _tokenize_for_similarity(text: str) -> set[str]:
    """对文本分词，用于 Jaccard 相似度计算。

    **同时**使用两种分词策略以支持中英文混合文本:
      - 英文/数字: 按空格分词，保留长度 > 1 的词
      - 中文 (CJK): 提取字符二元组 (bigram)，捕获词级语义

    Args:
        text: 输入文本。

    Returns:
        分词后的 token 集合。

    Examples:
        >>> sorted(_tokenize_for_similarity("hello world"))
        ['hello', 'world']
        >>> '分析' in _tokenize_for_similarity("复杂度分析")
        True
    """
    tokens: set[str] = set()
    lower = text.lower()
    # 英文/数字空格分词
    tokens.update(w for w in lower.split() if len(w) > 1)
    # CJK 字符二元组（滑动窗口）
    cjk = [c for c in lower if "\u4e00" <= c <= "\u9fff"]
    for i in range(len(cjk) - 1):
        tokens.add(cjk[i] + cjk[i + 1])
    return tokens


def text_similarity(a: str, b: str) -> float:
    """基于 Jaccard 的文本相似度（支持中英文混合文本）。

    使用 :func:`_tokenize_for_similarity` 对两段文本分词后，
    计算 Jaccard 系数: ``|A ∩ B| / |A ∪ B|``。

    Args:
        a: 文本 A。
        b: 文本 B。

    Returns:
        相似度分数，范围 [0.0, 1.0]。
    """
    tokens_a = _tokenize_for_similarity(a)
    tokens_b = _tokenize_for_similarity(b)
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def setup_logging(level: str = "INFO") -> None:
    """统一的日志配置。

    Args:
        level: 日志级别名（DEBUG / INFO / WARNING / ERROR）。
    """
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


# ── LaTeX 共用导言区 ──────────────────────────────────

# newtheorem 定义（Theorem 族）
_THEOREM_ENVS: list[tuple[str, str]] = [
    ("theorem", "Theorem"),
    ("corollary", "Corollary"),
    ("lemma", "Lemma"),
    ("proposition", "Proposition"),
    ("conjecture", "Conjecture"),
    ("definition", "Definition"),
    ("hypothesis", "Hypothesis"),
    ("observation", "Observation"),
    ("claim", "Claim"),
]


def latex_preamble(
    *,
    doc_options: str = "11pt",
    extra_packages: list[str] | None = None,
    section_numbered: bool = False,
) -> list[str]:
    """返回共用的 LaTeX 导言区行列表（不含 \\title / \\begin{document}）。

    Args:
        doc_options: ``\\documentclass`` 的可选参数，如 ``"11pt,a4paper"``。
        extra_packages: 额外的 ``\\usepackage`` 行（原样追加）。
        section_numbered: 若为 ``True``，theorem 编号带章节前缀 ``[section]``。
    """
    lines: list[str] = [
        rf"\documentclass[{doc_options}]{{article}}",
        r"\usepackage{fontspec}",
        r"\usepackage{xeCJK}",
        r"\setCJKmainfont{PingFang SC}",
        r"\usepackage{amsmath,amssymb,amsthm}",
        r"\usepackage[margin=1in]{geometry}",
    ]
    if extra_packages:
        lines.extend(extra_packages)
    lines.append("")

    # Theorem 族定义
    sect = "[section]" if section_numbered else ""
    lines.append(rf"\newtheorem{{theorem}}{{Theorem}}{sect}")
    for env, label in _THEOREM_ENVS[1:]:
        lines.append(rf"\newtheorem{{{env}}}[theorem]{{{label}}}")
    lines.append("")
    return lines
