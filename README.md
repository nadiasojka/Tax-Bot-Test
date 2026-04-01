# Decision Matrix Slackbot

This project provides a Slackbot that reads a decision matrix from a Word `.docx`
table and returns ranked options using weighted scoring.

## What it does

- Accepts a `/decision-matrix` slash command in Slack using:
  - a path/URL: `/decision-matrix <docx-path-or-url>`
  - latest uploaded Word file: `/decision-matrix latest`
  - Slack file URL/ID: `/decision-matrix <slack-file-url-or-id>`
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
  - `files:read` (required to fetch uploaded Word files)
  - `app_mentions:read` (optional but useful)
- Slash command:
  - `/decision-matrix`
  - Request URL can be a placeholder when using Socket Mode

Install/reinstall the app to your workspace after changing scopes or commands.

## Using uploaded Slack files

1. Upload a `.docx` matrix file to a channel where the bot is present.
2. Run:

   ```bash
   /decision-matrix latest
   ```

You can also pass a specific Slack file link or file ID:

- `/decision-matrix https://files.slack.com/files-pri/.../matrix.docx`
- `/decision-matrix F0123456789`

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
