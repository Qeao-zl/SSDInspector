"""SSD Inspector Pro - Scoring system. Healthy baseline with transparent deductions."""

from __future__ import annotations

from typing import Dict, List

from app.models import (
    Evidence,
    EvidenceSeverity,
    RiskLevel,
    ScoreResult,
    SmartData,
)

_WEIGHTS = {
    EvidenceSeverity.INFO: 0,
    EvidenceSeverity.WARNING: 2,
    EvidenceSeverity.RISK: 5,
    EvidenceSeverity.CRITICAL: 15,
}

_PENALTIES = {
    "reset": 25,
    "refurbish": 20,
    "firmware": 15,
    "temperature": 10,
    "bad block": 20,
    "wear": 15,
}


def calculate_score(evidence: List[Evidence], data: SmartData) -> ScoreResult:
    score = 100
    breakdown: Dict[str, int] = {}
    max_score = 100

    sev_counts = {s: 0 for s in EvidenceSeverity}
    for ev in evidence:
        sev_counts[ev.severity] = sev_counts.get(ev.severity, 0) + 1

    c = sev_counts[EvidenceSeverity.CRITICAL]
    r = sev_counts[EvidenceSeverity.RISK]
    w = sev_counts[EvidenceSeverity.WARNING]

    deduction = (c * _WEIGHTS[EvidenceSeverity.CRITICAL] +
                 r * _WEIGHTS[EvidenceSeverity.RISK] +
                 w * _WEIGHTS[EvidenceSeverity.WARNING])

    breakdown["critical"] = c
    breakdown["risk"] = r
    breakdown["warning"] = w
    breakdown["evidence_deduction"] = min(deduction, 40)

    text = " ".join(e.message + " " + e.detail for e in evidence if e.severity in (EvidenceSeverity.CRITICAL, EvidenceSeverity.RISK)).lower()
    extra = 0
    for kw, wt in _PENALTIES.items():
        if kw in text:
            extra += wt
            breakdown[kw + "_penalty"] = wt

    breakdown["extra_penalty"] = min(extra, 30)
    total_deduction = min(deduction, 40) + min(extra, 30)
    score = max(max_score - total_deduction, 0)

    bonus = 0
    po = data.power_on_hours()
    if po is not None and po < 100:
        bonus += 2
    life = data.remaining_life_percent()
    if life is not None and life > 90:
        bonus += 3
    if c == 0 and r == 0:
        bonus += 5
    score = min(score + bonus, max_score)
    breakdown["bonus"] = bonus

    confidence = _calc_confidence(evidence, data, total_deduction)
    risk = _risk_level(score, c, extra)

    return ScoreResult(
        total_score=score, max_score=max_score,
        risk_level=risk, confidence=confidence,
        breakdown=breakdown,
    )


def _calc_confidence(evidence: List[Evidence], data: SmartData, deduction: int) -> float:
    base = 85.0
    if not data.attributes:
        base -= 30
    if data.power_on_hours() is None:
        base -= 5
    if deduction > 50:
        base += 5
    return max(0, min(100, base))


def _risk_level(score: int, critical_count: int, extra_penalty: int) -> RiskLevel:
    if critical_count >= 2 or score <= 20:
        return RiskLevel.CRITICAL
    if critical_count >= 1 or score <= 45:
        return RiskLevel.HIGH
    if score <= 70 or extra_penalty >= 20:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


def risk_level_from_score(score: int, max_score: int) -> RiskLevel:
    ratio = score / max_score if max_score > 0 else 0
    if ratio <= 0.2:
        return RiskLevel.CRITICAL
    if ratio <= 0.45:
        return RiskLevel.HIGH
    if ratio <= 0.7:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


__all__ = ["calculate_score", "risk_level_from_score"]
