"""Maintenance commands for local visit analytics."""

import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
import json
import sqlite3

from app.analytics_store import configured_database, connect

# The site's operational dates use modern Asia/Shanghai time (UTC+08:00).
SITE_TIME = timezone(timedelta(hours=8), name="Asia/Shanghai")
SESSION_IDLE_MS = 30 * 60 * 1_000

TIMELINE = """
WITH events AS (
    SELECT id, id AS view_id, at_ms, 'page_view' AS kind, NULL AS content_id, 0 AS is_activity
    FROM page_views WHERE at_ms < :end
    UNION ALL
    SELECT id, view_id, at_ms, kind, content_id, 1 AS is_activity
    FROM activity WHERE at_ms < :end
)
SELECT events.*, v.path, v.browser_id, v.visible_ms, v.allowed_content,
       b.id IS NOT NULL AS is_confirmed,
       CASE WHEN :show_ip THEN ip.ip END AS ip
FROM events
JOIN page_views v ON v.id = events.view_id
LEFT JOIN confirmed_browsers b ON b.id = v.browser_id
LEFT JOIN client_ips ip ON :show_ip AND ip.event_id = events.id
WHERE :include_bots OR v.is_bot = 0
ORDER BY events.at_ms, events.is_activity, events.id
"""


def day_start(day: date) -> int:
    return int(datetime.combine(day, time.min, SITE_TIME).timestamp()) * 1_000


def local_time(milliseconds: int) -> datetime:
    return datetime.fromtimestamp(milliseconds / 1_000, SITE_TIME)


def stats(samples: list[int]) -> dict:
    return {
        "samples": len(samples),
        "mean_ms": round(sum(samples) / len(samples)) if samples else None,
    }


def query(db, start: int, end: int, *, details=False, show_ip=False, include_bots=False) -> dict:
    browsers = set()
    sessions = {}
    visits = 0
    traffic = Counter()
    pages = Counter()
    content = Counter()
    labels = {}
    durations = defaultdict(list)
    timelines = {}
    unlinked = []

    for row in db.execute(TIMELINE, {"end": end, "show_ip": show_ip, "include_bots": include_bots}):
        timestamp = row["at_ms"]
        kind = row["kind"]
        session = None
        if row["is_confirmed"]:
            browser = row["browser_id"]
            previous = sessions.get(browser)
            if previous is None or timestamp - previous[0] >= SESSION_IDLE_MS:
                session = (row["id"], timestamp)
                if timestamp >= start:
                    visits += 1
            else:
                session = previous[1]
            sessions[browser] = (timestamp, session)

        if timestamp < start:
            continue
        traffic[kind] += 1
        if session is not None:
            browsers.add(browser)
        if kind == "page_view":
            path = row["path"]
            pages[path] += 1
            if session is None:
                traffic["unlinked_page_view"] += 1
            if row["visible_ms"] is not None:
                durations[path].append(row["visible_ms"])

        title = None
        if row["content_id"] is not None:
            key = kind, row["content_id"]
            content[key] += 1
            title = json.loads(row["allowed_content"]).get(row["content_id"])
            labels[key] = title

        starts_session = session is not None and row["id"] == session[0]
        if details and (kind != "visible_time" or starts_session):
            item = {"time": local_time(timestamp).isoformat(), "kind": kind, "path": row["path"]}
            if kind == "page_view":
                item["visible_ms"] = row["visible_ms"]
            if row["content_id"] is not None:
                item.update(content_id=row["content_id"], title=title)
            if show_ip:
                item["ip"] = row["ip"]
            if session is None:
                unlinked.append(item)
            else:
                session_id, began_at = session
                if session_id not in timelines:
                    timelines[session_id] = {
                        "started_at": local_time(began_at).isoformat(), "events": [],
                    }
                timelines[session_id]["events"].append(item)

    output = {
        "page_views": traffic["page_view"],
        "visits": visits,
        "unique_browsers": len(browsers),
        "unlinked_page_views": traffic["unlinked_page_view"],
        "visible_time": stats([sample for path_samples in durations.values() for sample in path_samples]),
        "pages": [
            {"path": path, "page_views": count, "visible_time": stats(durations[path])}
            for path, count in pages.most_common()
        ],
        "content": [
            {"kind": key[0], "content_id": key[1], "title": labels[key], "count": count}
            for key, count in content.most_common()
        ],
    }
    if details:
        output.update(sessions=list(timelines.values()), unlinked_events=unlinked)
    return output


def daily_reports(db, first: date, stop: date, *, save: bool) -> list[dict]:
    reports = []
    today = datetime.now(SITE_TIME).date()
    day = first
    while day < stop:
        key = day.isoformat()
        next_day = day + timedelta(days=1)
        stored = db.execute("SELECT * FROM daily_reports WHERE day = ?", (key,)).fetchone()
        if stored is not None and stored["is_frozen"]:
            report = json.loads(stored["report"])
        else:
            report = query(db, day_start(day), day_start(next_day))
            if save and day < today:
                db.execute(
                    """INSERT INTO daily_reports (day, report) VALUES (?, ?)
                       ON CONFLICT(day) DO UPDATE SET report = excluded.report
                       WHERE daily_reports.is_frozen = 0""",
                    (key, json.dumps(report)),
                )
        reports.append({"day": key, **report})
        day = next_day
    return reports


def cleanup(db, scope: str, before: date, *, execute: bool) -> dict:
    cutoff = day_start(before)
    if execute:
        db.execute("BEGIN IMMEDIATE")
    if scope == "ips":
        condition = "at_ms < ?"
        tables = {"client_ips": condition}
    else:
        matching_views = "view_id IN (SELECT id FROM page_views WHERE at_ms < ?)"
        tables = {"page_views": "at_ms < ?", "activity": matching_views, "client_ips": matching_views}
    matches = {
        table: db.execute(f"SELECT count(*) FROM {table} WHERE {condition}", (cutoff,)).fetchone()[0]
        for table, condition in tables.items()
    }
    if execute and scope == "ips":
        db.execute("DELETE FROM client_ips WHERE at_ms < ?", (cutoff,))
    if execute and scope == "events" and matches["page_views"]:
        # Keep existing aggregates readable even after their detail has been removed.
        db.execute("UPDATE daily_reports SET is_frozen = 1")
        db.execute("DELETE FROM page_views WHERE at_ms < ?", (cutoff,))
        db.execute("DELETE FROM confirmed_browsers WHERE id NOT IN (SELECT browser_id FROM page_views)")
    return {"scope": scope, "before": before.isoformat(), "executed": execute, "matches": matches}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("summary", "daily", "details"):
        command = commands.add_parser(name)
        command.add_argument("--from", dest="first", required=True, type=date.fromisoformat)
        command.add_argument("--to", dest="stop", required=True, type=date.fromisoformat,
                             help="exclusive end date in Asia/Shanghai")
        if name == "daily":
            command.add_argument("--save", action="store_true")
        else:
            command.add_argument("--include-bots", action="store_true")
            if name == "details":
                command.add_argument("--show-ip", action="store_true")

    command = commands.add_parser("cleanup")
    command.add_argument("--scope", choices=("ips", "events"), required=True)
    command.add_argument("--before", required=True, type=date.fromisoformat)
    command.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "cleanup" and args.before > datetime.now(SITE_TIME).date():
        parser.error("--before must be today or earlier in Asia/Shanghai")
    if args.command != "cleanup" and args.first >= args.stop:
        parser.error("--from must be earlier than --to")

    try:
        path = configured_database()
        if path is None or not path.is_file():
            parser.error("analytics database is unavailable; verify EVARA_ANALYTICS_DB and generate a page view")
        with connect(path) as db:
            if args.command == "daily" and args.save:
                db.execute("BEGIN IMMEDIATE")
            elif args.command != "cleanup" or not args.execute:
                db.execute("BEGIN")
            if args.command == "cleanup":
                output = cleanup(db, args.scope, args.before, execute=args.execute)
            elif args.command == "daily":
                output = daily_reports(db, args.first, args.stop, save=args.save)
            else:
                output = query(
                    db, day_start(args.first), day_start(args.stop),
                    details=args.command == "details", show_ip=getattr(args, "show_ip", False),
                    include_bots=args.include_bots,
                )
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Analytics command failed ({type(error).__name__}).\n")
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
