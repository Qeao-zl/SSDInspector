"""SSD Inspector Pro - Report engine."""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.models import AnalysisResult, Evidence, EvidenceSeverity, Report, ReportFormat, SmartData
from app.utils import sanitize_filename

logger = logging.getLogger(__name__)


class ReportGenerator(ABC):
    def __init__(self, output_dir=None):
        self.output_dir = output_dir or Path("reports")

    @abstractmethod
    def generate(self, data, result, output_dir=None):
        ...

    def batch_generate(self, pairs, output_dir=None):
        return [self.generate(d, r, output_dir) for d, r in pairs]


class TxtReportGenerator(ReportGenerator):
    def generate(self, data, result, output_dir=None):
        out = Path(self.output_dir if not output_dir else output_dir)
        out.mkdir(parents=True, exist_ok=True)
        dev = data.device_info
        lines = [
            "=" * 70, "  SSD Inspector Pro v1.0 - Analysis Report", "=" * 70,
            f"  Model: {dev.vendor} {dev.model_name}", f"  Serial: {dev.serial_number}",
            f"  Firmware: {dev.firmware_version}", f"  Interface: {dev.interface_type.value}",
            f"  Capacity: {dev.capacity_gib():.1f} GiB", "=" * 70, "",
            f"  Risk: {result.risk_level.value}  Score: {result.score.total_score}/{result.score.max_score}",
            f"  Confidence: {result.confidence_score:.1f}%",
            f"  Life: {result.remaining_life:.1f}%" if result.remaining_life is not None else "  Life: N/A",
            f"  Reset: {'Yes' if result.reset_detected else 'No'}  Refurb: {'Yes' if result.refurbish_detected else 'No'}",
            "", "-" * 70, "  Summary", "-" * 70, f"  {result.summary}", "",
            "-" * 70, f"  Evidence ({len(result.evidence)})", "-" * 70,
        ]
        for ev in result.evidence:
            lines.extend([f"  [{ev.severity.value}] {ev.rule_name}", f"    {ev.message}", f"    {ev.detail}", ""])
        lines.extend(["", "=" * 70, f"  Generated: {datetime.now().isoformat()}", "=" * 70])
        path = out / f"{sanitize_filename(dev.serial_number)}.txt"
        path.write_text("\n".join(lines), encoding="utf-8")
        return path


class JsonReportGenerator(ReportGenerator):
    def generate(self, data, result, output_dir=None):
        out = Path(self.output_dir if not output_dir else output_dir)
        out.mkdir(parents=True, exist_ok=True)
        dev = data.device_info
        rd = {
            "tool": "SSD Inspector Pro", "version": "1.0.0",
            "generated_at": datetime.now().isoformat(),
            "device": {"model": dev.model_name, "serial": dev.serial_number, "firmware": dev.firmware_version,
                       "vendor": dev.vendor, "interface": dev.interface_type.value,
                       "capacity_bytes": dev.capacity_bytes, "capacity_gib": round(dev.capacity_gib(), 1)},
            "analysis": {"risk_level": result.risk_level.value, "total_score": result.score.total_score,
                         "max_score": result.score.max_score, "confidence": round(result.confidence_score, 1),
                         "remaining_life_pct": round(result.remaining_life, 1) if result.remaining_life is not None else None,
                         "verified": result.verified, "reset_detected": result.reset_detected,
                         "refurbish_detected": result.refurbish_detected, "firmware_modified": result.firmware_modified},
            "evidence": [{"severity": e.severity.value, "rule": e.rule_name, "message": e.message, "detail": e.detail}
                        for e in result.evidence],
            "attributes": [{"id": a.id, "name": a.name, "normalized": a.normalized, "worst": a.worst,
                            "threshold": a.threshold, "raw": a.raw, "failing": a.is_critical()}
                          for a in sorted(data.attributes.values(), key=lambda x: x.id)],
        }
        path = out / f"{sanitize_filename(dev.serial_number)}.json"
        path.write_text(json.dumps(rd, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        return path


class HtmlReportGenerator(ReportGenerator):
    def generate(self, data, result, output_dir=None):
        out = Path(self.output_dir if not output_dir else output_dir)
        out.mkdir(parents=True, exist_ok=True)
        dev = data.device_info
        rc = {"LOW": "#27ae60", "MEDIUM": "#f39c12", "HIGH": "#e67e22", "CRITICAL": "#e74c3c", "Unknown": "#95a5a6"}
        color = rc.get(result.risk_level.value, "#95a5a6")
        evr = "\n".join(f"<tr><td>{e.severity.value}</td><td>{e.rule_name}</td><td>{e.message}</td><td>{e.detail}</td></tr>" for e in result.evidence)
        ar = "\n".join(f"<tr{' class=fail' if a.is_critical() else ''}><td>{a.id}</td><td>{a.name}</td><td>{a.normalized}</td><td>{a.worst}</td><td>{a.threshold or '-'}</td><td>{a.raw:,}</td><td>{'FAIL' if a.is_critical() else 'OK'}</td></tr>" for a in sorted(data.attributes.values(), key=lambda x: x.id))
        nv = f"{result.remaining_life:.1f}%" if result.remaining_life is not None else "N/A"
        html = f"""<!DOCTYPE html><html lang=en><meta charset=utf-8><title>SSD Inspector Pro - {dev.summary()}</title>
<style>body{{font-family:sans-serif;max-width:1200px;margin:auto;padding:20px;background:#f5f6fa;color:#2c3e50}}
table{{width:100%;border-collapse:collapse;background:#fff;margin:15px 0}}
th,td{{padding:10px;text-align:left;border-bottom:1px solid #ddd}}th{{background:#34495e;color:#fff}}
.bdg{{display:inline-block;padding:8px 20px;border-radius:20px;font-weight:bold;font-size:1.2em;background:{color};color:#fff}}
.grd{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:15px;margin:20px 0}}
.crd{{background:#fff;padding:20px;border-radius:8px;box-shadow:0 2px 5px rgba(0,0,0,.1)}}.fail{{background:#fde8e8}}</style>
<h1>SSD Inspector Pro</h1><p>{dev.vendor} {dev.model_name} - {dev.serial_number}</p>
<div class=bdg>{result.risk_level.value} RISK</div>
<div class=grd><div class=crd><h3>Device</h3><p>Firmware: {dev.firmware_version}</p><p>{dev.interface_type.value}</p><p>{dev.capacity_gib():.1f} GiB</p></div>
<div class=crd><h3>Analysis</h3><p>Score: {result.score.total_score}/{result.score.max_score}</p><p>Confidence: {result.confidence_score:.1f}%</p><p>Life: {nv}</p></div>
<div class=crd><h3>Checks</h3><p>Verified: {'Yes' if result.verified else 'No'}</p><p>Reset: {'Yes' if result.reset_detected else 'No'}</p><p>Refurb: {'Yes' if result.refurbish_detected else 'No'}</p></div></div>
<h2>Summary</h2><p>{result.summary}</p>
<h2>Evidence ({len(result.evidence)})</h2><table><tr><th>Severity</th><th>Rule</th><th>Message</th><th>Detail</th></tr>{evr}</table>
<h2>SMART ({len(data.attributes)})</h2><table><tr><th>ID</th><th>Name</th><th>Val</th><th>Worst</th><th>Thr</th><th>Raw</th><th>Status</th></tr>{ar}</table>
<p style=text-align:center;color:#95a5a6>{datetime.now().isoformat()}</p>"""
        path = out / f"{sanitize_filename(dev.serial_number)}.html"
        path.write_text(html, encoding="utf-8")
        return path


class PdfReportGenerator(ReportGenerator):
    def generate(self, data, result, output_dir=None):
        raise ImportError("PDF requires WeasyPrint")


__all__ = ["ReportGenerator", "HtmlReportGenerator", "TxtReportGenerator", "JsonReportGenerator", "PdfReportGenerator"]
