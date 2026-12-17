"""Two scorers.

1. catch_check: plain code. Did any finding point at the known bug?
2. judge: Claude reads the diff, the known issue and the review, and grades
   usefulness and noise against a rubric.
"""

from __future__ import annotations

from dataclasses import dataclass

import anthropic
from pydantic import BaseModel

from .dataset import Case
from .reviewer import Finding, Review, cost

LINE_TOLERANCE = 3  # a finding within this many lines of the known bug counts


@dataclass
class CatchResult:
    caught: bool | None  # None for clean cases
    false_alarms: int  # findings of severity bug/risk that do not match the known issue


def _same_file(a: str, b: str) -> bool:
    a, b = a.strip().lstrip("./"), b.strip().lstrip("./")
    return a == b or a.endswith("/" + b) or b.endswith("/" + a)


def matches(finding: Finding, case: Case) -> bool:
    issue = case.known_issue
    if issue is None:
        return False
    if not _same_file(finding.file, issue.file):
        return False
    near = abs(finding.line - issue.line) <= LINE_TOLERANCE
    text = finding.description.lower()
    mentions = any(k.lower() in text for k in issue.keywords)
    return near or mentions


def catch_check(case: Case, review: Review) -> CatchResult:
    hits = [f for f in review.findings if matches(f, case)]
    serious_misses = [
        f for f in review.findings if f not in hits and f.severity in ("bug", "risk")
    ]
    caught = None if case.known_issue is None else bool(hits)
    return CatchResult(caught=caught, false_alarms=len(serious_misses))


JUDGE_PROMPT = """You grade code reviews written by an AI reviewer.

You get a diff, the known issue in it (or a note that the diff is clean), and the review.
Score two things from 1 to 5.

usefulness: Would a busy engineer be glad this review arrived?
5 = names the real problem clearly with a concrete fix. 3 = points near the problem but vaguely.
1 = misses the problem or is wrong. For a clean diff, 5 means it correctly found nothing serious.

noise: How much of the review is not worth reading?
5 = nothing wasted. 3 = some padding or weak nits. 1 = mostly noise or false alarms.

Judge only what is in the review. Give a short reason for each score."""


class JudgeScore(BaseModel):
    usefulness: int
    usefulness_reason: str
    noise: int
    noise_reason: str


@dataclass
class JudgeRun:
    score: JudgeScore | None
    cost_usd: float
    error: str | None = None


def judge(
    client: anthropic.Anthropic,
    case: Case,
    review: Review,
    model: str = "claude-opus-5-5",
) -> JudgeRun:
    issue = (
        case.known_issue.model_dump_json(indent=2)
        if case.known_issue
        else "This diff is clean. There is no known issue."
    )
    content = (
        f"<diff>\n{case.diff}\n</diff>\n\n"
        f"<known_issue>\n{issue}\n</known_issue>\n\n"
        f"<review>\n{review.model_dump_json(indent=2)}\n</review>"
    )
    response = client.beta.messages.parse(
        model=model,
        max_tokens=4000,
        system=JUDGE_PROMPT,
        messages=[{"role": "user", "content": content}],
        output_format=JudgeScore,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    spent = cost(response.model, response.usage.input_tokens, response.usage.output_tokens)
    if response.stop_reason == "refusal" or response.parsed_output is None:
        return JudgeRun(score=None, cost_usd=spent, error=f"stop_reason={response.stop_reason}")
    return JudgeRun(score=response.parsed_output, cost_usd=spent)
