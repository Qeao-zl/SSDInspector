"""SSD Inspector Pro data models."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional


class InterfaceType(Enum):
    SATA = "SATA"
    SAS = "SAS"
    NVMe = "NVMe"
    UNKNOWN = "Unknown"


class RiskLevel(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"
    UNKNOWN = "Unknown"


class EvidenceSeverity(Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    RISK = "RISK"
    CRITICAL = "CRITICAL"


class SelfTestStatus(Enum):
    PASSED = "passed"
    FAILED = "failed"
    ABORTED = "aborted"
    IN_PROGRESS = "in_progress"
    UNKNOWN = "unknown"


class SelfTestType(Enum):
    SHORT = "short"
    EXTENDED = "extended"
    CONVEYANCE = "conveyance"
    SELECTIVE = "selective"
    VENDOR_SPECIFIC = "vendor_specific"
    UNKNOWN = "unknown"


class ReportFormat(Enum):
    HTML = "html"
    TXT = "txt"
    JSON = "json"
    PDF = "pdf"


@dataclass(frozen=True)
class DeviceInfo:
    model_name: str
    serial_number: str
    firmware_version: str
    vendor: str = "Unknown"
    interface_type: InterfaceType = InterfaceType.UNKNOWN
    protocol_version: str = ""
    capacity_bytes: int = 0
    rotation_rate: int = 0
    form_factor: str = ""
    transport_type: str = ""
    nvme_pcie_lanes: Optional[int] = None
    nvme_pcie_generation: Optional[str] = None
    nvme_total_capacity: Optional[int] = None
    nvme_unallocated_capacity: Optional[int] = None
    sas_logical_unit_id: Optional[str] = None
    sas_address: Optional[str] = None
    sata_version: Optional[str] = None
    ata_version: Optional[str] = None

    def capacity_gib(self) -> float:
        return self.capacity_bytes / (1024 ** 3) if self.capacity_bytes else 0.0

    def is_ssd(self) -> bool:
        return self.rotation_rate == 0 or self.rotation_rate is None

    def summary(self) -> str:
        cap = f"{self.capacity_gib():.0f} GiB" if self.capacity_bytes else "N/A"
        return f"{self.vendor} {self.model_name} ({cap})"


@dataclass(frozen=True)
class SmartAttribute:
    id: int
    name: str
    normalized: int
    worst: int
    threshold: Optional[int]
    raw: int
    raw_string: str
    when_failed: Optional[str]
    flags: Optional[str] = None
    vendor_specific: bool = False

    def is_failing(self) -> bool:
        return self.when_failed is not None

    def is_threshold_exceeded(self) -> bool:
        if self.threshold is None:
            return False
        return self.normalized <= self.threshold

    def is_critical(self) -> bool:
        return self.is_failing() or self.is_threshold_exceeded()


@dataclass(frozen=True)
class ErrorLogEntry:
    lifetime_hours: int
    error_count: int
    error_type: str
    vendor_specific_data: str = ""


@dataclass(frozen=True)
class ErrorLog:
    log_version: int = 0
    entries: List[ErrorLogEntry] = field(default_factory=list)
    total_errors: int = 0

    def is_empty(self) -> bool:
        return len(self.entries) == 0


@dataclass(frozen=True)
class SelfTestLogEntry:
    test_number: int
    test_type: SelfTestType
    status: SelfTestStatus
    lifetime_hours: int
    segment_number: int = 0
    failing_lba: Optional[int] = None
    vendor_specific: str = ""


@dataclass(frozen=True)
class SelfTestLog:
    log_version: int = 0
    entries: List[SelfTestLogEntry] = field(default_factory=list)

    def is_empty(self) -> bool:
        return len(self.entries) == 0

    def last_test(self) -> Optional[SelfTestLogEntry]:
        if self.is_empty():
            return None
        return self.entries[0]

    def failed_count(self) -> int:
        return sum(1 for e in self.entries if e.status == SelfTestStatus.FAILED)


@dataclass(frozen=True)
class DeviceStatistics:
    power_on_hours: Optional[int] = None
    power_cycle_count: Optional[int] = None
    unsafe_shutdowns: Optional[int] = None
    temperature_current: Optional[float] = None
    temperature_max: Optional[float] = None
    temperature_min: Optional[float] = None
    nvme_media_errors: Optional[int] = None
    nvme_data_units_read: Optional[int] = None
    nvme_data_units_written: Optional[int] = None
    nvme_host_reads: Optional[int] = None
    nvme_host_writes: Optional[int] = None
    nvme_percentage_used: Optional[int] = None
    logical_block_size: Optional[int] = None
    physical_block_size: Optional[int] = None


@dataclass
class SmartData:
    device_info: DeviceInfo
    attributes: Dict[int, SmartAttribute] = field(default_factory=dict)
    error_log: Optional[ErrorLog] = None
    self_test_log: Optional[SelfTestLog] = None
    device_statistics: Optional[DeviceStatistics] = None
    raw_text: str = ""
    parsed_at: datetime = field(default_factory=datetime.now)
    source_format: str = ""
    vendor_raw_data: Dict[str, str] = field(default_factory=dict)

    def get_attribute(self, attr_id: int) -> Optional[SmartAttribute]:
        return self.attributes.get(attr_id)

    def get_attribute_by_name(self, name: str) -> Optional[SmartAttribute]:
        for attr in self.attributes.values():
            if attr.name.lower() == name.lower():
                return attr
        return None

    def power_on_hours(self) -> Optional[int]:
        if self.device_statistics and self.device_statistics.power_on_hours is not None:
            return self.device_statistics.power_on_hours
        attr = self.get_attribute(9)
        if attr is not None:
            return attr.raw
        return None

    def total_data_written(self) -> Optional[int]:
        if self.device_statistics and self.device_statistics.nvme_data_units_written is not None:
            return self.device_statistics.nvme_data_units_written * 512 * 1024
        attr = self.get_attribute(241)
        if attr is not None and attr.raw > 0:
            return attr.raw * 512
        return None

    def tbw_gib(self) -> Optional[float]:
        tw = self.total_data_written()
        if tw is not None:
            return tw / (1024 ** 3)
        return None

    def remaining_life_percent(self) -> Optional[float]:
        if self.device_statistics and self.device_statistics.nvme_percentage_used is not None:
            return 100.0 - float(self.device_statistics.nvme_percentage_used)
        for aid in (231, 202, 177, 233):
            attr = self.get_attribute(aid)
            if attr is not None:
                return float(min(attr.normalized, 100))
        return None


@dataclass(frozen=True)
class Evidence:
    rule_name: str
    severity: EvidenceSeverity
    message: str
    detail: str = ""
    attribute_id: Optional[int] = None
    attribute_name: Optional[str] = None

    def __str__(self) -> str:
        return f"[{self.severity.value}] {self.rule_name}: {self.message}"


@dataclass(frozen=True)
class ScoreResult:
    total_score: int = 0
    max_score: int = 0
    risk_level: RiskLevel = RiskLevel.UNKNOWN
    confidence: float = 0.0
    breakdown: Dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class AnalysisResult:
    verified: bool = False
    risk_level: RiskLevel = RiskLevel.UNKNOWN
    confidence_score: float = 0.0
    remaining_life: Optional[float] = None
    evidence: List[Evidence] = field(default_factory=list)
    score: ScoreResult = field(default_factory=ScoreResult)
    reset_detected: bool = False
    refurbish_detected: bool = False
    firmware_modified: bool = False
    summary: str = ""
    analysis_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    def critical_evidence(self) -> List[Evidence]:
        return [e for e in self.evidence if e.severity == EvidenceSeverity.CRITICAL]

    def risk_evidence(self) -> List[Evidence]:
        return [e for e in self.evidence if e.severity == EvidenceSeverity.RISK]

    def highest_severity(self) -> EvidenceSeverity:
        if not self.evidence:
            return EvidenceSeverity.INFO
        return max(e.severity for e in self.evidence)


@dataclass
class Report:
    device: DeviceInfo
    result: AnalysisResult
    raw_data: SmartData
    generated_at: datetime = field(default_factory=datetime.now)
    report_format: ReportFormat = ReportFormat.HTML
    path: Optional[Path] = None
    content: str = ""


@dataclass(frozen=True)
class VendorMetadata:
    vendor_name: str
    id_name_map: Dict[int, str] = field(default_factory=dict)
    known_reset_attributes: List[int] = field(default_factory=list)
    known_refurbish_indicators: List[int] = field(default_factory=list)
    notes: str = ""
