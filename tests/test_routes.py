"""Contract tests with synthetic observations only."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import build, flows
from tools.install import install, SKILL

CODE = flows.Surface(worktree=True, runner=True)
CHAT = flows.Surface(conversation=True, sources=True)
DOT = flows.Surface(persistent_task=True, activity=True)


def official(skill):
    return flows.Binding(skill, "affaan-m/ECC", "ecc@ecc", True, True)


class Routes(unittest.TestCase):
    def test_actual_signals_required(self):
        for cap, expected in [(CODE, "codex"), (CHAT, "chatgpt"), (DOT, "dots"),
                              (flows.Surface(), None), (flows.Surface(unknown=True), None),
                              (flows.Surface(worktree=True, runner="Codex"), None),
                              (flows.Surface(activity=True), None),
                              (flows.Surface(worktree=True, runner=True, activity=True,
                                             persistent_task=True), None)]:
            self.assertEqual(flows.select(cap), expected)
        with self.assertRaises(TypeError):
            flows.Surface(host="Codex")

    def test_ecc_discovery_is_not_execution(self):
        for available, state in [((), "unavailable"), (("search-first",), "partial"),
                                 (flows.SKILLS, "available")]:
            result = flows.workflow(CODE, [official(s) for s in available])
            self.assertEqual(result["ordinary"], [s for s in flows.SKILLS if s not in available])
            self.assertEqual(result["ecc"], state)
            self.assertEqual(result["eligible"], list(available))
            self.assertEqual(result["execution"], "UNVERIFIED")
        for cap in (CHAT, DOT, flows.Surface()):
            self.assertEqual(flows.workflow(cap, [official(s) for s in flows.SKILLS])["eligible"], [])
        self.assertEqual(flows.workflow(CODE, ("ecc@ecc", "plan"))["eligible"], [])

    def test_untrusted_or_unusable_bindings(self):
        for bad in [dict.fromkeys(flows.SKILLS, False), " ".join(flows.SKILLS), flows.SKILLS,
                    [flows.Binding("search-first", "mirror", "ecc@ecc", True, True)],
                    [flows.Binding("search-first", "affaan-m/ECC", "other", True, True)],
                    [flows.Binding("search-first", "affaan-m/ECC", "ecc@ecc", False, True)],
                    [flows.Binding("search-first", "affaan-m/ECC", "ecc@ecc", True, False)]]:
            self.assertEqual(flows.workflow(CODE, bad)["ecc"], "unavailable")
        planner = [official("plan-orchestrate")]
        self.assertFalse(flows.workflow(CODE, planner)["optional_plan"])
        self.assertTrue(flows.workflow(CODE, planner, existing_plan=True)["optional_plan"])

    def test_worker_rechecks_own_scope_and_generation(self):
        self.assertEqual(flows.worker(CHAT, "x", "x", review_only=True), "chatgpt")
        self.assertIsNone(flows.worker(CODE, "x", "y", review_only=True))
        self.assertIsNone(flows.worker(CODE, "", "", review_only=True))
        self.assertIsNone(flows.worker(CODE, "x", "x", review_only=False))
        self.assertIsNone(flows.worker(flows.Surface(), "x", "x", review_only=True))

    def test_default_install_has_codex_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            install(Path(tmp), apply=True)
            skill = (Path(tmp) / SKILL).read_text()
            for word in (*flows.SKILLS, "ecc@ecc", "independent", "unavailable"):
                self.assertIn(word, skill)
            self.assertFalse((Path(tmp) / "AGENTS.md").exists())


@unittest.skipUnless((build.ROOT / "docs/index.html").exists(), "needs built site")
class Release(unittest.TestCase):
    def setUp(self):
        self.docs = build.ROOT / "docs"
        self.pin = (self.docs / "flows.json").read_bytes()
        self.manifest = json.loads(self.pin)
        self.files = {name: (self.docs / (name + ".html")).read_bytes()
                      for name in ("live", "start", "skills", "dots", "codex", "chatgpt")}

    def test_single_module_and_no_other_reads(self):
        for cap, name in [(DOT, "dots"), (CHAT, "chatgpt"), (CODE, "codex"), (flows.Surface(), None)]:
            calls = []
            def read(url):
                calls.append(url)
                return self.files[url.split("/")[-1].split(".")[0]]
            self.assertEqual(flows.verify(cap, self.pin, read), name)
            paths = ["live", "start", "skills"] + ([name] if name else [])
            self.assertEqual(calls, [self.manifest["pages"][p]["url"] for p in paths])

    def test_unavailable_stale_and_conflicting(self):
        for name in ("live", "start", "skills", "codex"):
            url = self.manifest["pages"][name]["url"]
            for bad in (None, b"", b"old set", self.files["dots"]):
                def read(u):
                    return bad if u == url else self.files[u.split("/")[-1].split(".")[0]]
                with self.assertRaises((ValueError, FileNotFoundError)):
                    flows.verify(CODE, self.pin, read)
        self.manifest["pages"]["codex"]["url"] = "https://example.org/read"
        with self.assertRaises(ValueError):
            flows.verify(CODE, json.dumps(self.manifest).encode(), lambda url: self.fail(url))

    def test_export_with_swapped_module_labels(self):
        pages = self.manifest["pages"]
        a, b = [pages[n]["revision"].encode() for n in ("codex", "chatgpt")]
        bad = self.files["start"].replace(a, b"SWAP").replace(b, a).replace(b"SWAP", b)
        pages["start"]["sha256"] = hashlib.sha256(bad).hexdigest()
        self.files["start"] = bad
        with self.assertRaisesRegex(ValueError, "binding"):
            flows.verify(CODE, json.dumps(self.manifest).encode(),
                         lambda url: self.files[url.split("/")[-1].split(".")[0]])

    def test_independent_manifest(self):
        key = self.manifest["set"]
        for name, body in self.files.items():
            entry = self.manifest["pages"][name]
            self.assertEqual(hashlib.sha256(body).hexdigest(), entry["sha256"])
            self.assertEqual(body.count(f"Guide set <code>{key}</code>".encode()), 1)
            if name != "live":
                self.assertIn(f'<code>{entry["revision"]}</code>'.encode(), body)
            if name in ("chatgpt", "dots", "codex"):
                self.assertIn(entry["url"].encode(), self.files["start"])
                self.assertIn(entry["revision"].encode(), self.files["start"])
                self.assertNotIn(b"<script", body)
        self.assertNotIn(b"ecc@ecc", self.files["skills"])

    def test_module_change_rotates_pair_without_prompt_change(self):
        read = build.read
        def change(path):
            return read(path) + ("\nChange.\n" if path == "site/dots.md" else "")
        with patch.object(build, "read", change), patch.object(build.subprocess, "run") as pandoc:
            pandoc.return_value.stdout = ""
            data = build.generate()
        updated = json.loads(data["docs/flows.json"])
        self.assertNotEqual(updated["set"], self.manifest["set"])
        self.assertEqual(data["docs/chatgpt.txt"], (self.docs / "chatgpt.txt").read_bytes())
        for name in ("start", "skills", "chatgpt", "dots", "codex"):
            self.assertEqual(updated["pages"][name]["revision"] != self.manifest["pages"][name]["revision"],
                             name in ("start", "dots"))
