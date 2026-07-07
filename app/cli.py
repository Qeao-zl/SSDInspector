"""SSD Inspector Pro - CLI."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional, Sequence

from app.models import RiskLevel, SmartData
from app.utils import find_smartctl, read_file, run_smartctl_a, run_smartctl_x, run_smartctl_json, setup_logging


def parse_args(args=None):
    p = argparse.ArgumentParser(prog="ssd-inspector", description="SSD Inspector Pro")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--file", "-f", type=Path, help="Analyze a smartctl output file")
    g.add_argument("--dir", "-d", type=Path, help="Batch analyze directory")
    g.add_argument("--device", "-D", type=str, help="Run smartctl on device")
    g.add_argument("--stdin", action="store_true", help="Read from stdin")
    p.add_argument("--format", type=str, default="txt", choices=["html", "txt", "json", "pdf", "all"])
    p.add_argument("--output-dir", type=Path, default=Path("reports"))
    p.add_argument("--verbose", "-v", action="store_true")
    p.add_argument("--gui", action="store_true")
    p.add_argument("--version", "-V", action="version", version="SSD Inspector Pro v1.0.0")
    return p.parse_args(args)


def run_cli(args=None):
    parsed = parse_args(args)
    setup_logging("DEBUG" if parsed.verbose else "INFO")
    if parsed.gui:
        return _run_gui()
    data_list = []
    if parsed.file:
        data_list = [_load_file(parsed.file)]
    elif parsed.dir:
        data_list = _load_dir(parsed.dir)
    elif parsed.device:
        data_list = [_load_device(parsed.device)]
    elif parsed.stdin or not sys.stdin.isatty():
        data_list = [_load_text(sys.stdin.read())]
    else:
        print("Error: specify --file, --dir, --device, or pipe"); return 1
    if not data_list:
        return 1
    from app.analyzer import Analyzer
    results = Analyzer().batch_analyze(data_list)
    _output(data_list, results, parsed)
    return 2 if any(r.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL) for r in results) else 0


def _load_file(path):
    from app.parser import parse_smartctl_output
    data = parse_smartctl_output(read_file(path))
    print(f"Loaded: {data.device_info.summary()}")
    return data


def _load_dir(dir_path):
    from app.parser import parse_smartctl_output
    results = []
    for f in sorted(dir_path.iterdir()):
        if f.is_file() and f.suffix in (".txt", ".json", ".log", ""):
            try:
                results.append(parse_smartctl_output(read_file(f)))
            except Exception:
                pass
    return results


def _load_device(device):
    from app.parser import parse_smartctl_output
    if not find_smartctl():
        print("smartctl not found"); sys.exit(1)
    r = run_smartctl_a(device)
    if r.returncode != 0:
        print(f"smartctl error: {r.stderr[:200]}"); sys.exit(1)
    return parse_smartctl_output(r.stdout)


def _load_text(text):
    from app.parser import parse_smartctl_output
    return parse_smartctl_output(text)


def _output(data_list, results, parsed):
    from app.report import HtmlReportGenerator, JsonReportGenerator, TxtReportGenerator
    out = parsed.output_dir or Path("reports")
    out.mkdir(parents=True, exist_ok=True)
    pairs = list(zip(data_list, results))
    if parsed.format in ("html", "all"):
        HtmlReportGenerator(out).batch_generate(pairs, out)
    if parsed.format in ("txt", "all"):
        TxtReportGenerator(out).batch_generate(pairs, out)
    if parsed.format in ("json", "all"):
        JsonReportGenerator(out).batch_generate(pairs, out)
    if parsed.format == "pdf":
        try:
            from app.report import PdfReportGenerator
            PdfReportGenerator(out).batch_generate(pairs, out)
        except ImportError:
            print("PDF requires WeasyPrint")
    for i, r in enumerate(results):
        print(f"[{i+1}/{len(results)}] {r.summary}")


def _run_gui():
    try:
        from app.gui import run_gui
        return run_gui()
    except ImportError as e:
        print(f"GUI: {e}"); return 1


__all__ = ["run_cli", "parse_args"]
