 # Development Roadmap

 ## v1.0 (当前)

 ### 核心解析
 - [x] 项目结构搭建
 - [x] 数据模型定义 (models.py)
 - [ ] smartctl -a / -x / --json 解析器 (parser.py)
 - [ ] SATA/SAS/NVMe 协议支持

 ### 规则引擎
 - [ ] 通用规则 (generic.py)：跨厂商基础校验
 - [ ] Samsung 规则
 - [ ] Intel 规则
 - [ ] Micron / WD / SanDisk / Kioxia / SK hynix / Kingston / Crucial

 ### 分析引擎
 - [ ] 清零检测逻辑
 - [ ] 翻新检测逻辑
 - [ ] 磨损一致性评估
 - [ ] 置信度评分系统 (score.py)

 ### 报告系统
 - [ ] HTML 报告 (Jinja2)
 - [ ] TXT 报告
 - [ ] JSON 报告
 - [ ] PDF 报告 (WeasyPrint)

 ### 界面
 - [ ] CLI 模式
 - [ ] GUI 模式 (PySide6)
 - [ ] 拖拽支持
 - [ ] 批量分析

 ## v1.1
 - CrystalDiskInfo CSV/TXT 导出解析
 - 更多厂商规则
 - 硬件监控集成（nvme-cli, sg3_utils）

 ## v1.2
 - 持续监控模式（定时采集 SMART）
 - 趋势分析 & 预测
 - REST API

 ## v2.0
 - 远程管理
 - 数据库存储历史数据
 - Web Dashboard
 - 告警系统
 - 多语言支持
