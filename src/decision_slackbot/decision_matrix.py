"""Utilities for parsing and scoring decision matrices from DOCX tables."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import Dict, Iterable, List, Sequence

import requests
from docx import Document


class DecisionMatrixError(Exception):
    """Raised when the decision matrix file cannot be parsed."""


@dataclass(frozen=True)
class RankedOption:
    """Represents an option and its total weighted score."""

    option: str
    total_score: float
    weighted_breakdown: Dict[str, float]


def _normalize_text(value: str) -> str:
    return " ".join(value.strip().split()).lower()


def _coerce_number(raw: str) -> float:
    value = raw.strip()
    if not value:
        raise DecisionMatrixError("Encountered an empty numeric cell in the matrix.")
    try:
        return float(value)
    except ValueError as exc:
        raise DecisionMatrixError(f"Could not parse numeric value '{raw}'.") from exc


def _load_docx_from_source(source: str) -> Document:
    if source.startswith(("http://", "https://")):
        try:
            response = requests.get(source, timeout=15)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise DecisionMatrixError(
                f"Failed to download DOCX from URL '{source}'."
            ) from exc
        return Document(BytesIO(response.content))
    try:
        return Document(source)
    except Exception as exc:
        raise DecisionMatrixError(f"Failed to open DOCX file at '{source}'.") from exc


def _extract_first_table_rows(document: Document) -> List[List[str]]:
    if not document.tables:
        raise DecisionMatrixError("No tables were found in the Word document.")

    table = document.tables[0]
    rows: List[List[str]] = []
    for row in table.rows:
        rows.append([cell.text.strip() for cell in row.cells])
    if not rows:
        raise DecisionMatrixError("The first table in the document is empty.")
    return rows


def _find_criterion_and_weight_columns(header: Sequence[str]) -> tuple[int, int]:
    normalized = [_normalize_text(cell) for cell in header]
    criterion_idx = None
    weight_idx = None
    for idx, title in enumerate(normalized):
        if criterion_idx is None and title in {"criterion", "criteria"}:
            criterion_idx = idx
        if weight_idx is None and "weight" in title:
            weight_idx = idx

    if criterion_idx is None or weight_idx is None:
        raise DecisionMatrixError(
            "Expected header columns named Criterion/Criteria and Weight."
        )
    return criterion_idx, weight_idx


def _option_columns(header: Sequence[str], exclude: Iterable[int]) -> List[int]:
    excluded = set(exclude)
    option_indices = [idx for idx, cell in enumerate(header) if idx not in excluded and cell.strip()]
    if not option_indices:
        raise DecisionMatrixError(
            "No option columns were found. Add columns for each decision option."
        )
    return option_indices


def _rank_options_from_document(document: Document) -> List[RankedOption]:
    rows = _extract_first_table_rows(document)
    header = rows[0]
    if len(header) < 3:
        raise DecisionMatrixError(
            "Decision matrix header must include criterion, weight, and options."
        )

    criterion_col, weight_col = _find_criterion_and_weight_columns(header)
    option_cols = _option_columns(header, exclude=[criterion_col, weight_col])
    option_names = [header[idx].strip() for idx in option_cols]

    totals: Dict[str, float] = {option: 0.0 for option in option_names}
    breakdown: Dict[str, Dict[str, float]] = {option: {} for option in option_names}

    for row_number, row in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) <= max(option_cols + [criterion_col, weight_col]):
            raise DecisionMatrixError(
                f"Row {row_number} has fewer columns than the header row."
            )
        criterion = row[criterion_col].strip() or f"Criterion {row_number - 1}"
        weight = _coerce_number(row[weight_col])
        for idx, option in zip(option_cols, option_names):
            score = _coerce_number(row[idx])
            weighted_score = score * weight
            totals[option] += weighted_score
            breakdown[option][criterion] = weighted_score

    ranked = [
        RankedOption(
            option=option,
            total_score=round(totals[option], 4),
            weighted_breakdown=breakdown[option],
        )
        for option in option_names
    ]
    ranked.sort(key=lambda item: item.total_score, reverse=True)
    return ranked


def rank_options_from_docx(source: str) -> List[RankedOption]:
    """Parse a DOCX decision matrix and return options ranked by total score.

    Expected table format:
    - First row is headers and includes columns: Criterion (or Criteria), Weight,
      and one or more option columns.
    - Each subsequent row has a criterion label, numeric weight, and numeric scores
      for each option.
    """

    document = _load_docx_from_source(source)
    return _rank_options_from_document(document)


def rank_options_from_docx_bytes(content: bytes) -> List[RankedOption]:
    """Parse a DOCX from bytes and return options ranked by total score."""
    try:
        document = Document(BytesIO(content))
    except Exception as exc:
        raise DecisionMatrixError("Failed to parse DOCX content from Slack file.") from exc
    return _rank_options_from_document(document)

