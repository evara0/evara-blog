"""Persistent, local-only storage for blog traffic."""

from contextlib import contextmanager
from dataclasses import dataclass
import json
import logging
import os
from pathlib import Path
from queue import Empty, Full, Queue
import sqlite3
from threading import Thread
import time

logger = logging.getLogger(__name__)
DEFAULT_DATABASE = Path(__file__).resolve().parents[1] / ".site-data" / "analytics.sqlite3"
SCHEMA = """
CREATE TABLE IF NOT EXISTS page_views (
    id TEXT PRIMARY KEY,
    at_ms INTEGER NOT NULL,
    path TEXT NOT NULL,
    browser_id TEXT NOT NULL,
    is_bot INTEGER NOT NULL CHECK (is_bot IN (0, 1)),
    allowed_content TEXT NOT NULL,
    token TEXT NOT NULL,
    visible_ms INTEGER
);
CREATE INDEX IF NOT EXISTS page_views_time ON page_views(at_ms);
CREATE TABLE IF NOT EXISTS confirmed_browsers (
    id TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS activity (
    id TEXT PRIMARY KEY,
    view_id TEXT NOT NULL REFERENCES page_views(id) ON DELETE CASCADE,
    at_ms INTEGER NOT NULL,
    kind TEXT NOT NULL,
    content_id TEXT
);
CREATE INDEX IF NOT EXISTS activity_view ON activity(view_id);
CREATE INDEX IF NOT EXISTS activity_time ON activity(at_ms);
CREATE TABLE IF NOT EXISTS client_ips (
    event_id TEXT PRIMARY KEY,
    view_id TEXT NOT NULL REFERENCES page_views(id) ON DELETE CASCADE,
    at_ms INTEGER NOT NULL,
    ip TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS client_ips_view ON client_ips(view_id);
CREATE INDEX IF NOT EXISTS client_ips_time ON client_ips(at_ms);
CREATE TABLE IF NOT EXISTS daily_reports (
    day TEXT PRIMARY KEY,
    report TEXT NOT NULL,
    is_frozen INTEGER NOT NULL DEFAULT 0 CHECK (is_frozen IN (0, 1))
);
"""


def configured_database() -> Path | None:
    value = os.environ.get("EVARA_ANALYTICS_DB")
    if value == "off":
        return None
    path = Path(value).resolve() if value else DEFAULT_DATABASE
    if path.is_relative_to(Path(__file__).resolve().parent / "static"):
        raise ValueError("analytics database cannot be inside the public static directory")
    return path


@contextmanager
def connect(path: Path, *, initialize: bool = False):
    if initialize:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        descriptor = os.open(path, os.O_CREAT | os.O_WRONLY, 0o600)
        os.close(descriptor)
    database = sqlite3.connect(f"{path.resolve().as_uri()}?mode=rw", uri=True, timeout=2)
    try:
        database.row_factory = sqlite3.Row
        database.execute("PRAGMA foreign_keys = ON")
        if initialize:
            for attempt in range(3):
                try:
                    database.execute("PRAGMA journal_mode = WAL").fetchone()
                    break
                except sqlite3.OperationalError as error:
                    if error.sqlite_errorcode not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED) or attempt == 2:
                        raise
                    time.sleep(0.05)
            database.executescript(SCHEMA)
        with database:
            yield database
    finally:
        database.close()


@dataclass(frozen=True)
class PageView:
    id: str
    token: str
    at_ms: int
    path: str
    browser_id: str
    is_confirmed: bool
    is_bot: bool
    allowed_content: dict[str, str]
    ip: str | None


@dataclass(frozen=True)
class Activity:
    id: str
    view_id: str
    token: str
    at_ms: int
    kind: str
    content_id: str | None
    visible_ms: int | None
    browser_id: str | None
    ip: str | None


def write_view(db: sqlite3.Connection, view: PageView) -> None:
    db.execute(
        """INSERT INTO page_views (id, token, at_ms, path, browser_id, is_bot, allowed_content)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (view.id, view.token, view.at_ms, view.path, view.browser_id, view.is_bot,
         json.dumps(view.allowed_content)),
    )
    if view.is_confirmed:
        confirm_browser(db, view.browser_id)
    write_ip(db, view.id, view.id, view.at_ms, view.ip)


def confirm_browser(db: sqlite3.Connection, browser_id: str) -> None:
    db.execute("INSERT OR IGNORE INTO confirmed_browsers VALUES (?)", (browser_id,))


def write_ip(db: sqlite3.Connection, event_id: str, view_id: str, at_ms: int, ip: str | None) -> None:
    if ip:
        db.execute("INSERT INTO client_ips VALUES (?, ?, ?, ?)", (event_id, view_id, at_ms, ip))


def write_activity(db: sqlite3.Connection, activity: Activity) -> bool | None:
    view = db.execute("SELECT * FROM page_views WHERE id = ?", (activity.view_id,)).fetchone()
    if view is None:
        return None
    if activity.token != view["token"]:
        return False
    if db.execute("SELECT 1 FROM activity WHERE id = ?", (activity.id,)).fetchone():
        return True

    if activity.kind == "visible_time":
        elapsed = max(0, activity.at_ms - view["at_ms"])
        if activity.visible_ms > elapsed + 2_000:
            return False
    else:
        expected_kind = {"/blog": "content_open", "/records/media": "content_click"}.get(view["path"])
        if activity.kind != expected_kind or activity.content_id not in json.loads(view["allowed_content"]):
            return False

    if activity.browser_id == view["browser_id"]:
        confirm_browser(db, activity.browser_id)

    if activity.kind == "visible_time":
        if view["visible_ms"] is not None and activity.visible_ms <= view["visible_ms"]:
            return True
        db.execute("UPDATE page_views SET visible_ms = ? WHERE id = ?", (activity.visible_ms, view["id"]))

    db.execute(
        "INSERT INTO activity VALUES (?, ?, ?, ?, ?)",
        (activity.id, activity.view_id, max(view["at_ms"], activity.at_ms), activity.kind, activity.content_id),
    )
    write_ip(db, activity.id, activity.view_id, activity.at_ms, activity.ip)
    return True


_STOP = object()


class AnalyticsWriter:
    """Serialize local writes, independently of the HTTP response."""

    def __init__(self, path: Path):
        self.path = path
        self.queue = Queue(maxsize=256)
        self.thread = Thread(target=self._run, name="visit-analytics", daemon=True)
        self.thread.start()

    def submit(self, event: PageView | Activity) -> bool:
        try:
            self.queue.put_nowait(event)
            return True
        except Full:
            logger.warning("Analytics queue full, dropped one event")
            return False

    def close(self) -> None:
        self.queue.put(_STOP)
        self.thread.join()

    def _run(self) -> None:
        stopping = False
        initialized = False
        while not stopping:
            first = self.queue.get()
            batch = []
            item = first
            while item is not _STOP:
                batch.append(item)
                if len(batch) >= 32:
                    break
                try:
                    item = self.queue.get_nowait()
                except Empty:
                    break
            stopping = item is _STOP
            if not batch:
                continue
            try:
                pending = []
                with connect(self.path, initialize=not initialized) as db:
                    db.execute("BEGIN IMMEDIATE")
                    for event in batch:
                        if isinstance(event, PageView):
                            write_view(db, event)
                        elif write_activity(db, event) is None:
                            pending.append(event)
                initialized = True
                # Another worker may have sent the HTML while its page record is still queued.
                for delay in (0.02, 0.05, 0.10):
                    if not pending:
                        break
                    time.sleep(delay)
                    with connect(self.path) as db:
                        db.execute("BEGIN IMMEDIATE")
                        pending = [event for event in pending if write_activity(db, event) is None]
            except (OSError, sqlite3.Error) as error:
                initialized = False
                logger.error("Analytics write failed, dropped %d events (%s)", len(batch), type(error).__name__)
