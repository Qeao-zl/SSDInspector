 # Architecture Overview

 ## 设计原则

 - **分层架构**：展示层（GUI/CLI）→ 业务层（Analyzer/Report）→ 数据层（Parser/Models）
 - **单向依赖**：GUI 依赖业务层，业务层依赖数据层。反向不可见。
 - **插件化规则**：每家厂商的分析规则是独立模块，新增厂商只需添加一条规则文件。
 - **强类型**：所有数据有明确的 Python 类型，编译时即可发现不匹配。
 - **无全局状态**：所有组件通过构造函数注入依赖。

 ## 架构分层

 ```
 ┌─────────────────────────────────────────────────────┐
 │                   Presentation                      │
 │   gui.py (PySide6)          cli.py (argparse)      │
 └──────────────────────┬──────────────────────────────┘
                        │ 调用
 ┌──────────────────────▼──────────────────────────────┐
 │                   Business Layer                    │
 │   analyzer.py     score.py     report.py            │
 │   rules/generic.py  rules/samsung.py  rules/*.py   │
 └──────────────────────┬──────────────────────────────┘
                        │ 读取
 ┌──────────────────────▼──────────────────────────────┐
 │                   Data Layer                        │
 │   parser.py      models.py     utils.py             │
 │   smartctl 输出 → 强类型 Model                       │
 └─────────────────────────────────────────────────────┘
 ```

 ## 模块依赖图

 ```
 main.py
   ├── cli.py  →  analyzer.py, report.py
   ├── gui.py  →  analyzer.py, report.py
 analyzer.py
   ├── parser.py (解析 smartctl 输出 → models)
   ├── rules/   (各厂商规则)
   └── score.py
 report.py
   ├── models.py
   └── utils.py (模板渲染)
 parser.py
   └── models.py
 utils.py
   └── 无项目内依赖
 ```

 ## 关键设计决策

 1. **Parser 无厂商逻辑**：parser.py 只做通用格式解析，vendor-specific 属性在 rules/ 中识别。
 2. **Rule 插件化**：通过 RuleRegistry 自动发现和注册规则，analyzer.py 不直接引用任何厂商模块。
 3. **报告引擎模板化**：HTML 使用 Jinja2 模板，JSON/TXT 使用序列化器，PDF 使用 WeasyPrint。
 4. **GUI 零业务逻辑**：gui.py 只做布局和事件绑定，所有分析调用委托给 analyzer.py。
 5. **跨平台兼容**：smartctl 自动发现通过 `shutil.which` 实现，路径处理使用 `pathlib`。
 6. **厂商规则隔离**：每个厂商的规则是独立类，通过 @RuleRegistry.register() 装饰器注册。
