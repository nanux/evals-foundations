# How do you know an AI code reviewer is any good?

Most teams switch on an AI code reviewer and judge it by feel. This repo measures it instead.

It takes a set of diffs where the bug is already known, asks Claude to review each one, and
reports four numbers:

- **Catch rate:** how often the reviewer finds the known bug.
- **False alarms:** how often it flags problems that are not there, including on clean diffs.
- **Usefulness and noise:** a second Claude call grades each review against a short rubric.
- **Cost and time:** what each review costs and how long it takes.

Run it with two prompts, or two models, and you get a side by side table. That table is what you
show a team before you tell them which setup to use.

## How it works

1. `data/cases.jsonl` holds the cases. Each case is a diff plus the known issue (file, line,
   summary, keywords). A case with `"known_issue": null` is a clean diff.
2. `evals/reviewer.py` sends a diff to Claude with your review prompt and asks for structured
   findings (file, line, severity, description).
3. `evals/scorers.py` scores each review twice:
   - a code check: did any finding land on the known file within 3 lines, or mention one of
     its keywords?
   - Claude as judge: usefulness and noise from 1 to 5, with reasons.
4. `evals/report.py` writes the results and a markdown table to `results/<timestamp>/`.

The code check is cheap and repeatable. The judge catches what string matching cannot, such as
a review that finds the bug but explains it badly. Using both keeps either one honest.

## Run it

Needs Python 3.10 or later.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .

# Offline dry run with a fake reviewer, no API key needed
python -m evals.cli --fake

# Real run (sign in once with `ant auth login`, or set ANTHROPIC_API_KEY)
python -m evals.cli --prompt prompts/review_v1.md --prompt prompts/review_v2.md

# Cheaper run without the judge
python -m evals.cli --no-judge

# Tests for the scorers
python -m unittest discover tests
```

Options: `--model`, `--judge-model`, `--effort`, `--cases`, `--out`. The default model for both
the reviewer and the judge is `claude-opus-5-5`.

## The dataset

The four cases in `data/cases.jsonl` are small synthetic examples that show the format. They
are not a benchmark. The plan is 20 to 30 real cases from public open source bug fix commits:
take the commit that introduced the bug as the diff, and the fix as the known issue.

## Limits

- A small dataset gives noisy numbers. Treat a few points of difference as a tie.
- The code check can miss a correct finding that names a different line. The judge covers some
  of that.
- A Claude judge grading Claude reviews can share blind spots. Spot check a sample by hand.
