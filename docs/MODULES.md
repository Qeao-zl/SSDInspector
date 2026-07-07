 # Module Responsibilities

 ## `app/main.py`
 应用入口。根据命令行参数选择 CLI 或 GUI 模式。

 ## `app/models.py`
 所有数据模型定义。纯 dataclass，无业务逻辑。包括：
 - DeviceInfo, SmartAttribute, SmartData
 - ErrorLogEntry, ErrorLog, SelfTestLogEntry, SelfTestLog
 - DeviceStatistics, AnalysisResult, ScoreResult, Report

 ## `app/parser.py`
 解析 smartctl 输出为强类型对象。支持 -a / -x / --json。

 ## `app/analyzer.py`
 分析引擎核心。协调规则执行、评分、证据收集。

 ## `app/score.py`
 评分系统。根据证据权重计算风险等级和置信度。

 ## `app/report.py`
 报告生成器。HTML/TXT/JSON/PDF。

 ## `app/utils.py`
 工具函数。smartctl 检测、文件操作、日志。

 ## `app/cli.py`
 命令行接口。单文件、批量、管道输入。

 ## `app/gui.py`
 图形界面。PySide6，零业务逻辑。

 ## `app/rules/generic.py`
 通用规则：基础校验、矛盾检测、时间戳合理性。

 ## `app/rules/samsung.py` / `intel.py` / `micron.py` / `wd.py`
 各厂商特定规则：专属属性识别、清零手法检测、翻新指纹。

 ## `app/rules/__init__.py`
 RuleRegistry：自动发现和按厂商匹配规则。

 ## 测试和资源目录
 - `tests/`: 测试目录，mirror app/ 结构
 - `sample/`: 样本 SMART 数据
 - `reports/`: 报告输出
 - `assets/`: 图标、模板、样式
 - `docs/`: 文档
