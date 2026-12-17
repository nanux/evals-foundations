# Code review evals: brief

## What this is for

A learning project about evals: how to tell, with numbers, whether an AI code reviewer is any good. It covers the parts that come up whenever you put a model to work:

- **Structured outputs:** getting findings back as typed data, not free text.
- **Scoring:** a cheap code check against a known answer, plus Claude as a judge for what string matching misses.
- **Comparing setups:** two prompts, three models, two effort levels, side by side.
- **Trade offs:** quality against cost and time per review.
- **Honest data:** real bugs from public projects, clean diffs for false alarms, and held out cases so the result is not tuned to the test.

## Ground rules

- **Own every line.** The design calls and review prompts are yours. Claude Code can do the building, but you should be able to explain every choice.
- **Public data only.** Cases come from public open source commits, with the source link and licence noted on each case.
- **Watch the spend.** Measure cost on 3 cases before any full run. A rough guess is about $5 for a 30 case run with the judge on Claude Opus 5.5. Stop and check before any run that would cost more than $10.
- **No keys in the repo.** Sign in with `ant auth login`, or keep the API key in your shell, never in a file.

## Where it stands

- The first version works: dataset loader, reviewer, two scorers (code check and Claude judge), markdown report, command line.
- `data/cases.jsonl` has 4 made up example cases (3 buggy, 1 clean) that show the format.
- `prompts/review_v1.md` is a starting prompt. `prompts/review_v2.md` is empty, for your own.
- 4 unit tests pass and the offline dry run (`--fake`) works.
- It has not run against the API yet.

## Plan

### Step 1: set up

1. Clone the repo.
2. `python3 -m venv .venv && source .venv/bin/activate && pip install -e .`
3. Run `python -m unittest discover tests` and `python -m evals.cli --fake`.

### Step 2: build the real dataset

1. Collect 20 to 30 buggy cases from public bug fix commits in Java, TypeScript, Go, Rust and Python. Add 5 clean diffs (refactors, renames) to measure false alarms.
2. Pick fix commits with a small diff (under about 80 lines) and a clear commit message. Reverse the fix to get the buggy diff: `git show -R <sha>` gives the change that puts the bug back. The known issue is the line the fix changed.
3. Write `scripts/case_from_commit.py`, which takes a repo URL and a commit and writes one case line. Check every case by hand before you keep it.
4. Mix the bug types: logic, off by one, null handling, concurrency, security, resource leaks.
5. Put 5 cases in a separate held out file. Do not tune prompts on them.

### Step 3: first real run

1. Run 3 cases with `--no-judge` to see cost and time per review.
2. Run all cases with the judge on `review_v1.md`.
3. Read 10 reviews yourself. Do you agree with the code check and the judge? Where you disagree, fix the matcher or the rubric, and write down what you changed and why.

### Step 4: experiments

1. Write `review_v2.md` yourself and compare it with v1.
2. Compare models on the better prompt: Claude Opus 5.5, Claude Sonnet 5.5 and Claude Haiku 5.5. Then compare effort `low` and `high` on the winner.
3. Run the held out cases last to check the winner holds up.

### Step 5: write it up

1. Add a results section to the README: the table, what you learned, the limits.

## Done when

- At least 25 real cases, including clean ones.
- Results for 2 prompts and 3 models, plus the held out check.
- A README that states the findings and limits.
- You can explain every design choice in 5 minutes without notes.

## Open decisions

- Which public projects to take cases from. Projects you know well make checking easier.
- Licence for the repo.

## Starting Claude Code

Open Claude Code in the repo folder and start with:

> Read BRIEF.md and README.md. Step 1 is set up: create the venv, run the tests and the fake run. Then help me with Step 2: write scripts/case_from_commit.py, and I will pick the commits.
