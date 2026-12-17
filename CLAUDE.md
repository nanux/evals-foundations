# Working on this repo

Read BRIEF.md first. It explains what this repo is for, the plan, and where things stand.

Rules:
- This is a learning project. The owner makes the design calls and writes the review prompts in prompts/. Suggest, explain, and keep changes small so every line is easy to follow.
- Cases come only from public open source code, with the source link and licence noted on each case. Never add private or work code, data or names.
- Never commit API keys or .env files.
- Before a run that calls the API, estimate the cost. Run 3 cases first. Ask before any run that would cost more than $10.
- Default model is claude-opus-5-5. Change models only when asked.
- Run `python -m unittest discover tests` after changes to the scorers or dataset code.
