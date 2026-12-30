"""Allure (gráficos e tempos) + matriz de rastreabilidade e cobertura."""
import html
import json
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

from .config import ARTIFACTS, ROOT

VERSIONS = ROOT / "versions"


def latest_version_dir() -> Path:
    """Devolve a pasta versions/v.N com a numeração mais alta (v.10 > v.9)."""
    found = []
    if VERSIONS.is_dir():
        for path in VERSIONS.iterdir():
            match = re.fullmatch(r"v\.(\d+(?:\.\d+)*)", path.name, re.IGNORECASE)
            if path.is_dir() and match:
                found.append((tuple(map(int, match[1].split("."))), path))
    if not found:
        raise RuntimeError(f"Nenhuma pasta de versão (v.N) encontrada em {VERSIONS}")
    return max(found)[1]


def mirror(source: Path, target: Path) -> None:
    """Substitui target por uma cópia atual de source."""
    if not source.is_dir():
        raise RuntimeError(f"Pasta não encontrada: {source}")
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)


def coverage(results: list[dict]) -> dict:
    total = len(results)
    executed = sum(r["status"] != "not-run" for r in results)
    passed = sum(r["status"] == "passed" for r in results)
    pct = lambda n: round(100 * n / total, 1) if total else 0.0
    return {"total": total, "executed": executed, "passed": passed,
            "execution_coverage": pct(executed), "pass_rate": pct(passed)}


def render(state: dict) -> str:
    esc = lambda v: html.escape(str(v))
    summary = coverage(state["results"])
    issues = defaultdict(list)
    for r in state["results"]:
        issues[r["issue"]].append(r)

    def table(head, rows):
        cells = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>" for row in rows)
        return "<table><tr>" + "".join(f"<th>{h}</th>" for h in head) + f"</tr>{cells}</table>"

    def bar(label, value):
        return (f"<p>{label}: {value}%</p><div style='background:#ddd'>"
                f"<div style='width:{value}%;height:14px;background:#2e8b57'></div></div>")

    return (
        "<!doctype html><meta charset='utf-8'><title>Jira Coverage</title>"
        "<style>body{font-family:sans-serif;max-width:960px;margin:2em auto}"
        "table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:6px}</style>"
        "<h1>Traceability and Coverage of Requirements</h1>"
        + bar("Jira Cases Executed", summary["execution_coverage"])
        + bar("Pass rate", summary["pass_rate"])
        + "<h2>By Issue</h2>"
        + table(["Issue", "Cases", "PASS", "Time (s)"],
                [[k, len(v), sum(r["status"] == "passed" for r in v),
                  round(sum(r["duration"] for r in v) / 1000, 2)] for k, v in issues.items()])
        + "<h2>Test Cases</h2>"
        + table(["Test Case", "Summary", "Status", "Time Effort(s)"],
                [[r["id"], r["title"], r["status"], round(r["duration"] / 1000, 2)]
                 for r in state["results"]])
        + "<h2>Evolution by TRIES</h2>"
        + table(["TRIES", "Pass rate %"],
                [[h["attempt"], round(h["pass_rate"], 1)] for h in state["history"]]))


def build(state: dict) -> str:
    version = latest_version_dir()
    results_dir = version / "allure-results"
    target = version / "allure-report"

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS / "metrics.json").write_text(json.dumps(
        {**coverage(state["results"]), "history": state["history"]}, indent=2), encoding="utf-8")
    mirror(ARTIFACTS, version / ARTIFACTS.name)
    mirror(ROOT / "allure-results", results_dir)

    if target.exists():
        shutil.rmtree(target)
    cli = ROOT / "node_modules" / "allure" / "cli.js"
    proc = subprocess.run(["node", str(cli), "generate", str(results_dir), "--output", str(target)],
                          cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=300)
    if proc.returncode:
        raise RuntimeError(f"Allure falhou:\n{proc.stdout}{proc.stderr}")

    # Escrito depois do generate para não ser apagado por ele.
    target.mkdir(exist_ok=True)
    (target / "coverage.html").write_text(render(state), encoding="utf-8")
    return str(target)