"""Portões de qualidade dos specs TypeScript: política (AST), tsc e Playwright."""
import json
import subprocess
from pathlib import Path

from .config import ROOT

NODE_MODULES = ROOT / "node_modules"


def _node(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["node", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=180)


def policy(path: Path, ids: list[str], previous: Path | None = None) -> list[str]:
    args = [str(ROOT / "tools" / "check_spec.mjs"), str(path), ",".join(ids)]
    proc = _node(*args, *([str(previous)] if previous else []))
    if proc.returncode:
        raise RuntimeError(f"check_spec falhou: {proc.stderr}")
    return json.loads(proc.stdout)


def typecheck(path: Path) -> list[str]:
    proc = _node(str(NODE_MODULES / "typescript" / "bin" / "tsc"), "-p", "tsconfig.json",
                 "--pretty", "false")
    return [line for line in proc.stdout.splitlines() if path.name in line]


def loadable(path: Path) -> list[str]:
    proc = _node(str(NODE_MODULES / "@playwright" / "test" / "cli.js"), "test", path.name,
                 "--list", "--reporter=list")
    return [] if proc.returncode == 0 else [(proc.stdout + proc.stderr)[-3000:]]
