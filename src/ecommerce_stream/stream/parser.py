from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterator

from ecommerce_stream.domain.events import Event


def _optional_str(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value if value != "" else None


def _optional_float(value: str | None) -> float | None:
    value = _optional_str(value)
    if value is None:
        return None
    return float(value)


def _optional_int(value: str | None) -> int | None:
    value = _optional_str(value)
    if value is None:
        return None
    return int(value)


def parse_events_csv(path: str | Path) -> Iterator[Event]:
    """
    Parse a CSV file and yield Event objects.
    """
    encodings_to_try = ["utf-8-sig", "utf-8", "cp1252", "latin-1"]
    delimiters_to_try = [",", ";"]

    last_error = None

    for encoding in encodings_to_try:
        for delimiter in delimiters_to_try:
            try:
                with open(path, "r", encoding=encoding, newline="") as file:
                    reader = csv.DictReader(file, delimiter=delimiter)
                    rows = list(reader)
                    fieldnames = [name.strip() for name in (reader.fieldnames or [])]

                if not rows:
                    return

                normalized_map = {name.strip(): name for name in fieldnames}

                required = ["event_id", "timestamp_ms", "event_type", "user_id", "session_id"]
                if not all(col in normalized_map for col in required):
                    continue

                for row in rows:
                    yield Event(
                        event_id=row[normalized_map["event_id"]].strip(),
                        timestamp_ms=int(row[normalized_map["timestamp_ms"]]),
                        event_type=row[normalized_map["event_type"]].strip(),
                        user_id=row[normalized_map["user_id"]].strip(),
                        session_id=row[normalized_map["session_id"]].strip(),
                        product_id=_optional_str(row.get(normalized_map.get("product_id", ""))),
                        sku=_optional_str(row.get(normalized_map.get("sku", ""))),
                        product_name=_optional_str(row.get(normalized_map.get("product_name", ""))),
                        category=_optional_str(row.get(normalized_map.get("category", ""))),
                        query_text=_optional_str(row.get(normalized_map.get("query_text", ""))),
                        card_hash=_optional_str(row.get(normalized_map.get("card_hash", ""))),
                        ip_hash=_optional_str(row.get(normalized_map.get("ip_hash", ""))),
                        order_type=_optional_str(row.get(normalized_map.get("order_type", ""))),
                        amount=_optional_float(row.get(normalized_map.get("amount", ""))),
                        review_score=_optional_int(row.get(normalized_map.get("review_score", ""))),
                        purchase_status=_optional_str(row.get(normalized_map.get("purchase_status", ""))),
                    )
                return

            except (UnicodeDecodeError, KeyError, ValueError) as exc:
                last_error = exc

    raise ValueError(
        "Could not parse events CSV. Check encoding, delimiter, and headers."
    ) from last_error