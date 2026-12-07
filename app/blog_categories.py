"""Load blog navigation categories and optional per-article assignments."""

import json
import logging
from pathlib import Path

LOG = logging.getLogger(__name__)
DEFAULT_CONFIG = Path(__file__).with_name("blog_categories.json")


def load_categories(path: Path) -> tuple[list[str], str, dict[str, str]]:
    def read(source: Path) -> tuple[list[str], str, dict[str, str]]:
        data = json.loads(source.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("configuration must be an object")
        categories, default, articles = data.get("categories"), data.get("default"), data.get("articles", {})
        if (not isinstance(categories, list) or not categories
                or any(not isinstance(item, str) or not item.strip() or item != item.strip() for item in categories)
                or len(set(categories)) != len(categories) or default not in categories
                or not isinstance(articles, dict)
                or any(not isinstance(slug, str) or not isinstance(category, str) or category not in categories
                       for slug, category in articles.items())):
            raise ValueError("invalid categories, default or article assignments")
        return categories, default, articles

    try:
        return read(path)
    except FileNotFoundError:
        pass
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        LOG.warning("Cannot load blog category configuration %s: %s", path, exc)
    return read(DEFAULT_CONFIG)
