 # SSD Inspector Pro

 ## 项目目标

 SSD Inspector Pro 是一款面向企业级和生产环境的 SSD 检测分析平台。它不满足于像 CrystalDiskInfo 或 smartctl 那样仅展示 SMART 原始数据，而是进一步**推理**——判断一块 SSD 是否存在隐藏风险，是否被清零、翻新、修改固件，以及是否值得购买或继续使用。

 ## 核心价值

 | 工具 | 能力 |
 |------|------|
 | smartctl / CrystalDiskInfo | 读取并展示 SMART 数据 |
 | SSD Inspector Pro | 读取 → 解析 → 分析 → 推理 → 给出可信结论 |

 ## 解决的问题

 - 二手 SSD 交易中，卖家是否曾清零 SMART？
 - 硬盘是否存在固件刷写或翻新痕迹？
 - 厂商属性是否自洽？NAND 写入 vs 主机写入是否合理？
 - 磨损程度与声称的使用量是否匹配？
 - 当前剩余寿命评估。
 - 具体风险来自哪些证据？

 ## 版本

 v1.0 — 初始版本。支持 smartctl 输出解析、多厂商规则引擎、批量分析、CLI + GUI、HTML/TXT/JSON/PDF 报告生成。

 ## 平台支持

 - Windows
 - Linux x86_64
 - Linux ARM (aarch64)

 同一代码库，跨平台兼容。

 ## 开源协议

 MIT License
