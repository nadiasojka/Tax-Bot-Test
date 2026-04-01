# Decision Matrix Slackbot

This project provides a Slackbot that reads a decision matrix from a Word `.docx`
table and returns ranked options using weighted scoring.

## What it does

- Accepts a `/decision-matrix <docx-path-or-url>` slash command in Slack
- Parses the first table in the Word file
- Expects columns:
  - `Criterion` (or `Criteria`)
  - `Weight`
  - One or more option columns (for example `Option A`, `Option B`)
- Computes each option's total as `sum(score * weight)` across criteria
- Returns options sorted from highest to lowest score

## Project structure

- `src/decision_slackbot/decision_matrix.py` - DOCX parser and scoring engine
- `src/decision_slackbot/slackbot.py` - Slack Bolt app and command handlers
- `tests/test_decision_matrix.py` - parsing/scoring unit tests

## Setup

1. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   ```

2. Copy environment template:

   ```bash
   cp .env.example .env
   ```

3. Fill in your `.env` values from your Slack app:
   - `SLACK_BOT_TOKEN`
   - `SLACK_SIGNING_SECRET`
   - `SLACK_APP_TOKEN`

## Slack app configuration

Create or update your Slack app with:

- **Socket Mode** enabled (required for local running with app token)
- OAuth scopes including:
  - `commands`
  - `chat:write`
  - `app_mentions:read` (optional but useful)
- Slash command:
  - `/decision-matrix`
  - Request URL can be a placeholder when using Socket Mode

Install/reinstall the app to your workspace after changing scopes or commands.

## Run

```bash
decision-slackbot
```

or:

```bash
python -m decision_slackbot.slackbot
```

## Example matrix format in Word

Use the first table in the document like this:

| Criterion | Weight | Option A | Option B | Option C |
|-----------|--------|----------|----------|----------|
| Cost      | 0.5    | 9        | 7        | 6        |
| Speed     | 0.3    | 7        | 8        | 9        |
| Risk      | 0.2    | 8        | 6        | 7        |

## Test

```bash
pytest
```
