from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Optional


@dataclass(frozen=True)
class NormalizedEntry:
    title: str | None
    link: str
    summary: str | None
    published_at: Optional[datetime]
    categories: list[str]


def _parse_datetime(struct_time: Any) -> Optional[datetime]:
    if not struct_time:
        return None
    return datetime(*struct_time[:6], tzinfo=timezone.utc)


def normalize_entry(entry: dict[str, Any]) -> NormalizedEntry:
    title = entry.get("title")
    link = entry.get("link")
    if not link:
        raise ValueError("Entry missing link")

    summary = entry.get("summary") or entry.get("description")
    published_at = _parse_datetime(entry.get("published_parsed") or entry.get("updated_parsed"))

    categories: list[str] = []
    tags = entry.get("tags") or []
    for tag in tags:
        term = tag.get("term") if isinstance(tag, dict) else None
        if term:
            categories.append(term)

    return NormalizedEntry(
        title=title,
        link=link,
        summary=summary,
        published_at=published_at,
        categories=categories,
    )


def filter_entries(entries: Iterable[NormalizedEntry]) -> list[NormalizedEntry]:
    return [entry for entry in entries if entry.title or entry.summary]
