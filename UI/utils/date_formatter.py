"""Shared date formatting helpers for UI views, dialogs, and services."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any


def format_date_vn(value: Any, fallback: str = "—") -> str:
    """Format date-like values as dd/mm/YYYY with a fallback placeholder."""
    if hasattr(value, "strftime"):
        return value.strftime("%d/%m/%Y")
    return str(value) if value else fallback


def format_date(
    value: Any, fmt: str = "%Y-%m-%d", fallback: str = "—"
) -> str:
    """Format date/datetime values (default ISO YYYY-mm-dd) with fallback."""
    if isinstance(value, (date, datetime)):
        return value.strftime(fmt)
    return str(value) if value else fallback
