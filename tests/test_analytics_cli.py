from datetime import date
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from app.analytics import day_start, query
from app.analytics_store import Activity, PageView, connect, write_activity, write_view


class AnalyticsCLITests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.path = Path(directory) / "analytics.sqlite3"
        self.day = date(2025, 1, 1)
        self.next_day = date(2025, 1, 2)
        self.start = day_start(self.day)
        midnight = day_start(self.next_day)
        with connect(self.path, initialize=True) as db:
            self.add_view(db, "first", midnight - 30_000, "/")
            self.add_view(db, "article", midnight - 10_000, "/blog/example")
            self.add_view(db, "refresh", midnight + 20_000, "/blog/example")
            self.add_view(db, "returned", midnight + 1_820_000, "/blog")
            self.add_view(db, "rejected-cookie", midnight + 1_830_000, "/", confirmed=False)
            self.add_view(db, "bot", midnight + 1_840_000, "/", browser="robot", bot=True)
            write_activity(db, Activity(
                "open", "returned", "token", midnight + 1_825_000, "content_open",
                "slug", None, "browser", "192.0.2.1",
            ))
            write_activity(db, Activity(
                "heartbeat", "article", "token", midnight + 1_000, "visible_time",
                None, 10_000, "browser", "192.0.2.1",
            ))

    def add_view(self, db, ident, now, path, *, browser="browser", confirmed=True, bot=False):
        write_view(db, PageView(
            ident, "token", now, path, browser if confirmed else ident, confirmed, bot,
            {"slug": "Example"}, "192.0.2.1",
        ))

    def cli(self, *args):
        run = subprocess.run(
            [sys.executable, "-m", "app.analytics", *args], capture_output=True, text=True,
            env={**os.environ, "EVARA_ANALYTICS_DB": str(self.path)}, check=True,
        )
        return json.loads(run.stdout)

    def test_totals_sessions_dashboard_and_explicit_ip(self):
        start = ("--from", "2025-01-01", "--to", "2025-01-03")
        totals = self.cli("summary", *start)
        self.assertEqual((totals["page_views"], totals["visits"], totals["unique_browsers"]), (5, 2, 1))
        self.assertEqual(totals["unlinked_page_views"], 1)
        self.assertEqual(totals["visible_time"], {"samples": 1, "mean_ms": 10_000})
        self.assertEqual(totals["content"], [
            {"kind": "content_open", "content_id": "slug", "title": "Example", "count": 1},
        ])
        with_bots = self.cli("summary", *start, "--include-bots")
        self.assertEqual(with_bots["page_views"], 6)
        details = self.cli("details", *start)["sessions"]
        self.assertEqual(len(details[0]["events"]), 3)
        self.assertNotIn("ip", details[0]["events"][0])
        details = self.cli("details", *start, "--show-ip")["sessions"]
        self.assertEqual(details[0]["events"][0]["ip"], "192.0.2.1")
        daily = self.cli("daily", *start)
        self.assertEqual([(r["page_views"], r["visits"]) for r in daily], [(2, 1), (3, 1)])

    def test_cleanup_is_preview_only_until_executed_and_preserves_daily_reports(self):
        period = ("--from", "2025-01-01", "--to", "2025-01-03")
        saved = self.cli("daily", *period, "--save")
        self.assertEqual(self.cli("daily", *period, "--save"), saved)
        args = ("--scope", "ips", "--before", "2025-01-02")
        preview = self.cli("cleanup", *args)
        self.assertEqual(preview["matches"], {"client_ips": 2})
        self.assertFalse(preview["executed"])
        self.assertEqual(preview["matches"], self.cli("cleanup", *args, "--execute")["matches"])
        with connect(self.path) as db:
            self.assertEqual(query(db, self.start, day_start(self.next_day))["page_views"], 2)
            self.assertEqual(db.execute("SELECT count(*) FROM client_ips WHERE at_ms < ?",
                                        (day_start(self.next_day),)).fetchone()[0], 0)
        args = ("--scope", "events", "--before", "2025-01-02")
        self.assertEqual(self.cli("cleanup", *args)["matches"],
                         {"page_views": 2, "activity": 1, "client_ips": 1})
        with connect(self.path) as db:
            self.assertEqual(query(db, self.start, day_start(self.next_day))["page_views"], 2)
        self.cli("cleanup", *args, "--execute")
        with connect(self.path) as db:
            self.assertEqual(query(db, self.start, day_start(self.next_day))["page_views"], 0)
            self.assertEqual(db.execute("SELECT count(*) FROM activity").fetchone()[0], 1)
        self.assertEqual(self.cli("daily", *period, "--save"), saved)


if __name__ == "__main__":
    unittest.main()
