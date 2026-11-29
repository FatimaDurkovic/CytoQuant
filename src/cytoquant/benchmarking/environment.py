"""Record the computational environment for every run (reproducibility)."""
from __future__ import annotations

import importlib.metadata as md
import platform
import subprocess
from pathlib import Path

import psutil

PACKAGES = ["numpy", "scipy", "scikit-image", "opencv-python-headless", "pandas", "tifffile", "imageio"]


def _git(args: list[str], cwd: Path) -> str:
    try:
        return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


def snapshot(repo_root: Path) -> dict:
    versions = {}
    for p in PACKAGES:
        try:
            versions[p] = md.version(p)
        except md.PackageNotFoundError:
            versions[p] = None
    commit = _git(["rev-parse", "HEAD"], repo_root) or "no-commit"
    dirty = bool(_git(["status", "--porcelain", "--", "src", "configs", "scripts"], repo_root))
    return {
        "python": platform.python_version(),
        "os": platform.platform(),
        "cpu": platform.processor(),
        "logical_cpus": psutil.cpu_count(logical=True),
        "ram_gb": round(psutil.virtual_memory().total / 1e9, 1),
        "packages": versions,
        "git_commit": commit,
        "git_code_uncommitted_changes": dirty,
    }
