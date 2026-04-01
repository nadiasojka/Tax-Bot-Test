from pathlib import Path

import pytest
from docx import Document

from decision_slackbot.decision_matrix import (
    DecisionMatrixError,
    rank_options_from_docx,
    rank_options_from_docx_bytes,
)


def _write_matrix_docx(tmp_path: Path, rows: list[list[str]]) -> Path:
    file_path = tmp_path / "matrix.docx"
    doc = Document()
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    for row_idx, row in enumerate(rows):
        for col_idx, value in enumerate(row):
            table.cell(row_idx, col_idx).text = value
    doc.save(file_path)
    return file_path


def test_rank_options_from_docx_returns_sorted_results(tmp_path: Path) -> None:
    matrix = [
        ["Criterion", "Weight", "Option A", "Option B", "Option C"],
        ["Cost", "0.5", "9", "7", "6"],
        ["Speed", "0.3", "7", "8", "9"],
        ["Risk", "0.2", "8", "6", "7"],
    ]
    docx_path = _write_matrix_docx(tmp_path, matrix)

    ranked = rank_options_from_docx(str(docx_path))

    assert [item.option for item in ranked] == ["Option A", "Option B", "Option C"]
    assert ranked[0].total_score == pytest.approx(8.2)
    assert ranked[1].total_score == pytest.approx(7.1)
    assert ranked[2].total_score == pytest.approx(7.1)


def test_rank_options_raises_for_missing_required_columns(tmp_path: Path) -> None:
    matrix = [
        ["Criteria", "Importance", "Option A"],
        ["Cost", "5", "7"],
    ]
    docx_path = _write_matrix_docx(tmp_path, matrix)

    with pytest.raises(DecisionMatrixError, match="Criterion/Criteria and Weight"):
        rank_options_from_docx(str(docx_path))


def test_rank_options_from_docx_bytes_returns_sorted_results(tmp_path: Path) -> None:
    matrix = [
        ["Criterion", "Weight", "Keep Vendor", "Switch Vendor"],
        ["Cost", "0.6", "6", "9"],
        ["Security", "0.4", "9", "8"],
    ]
    docx_path = _write_matrix_docx(tmp_path, matrix)
    payload = docx_path.read_bytes()

    ranked = rank_options_from_docx_bytes(payload)

    assert [item.option for item in ranked] == ["Switch Vendor", "Keep Vendor"]
    assert ranked[0].total_score == pytest.approx(8.6)
    assert ranked[1].total_score == pytest.approx(7.2)
