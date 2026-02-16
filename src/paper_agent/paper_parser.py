"""
论文解析器
==========

负责将 PDF 科技论文转换为结构化的 ``ScientificEntity`` 列表。

处理流程::

    PDF 文件
      ↓  PyMuPDF (fitz) 提取文本
    原始文本
      ↓  LLM 领域检测（数学/物理/CS 等）
    检测到的领域 (PaperDomain)
      ↓  按章节/长度分段
    文本段落列表
      ↓  LLM 逐段提取实体（JSON 模式）
    ScientificEntity 列表
      ↓  去重（ID 冲突处理）
    最终实体列表

分段策略:
  - 优先按论文章节标题切分（Section / Theorem / Abstract 等）
  - 超过 24,000 字符的段落会进一步拆分

依赖: ``PyMuPDF (fitz)``
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from .config import AppConfig
from .llm_client import LLMClient
from .models import ENTITY_TYPE_MAP, EntityType, PaperDomain, ScientificEntity
from .prompts.shared_prompts import DOMAIN_DETECTION, PAPER_EXTRACTION
from .utils import ensure_list

logger = logging.getLogger(__name__)

__all__ = ["PaperParser"]

# 单段最大字符数（约占 Qwen3-30B 上下文窗口的安全区间）
_CHUNK_MAX_CHARS = 24_000


class PaperParser:
    """解析 PDF 科技论文 → 结构化 ``ScientificEntity`` 列表。

    Args:
        llm: LLM 客户端实例，用于领域检测和实体提取。
        config: 应用配置（可选，使用默认值）。
    """

    def __init__(self, llm: LLMClient, config: AppConfig | None = None):
        self.llm = llm
        self.cfg = config or AppConfig()

    def parse(self, pdf_path: str | Path) -> tuple[list[ScientificEntity], PaperDomain]:
        """解析入口。返回 (实体列表, 检测到的论文领域)。"""
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF 文件不存在: {pdf_path}")

        logger.info("开始解析论文: %s", pdf_path.name)

        raw_text = self._extract_text(pdf_path)
        logger.info("提取文本长度: %d 字符", len(raw_text))

        # 领域检测
        domain = self._detect_domain(raw_text[:3000])
        logger.info("检测到论文领域: %s", domain.value)

        chunks = self._split_text(raw_text)
        logger.info("文本分为 %d 个段落", len(chunks))

        all_entities: list[ScientificEntity] = []
        for i, chunk in enumerate(chunks):
            logger.info("正在处理第 %d/%d 段 …", i + 1, len(chunks))
            entities = self._extract_entities(chunk, id_offset=len(all_entities))
            # 设置领域
            for e in entities:
                if e.domain == PaperDomain.UNKNOWN:
                    e.domain = domain
                e.paper_id = pdf_path.stem
            all_entities.extend(entities)
            logger.info("  本段提取到 %d 个实体", len(entities))

        all_entities = self._deduplicate(all_entities)
        logger.info("总共提取 %d 个实体", len(all_entities))
        return all_entities, domain

    def _detect_domain(self, text_head: str) -> PaperDomain:
        """使用 LLM 检测论文领域。"""
        prompt = DOMAIN_DETECTION.format(paper_head=text_head)
        try:
            result = self.llm.generate_json(prompt, temperature=0.1)
            domain_str = result.get("domain", "unknown")
            try:
                return PaperDomain(domain_str)
            except ValueError:
                return PaperDomain.UNKNOWN
        except (ValueError, RuntimeError) as e:
            logger.warning("领域检测失败: %s，默认为 UNKNOWN", e)
            return PaperDomain.UNKNOWN

    @staticmethod
    def _extract_text(pdf_path: Path) -> str:
        try:
            import fitz
        except ImportError:
            raise ImportError("需要安装 PyMuPDF: pip install PyMuPDF")

        pages: list[str] = []
        with fitz.open(str(pdf_path)) as doc:
            for page in doc:
                text = page.get_text("text")
                pages.append(text)
        return "\n\n".join(pages)

    @staticmethod
    def _split_text(text: str) -> list[str]:
        if len(text) <= _CHUNK_MAX_CHARS:
            return [text]

        section_pattern = re.compile(
            r"\n(?=\d+\.?\s+[A-Z])|"
            r"\n(?=§\s*\d)|"
            r"\n(?=Chapter\s+\d)|"
            r"\n(?=Section\s+\d)|"
            r"\n(?=Theorem\s+\d)|"
            r"\n(?=Definition\s+\d)|"
            r"\n(?=Abstract)|"
            r"\n(?=Introduction)|"
            r"\n(?=Related\s+Work)|"
            r"\n(?=Methodology)|"
            r"\n(?=Experiments?)|"
            r"\n(?=Results?)|"
            r"\n(?=Discussion)|"
            r"\n(?=Conclusion)",
            re.IGNORECASE,
        )
        parts = section_pattern.split(text)

        chunks: list[str] = []
        current = ""
        for part in parts:
            if len(current) + len(part) > _CHUNK_MAX_CHARS and current:
                chunks.append(current.strip())
                current = part
            else:
                current += part
        if current.strip():
            chunks.append(current.strip())

        final: list[str] = []
        for c in chunks:
            while len(c) > _CHUNK_MAX_CHARS:
                final.append(c[:_CHUNK_MAX_CHARS])
                c = c[_CHUNK_MAX_CHARS:]
            if c:
                final.append(c)
        return final if final else [text]

    def _extract_entities(
        self, text: str, id_offset: int = 0
    ) -> list[ScientificEntity]:
        prompt = PAPER_EXTRACTION.format(paper_text=text)
        try:
            raw = self.llm.generate_json(prompt, temperature=0.1)
        except (ValueError, RuntimeError) as e:
            logger.error("LLM 提取失败: %s", e)
            return []

        if isinstance(raw, dict):
            raw = raw.get("entities", raw.get("results", [raw]))
        if not isinstance(raw, list):
            raw = [raw]

        entities: list[ScientificEntity] = []
        for idx, item in enumerate(raw):
            try:
                entity = self._dict_to_entity(item, idx + id_offset)
                entities.append(entity)
            except Exception as exc:
                logger.warning("解析实体失败: %s — %s", exc, str(item)[:200])
        return entities

    @staticmethod
    def _dict_to_entity(d: dict[str, Any], fallback_idx: int) -> ScientificEntity:
        raw_type = d.get("type", "result").lower().strip()
        etype = ENTITY_TYPE_MAP.get(raw_type, EntityType.RESULT)
        eid = d.get("id", f"{etype.value}_{fallback_idx}")

        raw_domain = d.get("domain", "unknown").lower().strip()
        try:
            domain = PaperDomain(raw_domain)
        except ValueError:
            domain = PaperDomain.UNKNOWN

        return ScientificEntity(
            id=eid,
            type=etype,
            name=d.get("name", f"Unnamed {etype.value}"),
            statement=d.get("statement", ""),
            domain=domain,
            conditions=ensure_list(d.get("conditions")),
            conclusions=ensure_list(d.get("conclusions")),
            proof_sketch=d.get("proof_sketch"),
            proof_techniques=ensure_list(d.get("proof_techniques")),
            dependencies=ensure_list(d.get("dependencies")),
            key_objects=ensure_list(
                d.get("key_objects", d.get("mathematical_objects"))
            ),
            tags=ensure_list(d.get("tags")),
            methodology=d.get("methodology"),
            limitations=ensure_list(d.get("limitations")),
            source="paper",
            confidence=1.0,
            section=d.get("section", ""),
        )

    @staticmethod
    def _deduplicate(entities: list[ScientificEntity]) -> list[ScientificEntity]:
        seen: dict[str, ScientificEntity] = {}
        result: list[ScientificEntity] = []
        for e in entities:
            if e.id in seen:
                suffix = 2
                while f"{e.id}_{suffix}" in seen:
                    suffix += 1
                e.id = f"{e.id}_{suffix}"
            seen[e.id] = e
            result.append(e)
        return result

