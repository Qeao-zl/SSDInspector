 # SMART Data Model

 ## 设计说明

 所有 SMART 数据使用 dataclass 建模，支持 SATA/SAS/NVMe 三种协议。
 协议差异通过 `InterfaceType` 枚举和可选字段表达。

 ## 核心模型

 ### DeviceInfo
 - model_name, serial_number, firmware_version
 - interface_type: SATA | SAS | NVMe
 - protocol_version
 - vendor: 厂商名（归一化）
 - capacity: 容量（bytes）
 - rotation_rate: 转速（0 = SSD）
 - form_factor, transport_type

 ### SmartAttribute
 - id: 属性 ID (hex)
 - name: 属性名
 - normalized: 当前值 (0-253)
 - worst: 最差值
 - threshold: 阈值
 - raw: 原始值 (int)
 - raw_string: 原始值字符串（用于厂商编码）
 - when_failed: 失败状态
 - flags: 属性标志
 - vendor_specific: 是否厂商自定义属性

 ### SmartData
 - device_info: DeviceInfo
 - attributes: dict[int, SmartAttribute]
 - error_log: ErrorLog | None
 - self_test_log: SelfTestLog | None
 - device_statistics: DeviceStatistics | None
 - raw_text: 原始 smartctl 输出
 - parsed_at: datetime
 - source_format: "text" | "json"

 ### ErrorLog
 - log_version
 - entries: list[ErrorLogEntry]
 - total_errors

 ### ErrorLogEntry
 - lifetime_hours
 - error_count
 - error_type
 - vendor_specific_data

 ### SelfTestLog
 - log_version
 - entries: list[SelfTestLogEntry]

 ### SelfTestLogEntry
 - test_number
 - test_type
 - status: passed | failed | aborted | in_progress
 - lifetime_hours
 - segment_number

 ### AnalysisResult
 - verified: bool
 - risk_level: LOW | MEDIUM | HIGH | CRITICAL
 - confidence_score: float (0-100)
 - remaining_life: float (百分比) or None
 - evidence: list[Evidence]
 - reset_detected: bool
 - refurbish_detected: bool
 - firmware_modified: bool
 - summary: str

 ### Evidence
 - rule_name: str
 - severity: INFO | WARNING | RISK | CRITICAL
 - message: str
 - detail: str
 - attribute_id: int | None
 - attribute_name: str | None

 ### ScoreResult
 - total_score: int
 - max_score: int
 - risk_level: str
 - confidence: float
 - breakdown: dict[str, int]

 ### Report
 - device: DeviceInfo
 - result: AnalysisResult
 - generated_at: datetime
 - format: str
 - path: Path | None
 - raw_data: SmartData
