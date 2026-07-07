"""SSD Inspector Pro analysis engine. Orchestrates rules, scores, and produces AnalysisResult."""

from __future__ import annotations

import logging
from typing import List, Optional

from app.models import (
    AnalysisResult,
    Evidence,
    EvidenceSeverity,
    RiskLevel,
    SmartData,
)
from app.rules import BaseRule, RuleRegistry
from app.score import calculate_score

logger = logging.getLogger(__name__)


class Analyzer:
    def __init__(self, rule_registry: Optional[RuleRegistry] = None):
        self._registry = rule_registry or RuleRegistry
        self._execution_log: List[str] = []

    def analyze(self, data: SmartData) -> AnalysisResult:
        self._execution_log = []
        vendor = data.device_info.vendor
        rules = self._registry.get_rules(vendor)

        all_evidence: List[Evidence] = []
        for rule_cls in rules:
            try:
                rule = rule_cls()
                if not rule.matches(data):
                    continue
                evidence_list = rule.evaluate(data)
                all_evidence.extend(evidence_list)
            except Exception as e:
                all_evidence.append(Evidence(
                    rule_name=rule_cls.rule_name(),
                    severity=EvidenceSeverity.WARNING,
                    message=f"Rule execution failed: {e}",
                ))

        all_evidence = self._deduplicate_evidence(all_evidence)

        severity_order = {
            EvidenceSeverity.CRITICAL: 0,
            EvidenceSeverity.RISK: 1,
            EvidenceSeverity.WARNING: 2,
            EvidenceSeverity.INFO: 3,
        }
        all_evidence.sort(key=lambda e: severity_order.get(e.severity, 99))

        score_result = calculate_score(all_evidence, data)
        reset_detected = self._detect_reset(all_evidence)
        refurbish_detected = self._detect_refurbish(all_evidence)
        firmware_modified = self._detect_firmware_modification(data, all_evidence)
        remaining_life = data.remaining_life_percent()
        verified = score_result.risk_level not in (RiskLevel.HIGH, RiskLevel.CRITICAL)

        return AnalysisResult(
            verified=verified,
            risk_level=score_result.risk_level,
            confidence_score=score_result.confidence,
            remaining_life=remaining_life,
            evidence=all_evidence,
            score=score_result,
            reset_detected=reset_detected,
            refurbish_detected=refurbish_detected,
            firmware_modified=firmware_modified,
            summary=self._generate_summary(data, score_result, reset_detected, refurbish_detected, firmware_modified),
        )

    def batch_analyze(self, data_list: List[SmartData]) -> List[AnalysisResult]:
        results: List[AnalysisResult] = []
        for i, data in enumerate(data_list):
            logger.info("Batch [%d/%d]: %s", i + 1, len(data_list), data.device_info.serial_number)
            results.append(self.analyze(data))
        return results

    def _deduplicate_evidence(self, evidence_list: List[Evidence]) -> List[Evidence]:
        seen = set()
        unique: List[Evidence] = []
        for ev in evidence_list:
            key = (ev.rule_name, ev.message)
            if key not in seen:
                seen.add(key)
                unique.append(ev)
        return unique

    def _detect_reset(self, evidence: List[Evidence]) -> bool:
        reset_kw = ["reset", "cleared", "zeroed", "all 0"]
        for ev in evidence:
            if ev.severity in (EvidenceSeverity.RISK, EvidenceSeverity.CRITICAL):
                text = (ev.message + " " + ev.detail).lower()
                if any(kw in text for kw in reset_kw):
                    return True
        return False

    def _detect_refurbish(self, evidence: List[Evidence]) -> bool:
        refurb_kw = ["refurbish", "refurb", "remanufactured"]
        for ev in evidence:
            if ev.severity in (EvidenceSeverity.RISK, EvidenceSeverity.CRITICAL):
                text = (ev.message + " " + ev.detail).lower()
                if any(kw in text for kw in refurb_kw):
                    return True
        return False

    def _detect_firmware_modification(self, data: SmartData, evidence: List[Evidence]) -> bool:
        fw = data.device_info.firmware_version.lower()
        if fw in ("", "0", "0000", "n/a", "none"):
            return True
        for ev in evidence:
            if ev.severity in (EvidenceSeverity.RISK, EvidenceSeverity.CRITICAL):
                text = (ev.message + " " + ev.detail).lower()
                if "firmware" in text:
                    return True
        return False

    def _generate_summary(self, data: SmartData, score: "ScoreResult",
                          reset_detected: bool, refurbish_detected: bool, firmware_modified: bool) -> str:
        parts = []
        dev = data.device_info
        life_str = f"Life {data.remaining_life_percent():.0f}%" if data.remaining_life_percent() is not None else "Life N/A"
        parts.append(f"{dev.summary()} - {life_str}")
        parts.append(f"Risk: {score.risk_level.value} | Score: {score.total_score}/{score.max_score} | Confidence: {score.confidence:.0f}%")
        warnings = []
        if reset_detected:
            warnings.append("SMART reset detected")
        if refurbish_detected:
            warnings.append("Refurbish suspected")
        if firmware_modified:
            warnings.append("Firmware anomaly")
        if warnings:
            parts.append("! " + ", ".join(warnings))
        return " | ".join(parts)

    def get_execution_log(self) -> List[str]:
        return self._execution_log


__all__ = ["Analyzer"]
