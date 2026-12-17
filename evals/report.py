"""Turn per-case results into a short markdown report."""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean, median


def summarise(rows: list[dict]) -> dict:
    buggy = [r for r in rows if r["has_bug"] and r["error"] is None]
    clean = [r for r in rows if not r["has_bug"] and r["error"] is None]
    judged = [r for r in rows if r.get("usefulness") is not None]
    ok = [r for r in rows if r["error"] is None]
    return {
        "cases": len(rows),
        "errors": sum(1 for r in rows if r["error"] is not None),
        "catch_rate": mean(r["caught"] for r in buggy) if buggy else None,
        "false_alarms_per_review": mean(r["false_alarms"] for r in ok) if ok else None,
        "clean_with_false_alarm": (
            mean(r["false_alarms"] > 0 for r in clean) if clean else None
        ),
        "usefulness": mean(r["usefulness"] for r in judged) if judged else None,
        "noise": mean(r["noise"] for r in judged) if judged else None,
        "median_seconds": median(r["seconds"] for r in ok) if ok else None,
        "total_cost_usd": sum(r["cost_usd"] for r in rows),
    }


def _fmt(value, kind: str = "") -> str:
    if value is None:
        return "n/a"
    if kind == "pct":
        return f"{value:.0%}"
    if kind == "usd":
        return f"${value:.4f}"
    if kind == "s":
        return f"{value:.1f}s"
    return f"{value:.2f}"


def to_markdown(runs: dict[str, dict]) -> str:
    """runs maps a label (prompt and model) to its summary."""
    labels = list(runs)
    lines = [
        "| Metric | " + " | ".join(labels) + " |",
        "|---|" + "---|" * len(labels),
    ]
    metrics = [
        ("Cases", "cases", ""),
        ("Errors", "errors", ""),
        ("Catch rate (buggy diffs)", "catch_rate", "pct"),
        ("False alarms per review", "false_alarms_per_review", ""),
        ("Clean diffs with a false alarm", "clean_with_false_alarm", "pct"),
        ("Judge: usefulness (1 to 5)", "usefulness", ""),
        ("Judge: noise (1 to 5, higher is less noise)", "noise", ""),
        ("Median time per review", "median_seconds", "s"),
        ("Total cost", "total_cost_usd", "usd"),
    ]
    for title, key, kind in metrics:
        cells = []
        for label in labels:
            v = runs[label][key]
            cells.append(str(v) if kind == "" and isinstance(v, int) else _fmt(v, kind))
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def write(out_dir: Path, label: str, rows: list[dict]) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{label}.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    summary = summarise(rows)
    (out_dir / f"{label}.summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary
