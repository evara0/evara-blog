"""Copy legacy article directories to a new flat directory; never modify sources."""

import argparse
from datetime import date, datetime
from pathlib import Path
import shutil

import yaml

from app.blog_categories import load_categories
from app.markdown_articles import SLUG, _read_html_metadata, _read_markdown_metadata


def migrate(source: Path, destination: Path, config: Path) -> int:
    source, destination = source.resolve(), destination.resolve()
    if not source.is_dir() or destination.exists() or destination.is_relative_to(source):
        raise ValueError("source must exist and destination must be a new directory outside source")
    categories, default, assignments = load_categories(config)
    prepared = []
    for folder in sorted(source.iterdir()):
        if folder.is_symlink():
            raise ValueError(f"Unsafe entry: {folder.name}")
        if folder.is_file() and folder.name != '.gitkeep':
            raise ValueError(f"Unexpected existing file: {folder.name}")
        if not folder.is_dir() or folder.is_symlink() or not SLUG.fullmatch(folder.name):
            continue
        md, html = folder / "index.md", folder / "index.html"
        path = md if md.exists() else html
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Missing or unsafe article: {folder.name}")
        assets = [p for p in folder.rglob('*') if p not in {md, html}]
        if any(p.is_symlink() for p in assets):
            raise ValueError(f"Unsafe asset: {folder.name}")
        with path.open(encoding='utf-8-sig') as stream:
            metadata = _read_markdown_metadata(stream) if path == md else _read_html_metadata(stream)
        if not isinstance(metadata, dict):
            raise ValueError(f"Invalid metadata: {folder.name}")
        published = metadata.get('date')
        if isinstance(published, str):
            published = date.fromisoformat(published)
        if not isinstance(published, date) or isinstance(published, datetime):
            raise ValueError(f"Invalid date: {folder.name}")
        category = metadata.get('category') or assignments.get(folder.name, default)
        if category not in categories:
            raise ValueError(f"Invalid category: {folder.name}")
        text = path.read_text(encoding='utf-8-sig')
        if path == md:
            if not metadata.get('category'):
                lines = text.splitlines(keepends=True)
                lines.insert(1, 'category: ' + yaml.safe_dump(category, allow_unicode=True, default_flow_style=True).strip().removesuffix('\n...') + '\n')
                text = ''.join(lines)
        else:
            metadata['category'] = category
            text = '---\n' + yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False) + '---\n' + text
        prepared.append((folder, f'{published.isoformat()}-{folder.name}{path.suffix}', text, assets))
    destination.mkdir(parents=True, exist_ok=False)
    for folder, name, text, assets in prepared:
        (destination / name).write_text(text, encoding='utf-8', newline='')
        for asset in assets:
            target = destination / 'assets' / folder.name / asset.relative_to(folder)
            if asset.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            elif asset.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(asset, target)
    return len(prepared)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--config', type=Path, required=True)
    args = parser.parse_args()
    print(f"Copied {migrate(args.source, args.destination, args.config)} articles")


if __name__ == '__main__':
    main()
