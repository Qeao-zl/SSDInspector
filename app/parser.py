"""SSD Inspector Pro - smartctl output parser."""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Dict, List, Optional

from app.models import (
    DeviceInfo, ErrorLog, ErrorLogEntry, InterfaceType,
    SelfTestLog, SelfTestLogEntry, SelfTestStatus, SelfTestType,
    SmartAttribute, SmartData, DeviceStatistics,
)

_ATTR_HEADER_RE = re.compile(r"^ID#\s+ATTRIBUTE_NAME")
_DEVICE_MODEL_RE = re.compile(r"Device Model:\s*(.+)", re.IGNORECASE)
_SERIAL_RE = re.compile(r"Serial Number:\s*(.+)", re.IGNORECASE)
_FW_RE = re.compile(r"Firmware Version:\s*(.+)", re.IGNORECASE)
_CAP_RE = re.compile(r"User Capacity:\s*([\d,]+)\s+bytes", re.IGNORECASE)
_ROT_RE = re.compile(r"Rotation Rate:\s*(\d+)", re.IGNORECASE)
_NVME_PCT_RE = re.compile(r"Percentage Used:\s*(\d+)%", re.IGNORECASE)
_NVME_TMP_RE = re.compile(r"Temperature:\s*(\d+)\s*C", re.IGNORECASE)
_NVME_DR_RE = re.compile(r"Data Units Read:\s*([\d,]+)", re.IGNORECASE)
_NVME_DW_RE = re.compile(r"Data Units Written:\s*([\d,]+)", re.IGNORECASE)

_VENDOR_PATTERNS = {
    "Samsung": ["samsung", "mz"],
    "Intel": ["intel", "ssdsc", "ssdpe"],
    "Micron": ["micron", "mtfd"],
    "Western Digital": ["wdc", "wd "],
    "Kioxia": ["kioxia"],
    "SK hynix": ["hynix"],
}


def detect_vendor(model_name):
    nl = model_name.lower()
    for v, pats in _VENDOR_PATTERNS.items():
        for p in pats:
            if p in nl:
                return v
    return "Unknown"


def _parse_raw_value(raw_str):
    c = raw_str.strip().replace(",", "").replace(" ", "")
    try:
        return int(c, 16) if c.startswith("0x") else int(c)
    except ValueError:
        return 0


class SmartctlParser:

    def parse(self, text):
        s = text.strip()
        if not s:
            raise ValueError("Empty smartctl output")
        if s.startswith("{") or s.startswith("["):
            return self._parse_json(s)
        return self._parse_text(s)

    def _e(self, text, pattern, default=None):
        m = pattern.search(text)
        return m.group(1).strip() if m else default

    def _parse_device_info(self, text):
        model = self._e(text, _DEVICE_MODEL_RE, "Unknown")
        lo = text.lower()
        iface = InterfaceType.UNKNOWN
        if re.search(r"nvme", lo):
            iface = InterfaceType.NVMe
        elif "sas" in lo or "scsi" in lo:
            iface = InterfaceType.SAS
        elif "sata" in lo or "ata" in lo:
            iface = InterfaceType.SATA
        cap_raw = self._e(text, _CAP_RE, "0")
        return DeviceInfo(
            model_name=model,
            serial_number=self._e(text, _SERIAL_RE, "Unknown"),
            firmware_version=self._e(text, _FW_RE, "Unknown"),
            vendor=detect_vendor(model),
            interface_type=iface,
            capacity_bytes=int(cap_raw.replace(",", "")),
            rotation_rate=int(self._e(text, _ROT_RE, "0")),
        )

    def _parse_attributes(self, text):
        """Parse SMART attributes from smartctl table output."""
        attrs = {}
        in_tbl = False
        for line in text.splitlines():
            if _ATTR_HEADER_RE.search(line):
                in_tbl = True
                continue
            if in_tbl:
                if not line.strip() or line.strip().startswith("SMART"):
                    in_tbl = False
                    continue
                tokens = line.split()
                if len(tokens) >= 10:
                    try:
                        attr_id = int(tokens[0])
                        name = tokens[1]
                        normalized = int(tokens[3])
                        worst = int(tokens[4])
                        threshold = int(tokens[5])
                        when_failed = tokens[8] if tokens[8] != "-" else None
                        raw_str = tokens[9]
                        raw_int = _parse_raw_value(raw_str)
                        attrs[attr_id] = SmartAttribute(
                            id=attr_id, name=name,
                            normalized=normalized, worst=worst,
                            threshold=threshold if threshold > 0 else None,
                            raw=raw_int, raw_string=raw_str,
                            when_failed=when_failed,
                            vendor_specific=(attr_id >= 200),
                        )
                    except (ValueError, IndexError, TypeError):
                        pass
        return attrs

    def _parse_text(self, text):
        lines = text.splitlines()
        return SmartData(
            device_info=self._parse_device_info(text),
            attributes=self._parse_attributes(text),
            error_log=self._parse_error_log(lines),
            device_statistics=self._parse_stats(text),
            
            raw_text=text, parsed_at=datetime.now(), source_format="text",
        )

    def _parse_error_log(self, lines):
        entries = []
        in_log = False
        for line in lines:
            if re.search(r"SMART Error Log", line, re.IGNORECASE):
                in_log = True
                continue
            if in_log:
                if line.strip().startswith("Error") and "occurred" in line.lower():
                    m = re.search(r"at\s+lifetime:\s*(\d+)", line, re.IGNORECASE)
                    if m:
                        entries.append(ErrorLogEntry(
                            lifetime_hours=int(m.group(1)),
                            error_count=1,
                            error_type=line.strip()[:60],
                        ))
                elif line.strip() == "" and len(entries) > 0:
                    break
        return ErrorLog(entries=entries, total_errors=len(entries)) if entries else None

    def _parse_stats(self, text):
        lo = text.lower()
        if any(k in lo for k in ["nvme", "percentage used"]):
            def pi(s):
                return int(s.replace(",","")) if s else None
            return DeviceStatistics(
                nvme_percentage_used=pi(self._e(text, _NVME_PCT_RE)),
                temperature_current=float(self._e(text, _NVME_TMP_RE)) if self._e(text, _NVME_TMP_RE) else None,
                nvme_data_units_read=pi(self._e(text, _NVME_DR_RE)),
                nvme_data_units_written=pi(self._e(text, _NVME_DW_RE)),
            )
        attrs = self._parse_attributes(text)
        po = attrs.get(9).raw if 9 in attrs else None
        pc = attrs.get(12).raw if 12 in attrs else None
        temp = None
        for tid in (190, 194):
            if tid in attrs and attrs[tid].raw > 0:
                temp = float(attrs[tid].raw); break
        us = attrs.get(174).raw if 174 in attrs else None
        return DeviceStatistics(power_on_hours=po, power_cycle_count=pc, temperature_current=temp, unsafe_shutdowns=us)
    def _parse_json(self, text):
        data = json.loads(text)
        info = data.get("device", {})
        model = info.get("model_name", "")
        ps = info.get("protocol", "")
        iface = InterfaceType.UNKNOWN
        if "nvme" in (ps or "").lower():
            iface = InterfaceType.NVMe
        elif "sata" in (ps or "").lower():
            iface = InterfaceType.SATA
        elif "sas" in (ps or "").lower():
            iface = InterfaceType.SAS
        di = DeviceInfo(
            model_name=model,
            serial_number=info.get("serial_number", ""),
            firmware_version=info.get("firmware_version", ""),
            vendor=detect_vendor(model),
            interface_type=iface,
            capacity_bytes=data.get("user_capacity", {}).get("bytes", 0),
            rotation_rate=data.get("rotation_rate", 0),
        )
        attrs = {}
        for item in data.get("ata_smart_attributes", {}).get("table", []):
            try:
                aid = item.get("id", 0)
                rv = item.get("raw", {})
                ri = rv.get("value", 0) if isinstance(rv, dict) else int(rv)
                rs = str(rv.get("string", str(ri))) if isinstance(rv, dict) else str(rv)
                thr = item.get("threshold")
                if thr is not None:
                    thr = int(thr)
                attrs[aid] = SmartAttribute(
                    id=aid, name=item.get("name", ""),
                    normalized=int(item.get("value", 0)),
                    worst=int(item.get("worst", 0)),
                    threshold=thr, raw=ri, raw_string=rs,
                    when_failed=item.get("when_failed"),
                )
            except (ValueError, TypeError, KeyError):
                pass
        return SmartData(
            device_info=di, attributes=attrs,
            raw_text=text, parsed_at=datetime.now(), source_format="json",
        )


def parse_smartctl_output(text):
    return SmartctlParser().parse(text)


__all__ = ["SmartctlParser", "parse_smartctl_output", "detect_vendor"]