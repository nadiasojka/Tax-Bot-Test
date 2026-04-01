"""Slackbot interface for running decision matrices from Word documents."""

from __future__ import annotations

import os
import re
from typing import List, Optional

from dotenv import load_dotenv
import requests
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from decision_slackbot.decision_matrix import (
    DecisionMatrixError,
    RankedOption,
    rank_options_from_docx,
    rank_options_from_docx_bytes,
)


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


def _extract_last_docx_file_id(message_history: list[dict]) -> Optional[str]:
    # Slack conversations_history returns messages newest-first.
    for message in message_history:
        for file_obj in message.get("files", []):
            file_name = (file_obj.get("name") or "").lower()
            mimetype = (file_obj.get("mimetype") or "").lower()
            if file_name.endswith(".docx") or mimetype == (
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            ):
                return file_obj.get("id")
    return None


def _extract_slack_file_id(arg_text: str) -> Optional[str]:
    match = re.search(r"\b(F[A-Z0-9]{8,})\b", arg_text.strip().upper())
    return match.group(1) if match else None


def _resolve_docx_source(client, channel_id: str, arg_text: str) -> tuple[str, Optional[str]]:
    text = arg_text.strip()
    if text.lower() == "latest":
        history = client.conversations_history(channel=channel_id, limit=20)
        file_id = _extract_last_docx_file_id(history.get("messages", []))
        if not file_id:
            raise DecisionMatrixError(
                "No recent `.docx` upload found in this channel. Upload one, then run `/decision-matrix latest`."
            )
        return f"slack://file/{file_id}", file_id

    file_id = _extract_slack_file_id(text)
    if file_id:
        return f"slack://file/{file_id}", file_id

    return text, None


def _download_slack_docx(client, file_id: str) -> bytes:
    try:
        file_info = client.files_info(file=file_id)
        file_obj = file_info.get("file", {})
        url_private_download = file_obj.get("url_private_download") or file_obj.get("url_private")
        if not url_private_download:
            raise DecisionMatrixError("Could not get a downloadable URL for the Slack file.")
        response = requests.get(
            url_private_download,
            headers={"Authorization": f"Bearer {client.token}"},
            timeout=20,
        )
        response.raise_for_status()
        return response.content
    except DecisionMatrixError:
        raise
    except requests.RequestException as exc:
        raise DecisionMatrixError("Failed to download DOCX from Slack file URL.") from exc
    except Exception as exc:
        raise DecisionMatrixError("Failed to fetch Slack file metadata.") from exc


def build_app(bot_token: str, signing_secret: str) -> App:
    """Build and return a Slack Bolt app with matrix command handlers."""
    app = App(token=bot_token, signing_secret=signing_secret)

    @app.command("/decision-matrix")
    def decision_matrix_command(ack, respond, command):
        ack()
        text = (command.get("text") or "").strip()
        if not text:
            respond(
                "Usage: `/decision-matrix <docx-path-or-url|latest|slack-file-id>`\n"
                "Examples:\n"
                "- `/decision-matrix latest`\n"
                "- `/decision-matrix F12345678`\n"
                "- `/decision-matrix https://example.com/matrix.docx`"
            )
            return
        try:
            source, slack_file_id = _resolve_docx_source(
                client=app.client,
                channel_id=command["channel_id"],
                arg_text=text,
            )
            if slack_file_id:
                payload = _download_slack_docx(app.client, slack_file_id)
                ranked = rank_options_from_docx_bytes(payload)
            else:
                ranked = rank_options_from_docx(source)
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
            "`/decision-matrix latest` (or pass a URL/path/file ID) to get ranked options."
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
