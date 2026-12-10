"""Read and render locally maintained, published articles."""

from dataclasses import dataclass
from datetime import date, datetime
from html.parser import HTMLParser
import logging
from pathlib import Path
import re
from typing import Literal, TextIO
from urllib.parse import quote, unquote, urlsplit

from markdown_it import MarkdownIt
import yaml

LOG = logging.getLogger(__name__)
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
FLAT_NAME = re.compile(r"(\d{4}-\d{2}-\d{2})-([a-z0-9]+(?:-[a-z0-9]+)*)\.(md|html)\Z")
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp", ".avif": "image/avif"}
ASSET_TYPES = IMAGE_TYPES | {".css": "text/css"}


@dataclass(frozen=True)
class Article:
    slug: str
    title: str
    date: date
    summary: str
    tags: list[str]
    body: str
    format: Literal["markdown", "html"] = "markdown"
    category: str | None = None
    flat: bool = False


class _HTMLMetadata(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title: list[str] = []
        self.fields: dict[str, str] = {}
        self.in_title = False
        self.finished = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.finished:
            return
        if tag == "body":
            self.finished = True
        elif tag == "title":
            self.in_title = True
        elif tag == "meta":
            attributes = dict(attrs)
            name = (attributes.get("name") or "").lower()
            if name in {"description", "date", "keywords", "draft"}:
                self.fields[name] = attributes.get("content") or ""

    def handle_endtag(self, tag: str) -> None:
        if tag == "head":
            self.finished = True
        elif tag == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title and not self.finished:
            self.title.append(data)


def _read_html_metadata(source: TextIO) -> dict:
    parser = _HTMLMetadata()
    try:
        for line in source:
            parser.feed(line)
            if parser.finished:
                break
    except AssertionError as exc:
        raise ValueError("invalid HTML metadata") from exc
    fields = parser.fields
    return {
        "title": "".join(parser.title),
        "summary": fields.get("description"),
        "date": fields.get("date"),
        "tags": [tag.strip() for tag in fields.get("keywords", "").split(",") if tag.strip()],
        "draft": {"true": True, "false": False}.get(fields.get("draft", "false").strip().lower()),
    }


def _read_markdown_metadata(source: TextIO) -> object:
    if source.readline().strip() != "---":
        raise ValueError("missing front matter")
    lines = []
    for line in source:
        if line.strip() == "---":
            return yaml.safe_load("".join(lines))
        lines.append(line)
    raise ValueError("unclosed front matter")


def read_article(root: Path, slug: str, today: date | None = None, *, include_body: bool = True, allowed_categories: list[str] | None = None, category_directories: dict[str, str] | None = None) -> Article | None:
    if not SLUG.fullmatch(slug):
        return None
    folder = root / slug
    try:
        candidates = [(entry, match, None) for entry in root.iterdir() if (match := FLAT_NAME.fullmatch(entry.name)) and match.group(2) == slug and (entry.is_file() or entry.is_symlink())]
        for dirname, category in (category_directories or {}).items():
            directory = root / dirname
            if directory.is_symlink() or not directory.is_dir() or not directory.resolve().is_relative_to(root.resolve()):
                continue
            candidates.extend((entry, match, category) for entry in directory.iterdir() if (match := FLAT_NAME.fullmatch(entry.name)) and match.group(2) == slug and (entry.is_file() or entry.is_symlink()))
        dates = {match.group(1) for _, match, _ in candidates}
        locations = {entry.parent for entry, _, _ in candidates}
        if len(dates) > 1 or len(locations) > 1 or (candidates and (folder / 'index.md').exists()) or (candidates and (folder / 'index.html').exists()):
            LOG.warning("Ambiguous flat article slug %s", slug)
            return None
        flat = bool(candidates)
        if flat:
            path, match, directory_category = min(candidates, key=lambda item: item[1].group(3) != "md")
            prefix_date = match.group(1)
        else:
            directory_category = None
            markdown = folder / "index.md"
            path = markdown if markdown.exists() or markdown.is_symlink() else folder / "index.html"
            prefix_date = None
        if (not flat and folder.is_symlink()) or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            return None
        article_format = "markdown" if path.suffix == ".md" else "html"
        with path.open(encoding="utf-8-sig") as source:
            if article_format == "html":
                first = source.readline()
                source.seek(0)
                if first.strip() == "---":
                    metadata = _read_markdown_metadata(source)
                else:
                    metadata = _read_html_metadata(source)
                    source.seek(0)
            else:
                metadata = _read_markdown_metadata(source)
            body = source.read() if include_body else ""
        if not isinstance(metadata, dict):
            raise ValueError("front matter must be a mapping")
        title, summary, tags = (metadata.get(key) for key in ("title", "summary", "tags"))
        published = metadata.get("date")
        draft = metadata.get("draft", False)
        category = directory_category if directory_category is not None else metadata.get("category")
        if not all(isinstance(v, str) and v.strip() for v in (title, summary)):
            raise ValueError("title and summary must be nonempty strings")
        if not isinstance(tags, list) or not all(isinstance(tag, str) and tag.strip() for tag in tags):
            raise ValueError("tags must be a list of nonempty strings")
        if isinstance(published, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", published):
            published = date.fromisoformat(published)
        if not isinstance(published, date) or isinstance(published, datetime) or not isinstance(draft, bool):
            raise ValueError("invalid date or draft")
        if prefix_date and published.isoformat() != prefix_date:
            raise ValueError("filename date does not match metadata")
        if category is not None and (not isinstance(category, str) or not category.strip()):
            raise ValueError("invalid category")
        if category and allowed_categories is not None and category.strip() not in allowed_categories:
            raise ValueError("unknown category")
        if draft or published > (today or date.today()):
            return None
        return Article(slug, title.strip(), published, summary.strip(), [tag.strip() for tag in tags], body, article_format, category.strip() if category else None, flat)
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError, ValueError, yaml.YAMLError) as exc:
        LOG.warning("Skipping invalid article %s: %s", slug, exc)
        return None


def list_articles(root: Path, *, today: date | None = None, allowed_categories: list[str] | None = None, category_directories: dict[str, str] | None = None) -> list[Article]:
    try:
        entries = list(root.iterdir())
    except (FileNotFoundError, NotADirectoryError):
        return []
    except OSError as exc:
        LOG.warning("Cannot read article directory: %s", exc)
        return []
    slugs = {match.group(2) if match else entry.name for entry in entries if (match := FLAT_NAME.fullmatch(entry.name)) or entry.is_dir()}
    for dirname in category_directories or {}:
        folder = root / dirname
        if folder.is_dir() and not folder.is_symlink() and folder.resolve().is_relative_to(root.resolve()):
            slugs.update(match.group(2) for entry in folder.iterdir() if (match := FLAT_NAME.fullmatch(entry.name)))
    articles = []
    for slug in slugs:
        article = read_article(root, slug, today=today, include_body=False, allowed_categories=allowed_categories, category_directories=category_directories)
        if article is not None:
            articles.append(article)
    return sorted(articles, key=lambda article: (-article.date.toordinal(), article.slug))


def article_asset_path(root: Path, slug: str, name: str, *, allowed_categories: list[str] | None = None, category_directories: dict[str, str] | None = None) -> Path | None:
    article = read_article(root, slug, include_body=False, allowed_categories=allowed_categories, category_directories=category_directories)
    if article is None:
        return None
    parts = name.split("/")
    if not parts or any(not part or part in (".", "..") or "\\" in part or ":" in part or part.startswith(".") for part in parts):
        return None
    folder = root / "assets" / slug if article.flat else root / slug
    path = folder
    try:
        if folder.is_symlink() or (article.flat and (root / "assets").is_symlink()):
            return None
        for part in parts:
            path = path / part
            if path.is_symlink():
                return None
        types = ASSET_TYPES if article.format == "html" else IMAGE_TYPES
        if path.suffix.lower() not in types or not path.resolve().is_relative_to(folder.resolve()) or not path.is_file():
            return None
    except OSError:
        return None
    return path


def render_article(article: Article) -> tuple[str, list[dict]]:
    return render_markdown(article.body, image_base=f"/blog/{article.slug}/assets/")


def render_markdown(body: str, *, image_base: str | None = None) -> tuple[str, list[dict]]:
    md = MarkdownIt("js-default", {"html": False})
    tokens = md.parse(body)
    toc = []
    used = set()
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            inline = tokens[index + 1]
            label = "".join(child.content for child in inline.children or [] if child.type in ("text", "code_inline", "image"))
            base = re.sub(r"[^\w-]+", "-", label.lower(), flags=re.UNICODE).strip("-_") or "section"
            anchor, suffix = base, 2
            while anchor in used:
                anchor, suffix = f"{base}-{suffix}", suffix + 1
            used.add(anchor)
            token.attrSet("id", anchor)
            toc.append({"id": anchor, "label": label, "level": int(token.tag[1])})
        if image_base is not None and token.type == "inline":
            for child in token.children or []:
                if child.type != "image":
                    continue
                src = child.attrGet("src") or ""
                parsed = urlsplit(src)
                if not parsed.scheme and not parsed.netloc:
                    name = unquote(parsed.path)
                    parts = name.split("/")
                    while parts and parts[0] == ".":
                        parts.pop(0)
                    if not parts or any(not part or part in (".", "..") or "\\" in part or ":" in part or part.startswith(".") for part in parts):
                        child.attrSet("src", "")
                    else:
                        child.attrSet("src", image_base + "/".join(quote(part, safe="") for part in parts))
    return md.renderer.render(tokens, md.options, {}), toc
