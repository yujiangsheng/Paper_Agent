"""
验证模块
========

对智能体产生的推导候选进行多层验证，确保结果的可靠性。

验证层级（由外到内）::

    ┌──────────────────────────────────────┐
    │  综合置信度计算（加权融合各层评分）     │
    │  ┌────────────────────────────────┐  │
    │  │  自洽性检查                      │  │
    │  │  · 多次独立 LLM 判定 + 多数投票   │  │
    │  ├────────────────────────────────┤  │
    │  │  反例搜索                        │  │
    │  │  · 构造特殊值/边界/退化情况       │  │
    │  ├────────────────────────────────┤  │
    │  │  论证有效性检查                   │  │
    │  │  · 逐步检查论证链的逻辑正确性     │  │
    │  └────────────────────────────────┘  │
    └──────────────────────────────────────┘

置信度权重:
  - 自洽性: 25%
  - 反例搜索: 25%
  - 论证有效性: 30%
  - 边界检查: 20%

还提供 ``try_fix()`` 方法尝试修正未通过验证的候选。
"""

from __future__ import annotations

import copy
import logging
from concurrent.futures import ThreadPoolExecutor

from .config import AppConfig
from .llm_client import LLMClient
from .models import (
    DerivationCandidate,
    ScientificEntity,
    VerificationResult,
)
from .prompts.shared_prompts import (
    FIX_DERIVATION,
    VERIFY_COUNTEREXAMPLE,
    VERIFY_PROOF_STEP,
    VERIFY_SELF_CONSISTENCY,
)

logger = logging.getLogger(__name__)

__all__ = ["VerificationModule"]


class VerificationModule:
    """多层验证机制。

    Args:
        llm: LLM 客户端实例。
        config: 应用配置（验证参数和推理阈值均来自此配置）。
    """

    def __init__(self, llm: LLMClient, config: AppConfig | None = None):
        self.llm = llm
        cfg = config or AppConfig()
        self.v_cfg = cfg.verification
        self.r_cfg = cfg.reasoning
        self._max_workers: int = getattr(cfg, "max_workers", 4)

    def verify(self, candidate: DerivationCandidate) -> VerificationResult:
        entity = candidate.entity
        logger.info("验证候选: %s [%s] (by %s)", entity.name, entity.id, candidate.agent_id)
        details: list[str] = []

        # ── 三项子检查并行执行 ──
        with ThreadPoolExecutor(max_workers=min(3, self._max_workers)) as pool:
            sc_future = pool.submit(self._check_self_consistency, entity)

            if self.v_cfg.enable_counterexample_search:
                ce_future = pool.submit(
                    self._search_counterexample, entity, candidate.proof
                )
            else:
                ce_future = None

            proof_future = pool.submit(
                self._check_proof_steps, entity, candidate.proof
            )

            sc_score = sc_future.result()
            proof_score = proof_future.result()

            if ce_future is not None:
                ce_found, ce_detail, ce_confidence = ce_future.result()
            else:
                ce_found, ce_detail, ce_confidence = False, "", 0.8

        details.append(f"自洽性评分: {sc_score:.2f}")
        if self.v_cfg.enable_counterexample_search:
            details.append(f"反例搜索: {'发现反例' if ce_found else '未发现反例'}")
            if ce_found:
                details.append(f"  反例: {ce_detail}")
        details.append(f"论证有效性: {proof_score:.2f}")

        confidence = self._compute_confidence(
            sc_score, ce_found, ce_confidence, proof_score
        )
        passed = confidence >= self.r_cfg.confidence_threshold_accept
        details.append(f"综合置信度: {confidence:.2f} → {'通过' if passed else '未通过'}")

        return VerificationResult(
            candidate_id=entity.id,
            passed=passed,
            confidence=confidence,
            self_consistency_score=sc_score,
            counterexample_found=ce_found,
            counterexample_detail=ce_detail,
            proof_validity_score=proof_score,
            boundary_check_score=ce_confidence,
            details=details,
        )

    def _check_self_consistency(self, entity: ScientificEntity) -> float:
        n = self.v_cfg.self_consistency_trials

        def _single_trial(trial: int) -> tuple[str, float]:
            prompt = VERIFY_SELF_CONSISTENCY.format(
                statement=entity.statement,
                conditions="; ".join(entity.conditions) or "无显式条件",
            )
            try:
                result = self.llm.generate_json(prompt, temperature=0.5 + trial * 0.1)
                return result.get("verdict", "uncertain"), float(result.get("confidence", 0.5))
            except (ValueError, RuntimeError) as e:
                logger.warning("自洽性检查第 %d 次失败: %s", trial + 1, e)
                return "uncertain", 0.3

        # 多次独立试验并行执行
        verdicts: list[str] = []
        confidences: list[float] = []
        with ThreadPoolExecutor(max_workers=min(n, self._max_workers)) as pool:
            futures = [pool.submit(_single_trial, t) for t in range(n)]
            for f in futures:
                verdict, conf = f.result()
                verdicts.append(verdict)
                confidences.append(conf)

        correct_count = sum(1 for v in verdicts if v == "correct")
        consistency = correct_count / len(verdicts) if verdicts else 0
        avg_conf = sum(confidences) / len(confidences) if confidences else 0
        return consistency * 0.6 + avg_conf * 0.4

    def _search_counterexample(
        self, entity: ScientificEntity, proof: str
    ) -> tuple[bool, str, float]:
        prompt = VERIFY_COUNTEREXAMPLE.format(
            statement=entity.statement,
            conditions="; ".join(entity.conditions) or "无显式条件",
            proof=proof or "无论证",
        )
        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
        except (ValueError, RuntimeError) as e:
            logger.warning("反例搜索失败: %s", e)
            return False, "", 0.5

        ce_found = bool(result.get("counterexample_found", False))
        ce_detail = result.get("counterexample_detail", "")
        conf = float(result.get("confidence_in_correctness", 0.5))

        assessment = result.get("overall_assessment", "has_gaps")
        if assessment == "flawed":
            conf = min(conf, 0.2)
        elif assessment == "has_gaps":
            conf = min(conf, 0.6)
        return ce_found, ce_detail, conf

    def _check_proof_steps(self, entity: ScientificEntity, proof: str) -> float:
        if not proof or proof.strip() == "":
            return 0.3
        prompt = VERIFY_PROOF_STEP.format(
            statement=entity.statement, proof=proof,
        )
        try:
            result = self.llm.generate_json(prompt, temperature=0.2)
        except (ValueError, RuntimeError) as e:
            logger.warning("论证检查失败: %s", e)
            return 0.4

        score = float(result.get("score", 0.5))
        steps = result.get("steps", [])
        if steps:
            valid_steps = sum(1 for s in steps if s.get("is_valid", False))
            step_ratio = valid_steps / len(steps)
            score = score * 0.6 + step_ratio * 0.4
        return score

    @staticmethod
    def _compute_confidence(
        self_consistency: float,
        counterexample_found: bool,
        counterexample_confidence: float,
        proof_validity: float,
    ) -> float:
        if counterexample_found:
            return 0.05
        weights = {
            "self_consistency": 0.25,
            "no_counterexample": 0.25,
            "proof_validity": 0.30,
            "boundary": 0.20,
        }
        # 边界分数独立于反例置信度，取证明和自洽性的均值作为近似
        boundary_score = (self_consistency + proof_validity) / 2.0
        score = (
            weights["self_consistency"] * self_consistency
            + weights["no_counterexample"] * counterexample_confidence
            + weights["proof_validity"] * proof_validity
            + weights["boundary"] * boundary_score
        )
        return round(min(max(score, 0.0), 1.0), 3)

    def try_fix(
        self, candidate: DerivationCandidate, issues: list[str]
    ) -> DerivationCandidate | None:
        prompt = FIX_DERIVATION.format(
            statement=candidate.entity.statement,
            proof=candidate.proof,
            issues="\n".join(f"- {i}" for i in issues),
        )
        try:
            result = self.llm.generate_json(prompt, temperature=0.3)
        except (ValueError, RuntimeError) as e:
            logger.warning("修正失败: %s", e)
            return None

        if not result.get("fixable", False):
            return None

        # 深拷贝，避免修改原始候选
        fixed = copy.deepcopy(candidate)
        fixed.entity.statement = result.get("fixed_statement", candidate.entity.statement)
        fixed.entity.conditions = result.get("fixed_conditions", candidate.entity.conditions)
        fixed.entity.conclusions = result.get("fixed_conclusions", candidate.entity.conclusions)
        fixed.proof = result.get("fixed_proof", candidate.proof)
        fixed.entity.proof_sketch = fixed.proof
        fixed.verification_log.append(f"修正: {result.get('explanation', '')}")
        return fixed
