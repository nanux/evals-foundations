"""Load eval cases from a JSONL file.

Each line is one case: a diff to review and, if the diff has a bug, the
known issue the reviewer should find. Cases with "known_issue": null are
clean diffs. They measure false alarms.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel


class KnownIssue(BaseModel):
    summary: str
    file: str
    line: int
    keywords: list[str] = []


class Case(BaseModel):
    id: str
    source: str  # where the diff came from (public commit URL, or "synthetic")
    language: str
    diff: str
    known_issue: KnownIssue | None = None


def load_cases(path: str | Path) -> list[Case]:
    cases = []
    for n, line in enumerate(Path(path).read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            cases.append(Case.model_validate_json(line))
        except Exception as e:  # show which line is broken
            raise ValueError(f"{path}:{n}: {e}") from e
    ids = [c.id for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path}: duplicate case ids")
    return cases
