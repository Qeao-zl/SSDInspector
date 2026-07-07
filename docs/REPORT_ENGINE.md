 # Report Engine Design

 ## 输出格式

 | 格式 | 技术选型 | 用途 |
 |------|----------|------|
 | HTML | Jinja2 + 自定义 CSS | 可读报告，含图表渲染 |
 | TXT | 纯文本模板 | 快速查看 |
 | JSON | json.dumps | 程序接口 |
 | PDF | WeasyPrint (HTML→PDF) | 正式文档 |

 ## ReportGenerator 接口

 ```python
 class ReportGenerator(ABC):
     @abstractmethod
     def generate(self, data: SmartData, result: AnalysisResult, output: Path) -> Path:
         ...
 ```

 ## 报告结构

 所有格式共享同一数据来源：
 - 设备摘要
 - SMART 属性表格（标记异常属性）
 - 风险分析结果
 - 证据列表（按严重性排序）
 - 评分详情
 - 检查清单（清零/翻新/固件/磨损/寿命）

 ## 模板路径

 - `assets/templates/html/` — HTML 模板
 - `assets/templates/txt/` — TXT 模板
 - `assets/css/` — CSS 样式
 - `assets/favicon.ico` — 图标

 ## 批量报告

 ReportGenerator.batch_generate() 支持多设备输入，
 生成合并报告（HTML 分页/JSON 数组/ZIP 压缩）。
