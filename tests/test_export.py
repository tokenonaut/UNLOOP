import csv
import hashlib
import html
import json
import re
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urljoin

from tools.build import ROOT, SKILL, chatgpt_prompt, export_sources

DOCS = ROOT / "docs"


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls, self.ids = [], set()
        self.profiles = []
        self.by_id = {}

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "button" and "data-mode" in values:
            self.profiles.append(values)
        for key, value in attrs:
            if key == "id":
                if value in self.ids:
                    raise ValueError("duplicate anchor: " + value)
                self.ids.add(value)
                self.by_id[value] = values
            if key in ("href", "src"):
                self.urls.append(value)


class SourceTests(unittest.TestCase):
    def test_chatgpt_usage_matches_download(self):
        readme = (ROOT / "README.md").read_text()
        usage = readme.split("\n## Usage\n", 1)[1].split("\n## ", 1)[0]
        prompt = chatgpt_prompt(usage)
        self.assertEqual(prompt, (DOCS / "chatgpt.txt").read_text())
        self.assertEqual(prompt, chatgpt_prompt(readme))
        self.assertLessEqual(len(prompt), 1500)
        self.assertNotIn("https://", prompt)

    def test_chatgpt_prompt_boundaries(self):
        block = "<!-- unloop:chatgpt -->\n```text\n{}\n```\n"
        self.assertEqual(len(chatgpt_prompt(block.format("x" * 1499))), 1500)
        for invalid in ("", block.format("   "), block.format("x" * 1500), block.format("x") * 2):
            with self.assertRaises(ValueError):
                chatgpt_prompt(invalid)

    def test_metrics_and_urls(self):
        with (ROOT / "research/model-evidence.csv").open() as source:
            data = list(csv.DictReader(source))
        self.assertEqual(len(data), 36)
        keys = set()
        for row in data:
            self.assertTrue(row["locator"])
            self.assertTrue(row["source_url"].startswith("https://"))
            float(row["value"])
            keys.add(tuple(row[k] for k in ("study", "model", "population", "metric")))
        self.assertEqual(len(keys), len(data))
        self.assertEqual((ROOT / "research/sources.csv").read_text(), export_sources())

    def test_role_files_and_playbook(self):
        for name in ("mapper", "challenger", "verifier"):
            from tools.review import role_text
            self.assertTrue(role_text("unloop_" + name))
        self.assertEqual((ROOT / "AGENTS.md").read_bytes(), (DOCS / "AGENTS.md").read_bytes())
        raw = (ROOT / SKILL).read_text().split("\n---\n", 1)[1].lstrip()
        self.assertEqual(raw, (DOCS / "unloop.txt").read_text())

    def test_pilot_grade(self):
        for name in ("team", "baseline", "core"):
            record = json.loads((ROOT / "lab/pilot" / (name + ".json")).read_text())
            self.assertTrue(record["passed"])
            self.assertEqual(len(record["checks"]), 6)
            self.assertTrue(all(record["checks"].values()))


@unittest.skipUnless((DOCS / "index.html").exists(), "run tools/build.py to test the Pages export")
class ExportTests(unittest.TestCase):
    def test_relative_links(self):
        pages = {}
        for file in DOCS.glob("*.html"):
            page = Links()
            page.feed(file.read_text())
            pages[file] = page
        for file, page in pages.items():
            for href in page.urls:
                url = urlsplit(href)
                if url.scheme:
                    self.assertEqual(url.scheme, "https")
                    continue
                self.assertFalse(url.path.startswith("/"))
                path = (file.parent / url.path) if url.path else file
                for base in ("file:///offline/docs/", "https://example.org/project/"):
                    resolved = urljoin(base + file.name, href)
                    self.assertTrue(resolved.startswith(base), resolved)
                    self.assertFalse(urlsplit(resolved).path.endswith("/"), resolved)
                self.assertTrue(path.is_file(), href)
                if url.fragment:
                    self.assertIn(url.fragment, pages[path].ids, href)

    def test_text_to_copy(self):
        markup = (DOCS / 'index.html').read_text()
        for key, file in [('chatgpt', 'chatgpt.txt'), ('core', 'AGENTS.md'), ('deep', 'unloop.txt')]:
            pane = re.search(f'<pre id="{key}"[^>]*>(.*?)</pre>', markup, re.S)
            self.assertIsNotNone(pane)
            self.assertEqual(html.unescape(pane.group(1)), (DOCS / file).read_text())

    def test_chatgpt_is_default_with_or_without_javascript(self):
        page = Links()
        page.feed((DOCS / "index.html").read_text())
        self.assertEqual(page.by_id["raw"]["href"], "chatgpt.txt")
        self.assertEqual([(b["data-mode"], b["data-file"]) for b in page.profiles],
                         [("chatgpt", "chatgpt.txt"), ("deep", "unloop.txt"), ("core", "AGENTS.md")])
        for button in page.profiles:
            key = button["data-mode"]
            self.assertEqual(button["aria-pressed"], "true" if key == "chatgpt" else "false")
            for element in (key, key + "-help"):
                self.assertEqual("hidden" in page.by_id[element], key != "chatgpt")

    def test_manifest(self):
        listed = set()
        for line in (DOCS / "SHA256SUMS").read_text().splitlines():
            digest, file = line.split("  ", 1)
            listed.add(file)
            self.assertEqual(hashlib.sha256((DOCS / file).read_bytes()).hexdigest(), digest)
        self.assertEqual(listed, {f.name for f in DOCS.iterdir()} - {"SHA256SUMS"})

    def test_kit(self):
        with zipfile.ZipFile(DOCS / "unloop-kit.zip") as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn("unloop/" + SKILL, archive.namelist())
            self.assertIn("unloop/docs/chatgpt.txt", archive.namelist())
            for name in archive.namelist():
                relative = name.removeprefix("unloop/")
                self.assertFalse(set(Path(relative).parts) & {".git", ".env", ".runs", "__pycache__", ".."})
                self.assertEqual(archive.read(name), (ROOT / relative).read_bytes(), relative)

    def test_unbuilt_kit_links(self):
        import posixpath
        with zipfile.ZipFile(DOCS / "unloop-kit.zip") as archive:
            members = set(archive.namelist())
            self.assertIn("unloop/README.md", members)
            for name in sorted(members):
                if not name.endswith(".md"):
                    continue
                text = archive.read(name).decode("utf-8")
                for href in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
                    url = urlsplit(href)
                    if not url.scheme and url.path:
                        target = posixpath.normpath(posixpath.join(posixpath.dirname(name), url.path))
                        self.assertIn(target, members, (name, href))

    def test_internal_markdown_links(self):
        for p in ROOT.rglob("*.md"):
            if ".git" in p.parts:
                continue
            for href in re.findall(r"\[[^\]]+\]\(([^)]+)\)", p.read_text()):
                url = urlsplit(href)
                if url.scheme:
                    continue
                base = DOCS if p.parent == ROOT / "site" else p.parent
                target = base / url.path if url.path else p
                self.assertTrue(target.exists(), (p, href))
                if url.fragment and target.suffix == ".md":
                    # The linked headings in this project use plain text and unique names.
                    headings = re.findall(r"^#{1,6} +(.+)$", target.read_text(), re.M)
                    anchors = {re.sub(r"[^\w -]", "", h.lower().strip()).replace(" ", "-")
                               for h in headings}
                    self.assertIn(url.fragment, anchors, (p, href))
