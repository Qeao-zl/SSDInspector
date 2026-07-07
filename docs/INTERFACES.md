 # Module APIs

 ## parser.py

 ```python
 def parse_smartctl_a(text: str) -> SmartData
 def parse_smartctl_x(text: str) -> SmartData
 def parse_smartctl_json(text: str) -> SmartData
 def parse_smartctl_auto(text: str) -> SmartData
 def detect_interface_type(text: str) -> InterfaceType
 ```

 ## analyzer.py

 ```python
 class Analyzer:
     def __init__(self, rule_registry: RuleRegistry)
     def analyze(self, data: SmartData) -> AnalysisResult
     def batch_analyze(self, data_list: list[SmartData]) -> list[AnalysisResult]
 ```

 ## score.py

 ```python
 def calculate_score(evidence: list[Evidence], data: SmartData) -> ScoreResult
 def risk_level_from_score(score: int, max_score: int) -> RiskLevel
 def confidence_from_evidence(evidence: list[Evidence]) -> float
 ```

 ## report.py

 ```python
 class ReportGenerator(ABC):
     def generate(data: SmartData, result: AnalysisResult, output: Path) -> Path
     def batch_generate(data_list: list[tuple[SmartData, AnalysisResult]], output_dir: Path) -> list[Path]

 class HtmlReportGenerator(ReportGenerator): ...
 class TxtReportGenerator(ReportGenerator): ...
 class JsonReportGenerator(ReportGenerator): ...
 class PdfReportGenerator(ReportGenerator): ...
 ```

 ## cli.py

 ```python
 def run_cli(args: list[str] | None = None)
 def parse_args(args: list[str]) -> argparse.Namespace
 ```

 ## utils.py

 ```python
 def find_smartctl() -> Path | None
 def run_smartctl(device: str, options: list[str]) -> subprocess.CompletedProcess
 def setup_logging(level: str = "INFO")
 def detect_vendor(model_name: str) -> str | None
 def read_file(path: Path) -> str
 def write_report(path: Path, content: str)
 ```

 ## main.py

 ```python
 def main()
 # CLI: python -m app.main --file smartctl_output.txt
 # GUI: python -m app.main --gui
 ```
