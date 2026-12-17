"""Command line entry point.

  python -m evals.cli --prompt prompts/review_v1.md --prompt prompts/review_v2.md
  python -m evals.cli --fake   # offline dry run, no API calls
"""

from __future__ import annotations

import argparse
import random
from datetime import datetime
from pathlib import Path

from .dataset import Case, load_cases
from .report import to_markdown, write
from .reviewer import Finding, Review, ReviewRun
from .scorers import JudgeRun, JudgeScore, catch_check, judge


def fake_review(case: Case, rng: random.Random) -> ReviewRun:
    """Stand-in reviewer for testing the pipeline without an API key."""
    findings = []
    if case.known_issue and rng.random() < 0.7:
        i = case.known_issue
        findings.append(Finding(file=i.file, line=i.line, severity="bug", description=i.summary))
    if rng.random() < 0.3:
        findings.append(Finding(file="somewhere.py", line=1, severity="risk", description="made up"))
    return ReviewRun(Review(findings=findings), "fake", 0, 0, 0.0, 0.0)


def run_one(label, prompt_text, cases, args, client, rng) -> list[dict]:
    rows = []
    for case in cases:
        if args.fake:
            rr = fake_review(case, rng)
        else:
            from .reviewer import review_diff

            rr = review_diff(client, case.diff, prompt_text, model=args.model, effort=args.effort)
        row = {
            "case": case.id,
            "has_bug": case.known_issue is not None,
            "model": rr.model,
            "seconds": rr.seconds,
            "cost_usd": rr.cost_usd,
            "error": rr.error,
            "caught": None,
            "false_alarms": None,
            "usefulness": None,
            "noise": None,
            "findings": [f.model_dump() for f in rr.review.findings] if rr.review else [],
        }
        if rr.review is not None:
            cr = catch_check(case, rr.review)
            row["caught"], row["false_alarms"] = cr.caught, cr.false_alarms
            if not args.no_judge:
                jr = (
                    JudgeRun(JudgeScore(usefulness=3, usefulness_reason="fake",
                                        noise=3, noise_reason="fake"), 0.0)
                    if args.fake
                    else judge(client, case, rr.review, model=args.judge_model)
                )
                row["cost_usd"] += jr.cost_usd
                if jr.score:
                    row["usefulness"], row["noise"] = jr.score.usefulness, jr.score.noise
        rows.append(row)
        status = "error" if row["error"] else ("caught" if row["caught"] else "missed" if row["has_bug"] else "clean")
        print(f"  {case.id}: {status}")
    return rows


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Evaluate an AI code reviewer on known bugs.")
    p.add_argument("--cases", default="data/cases.jsonl")
    p.add_argument("--prompt", action="append", help="review prompt file; repeat to compare")
    p.add_argument("--model", default="claude-opus-5-5")
    p.add_argument("--judge-model", default="claude-opus-5-5")
    p.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    p.add_argument("--no-judge", action="store_true", help="skip the Claude judge (cheaper)")
    p.add_argument("--fake", action="store_true", help="offline dry run, no API calls")
    p.add_argument("--out", default="results")
    args = p.parse_args(argv)

    prompts = args.prompt or ["prompts/review_v1.md"]
    cases = load_cases(args.cases)
    client = None
    if not args.fake:
        import anthropic

        client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY or an `ant auth login` profile
    rng = random.Random(0)

    out_dir = Path(args.out) / datetime.now().strftime("%Y%m%d-%H%M%S")
    summaries = {}
    for prompt_path in prompts:
        label = f"{Path(prompt_path).stem}__{'fake' if args.fake else args.model}"
        print(f"{label} on {len(cases)} cases")
        rows = run_one(label, Path(prompt_path).read_text(), cases, args, client, rng)
        summaries[label] = write(out_dir, label, rows)

    report = to_markdown(summaries)
    (out_dir / "report.md").write_text(report)
    print()
    print(report)
    print(f"Saved to {out_dir}")


if __name__ == "__main__":
    main()
