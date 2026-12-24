"""FastAPI entry point for the personal blog and read-only notes."""

from __future__ import annotations

from datetime import date
from html import escape
import json
import os
from pathlib import Path
import re
from urllib.parse import urlencode, urlsplit

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from app.analytics_web import AnalyticsRoute, analytics_event, analytics_lifespan, media_source_id
from app.article_scripts import approved_script_hashes
from app.article_navigation import prepare_html_navigation
from app.blog_categories import load_categories, load_category_directories
from app.articles import load_articles, render_article, render_directory
from app.markdown_articles import (
    ASSET_TYPES,
    IMAGE_TYPES,
    article_asset_path,
    list_articles,
    read_article,
    render_article as render_markdown_article,
    render_markdown,
)
from app.media_records import group_media_records, load_media_records, published_cover, read_media_review
from app.notes import categorized_notes, current_note, monthly_notes, note_files


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "app" / "static"
RESOURCES_DIR = Path(os.environ.get("EVARA_RESOURCES_DIR") or BASE_DIR / "resources").expanduser().resolve()
HTML_SCRIPT_ALLOWLIST = RESOURCES_DIR / "html-script-allowlist.toml"
NOTES_DIR = RESOURCES_DIR / "notes"
MOODS_DIR = RESOURCES_DIR / "moods"
SIGNATURES_DIR = RESOURCES_DIR / "signatures"
PERSONAL_DIR = RESOURCES_DIR / "personal"
FOOTPRINTS_FILE = RESOURCES_DIR / "footprints" / "visits.json"
CAROUSEL_DIR = RESOURCES_DIR / "carousel"
ARTICLES_FILE = CAROUSEL_DIR / "catalog.json"
MARKDOWN_ARTICLES_DIR = RESOURCES_DIR / "articles"
BLOG_CATEGORIES_FILE = RESOURCES_DIR / "blog-categories.json"
MEDIA_DIR = RESOURCES_DIR / "media"
PROJECT_CARDS_FILE = RESOURCES_DIR / "project_cards.json"
TEMPLATES_DIR = STATIC_DIR.parent / "templates"
templates = Environment(loader=FileSystemLoader(TEMPLATES_DIR), autoescape=select_autoescape(["html"]))
ARTICLES_PREVIEW = False
MONTH_PATTERN = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
EMOJI_COMPONENT = (
    r"[\u00A9\u00AE\u203C\u2049\u2122\u2139\u2194-\u21AA\u231A-\u23FA"
    r"\u24C2\u25AA-\u27BF\u2934\u2935\u2B05-\u2B55\u3030\u303D\u3297\u3299"
    r"\U0001F170-\U0001F251\U0001F300-\U0001FAFF]"
    r"\uFE0F?[\U0001F3FB-\U0001F3FF]?"
)
MOOD_EMOJI_PATTERN = re.compile(
    rf"{EMOJI_COMPONENT}(?:\u200D{EMOJI_COMPONENT})*"
    r"|[\U0001F1E6-\U0001F1FF]{2}"
    r"|[0-9#*]\uFE0F?\u20E3"
)

app = FastAPI(title="EVARA'S BLOG", docs_url=None, redoc_url=None, lifespan=analytics_lifespan)
app.router.route_class = AnalyticsRoute
app.post("/api/analytics/events", include_in_schema=False)(analytics_event)


@app.get("/static/me.html", include_in_schema=False)
def old_personal_page() -> RedirectResponse:
    return RedirectResponse("/me", status_code=307, headers={"Cache-Control": "no-store"})


@app.get("/static/projects.html", include_in_schema=False)
@app.get("/projects", include_in_schema=False)
def old_projects_page() -> RedirectResponse:
    return RedirectResponse("/me#projects", status_code=308)


@app.get("/static/record-notes.html", include_in_schema=False)
@app.get("/records/notes", include_in_schema=False)
def record_notes() -> RedirectResponse:
    return RedirectResponse("/articles", status_code=308)


@app.get("/static/blog.html", include_in_schema=False)
def old_technical_blog() -> RedirectResponse:
    return RedirectResponse("/blog", status_code=308)


@app.get("/static/record-media.html", include_in_schema=False)
def old_media_page() -> RedirectResponse:
    return RedirectResponse("/records/media", status_code=307)


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def read_text_or_empty(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeError):
        return ""


def read_signature(today: date | None = None) -> str:
    day = today or date.today()
    return read_text_or_empty(SIGNATURES_DIR / f"{day.isoformat()}.txt")


def render_page(filename: str, *, directory: Path = STATIC_DIR, **fragments: str) -> HTMLResponse:
    signature = read_signature() if filename != "index.html" else ""
    footer = ""
    if signature:
        footer = f'<footer class="site-footer"><p class="site-signature">{escape(signature)}</p></footer>'
    page = (directory / filename).read_text(encoding="utf-8-sig")
    fragments["SITE_FOOTER"] = footer
    if "<!-- TITLE_GITHUB -->" in page:
        fragments["TITLE_GITHUB"] = templates.get_template("_title_github.html").render()
    page = re.sub(r"<!-- ([A-Z_]+) -->", lambda match: fragments.get(match[1], match[0]), page)
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})


@app.get("/", include_in_schema=False)
def home() -> HTMLResponse:
    today = date.today()
    signature = read_signature(today)
    mood_path = MOODS_DIR / f"{today.isoformat()}.txt"
    mood = read_text_or_empty(mood_path) if signature and not mood_path.is_symlink() else ""
    note_error = False
    try:
        note = current_note(NOTES_DIR, today)
    except (OSError, UnicodeError):
        note = None
        note_error = True
    content = templates.get_template("home.html").render(
        mood_emoji=mood if MOOD_EMOJI_PATTERN.fullmatch(mood) else "",
        signature=signature,
        articles=list_articles(MARKDOWN_ARTICLES_DIR, today=today, allowed_categories=load_categories(BLOG_CATEGORIES_FILE)[0], category_directories=load_category_directories(BLOG_CATEGORIES_FILE))[:2],
        note=note,
        note_error=note_error,
    )
    return render_page("index.html", HOME_CONTENT=content)


@app.get("/now", include_in_schema=False)
def now() -> HTMLResponse:
    return render_page("now.html")


@app.get("/me", include_in_schema=False)
def me() -> HTMLResponse:
    try:
        files = note_files(PERSONAL_DIR)
        introduction = files[0][1].read_text(encoding="utf-8-sig").strip() if files else ""
        content = escape(introduction) if introduction else "个人介绍暂未填写。"
    except (OSError, UnicodeError):
        content = "个人介绍暂时无法读取。"
    return render_page("me.html", PERSONAL_INTRO=content, PROJECT_CARDS=render_project_cards())


@app.get("/api/footprints", include_in_schema=False)
def footprints() -> JSONResponse:
    try:
        data = json.loads(FOOTPRINTS_FILE.read_text(encoding="utf-8-sig"))
        if not isinstance(data, list):
            raise ValueError("Footprints must be a list")
    except FileNotFoundError:
        data = []
    except (OSError, UnicodeError, ValueError):
        return JSONResponse({"detail": "足迹记录暂时无法读取。"}, status_code=503, headers={"Cache-Control": "no-store"})
    return JSONResponse(data, headers={"Cache-Control": "no-store"})


def render_project_cards() -> str:
    try:
        configured = json.loads(read_text_or_empty(PROJECT_CARDS_FILE))
    except json.JSONDecodeError:
        configured = []
    if not isinstance(configured, list):
        configured = []
    cards = []
    for item in configured:
        if not isinstance(item, dict):
            continue
        title, description, url = (item.get(key) for key in ("title", "description", "url"))
        if not all(isinstance(value, str) and value.strip() for value in (title, description, url)):
            continue
        url = url.strip()
        try:
            destination = urlsplit(url)
        except ValueError:
            continue
        if destination.scheme not in {"http", "https"} or not destination.hostname:
            continue
        cover = item.get("cover")
        if cover not in ("loop", "cards", "journal"):
            cover = "loop"
        cards.append({"title": title.strip(), "description": description.strip(), "url": url, "cover": cover})
    return templates.get_template("_external_project_cards.html").render(cards=cards)


@app.get("/blog", include_in_schema=False)
def blog(q: str = "", tag: str = "", year: str = "", sort: str = "newest", category: str = "") -> HTMLResponse:
    categories, default_category = load_categories(BLOG_CATEGORIES_FILE)
    all_articles = list_articles(MARKDOWN_ARTICLES_DIR, allowed_categories=categories, category_directories=load_category_directories(BLOG_CATEGORIES_FILE))
    q, tag, year, category = q.strip(), tag.strip(), year.strip(), category.strip()
    sort = sort if sort in {"newest", "oldest"} else "newest"
    needle = q.casefold()
    articles = [article for article in all_articles
                if (not needle or any(needle in value.casefold() for value in [article.title, article.summary, *article.tags]))
                and (not tag or tag in article.tags)
                and (not category or (article.category or default_category) == category)
                and (not year or year == str(article.date.year))]
    if sort == "oldest":
        articles.sort(key=lambda article: (article.date, article.slug))
    def filter_url(**changes: str) -> str:
        values = {"q": q, "tag": tag, "category": category, "year": year, "sort": sort if sort != "newest" else ""}
        values.update(changes)
        query = urlencode({key: value for key, value in values.items() if value})
        return "/blog" + (f"?{query}" if query else "")
    return render_page(
        "blog.html",
        directory=TEMPLATES_DIR,
        MARKDOWN_ARTICLES=templates.get_template("_blog_directory.html").render(
            articles=articles, all_articles=all_articles, q=q, tag=tag, category=category, year=year, sort=sort, filter_url=filter_url,
            categories=categories,
            years=sorted({article.date.year for article in all_articles}, reverse=True),
        ),
    )


@app.get("/blog/{slug}/assets/index.html", include_in_schema=False)
def html_article_document(slug: str, reader: bool = False) -> HTMLResponse:
    article = read_article(MARKDOWN_ARTICLES_DIR, slug, allowed_categories=load_categories(BLOG_CATEGORIES_FILE)[0], category_directories=load_category_directories(BLOG_CATEGORIES_FILE))
    if article is None or article.format != "html":
        raise HTTPException(status_code=404, detail="找不到 HTML 正文")
    script_hashes = approved_script_hashes(HTML_SCRIPT_ALLOWLIST, slug, article.body)
    policy = [
        "sandbox allow-scripts" if script_hashes else "sandbox",
        "default-src 'none'",
        "img-src 'self' data:",
        "style-src 'self' 'unsafe-inline'",
        "base-uri 'none'",
        "form-action 'none'",
        "frame-ancestors 'self'",
    ]
    if script_hashes:
        policy.append("script-src " + " ".join(f"'{digest}'" for digest in script_hashes))
    body = prepare_html_navigation(article.body)[0] if reader else article.body
    return HTMLResponse(body, headers={
        "Cache-Control": "no-store",
        "Content-Security-Policy": "; ".join(policy),
        "X-Content-Type-Options": "nosniff",
    })


@app.get("/blog/{slug}/assets/{name:path}", include_in_schema=False)
def article_asset(slug: str, name: str) -> FileResponse:
    path = article_asset_path(MARKDOWN_ARTICLES_DIR, slug, name, allowed_categories=load_categories(BLOG_CATEGORIES_FILE)[0], category_directories=load_category_directories(BLOG_CATEGORIES_FILE))
    if path is None:
        raise HTTPException(status_code=404, detail="找不到文章资源")
    return FileResponse(path, media_type=ASSET_TYPES[path.suffix.lower()], headers={
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store",
    })


@app.get("/blog/{slug}", include_in_schema=False)
def markdown_article(slug: str) -> HTMLResponse:
    article = read_article(MARKDOWN_ARTICLES_DIR, slug, allowed_categories=load_categories(BLOG_CATEGORIES_FILE)[0], category_directories=load_category_directories(BLOG_CATEGORIES_FILE))
    if article is None:
        raise HTTPException(status_code=404, detail="找不到这篇技术文章")
    script_hashes = ()
    if article.format == "html":
        content, toc = "", prepare_html_navigation(article.body)[1]
        script_hashes = approved_script_hashes(HTML_SCRIPT_ALLOWLIST, slug, article.body)
    else:
        html, toc = render_markdown_article(article)
        content = Markup(html)
    page = templates.get_template("article.html").render(
        article=article,
        content=content,
        toc=toc,
        signature=read_signature(),
        script_hashes=script_hashes,
    )
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})


@app.get("/records", include_in_schema=False)
def records() -> HTMLResponse:
    return render_page("records.html")


@app.get("/articles", include_in_schema=False)
def articles() -> HTMLResponse:
    catalog = load_articles(ARTICLES_FILE)
    return render_page(
        "articles.html",
        directory=STATIC_DIR.parent / "templates",
        ARTICLE_TITLE="见闻",
        ARTICLE_SCRIPT='<script src="/static/articles/carousel.js" defer></script>' if catalog else "",
        ARTICLE_CONTENT=render_directory(catalog, ARTICLES_PREVIEW),
    )


@app.get("/articles/images/{name}", include_in_schema=False)
def carousel_image(name: str) -> FileResponse:
    url = f"/articles/images/{name}"
    articles = load_articles(ARTICLES_FILE)
    if not any(entry.cover == url or any(image.src == url for image in entry.images) for entry in articles):
        raise HTTPException(status_code=404, detail="找不到图片")
    # Reuse the media cover resolver's filename, extension and symlink checks.
    from app.media_records import _cover_path
    path = _cover_path(CAROUSEL_DIR, name)
    if path is None:
        raise HTTPException(status_code=404, detail="找不到图片")
    return FileResponse(path, media_type=IMAGE_TYPES[path.suffix.lower()], headers={
        "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store",
    })


@app.get("/articles/{slug}", include_in_schema=False)
def article(slug: str) -> HTMLResponse:
    for entry in load_articles(ARTICLES_FILE):
        if entry.slug == slug:
            return render_page(
                "articles.html",
                directory=STATIC_DIR.parent / "templates",
                ARTICLE_TITLE=escape(entry.title),
                ARTICLE_SCRIPT="",
                ARTICLE_CONTENT=render_article(entry, ARTICLES_PREVIEW),
            )
    raise HTTPException(status_code=404, detail="找不到这篇文章")


@app.get("/records/media", include_in_schema=False)
def record_media() -> HTMLResponse:
    records = load_media_records(MEDIA_DIR)
    groups = None if records is None else group_media_records(records)
    slugs = {record.review for record in records or [] if record.review is not None}
    available_reviews = {slug for slug in slugs if read_media_review(MEDIA_DIR, slug) is not None}
    source_ids = {record: media_source_id(record) for record in records or [] if record.source_url}
    content = templates.get_template("_media_records.html").render(
        groups=groups, available_reviews=available_reviews, source_ids=source_ids,
    )
    response = render_page("record-media.html", MEDIA_CONTENT=content)
    response.analytics_content = {source_id: record.title for record, source_id in source_ids.items()}
    return response


@app.get("/records/media/covers/{name}", include_in_schema=False)
def media_cover(name: str) -> FileResponse:
    path = published_cover(MEDIA_DIR, name)
    if path is None:
        raise HTTPException(status_code=404, detail="找不到图片")
    return FileResponse(path, media_type=IMAGE_TYPES[path.suffix.lower()], headers={
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store",
    })


@app.get("/records/media/reviews/{slug}", include_in_schema=False)
def media_review(slug: str) -> HTMLResponse:
    records = load_media_records(MEDIA_DIR)
    record = next((entry for entry in records or [] if entry.review == slug), None)
    body = read_media_review(MEDIA_DIR, slug) if record is not None else None
    if body is None:
        raise HTTPException(status_code=404, detail="找不到此作品的长评")
    html, _ = render_markdown(body)
    page = templates.get_template("media_review.html").render(
        record=record, content=Markup(html), signature=read_signature(),
    )
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})


@app.get("/api/current")
def get_current(category: str | None = None) -> dict:
    today = date.today()
    if category is not None:
        if category not in ("technical", "personal"):
            raise HTTPException(status_code=422, detail="invalid category")
        notes = categorized_notes(NOTES_DIR, category, today)
        return {"today": today.isoformat(), "note": notes[0] if notes else None}
    return {"today": today.isoformat(), "note": current_note(NOTES_DIR, today)}


@app.get("/api/notes")
def get_notes(month: str = Query(description="Month in YYYY-MM format"), category: str | None = None) -> dict:
    match = MONTH_PATTERN.fullmatch(month)
    if match is None:
        raise HTTPException(status_code=422, detail="month must be YYYY-MM")
    year, month_number = int(match.group(1)), int(match.group(2))
    if year < 1:
        raise HTTPException(status_code=422, detail="invalid year")
    if category is not None:
        if category not in ("technical", "personal"):
            raise HTTPException(status_code=422, detail="invalid category")
        notes = [note for note in categorized_notes(NOTES_DIR, category) if note["date"].startswith(month + "-")]
        return {"month": month, "notes": notes}
    return {"month": month, "notes": monthly_notes(NOTES_DIR, year, month_number)}
