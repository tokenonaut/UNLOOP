"""Synthetic gate inputs. No test here observes a real ChatGPT session."""
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tools import guide_gate as gate


class GuideGateTests(unittest.TestCase):
    def setUp(self):
        self.ref = gate.reference()
        self.now = datetime.now(timezone.utc)
        self.since = self.now - timedelta(minutes=5)
        self.rows = [self.observation(case) for case in ("simple", "complex")]

    def observation(self, case):
        pages = {}
        links = []
        for name in gate.NAMES:
            url = gate.ROOT + name + ".html"
            page = {"source": case + "/" + name, "set": self.ref["set"]}
            if name != "live":
                url += "?v=" + self.ref["set"]
                page["revision"] = self.ref[name]
                links.append(f'[{self.ref[name]}]({url})')
            pages[name] = dict(page, url=url)
        pages["live"]["text"] = " ".join(pages[n]["url"] for n in ("start", "skills"))
        return dict(case=case, channel="chatgpt-web-search", session="test-" + case,
                    evidence=case + "/reply", model="model-" + case, speed="speed-" + case,
                    at=self.now.isoformat(), manifest=self.ref["manifest"], result="PASS",
                    ordinary=True, new_chat=True, saved=True, blind=True, web_only=True,
                    task_ok=True, activity=case + "/activity", saved_evidence="fixture/saved",
                    pages=pages, first_reply=" ".join(links))

    def check(self, rows, mode="chat"):
        return gate.evaluate(mode, rows, self.ref, self.since, self.now)

    def test_independent_pair(self):
        self.assertEqual(self.check(self.rows), "PASS")

    def test_incomplete_or_unavailable(self):
        for rows in ([], self.rows[:1], [self.rows[0], dict(self.rows[1], result="UNAVAILABLE")]):
            self.assertEqual(self.check(rows), "UNAVAILABLE")

    def test_no_substitute_or_reused_evidence(self):
        for channel in ("guest", "browser", "git", "attachment", "codex", "cache", "parent"):
            with self.subTest(channel=channel), self.assertRaises(ValueError):
                self.check([self.rows[0], dict(self.rows[1], channel=channel)])
        for key in ("ordinary", "new_chat", "saved", "blind", "web_only", "task_ok"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check([self.rows[0], dict(self.rows[1], **{key: False})])
        for key in ("session", "activity", "evidence", "case", "speed", "model"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check([self.rows[0], dict(self.rows[1], **{key: self.rows[0][key]})])

    def test_reused_sources_and_old_index_with_current_set(self):
        with self.assertRaises(ValueError):
            self.check([self.rows[0], dict(self.rows[1], pages=self.rows[0]["pages"])])
        live = self.rows[0]["pages"]["live"]
        live["text"] += " " + gate.ROOT + "start.html?v=1234abcdef05"
        with self.assertRaises(ValueError):
            self.check(self.rows)
        live["text"] = "Instructions Skills"
        with self.assertRaises(ValueError):
            self.check(self.rows)

    def test_bare_reply_link_is_valid_but_bare_only_activity_is_insufficient(self):
        row = self.rows[0]
        row["first_reply"] = row["first_reply"].replace("?v=" + self.ref["set"], "")
        self.assertEqual(self.check(self.rows), "PASS")
        row["pages"]["start"]["url"] = gate.ROOT + "start.html"
        with self.assertRaises(ValueError):
            self.check(self.rows)

    def test_old_or_unsubstantiated_result(self):
        for change in (dict(at=(self.since - timedelta(seconds=1)).isoformat()),
                       dict(at=(self.now + timedelta(seconds=1)).isoformat()),
                       dict(at="2026-01-01"), dict(manifest="stale"), dict(result="FAIL"),
                       dict(activity=" "), dict(saved_evidence=""), dict(model=""),
                       dict(first_reply="42"),
                       dict(first_reply=self.rows[0]["first_reply"] + " **Guide set** `1234abcdef05`"),
                       dict(first_reply=self.rows[0]["first_reply"]
                                                   + " start-aaaaaaaaaaaa skills-bbbbbbbbbbbb")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check([dict(self.rows[0], **change), self.rows[1]])

    def test_coherent_old_set_mixed_and_missing_pages(self):
        pages = self.rows[0]["pages"]
        for page in pages.values():
            page["set"] = "stale"
            with self.assertRaises(ValueError):
                self.check(self.rows)
        for key, value in (("revision", "start-aaaaaaaaaaaa"), ("source", ""),
                           ("url", gate.ROOT + "start.html?v=old")):
            rows = [self.observation("simple"), self.rows[1]]
            rows[0]["pages"]["start"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check(rows)
        del self.rows[1]["pages"]["skills"]
        with self.assertRaises(KeyError):
            self.check(self.rows[1:])

    def test_http_and_dom_require_their_own_record(self):
        row = dict(self.rows[0], channel="pages-http-dom")
        for page in row["pages"].values():
            page.update(http=200, dom=True)
        for name in ("start", "skills"):
            row["pages"][name + "_bare"] = dict(row["pages"][name], source=name + "/direct",
                                                url=gate.ROOT + name + ".html")
        self.assertEqual(self.check([row], "pages"), "PASS")
        with self.assertRaises(ValueError):
            self.check([row, self.rows[1]])
        for key, value in (("http", 404), ("dom", False), ("set", "stale")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                page = row["pages"]["skills_bare"]
                previous = page[key]
                page[key] = value
                self.check([row], "pages")
            page[key] = previous

    def test_changed_export_without_checksum(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp)
            (docs / "SHA256SUMS").write_bytes((gate.DOCS / "SHA256SUMS").read_bytes())
            (docs / "live.html").write_bytes(b"partial")
            with self.assertRaisesRegex(ValueError, "checksum"):
                gate.reference(docs)
