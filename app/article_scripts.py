"""Match an HTML article's inline scripts against its local CSP allowlist."""

from base64 import b64encode
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import re
import tomllib


SCRIPT_HASH = re.compile(r"sha256-[A-Za-z0-9+/]{43}=")


class _InlineScripts(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hashes: set[str] = set()
        self.script: list[str] | None = None
        self.has_external_script = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script":
            self.has_external_script |= any(name == "src" for name, _ in attrs)
            self.script = []

    def handle_data(self, data: str) -> None:
        if self.script is not None:
            self.script.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self.script is not None:
            digest = sha256("".join(self.script).encode("utf-8")).digest()
            self.hashes.add(f"sha256-{b64encode(digest).decode('ascii')}")
            self.script = None


def inline_script_hashes(document: str) -> tuple[str, ...]:
    """Calculate CSP hashes for a complete document with inline scripts only."""
    parser = _InlineScripts()
    try:
        parser.feed(document.replace("\r\n", "\n").replace("\r", "\n"))
        parser.close()
    except AssertionError:
        return ()
    if parser.has_external_script or parser.script is not None:
        return ()
    return tuple(sorted(parser.hashes))


def approved_script_hashes(allowlist: Path, slug: str, document: str) -> tuple[str, ...]:
    try:
        with allowlist.open("rb") as source:
            entry = tomllib.load(source).get(slug)
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        return ()
    declared = entry.get("script_hashes") if isinstance(entry, dict) else None
    if not isinstance(declared, list) or not declared or not all(
        isinstance(value, str) and SCRIPT_HASH.fullmatch(value) for value in declared
    ):
        return ()
    actual = inline_script_hashes(document)
    return actual if set(declared) == set(actual) else ()
