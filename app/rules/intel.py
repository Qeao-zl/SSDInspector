"""SSD Inspector Pro - Intel SSD rules."""

from __future__ import annotations

from typing import List, Optional
from app.models import Evidence, EvidenceSeverity, SmartData
from app.rules import BaseRule, RuleRegistry

_I, _W, _R, _C = EvidenceSeverity.INFO, EvidenceSeverity.WARNING, EvidenceSeverity.RISK, EvidenceSeverity.CRITICAL


def _ev(r, s, m, d="", aid=None, an=None):
    return Evidence(rule_name=r, severity=s, message=m, detail=d, attribute_id=aid, attribute_name=an)


@RuleRegistry.register(vendor="Intel")
class IntelNandWriteAnalysis(BaseRule):
    def evaluate(self, data):
        ev = []
        a225 = data.get_attribute(225)
        if a225 is None:
            return ev
        nand_gib = a225.raw * 32.0 / 1024.0
        ev.append(_ev("IntelNandWriteAnalysis", _I, f"NAND writes: {nand_gib:.0f} GiB ({nand_gib/1024:.1f} TBW)", aid=225))
        a241 = data.get_attribute(241)
        if a241 and a241.raw > 0 and a225.raw > 0:
            host_gib = a241.raw * 512.0 / (1024 ** 3)
            if host_gib > 0:
                waf = host_gib / nand_gib
                ev.append(_ev("IntelNandWriteAnalysis", _I, f"WAF: {waf:.2f}x (host {host_gib:.0f} GiB, NAND {nand_gib:.0f} GiB)"))
                if waf > 10:
                    ev.append(_ev("IntelNandWriteAnalysis", _W, f"WAF {waf:.1f}x exceeds normal range"))
                elif waf < 0.5:
                    ev.append(_ev("IntelNandWriteAnalysis", _W, f"WAF {waf:.2f}x below 1.0 - impossible, data may be fake"))
        return ev


@RuleRegistry.register(vendor="Intel")
class IntelResetFingerprint(BaseRule):
    def evaluate(self, data):
        ev = []
        a9 = data.get_attribute(9)
        a12 = data.get_attribute(12)
        if a9 and a12 and a9.raw == 0 and a12.raw == 1:
            ev.append(_ev("IntelResetFingerprint", _W, "Power-on=0 but cycle=1 - known Intel reset tool pattern"))
        return ev


__all__ = ["IntelNandWriteAnalysis", "IntelResetFingerprint"]
