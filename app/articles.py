"""Read the public article catalog and render its directory and reading views."""

import json
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import HTTPException
from pydantic import BaseModel, Field, HttpUrl, model_validator


STATIC_IMAGE_PATTERN = r"^(?:/static/(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_.-]+\.(?:avif|gif|jpe?g|png|svg|webp)|/articles/images/[a-zA-Z0-9_-][a-zA-Z0-9_.-]*\.(?:avif|gif|jpe?g|png|webp))$"


class ArticleImage(BaseModel):
    after_paragraph: int = Field(ge=1)
    src: str = Field(pattern=STATIC_IMAGE_PATTERN)
    alt: str = Field(min_length=1)
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class Article(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    title: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    cover: str = Field(pattern=STATIC_IMAGE_PATTERN)
    cover_alt: str = Field(min_length=1)
    paragraphs: list[str] = Field(min_length=1)
    author: str | None = Field(default=None, min_length=1)
    source_url: HttpUrl | None = None
    images: list[ArticleImage] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_image_positions(self):
        if any(image.after_paragraph > len(self.paragraphs) for image in self.images):
            raise ValueError("article image refers to a missing paragraph")
        return self

    @property
    def url(self) -> str:
        return f"/articles/{self.slug}"


def load_articles(path: Path) -> list[Article]:
    try:
        records = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(records, list):
            raise ValueError("expected an array")
        articles = [Article.model_validate(record) for record in records]
        if len({article.slug for article in articles}) != len(articles):
            raise ValueError("article slugs must be unique")
        return articles
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as error:
        raise HTTPException(status_code=503, detail="文章目录暂时无法读取") from error


def cover_image(article: Article) -> str:
    return f'<img src="{escape(article.cover)}" alt="{escape(article.cover_alt)}" width="960" height="720">'


def source_link(article: Article) -> str:
    if not article.source_url:
        return ""
    url = str(article.source_url)
    label = "公众号原文" if urlsplit(url).hostname == "mp.weixin.qq.com" else "查看原文"
    return f'<a class="article-source" href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label} <span aria-hidden="true">↗</span><span class="source-new-window">（新窗口）</span></a>'


def render_directory(articles: list[Article], preview: bool) -> str:
    label = '<p class="articles-preview">本机验收样例</p>' if preview else ""
    heading = f'<header class="articles-heading"><h1>见闻</h1>{label}</header>'
    if not articles:
        return heading + """
          <div class="articles-empty">
            <div class="articles-empty-orbit" aria-hidden="true"></div>
            <p>还没有发布文章。</p>
          </div>"""

    index = "\n".join(index_item(article, i, len(articles)) for i, article in enumerate(articles))
    cards = "\n".join(
        f'<article class="article-card" inert>'
        f'<figure class="article-cover">{cover_image(article)}</figure>'
        f'<div class="article-card-copy"><div class="article-card-heading"><span class="article-card-number" aria-hidden="true">{i:02d}</span>'
        f'<h2>{escape(article.title)}</h2></div>'
        f'<div class="article-card-excerpt"><p>{escape(article.summary)}</p>'
        f'<div class="article-actions"><a class="article-read" href="{article.url}">阅读文章 <span aria-hidden="true">→</span></a>{source_link(article)}</div></div>'
        '</div></article>'
        for i, article in enumerate(articles, 1)
    )
    fallback = "\n".join(
        f'<li><a href="{article.url}">{escape(article.title)}</a><p>{escape(article.summary)}</p></li>'
        for article in articles
    )
    controls = """
            <div class="articles-controls" aria-label="转盘控制">
              <button type="button" data-step="-1" aria-label="上一篇">←</button>
              <span class="articles-page-count" aria-hidden="true"></span>
              <button type="button" data-step="1" aria-label="下一篇">→</button>
            </div>""" if len(articles) > 1 else ""
    slider = f"""
              <div class="article-ruler">
                <input type="range" min="0" max="{len(articles)-1}" value="0" step="1" aria-label="选择见闻篇目" aria-orientation="vertical">
                <span class="ruler-rail" aria-hidden="true"></span>
                <span class="ruler-ends" aria-hidden="true"></span>
              </div>""" if len(articles) > 1 else ""
    return f"""
          {f'<div class="articles-preview">{label}</div>' if preview else ''}
          <noscript><h1>见闻</h1></noscript>
          <ul class="articles-fallback">{fallback}</ul>
          <section class="articles-carousel{' is-single' if len(articles) == 1 else ''}" aria-label="见闻转盘" hidden>
            <div class="articles-index">
              <div class="selector-heading"><h1>见闻</h1><button class="directory-toggle" type="button" aria-expanded="false" aria-controls="articles-directory">目录 ⌄</button></div>
              <div class="article-dial" role="slider" tabindex="0" aria-label="拖动轮盘选择见闻" aria-valuemin="1" aria-valuemax="{len(articles)}" aria-valuenow="1"{' aria-disabled="true"' if len(articles) == 1 else ''}>
                <span class="dial-needle"></span><span class="dial-center"></span>
                <span class="dial-labels" aria-hidden="true"></span>
              </div>
              <p class="articles-count" aria-hidden="true"></p>
              <ol id="articles-directory">{index}</ol>
            </div>
            <div class="articles-visual">
              <div class="articles-track">{cards}</div>
              {slider}
              {controls}
            </div>
            <p class="articles-status" role="status"></p>
          </section>"""


def index_item(article: Article, position: int, total: int) -> str:
    angle = 360 * position / total - 25
    label_direction = " is-flipped" if 90 < angle < 270 else ""
    return (
        f'<li class="articles-spoke{label_direction}" style="--spoke-angle:{angle:g}deg">'
        f'<button type="button" aria-pressed="false" title="{escape(article.title)}">'
        f'<span class="articles-index-label"><span aria-hidden="true">{position + 1:02d}</span>'
        f'<span class="articles-index-title">{escape(article.title)}</span></span></button></li>'
    )


def render_article(article: Article, preview: bool) -> str:
    label = '<p class="articles-preview">本机验收样例</p>' if preview else ""
    byline = f'<p class="article-byline">{escape(article.author)}</p>' if article.author else ""
    source = source_link(article)
    images_by_paragraph = defaultdict(list)
    for image in article.images:
        images_by_paragraph[image.after_paragraph].append(
            f'<figure><img src="{escape(image.src)}" alt="{escape(image.alt)}" '
            f'width="{image.width}" height="{image.height}" loading="lazy"></figure>'
        )

    body = []
    for number, paragraph in enumerate(article.paragraphs, 1):
        body.append(f"<p>{escape(paragraph)}</p>")
        body.extend(images_by_paragraph.get(number, ()))

    return f"""
          <article class="article-reading">
            <a class="article-back" href="/articles">← 返回见闻目录</a>
            <header>{label}<h1>{escape(article.title)}</h1>{byline}<p>{escape(article.summary)}</p>{f'<div class="article-reading-actions">{source}</div>' if source else ''}</header>
            <figure>{cover_image(article)}</figure>
            <div class="article-prose">{''.join(body)}{f'<p>{source}</p>' if source else ''}</div>
          </article>"""
