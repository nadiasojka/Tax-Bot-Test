from decision_slackbot.slackbot import _extract_last_docx_file_id, _extract_slack_file_id


def test_extract_slack_file_id_from_f_prefix() -> None:
    assert _extract_slack_file_id("F12345678") == "F12345678"


def test_extract_slack_file_id_from_file_url() -> None:
    token = "<https://acme.slack.com/files/U123/F87654321/matrix.docx>"
    assert _extract_slack_file_id(token) == "F87654321"


def test_extract_slack_file_id_from_message_link() -> None:
    token = "https://acme.slack.com/files/U123/F23456789"
    assert _extract_slack_file_id(token) == "F23456789"


def test_extract_slack_file_id_returns_none_for_non_slack_input() -> None:
    assert _extract_slack_file_id("https://example.com/matrix.docx") is None


def test_extract_last_docx_file_id_picks_latest_docx() -> None:
    messages = [
        {"files": [{"id": "FOLDER", "name": "notes.txt", "mimetype": "text/plain"}]},
        {
            "files": [
                {
                    "id": "F111",
                    "name": "matrix.docx",
                    "mimetype": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                }
            ]
        },
        {"files": [{"id": "F222", "name": "budget.xlsx", "mimetype": "application/vnd.ms-excel"}]},
    ]
    assert _extract_last_docx_file_id(messages) == "F111"
