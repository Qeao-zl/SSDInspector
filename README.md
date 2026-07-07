 # SSD Inspector Pro

 企业级 SSD 检测分析平台 | Enterprise SSD Inspection Platform

 ## 简介 | Introduction

 SSD Inspector Pro 是一款面向企业级和生产环境的 SSD 检测分析平台。
 它不满足于像 CrystalDiskInfo 或 smartctl 那样仅展示 SMART 原始数据，
 而是进一步推理——判断一块 SSD 是否存在隐藏风险，是否被清零、翻新、修改固件。

 SSD Inspector Pro is an enterprise-grade SSD inspection and analysis platform.
 It goes beyond simply displaying raw SMART data like CrystalDiskInfo or smartctl,
 and provides risk analysis, reset detection, refurbishment detection, and purchase recommendations.

 ## 功能特性 | Features

 - **SMART 解析**: 支持 smartctl -a / -x / --json 输出解析 (SATA / SAS / NVMe)
 - **清零检测**: 检测 SMART 数据是否被人为重置
 - **翻新检测**: 检测固件和序列号异常
 - **磨损评估**: 基于 Wear_Leveling_Count 等属性评估剩余寿命
 - **温度监控**: 统一的温度来源，避免不同解析路径的数值偏差
 - **数据流验证**: `--debug` 模式下输出全链路数据流追踪
 - **报告生成**: HTML / TXT / JSON
 - **GUI 界面**: 基于浏览器的 Web GUI，零外部依赖
 - **CLI 界面**: 命令行批量分析

 ## 快速开始 | Quick Start

 ### 依赖 | Requirements

 - Python 3.12+
 - smartmontools (smartctl 命令行工具)

 ### 安装 | Install

 ```bash
 pip install -r requirements.txt
 ```

 ### 使用示例 | Usage

 ```bash
 # CLI 模式
 python -m app.main --file sample.txt
 python -m app.main --device /dev/sda

 # GUI 模式
 python -m app.main --gui

 # 调试模式（查看数据流）
 python -m app.main --file sample.txt --debug

 # 查看版本
 python -m app.main --version
 ```

 ## 项目结构 | Project Structure

 ```
 SSD-select/
   app/
     main.py         入口
     models.py       数据模型
     parser.py       smartctl 解析器
     analyzer.py     分析引擎
     score.py        评分系统
     report.py       报告生成
     cli.py          命令行接口
     gui.py          Web GUI
     rules/          规则引擎（插件化）
       generic.py    通用规则
       samsung.py    Samsung 专用规则
       intel.py      Intel 专用规则
   docs/             架构文档
   tests/            单元测试
 ```

 ## 技术架构 | Architecture

 - **分层架构**: GUI/CLI → Analyzer → Parser/Models，单向依赖
 - **插件化规则引擎**: 新增厂商只需添加 `rules/vendor.py` + `@RuleRegistry.register()`
 - **强类型数据模型**: 所有数据使用 Python dataclass，支持 SATA/SAS/NVMe
 - **统一的温度来源**: DeviceStatistics.temperature_current 为唯一温度入口
 - **统一的寿命计算**: remaining_life_percent() 为唯一剩余寿命入口

 ## 厂商规则 | Vendor Rules

 | 厂商 | 规则文件 | 状态 |
 |------|----------|------|
 | Samsung | `app/rules/samsung.py` | ✅ 已完成 |
 | Intel | `app/rules/intel.py` | ✅ 已完成 |
 | Micron | `app/rules/micron.py` | 📝 待完善 |
 | Western Digital | `app/rules/wd.py` | 📝 待完善 |
 | Kioxia | - | ⏳ 计划中 |
 | SK hynix | - | ⏳ 计划中 |

 ## 数据流验证 | Data Flow Verification

 使用 `--debug` 模式可以查看完整的 SMART 数据流：

 ```bash
 python -m app.main --file sample.txt --debug
 ```

 输出示例：
 ```
 [DEBUG] Raw attr lines: 27
 [DEBUG] Parser attrs: 22
 [DEBUG] Model attrs: 22
 [DEBUG] Rule attrs: 22
 [DEBUG] Temperature: 29C
 [DEBUG] Life: 96%
 ```

 ## 许可证 | License

 MIT License
