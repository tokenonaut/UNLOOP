"""Synthetic gate inputs. No test here observes a real ChatGPT session."""
import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tools import guide_gate as gate


class GuideGateTests(unittest.TestCase):
    def setUp(self):
        # The unbuilt source kit ships neither HTML nor the release manifest.
        self.docs = Path(self.enterContext(tempfile.TemporaryDirectory()))
        checksums = []
        pages = {}
        for name, revision in (("live", None), ("start", "start-111111111111"),
                               ("skills", "skills-222222222222"),
                               *((m, m + "-333333333333") for m in gate.MODULES)):
            page = "Guide set <code>0123456789ab</code>\n"
            if revision:
                label = "Module" if name in gate.MODULES else "Guide"
                page += f"{label} revision <code>{revision}</code>\n"
            body = page.encode()
            (self.docs / f"{name}.html").write_bytes(body)
            checksums.append(f"{hashlib.sha256(body).hexdigest()}  {name}.html\n")
            pages[name] = {"url": gate.address(name, "0123456789ab"),
                           "sha256": hashlib.sha256(body).hexdigest()}
            if revision:
                pages[name]["revision"] = revision
        raw = json.dumps({"schema": 1, "pages": pages, "set": "0123456789ab"}).encode()
        (self.docs / "flows.json").write_bytes(raw)
        checksums.append(f"{hashlib.sha256(raw).hexdigest()}  flows.json\n")
        (self.docs / "SHA256SUMS").write_bytes("".join(checksums).encode())
        self.ref = gate.reference(self.docs)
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
        links.append(self.ref["chatgpt"])
        pages["chatgpt"] = self.module(case, "chatgpt")
        return dict(case=case, channel="chatgpt-web-search", session="test-" + case,
                    evidence=case + "/reply", model="model-" + case, speed="speed-" + case,
                    at=self.now.isoformat(), manifest=self.ref["manifest"], result="PASS",
                    ordinary=True, new_chat=True, saved=True, blind=True, web_only=True,
                    task_ok=True, activity=case + "/activity", saved_evidence="fixture/saved",
                    pages=pages, first_reply=" ".join(links))

    def module(self, case, name):
        return dict(url=gate.ROOT + name + ".html?v=" + self.ref["set"], source=case + "/" + name,
                    set=self.ref["set"], revision=self.ref[name])

    def test_chat_requires_selected_module(self):
        for key, value in (("revision", "wrong"), ("source", "simple/live"), ("set", "mixed")):
            row = self.observation("simple")
            row["pages"]["chatgpt"][key] = value
            with self.assertRaises(ValueError):
                self.check([row, self.rows[1]])
        self.rows[0]["pages"]["dots"] = self.module("simple", "dots")
        with self.assertRaises(ValueError):
            self.check(self.rows)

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
        for name in ("dots", "codex"):
            row["pages"][name] = self.module("simple", name)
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

    def test_inconsistent_manifest_even_with_matching_checksum(self):
        path = self.docs / "flows.json"
        sums = self.docs / "SHA256SUMS"
        old = path.read_bytes()
        new = old.replace(b"chatgpt-333333333333", b"chatgpt-444444444444")
        path.write_bytes(new)
        sums.write_text(sums.read_text().replace(hashlib.sha256(old).hexdigest(),
                                                  hashlib.sha256(new).hexdigest()))
        with self.assertRaisesRegex(ValueError, "disagrees"):
            gate.reference(self.docs)

    def test_changed_export_without_checksum(self):
        (self.docs / "live.html").write_bytes(b"partial")
        with self.assertRaisesRegex(ValueError, "checksum"):
            gate.reference(self.docs)

    def test_default_reference_requires_a_built_export(self):
        if (gate.DOCS / "index.html").is_file():
            self.assertEqual(set(gate.reference()), {"manifest", "set", "start", "skills", *gate.MODULES})
        else:
            with self.assertRaises(FileNotFoundError):
                gate.reference()
