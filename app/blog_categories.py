"""Load blog navigation categories and the default category."""

import json
import logging
import re
from pathlib import Path

LOG = logging.getLogger(__name__)
DEFAULT_CONFIG = Path(__file__).with_name("blog_categories.json")


def load_categories(path: Path) -> tuple[list[str], str]:
    def read(source: Path) -> tuple[list[str], str]:
        data = json.loads(source.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("configuration must be an object")
        categories, default = data.get("categories"), data.get("default")
        if (not isinstance(categories, list) or not categories
                or any(not isinstance(item, str) or not item.strip() or item != item.strip() for item in categories)
                or len(set(categories)) != len(categories) or default not in categories):
            raise ValueError("invalid categories or default")
        return categories, default

    try:
        return read(path)
    except FileNotFoundError:
        pass
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        LOG.warning("Cannot load blog category configuration %s: %s", path, exc)
    return read(DEFAULT_CONFIG)


def load_category_directories(path: Path) -> dict[str, str]:
    """Read optional directory mappings from the same effective category configuration."""
    categories, default = load_categories(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict) or data.get("categories") != categories or data.get("default") != default:
            raise ValueError("invalid category configuration")
    except (FileNotFoundError, OSError, UnicodeError, ValueError, TypeError):
        data = json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8-sig"))
    mapping = data.get("directories", {})
    if (not isinstance(mapping, dict) or any(
        not isinstance(key, str) or re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key) is None
        or key in {"assets", "pending"} or not isinstance(value, str) or value not in categories
        for key, value in mapping.items()
    ) or len(set(mapping.values())) != len(mapping)):
        LOG.warning("Invalid article directory mapping")
        return {}
    return mapping
