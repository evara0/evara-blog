"""Read the public media catalog and resolve its locally published covers."""

from dataclasses import dataclass
from datetime import date
import json
import logging
from os import path as os_path
from pathlib import Path
import re
from urllib.parse import quote, urlsplit

from app.markdown_articles import IMAGE_TYPES, SLUG


LOG = logging.getLogger(__name__)
CATEGORIES = {
    "book": "书籍",
    "movie": "电影",
    "anime": "动漫",
    "series": "剧集",
    "game": "游戏",
    "album": "专辑",
}
LEGACY_CATEGORIES = {"film-tv": "movie", "music": "album"}


@dataclass(frozen=True)
class MediaRecord:
    title: str
    category: str
    cover: str | None
    date: str | None
    rating: int | float | None
    comment: str | None
    source_url: str | None
    review: str | None = None

    @property
    def cover_url(self) -> str | None:
        if self.cover is not None:
            return f"/records/media/covers/{quote(self.cover, safe='')}"
        return None

    @property
    def source_label(self) -> str:
        if self.source_url and urlsplit(self.source_url).hostname in {"bangumi.tv", "bgm.tv"}:
            return "Bangumi"
        return "来源"


def _text(value: object) -> str | None:
    if isinstance(value, str) and value.strip() and not re.search(r"[\ud800-\udfff]", value):
        return value.strip()
    return None


def _record_date(value: object) -> str | None:
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            pass
    return None


def _rating(value: object) -> int | float | None:
    if type(value) in (int, float) and 0 <= value <= 10:
        return value
    return None


def _source_url(value: object) -> str | None:
    url = _text(value)
    if url is None or any(c.isspace() or ord(c) < 32 or c in "\\\x7f" for c in url):
        return None
    try:
        parsed = urlsplit(url)
        if parsed.scheme in ("http", "https") and parsed.hostname and parsed.username is None:
            if parsed.port is None or parsed.port > 0:
                return url
    except ValueError:
        pass
    return None


def _local_file(root: Path, directory: str, name: str) -> Path | None:
    folder = root / directory
    path = folder / name
    is_reserved = getattr(os_path, "isreserved", None)
    reserved = is_reserved(name) if is_reserved is not None else Path(name).is_reserved()
    if reserved:
        return None
    try:
        if root.is_symlink() or folder.is_symlink() or path.is_symlink() or not path.is_file():
            return None
        resolved_root = root.parent.resolve() / root.name
        if path.resolve() != resolved_root / directory / name:
            return None
    except (OSError, RuntimeError, ValueError):
        return None
    return path


def _cover_path(root: Path, name: object) -> Path | None:
    if not isinstance(name, str) or name.startswith(".") or re.search(r'[<>:"/\\|?*\x00-\x1f\ud800-\udfff]', name):
        return None
    if Path(name).suffix.lower() not in IMAGE_TYPES:
        return None
    return _local_file(root, "covers", name)


def _review_slug(value: object) -> str | None:
    return value if isinstance(value, str) and SLUG.fullmatch(value) else None


def read_media_review(root: Path, slug: str) -> str | None:
    if _review_slug(slug) is None:
        return None
    path = _local_file(root, "reviews", f"{slug}.md")
    if path is None:
        return None
    try:
        body = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return None
    return body if body.strip() else None


def load_media_records(root: Path) -> list[MediaRecord] | None:
    """Return None for an unreadable or invalid catalog and [] for absent content."""
    try:
        data = json.loads((root / "records.json").read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError, RecursionError) as exc:
        LOG.warning("Cannot read media catalog (%s)", type(exc).__name__)
        return None

    if not isinstance(data, list):
        LOG.warning("Media catalog must contain an array")
        return None

    records = []
    validators = {
        "cover": lambda value: value if _cover_path(root, value) is not None else None,
        "date": _record_date,
        "rating": _rating,
        "comment": _text,
        "source_url": _source_url,
        "review": _review_slug,
    }
    for index, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            LOG.warning("Media record %d must be an object", index)
            return None
        title = _text(item.get("title"))
        category = item.get("category")
        if isinstance(category, str):
            category = LEGACY_CATEGORIES.get(category, category)
        if title is None or not isinstance(category, str) or category not in CATEGORIES:
            LOG.warning("Media record %d has an invalid title or category", index)
            return None

        fields = {}
        for field, validate in validators.items():
            value = item.get(field)
            fields[field] = validate(value)
            if value is not None and fields[field] is None:
                LOG.warning("Ignoring invalid or unavailable %s for media record %d", field, index)

        records.append(MediaRecord(title=title, category=category, **fields))
    return records


def group_media_records(records: list[MediaRecord]) -> list[tuple[str, str, list[MediaRecord]]]:
    groups: dict[str, list[MediaRecord]] = {category: [] for category in CATEGORIES}
    for record in records:
        groups[record.category].append(record)
    return [(category, CATEGORIES[category], entries) for category, entries in groups.items() if entries]


def published_cover(root: Path, name: str) -> Path | None:
    records = load_media_records(root)
    if records and any(record.cover == name for record in records):
        return _cover_path(root, name)
    return None
