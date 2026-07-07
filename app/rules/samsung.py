"""SSD Inspector Pro - Samsung SSD rules."""
from __future__ import annotations
from typing import List, Optional
from app.models import Evidence, EvidenceSeverity, SmartData
from app.rules import BaseRule, RuleRegistry

_I, _W, _R, _C = EvidenceSeverity.INFO, EvidenceSeverity.WARNING, EvidenceSeverity.RISK, EvidenceSeverity.CRITICAL


def _ev(r, s, m, d="", aid=None, an=None):
    return Evidence(rule_name=r, severity=s, message=m, detail=d, attribute_id=aid, attribute_name=an)


@RuleRegistry.register(vendor="Samsung")
class SamsungWearAnalysis(BaseRule):
    def evaluate(self, data):
        ev = []
        a177 = data.get_attribute(177)
        if a177:
            ev.append(_ev("SamsungWearAnalysis", _I, f"Wear leveling: {a177.raw} ops (norm: {a177.normalized})", aid=177))
            if a177.normalized < 10:
                ev.append(_ev("SamsungWearAnalysis", _C, f"NAND nearly worn out ({a177.normalized}%)", aid=177))
            elif a177.normalized < 30:
                ev.append(_ev("SamsungWearAnalysis", _R, f"NAND wear high ({a177.normalized}%)", aid=177))
            elif a177.normalized < 60:
                ev.append(_ev("SamsungWearAnalysis", _W, f"NAND moderate wear ({a177.normalized}%)", aid=177))
            else:
                ev.append(_ev("SamsungWearAnalysis", _I, f"NAND wear normal ({a177.normalized}%)", aid=177))
        return ev


@RuleRegistry.register(vendor="Samsung")
class SamsungTbwAnalysis(BaseRule):
    def evaluate(self, data):
        ev = []
        a241 = data.get_attribute(241)
        if a241 and a241.raw > 0:
            gib = a241.raw * 512 / (1024**3)
            tbw = gib / 1024
            ev.append(_ev("SamsungTbwAnalysis", _I, f"Host writes: {gib:.0f} GiB ({tbw:.2f} TBW)", aid=241))
            po = data.power_on_hours()
            if po and po > 0:
                ev.append(_ev("SamsungTbwAnalysis", _I, f"Avg daily write: {tbw/(po/24):.2f} GB/day"))
            a242 = data.get_attribute(242)
            if a242 and a242.raw > 0:
                gib_r = a242.raw * 512 / (1024**3)
                ev.append(_ev("SamsungTbwAnalysis", _I, f"Host reads: {gib_r:.0f} GiB ({gib_r/1024:.2f} TB)", aid=242))
        return ev


@RuleRegistry.register(vendor="Samsung")
class SamsungSsdAge(BaseRule):
    def evaluate(self, data):
        ev = []
        po = data.power_on_hours()
        if po is not None:
            ev.append(_ev("SamsungSsdAge", _I, f"Usage: {po}h ({po/(365*24):.1f}y)"))
        life = data.remaining_life_percent()
        if life is not None:
            ev.append(_ev("SamsungSsdAge", _I, f"Life remaining: {life:.0f}%"))
        pc = data.get_attribute(12)
        if pc and pc.raw > 0:
            ev.append(_ev("SamsungSsdAge", _I, f"Power cycles: {pc.raw}", aid=12))
        return ev


@RuleRegistry.register(vendor="Samsung")
class SamsungHealthSummary(BaseRule):
    def evaluate(self, data):
        ev = []
        bad = any(data.get_attribute(a) and data.get_attribute(a).raw > 0 for a in (5, 187, 197))
        if not bad:
            ev.append(_ev("SamsungHealthSummary", _I, "No bad blocks or errors"))
        a199 = data.get_attribute(199)
        if a199 and a199.raw == 0:
            ev.append(_ev("SamsungHealthSummary", _I, "No CRC interface errors"))
        a190 = data.get_attribute(190) or data.get_attribute(194)
        if a190:
            ev.append(_ev("SamsungHealthSummary", _I, f"Temperature: {a190.raw}C"))
        for aid in (179, 181, 182, 183, 184):
            a = data.get_attribute(aid)
            if a and a.raw > 0:
                ev.append(_ev("SamsungHealthSummary", _W, f"Samsung #{aid} ({a.name}) non-zero: {a.raw}", aid=aid))
        return ev


__all__ = ["SamsungWearAnalysis", "SamsungTbwAnalysis", "SamsungSsdAge", "SamsungHealthSummary"]
