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

from tools.build import ROOT, SKILL, chatgpt_profiles, chatgpt_prompt, export_sources

DOCS = ROOT / "docs"
LIMITS = {"full": 5000, "lite": 1500, "dynamic": 1500}
PROFILES = {name: f"chatgpt-{name}.txt" for name in LIMITS}
PROFILES.update(deep="unloop.txt", core="AGENTS.md")
PLAYBOOK_URL = "https://tokenonaut.github.io/UNLOOP/unloop.txt"


def markdown_prose(text):
    """Mask fenced examples without moving the real headings in the source."""
    return re.sub(r"^```[^\n]*\n.*?^```[ \t]*$", lambda m: " " * len(m[0]), text, flags=re.M | re.S)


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
    def test_chatgpt_usage_matches_downloads(self):
        readme = (ROOT / "README.md").read_text()
        section = re.search(r"^## Usage\n.*?(?=^## |\Z)", markdown_prose(readme), re.M | re.S)
        self.assertIsNotNone(section)
        usage = readme[section.start():section.end()]
        for profile, limit in LIMITS.items():
            with self.subTest(profile=profile):
                prompt = chatgpt_prompt(usage, profile)
                self.assertEqual(prompt, chatgpt_prompt(readme, profile))
                self.assertEqual(prompt.encode(), (DOCS / PROFILES[profile]).read_bytes())
                self.assertLessEqual(len(prompt), limit)
                self.assertLessEqual(len(prompt.replace("\n", "\r\n")), limit)
                picker = f"https://tokenonaut.github.io/UNLOOP/?profile={profile}#install"
                row = next(line for line in usage.splitlines() if picker in line)
                self.assertIn(f"| {len(prompt):,} |", row)
                self.assertIn(f"(https://tokenonaut.github.io/UNLOOP/{PROFILES[profile]})", row)

    def test_chatgpt_playbook_and_update_links(self):
        full = (DOCS / PROFILES["full"]).read_text()
        self.assertTrue(full.endswith((DOCS / "unloop.txt").read_text()))
        for profile in ("full", "dynamic"):
            prompt = (DOCS / PROFILES[profile]).read_text()
            self.assertEqual(re.findall(r"https?://\S+", prompt, re.I), [PLAYBOOK_URL], profile)
        lite = (DOCS / PROFILES["lite"]).read_bytes()
        self.assertNotRegex(lite.decode(), r"(?i)https?://")
        self.assertEqual(lite, (DOCS / "chatgpt.txt").read_bytes())

    def test_workflow_download_needs_no_repository_or_followup_fetch(self):
        playbook = (DOCS / "unloop.txt").read_text()
        self.assertNotRegex(playbook, r"(?i)https?://")
        for role in ("mapper", "challenger", "verifier"):
            self.assertIn("unloop_" + role, playbook)
        for name in (*LIMITS, "deep"):
            prompt = (DOCS / PROFILES[name]).read_text()
            self.assertNotRegex(prompt, r"(?i)\b(?:git (?:clone|pull|fetch)|gh repo|github\.com|githubusercontent\.com)\b")

    def test_build_rejects_stale_playbook_and_unexpected_urls(self):
        readme = (ROOT / "README.md").read_text()
        playbook = (DOCS / "unloop.txt").read_text()
        chatgpt_profiles(readme, playbook)
        with self.assertRaisesRegex(ValueError, "exact playbook"):
            chatgpt_profiles(readme, playbook + "Change the workflow.\n")
        for replacement in ("", PLAYBOOK_URL + " HTTPS://example.org/", PLAYBOOK_URL + "?data=1"):
            with self.subTest(replacement=replacement), self.assertRaisesRegex(ValueError, "workflow links"):
                chatgpt_profiles(readme.replace(PLAYBOOK_URL, replacement), playbook)

    def test_chatgpt_prompt_boundaries(self):
        for profile, limit in LIMITS.items():
            with self.subTest(profile=profile):
                block = f"<!-- unloop:{profile} -->\n```text\n{{}}\n```\n"
                at_limit = "x" * (limit - 1)
                self.assertEqual(chatgpt_prompt(block.format(at_limit), profile), at_limit + "\n")
                for invalid in ("", block.format("   "), block.format(at_limit + "x"), block.format("x") * 2):
                    with self.assertRaises(ValueError):
                        chatgpt_prompt(invalid, profile)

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
        for key, file in PROFILES.items():
            pane = re.search(f'<pre [^>]*id="{key}"[^>]*>(.*?)</pre>', markup, re.S)
            self.assertIsNotNone(pane)
            self.assertEqual(html.unescape(pane.group(1)), (DOCS / file).read_text())

    def test_full_is_default_without_javascript(self):
        page = Links()
        markup = (DOCS / "index.html").read_text()
        page.feed(markup)
        self.assertEqual(page.by_id["raw"]["href"], PROFILES["full"])
        self.assertEqual([(b["data-mode"], b["data-file"]) for b in page.profiles],
                         list(PROFILES.items()))
        fallback = Links()
        fallback.feed("".join(re.findall(r"<noscript>(.*?)</noscript>", markup, re.S)))
        for button in page.profiles:
            key = button["data-mode"]
            self.assertIn(PROFILES[key], fallback.urls)
            self.assertEqual(button["aria-pressed"], "true" if key == "full" else "false")
            for element in (key, key + "-help"):
                self.assertEqual("hidden" in page.by_id[element], key != "full")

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
            for name in ("chatgpt.txt", *PROFILES.values()):
                self.assertIn("unloop/docs/" + name, archive.namelist())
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
                    headings = re.findall(r"^#{1,6} +(.+)$", markdown_prose(target.read_text()), re.M)
                    anchors = {re.sub(r"[^\w -]", "", h.lower().strip()).replace(" ", "-")
                               for h in headings}
                    self.assertIn(url.fragment, anchors, (p, href))
