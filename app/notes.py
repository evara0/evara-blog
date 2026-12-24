"""Read dated plain-text notes from a directory."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import re


FILE_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})\.txt$")


def note_files(directory: Path) -> list[tuple[date, Path]]:
    """Find regular files named with valid ISO calendar dates."""
    if not directory.is_dir():
        return []

    found: list[tuple[date, Path]] = []
    for path in directory.iterdir():
        if not path.is_file() or path.is_symlink():
            continue
        match = FILE_NAME.fullmatch(path.name)
        if match is None:
            continue
        try:
            day = date.fromisoformat(match.group(1))
        except ValueError:
            continue
        found.append((day, path))
    return sorted(found, key=lambda item: item[0], reverse=True)


def serialize_note(day: date, path: Path) -> dict[str, str]:
    return {"date": day.isoformat(), "content": path.read_text(encoding="utf-8")}


def current_note(directory: Path, today: date) -> dict[str, str] | None:
    """Return the latest note no later than today."""
    for day, path in note_files(directory):
        if day <= today:
            return serialize_note(day, path)
    return None


def monthly_notes(directory: Path, year: int, month: int) -> list[dict[str, str]]:
    """Return every note in a month, newest first."""
    return [
        serialize_note(day, path)
        for day, path in note_files(directory)
        if day.year == year and day.month == month
    ]


PERSONAL_HEADINGS = ("追番", "日语", "扒谱", "音乐", "电影", "阅读", "生活", "心情", "旅行")
BLOG_HEADING = re.compile(r"blog\s*([：:]|$)", re.IGNORECASE)
PERSONAL_BLOG_LINE = re.compile(r"[^：:]*个人\s*blog(?![a-z0-9_])[^：:]*", re.IGNORECASE)


def categorized_content(content: str) -> dict[str, str]:
    """Split dated notes by top-level headings without modifying their files."""
    sections: dict[str, list[str]] = {"technical": [], "personal": []}
    category = "technical"
    explicit = False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped in ("[技术]", "[个人]"):
            category = "technical" if stripped == "[技术]" else "personal"
            explicit = True
            continue
        if not explicit and line == line.lstrip() and stripped:
            if stripped.startswith(PERSONAL_HEADINGS) or BLOG_HEADING.match(stripped):
                category = "personal"
            elif PERSONAL_BLOG_LINE.fullmatch(stripped):
                # Older notes mention a personal blog in a single untitled entry.
                sections["personal"].append(line)
                continue
            elif re.match(r"^[^：:]{1,40}[：:]", stripped):
                category = "technical"
        sections[category].append(line)
    return {key: "\n".join(lines).strip("\n") for key, lines in sections.items()}


def categorized_notes(directory: Path, category: str, today: date | None = None) -> list[dict[str, str]]:
    result = []
    for day, path in note_files(directory):
        if today is not None and day > today:
            continue
        content = categorized_content(path.read_text(encoding="utf-8"))[category]
        if content.strip():
            result.append({"date": day.isoformat(), "content": content})
    return result
