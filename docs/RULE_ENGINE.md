 # Rule Engine Architecture

 ## 设计目标

 - 新增厂商只需添加一个 Python 文件，不修改任何现有代码。
 - 规则模块自包含：一个规则类负责识别、校验、证据收集。
 - 通用规则适用于所有 SSD，厂商规则只在匹配时加载。

 ## RuleRegistry

 ```python
 class RuleRegistry:
     _rules: dict[str, type[BaseRule]] = {}
     
     @classmethod
     def register(cls, vendor: str | None = None):
         """装饰器：注册规则类。vendor=None 表示通用规则。"""
     
     @classmethod
     def get_rules(cls, vendor: str | None) -> list[type[BaseRule]]:
         """获取匹配的规则类列表。"""
     
     @classmethod
     def discover(cls):
         """扫描 rules/ 目录自动导入。"""
 ```

 ## BaseRule 接口

 ```python
 class BaseRule(ABC):
     vendor: ClassVar[str | None] = None  # None = generic
     
     @abstractmethod
     def evaluate(self, data: SmartData) -> list[Evidence]:
         ...
     
     @classmethod
     def matches(cls, data: SmartData) -> bool:
         """判断是否应应用此规则。全缺省返回 True（通用规则）。"""
         return True
 ```

 ## 证据链

 每个 Evidence 包含：
 - 来源规则名称
 - 严重级别（INFO/WARNING/RISK/CRITICAL）
 - 人类可读的描述
 - 详细数据
 - 关联的 SMART 属性

 分析引擎聚合所有 Evidence，综合判断：
 - Reset 检测：多个证据叠加
 - 翻新检测：多个证据叠加
 - 置信度：基于证据数量和严重性

 ## 规则执行顺序

 1. 通用规则 (generic.py) — 始终执行
 2. 厂商规则 — 仅当 DeviceInfo.vendor 匹配时执行
 3. 所有证据合并后统一评分
