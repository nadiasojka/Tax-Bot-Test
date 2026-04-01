"""Slackbot interface for running decision matrices from Word documents."""

from __future__ import annotations

import os
from typing import List

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from decision_slackbot.decision_matrix import DecisionMatrixError, RankedOption, rank_options_from_docx


def _format_ranking(ranked: List[RankedOption]) -> str:
    if not ranked:
        return "No options were found in the matrix."

    lines = ["*Decision Matrix Results*"]
    for idx, item in enumerate(ranked, start=1):
        lines.append(f"{idx}. *{item.option}* — total score `{item.total_score}`")
    winner = ranked[0]
    lines.append("")
    lines.append(f":trophy: Recommended option: *{winner.option}*")
    return "\n".join(lines)


def build_app(bot_token: str, signing_secret: str) -> App:
    """Build and return a Slack Bolt app with matrix command handlers."""
    app = App(token=bot_token, signing_secret=signing_secret)

    @app.command("/decision-matrix")
    def decision_matrix_command(ack, respond, command):
        ack()
        text = (command.get("text") or "").strip()
        if not text:
            respond(
                "Usage: `/decision-matrix <docx-path-or-url>`\n"
                "Example: `/decision-matrix https://example.com/matrix.docx`"
            )
            return
        try:
            ranked = rank_options_from_docx(text)
            respond(_format_ranking(ranked))
        except DecisionMatrixError as exc:
            respond(f"Could not parse decision matrix: {exc}")
        except Exception as exc:  # pragma: no cover
            respond(f"Unexpected error while processing matrix: {exc}")

    @app.message("decision matrix")
    def decision_matrix_help(message, say):
        user = message.get("user")
        say(
            f"Hi <@{user}>! Upload your matrix as a `.docx` table and run "
            "`/decision-matrix <docx-path-or-url>` to get ranked options."
        )

    return app


def main() -> None:
    load_dotenv()
    bot_token = os.getenv("SLACK_BOT_TOKEN")
    signing_secret = os.getenv("SLACK_SIGNING_SECRET")
    app_token = os.getenv("SLACK_APP_TOKEN")

    missing = [
        name
        for name, value in {
            "SLACK_BOT_TOKEN": bot_token,
            "SLACK_SIGNING_SECRET": signing_secret,
            "SLACK_APP_TOKEN": app_token,
        }.items()
        if not value
    ]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")

    app = build_app(bot_token=bot_token, signing_secret=signing_secret)
    SocketModeHandler(app, app_token).start()


if __name__ == "__main__":
    main()
