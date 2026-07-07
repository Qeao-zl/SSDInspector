"""SSD Inspector Pro utility functions."""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Sequence


def find_smartctl() -> Optional[Path]:
    which = shutil.which("smartctl")
    if which:
        return Path(which)
    windows_paths = [
        Path("C:/Program Files/smartmontools/bin/smartctl.exe"),
        Path("C:/Program Files (x86)/smartmontools/bin/smartctl.exe"),
    ]
    for p in windows_paths:
        if p.exists():
            return p
    return None


def run_smartctl(device: str, options: Optional[Sequence[str]] = None, timeout: int = 30) -> subprocess.CompletedProcess:
    smartctl = find_smartctl()
    if smartctl is None:
        raise FileNotFoundError("smartctl not found. Install smartmontools.")
    cmd: List[str] = [str(smartctl)]
    if options:
        cmd.extend(options)
    cmd.append(device)
    logger = logging.getLogger(__name__)
    logger.info("Running: %s", " ".join(cmd))
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def run_smartctl_a(device: str) -> subprocess.CompletedProcess:
    return run_smartctl(device, ["-a"])


def run_smartctl_x(device: str) -> subprocess.CompletedProcess:
    return run_smartctl(device, ["-x"])


def run_smartctl_json(device: str) -> subprocess.CompletedProcess:
    return run_smartctl(device, ["--json", "-a"])


def setup_logging(level: str = "INFO", log_file: Optional[Path] = None) -> None:
    handlers: List[logging.Handler] = [logging.StreamHandler(sys.stderr)]
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(str(log_file), encoding="utf-8"))
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=handlers,
        force=True,
    )


def read_file(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def write_file(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def write_json(path: Path, data: object) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return path


def sanitize_filename(name: str) -> str:
    keep = (" ", "_", "-")
    return "".join(c if c.isalnum() or c in keep else "_" for c in name).strip()


def ensure_reports_dir(subdir: str = "") -> Path:
    base = Path("reports")
    if subdir:
        base = base / subdir
    base.mkdir(parents=True, exist_ok=True)
    return base


__all__ = [
    "find_smartctl",
    "run_smartctl",
    "run_smartctl_a",
    "run_smartctl_x",
    "run_smartctl_json",
    "setup_logging",
    "read_file",
    "write_file",
    "write_json",
    "sanitize_filename",
    "ensure_reports_dir",
]
