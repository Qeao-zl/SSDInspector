"""Generic SSD analysis rules - cross-vendor detection."""
from __future__ import annotations
from typing import List, Optional
from app.models import Evidence, EvidenceSeverity, SelfTestStatus, SmartData
from app.rules import BaseRule, RuleRegistry

_I, _W, _R, _C = EvidenceSeverity.INFO, EvidenceSeverity.WARNING, EvidenceSeverity.RISK, EvidenceSeverity.CRITICAL


def _ev(r, s, m, d="", aid=None, an=None):
    return Evidence(rule_name=r, severity=s, message=m, detail=d, attribute_id=aid, attribute_name=an)


@RuleRegistry.register()
class AttributeIntegrityCheck(BaseRule):
    CRITICAL_IDS = {5, 187, 197}

    def evaluate(self, data):
        ev = []
        attrs = data.attributes
        if not attrs:
            ev.append(_ev("AttributeIntegrityCheck", _C, "No SMART attributes found"))
            return ev
        for aid in self.CRITICAL_IDS:
            a = attrs.get(aid)
            if a and a.is_critical():
                sev = _C if a.when_failed else _R
                ev.append(_ev("AttributeIntegrityCheck", sev, f"#{aid} ({a.name}) failing: val={a.normalized}", aid=aid))
        for a in attrs.values():
            if a.when_failed and "FAILING_NOW" in str(a.when_failed).upper():
                ev.append(_ev("AttributeIntegrityCheck", _C, f"#{a.id} ({a.name}) FAILING NOW", aid=a.id))
        return ev


@RuleRegistry.register()
class PowerOnTimeConsistency(BaseRule):
    def evaluate(self, data):
        ev = []
        po = data.power_on_hours()
        if po is None:
            return ev
        if po == 0:
            ev.append(_ev("PowerOnTimeConsistency", _R, "Power-on hours is 0 - SMART may have been reset"))
        life = data.remaining_life_percent()
        if life is not None and po > 30000 and life > 95:
            ev.append(_ev("PowerOnTimeConsistency", _R, f"Ran {po}h but life still {life:.0f}% - possible reset"))
        return ev


@RuleRegistry.register()
class SmartResetDetection(BaseRule):
    def evaluate(self, data):
        ev = []
        po = data.power_on_hours()
        if po is None or po == 0:
            return ev
        writable = [5, 9, 12, 174, 177, 187, 196, 197, 198, 199, 241, 242]
        zero_w = [a for a in writable if data.get_attribute(a) and data.get_attribute(a).raw == 0]
        all_present = [a for a in writable if data.get_attribute(a)]
        if all_present and len(zero_w) == len(all_present) and po > 10:
            ev.append(_ev("SmartResetDetection", _C, f"All writable attributes zeroed ({len(zero_w)}) but power-on={po}h"))
        a5, a9, a12 = data.get_attribute(5), data.get_attribute(9), data.get_attribute(12)
        if a5 and a9 and a12 and a5.raw == 0 and a9.raw == 0 and a12.raw == 0:
            ev.append(_ev("SmartResetDetection", _R, "Reallocated=0, PowerOn=0, Cycle=0 - possible reset"))
        return ev


@RuleRegistry.register()
class RefurbishDetection(BaseRule):
    def evaluate(self, data):
        ev = []
        dev = data.device_info
        for kw in ["refurb", "recert", "renew", "rma"]:
            if kw in dev.firmware_version.lower():
                ev.append(_ev("RefurbishDetection", _R, f"Firmware contains '{kw}'"))
        if dev.firmware_version in ("", "0", "0000", "N/A"):
            ev.append(_ev("RefurbishDetection", _W, f"Firmware '{dev.firmware_version}' may be wiped"))
        po, life = data.power_on_hours(), data.remaining_life_percent()
        if po is not None and life is not None and po < 100 and life < 70:
            ev.append(_ev("RefurbishDetection", _W, f"Only {po}h but life {life:.0f}% - possible refurbish"))
        serial = dev.serial_number
        if serial and serial.strip() in ("", "0", "N/A", "000000000000"):
            ev.append(_ev("RefurbishDetection", _R, f"Serial '{serial}' may be wiped"))
        return ev


@RuleRegistry.register()
class WearLevelConsistency(BaseRule):
    def evaluate(self, data):
        ev = []
        life = data.remaining_life_percent()
        po = data.power_on_hours()
        if life is not None:
            if life <= 1:
                ev.append(_ev("WearLevelConsistency", _C, f"Life exhausted ({life:.0f}%), replace now"))
            elif life <= 10:
                ev.append(_ev("WearLevelConsistency", _R, f"Life critically low ({life:.0f}%)"))
            elif life <= 30:
                ev.append(_ev("WearLevelConsistency", _W, f"Life low ({life:.0f}%)"))
            elif life > 80:
                ev.append(_ev("WearLevelConsistency", _I, f"Good remaining life ({life:.0f}%)"))
        else:
            ev.append(_ev("WearLevelConsistency", _W, "Cannot determine remaining life"))
        if life is not None and po is not None and po > 0 and life < 50 and po < 1000:
            ev.append(_ev("WearLevelConsistency", _R, f"Rapid wear: {po}h but only {life:.0f}% life"))
        return ev


@RuleRegistry.register()
class SelfTestLogConsistency(BaseRule):
    def evaluate(self, data):
        ev = []
        st = data.self_test_log
        if not st or st.is_empty():
            return ev
        last = st.last_test()
        if last and last.status == SelfTestStatus.FAILED:
            ev.append(_ev("SelfTestLogConsistency", _R, f"Last self-test failed at {last.lifetime_hours}h"))
        failures = [e for e in st.entries if e.status == SelfTestStatus.FAILED]
        if len(failures) > 3:
            ev.append(_ev("SelfTestLogConsistency", _C, f"{len(failures)} failed self-tests"))
        if failures:
            po = data.power_on_hours()
            if po is not None and po == 0:
                ev.append(_ev("SelfTestLogConsistency", _C, "Self-test failures but power-on=0 - partial reset"))
        return ev


@RuleRegistry.register()
class TemperatureAnomalyCheck(BaseRule):
    def evaluate(self, data):
        ev = []
        temp = None
        if data.device_statistics and data.device_statistics.temperature_current is not None:
            temp = data.device_statistics.temperature_current
        else:
            for tid in (190, 194):
                a = data.attributes.get(tid)
                if a:
                    temp = float(a.raw); break
        if temp is not None:
            if temp > 85:
                ev.append(_ev("TemperatureAnomalyCheck", _R, f"Temperature {temp:.0f}C exceeds 85C"))
            elif temp > 70:
                ev.append(_ev("TemperatureAnomalyCheck", _W, f"Temperature high ({temp:.0f}C)"))
            else:
                ev.append(_ev("TemperatureAnomalyCheck", _I, f"Temperature normal ({temp:.0f}C)"))
        us = data.device_statistics.unsafe_shutdowns if data.device_statistics else None
        if us is None:
            a = data.attributes.get(174)
            if a: us = a.raw
        if us is not None and us > 1000:
            ev.append(_ev("TemperatureAnomalyCheck", _R, f"{us} unsafe shutdowns"))
        elif us is not None and us > 100:
            ev.append(_ev("TemperatureAnomalyCheck", _W, f"{us} unsafe shutdowns"))
        return ev


@RuleRegistry.register()
class PurchaseAdvisory(BaseRule):
    def evaluate(self, data):
        ev = []
        po, life = data.power_on_hours(), data.remaining_life_percent()
        if po is not None and life is not None:
            if po < 100 and life > 90:
                ev.append(_ev("PurchaseAdvisory", _I, f"Near-new: {po}h power-on, {life:.0f}% life"))
            elif po < 500 and life > 80:
                ev.append(_ev("PurchaseAdvisory", _I, f"Light use: {po}h, {life:.0f}% life"))
            elif po < 3000 and life > 70:
                ev.append(_ev("PurchaseAdvisory", _I, f"Moderate use: {po}h, {life:.0f}% life"))
            elif po > 15000 or life < 60:
                ev.append(_ev("PurchaseAdvisory", _W, f"Heavy use: {po}h, {life:.0f}% life"))
            elif po < 10 and life > 95:
                ev.append(_ev("PurchaseAdvisory", _I, f"Almost NEW: {po}h power-on, {life:.0f}% life"))
        return ev


@RuleRegistry.register()
class PositiveHealthReport(BaseRule):
    def evaluate(self, data):
        ev = []
        attrs = data.attributes
        po = data.power_on_hours()
        for aid, label in [(5, "Reallocated"), (197, "Pending"), (187, "Uncorrectable"), (199, "CRC errors")]:
            a = attrs.get(aid)
            if a is not None and a.raw == 0:
                ev.append(_ev("PositiveHealthReport", _I, f"{label}: 0"))
        if po and po < 10000:
            ev.append(_ev("PositiveHealthReport", _I, f"Power-on: {po}h"))
        life = data.remaining_life_percent()
        if life and life > 50:
            ev.append(_ev("PositiveHealthReport", _I, f"Life: {life:.0f}%"))
        tw = data.tbw_gib()
        if tw is not None:
            ev.append(_ev("PositiveHealthReport", _I, f"Writes: {tw:.0f} GiB ({tw/1024:.1f} TBW)"))
        return ev


__all__ = [
    "AttributeIntegrityCheck", "PowerOnTimeConsistency", "SmartResetDetection",
    "RefurbishDetection", "WearLevelConsistency", "SelfTestLogConsistency",
    "TemperatureAnomalyCheck", "PurchaseAdvisory", "PositiveHealthReport",
]
