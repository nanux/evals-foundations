"""Run one diff through Claude with a review prompt and get structured findings."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Literal

import anthropic
from pydantic import BaseModel

# USD per million tokens (input, output). Check current prices before you publish numbers.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}


class Finding(BaseModel):
    file: str
    line: int
    severity: Literal["bug", "risk", "nit"]
    description: str


class Review(BaseModel):
    findings: list[Finding]


@dataclass
class ReviewRun:
    review: Review | None
    model: str
    input_tokens: int
    output_tokens: int
    seconds: float
    cost_usd: float
    error: str | None = None


def cost(model: str, input_tokens: int, output_tokens: int) -> float:
    price_in, price_out = PRICES.get(model, (0.0, 0.0))
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000


def review_diff(
    client: anthropic.Anthropic,
    diff: str,
    prompt: str,
    model: str = "claude-opus-5-5",
    effort: str = "high",
) -> ReviewRun:
    start = time.monotonic()
    response = client.beta.messages.parse(
        model=model,
        max_tokens=16000,
        system=prompt,
        messages=[{"role": "user", "content": f"Review this diff:\n\n{diff}"}],
        output_format=Review,
        output_config={"effort": effort},
        # If a safety check declines the request, the API retries it on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    seconds = time.monotonic() - start
    usage = response.usage
    served_by = response.model
    run = ReviewRun(
        review=None,
        model=served_by,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        seconds=seconds,
        cost_usd=cost(served_by, usage.input_tokens, usage.output_tokens),
    )
    if response.stop_reason == "refusal":
        run.error = "refused"
    elif response.parsed_output is None:
        run.error = f"no structured output (stop_reason={response.stop_reason})"
    else:
        run.review = response.parsed_output
    return run
