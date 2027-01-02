import csv
import hashlib
import html
import io
import json
import re
import unittest
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit, urljoin

from tools import build
from tools.build import ROOT, SKILL, chatgpt_prompt, export_sources, skills_guide
from tools.review import role_text

DOCS = ROOT / "docs"
GUIDES = ("start.html", "skills.html")
GUIDE_URLS = ["https://tokenonaut.github.io/UNLOOP/" + name for name in GUIDES]
ENTRY = "https://tokenonaut.github.io/UNLOOP/live.html"


def markdown_prose(text):
    """Mask fenced examples without moving the real headings in the source."""
    return re.sub(r"^```[^\n]*\n.*?^```[ \t]*$", lambda m: " " * len(m[0]), text, flags=re.M | re.S)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls, self.ids = [], set()
        self.by_id = {}
        self.canonicals = []
        self.descriptions = []
        self.text = []

    def handle_data(self, data):
        self.text.append(data)

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "link" and values.get("rel") == "canonical":
            self.canonicals.append(values["href"])
            return
        if tag == "meta" and values.get("name") == "description":
            self.descriptions.append(values["content"])
        for key, value in attrs:
            if key == "id":
                if value in self.ids:
                    raise ValueError("duplicate anchor: " + value)
                self.ids.add(value)
                self.by_id[value] = values
            if key in ("href", "src"):
                self.urls.append(value)


class SourceTests(unittest.TestCase):
    def test_single_prompt_in_usage_matches_download(self):
        readme = (ROOT / "README.md").read_text()
        section = re.search(r"^## Usage\n.*?(?=^## |\Z)", markdown_prose(readme), re.M | re.S)
        self.assertIsNotNone(section)
        usage = readme[section.start():section.end()]
        prompt = chatgpt_prompt(usage)
        self.assertEqual(prompt, chatgpt_prompt(readme))
        self.assertEqual(re.findall(r"^```text\n(.*?)^```$", usage, re.M | re.S), [prompt])
        self.assertEqual(prompt.encode(), (DOCS / "chatgpt.txt").read_bytes())
        self.assertLessEqual(len(prompt), 400)
        urls = re.findall(r"https?://\S+", prompt, re.I)
        self.assertEqual(urls, [ENTRY, *GUIDE_URLS])
        for url in urls:
            self.assertIn(url, prompt.splitlines())
        self.assertNotRegex(prompt, r"(?i)\b(?:git (?:clone|pull|fetch)|gh repo|github\.com|githubusercontent\.com)\b")
        self.assertNotRegex(usage, r"(?:\?profile=|chatgpt-\w+\.txt|<!-- unloop:(?:full|lite|dynamic) -->)")

    def test_prompt_boundaries_and_download_targets(self):
        block = "## Usage\n\n<!-- unloop:chatgpt -->\n```text\n{}```\n"
        start, skills = GUIDE_URLS
        urls = f"{ENTRY}\n{start}\n{skills}\n"
        at_limit = urls + "x" * (399 - len(urls)) + "\n"
        self.assertEqual(chatgpt_prompt(block.format(at_limit)), at_limit)
        for invalid in ("", block.format("   \n"), block.format(urls) * 2,
                        block.format(at_limit[:-1] + "x\n")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                chatgpt_prompt(invalid)
        for invalid in (start, skills, f"{start}\n{skills}", f"{ENTRY}\n{skills}\n{start}",
                        urls + start, urls + "HTTPS://example.org/",
                        urls.replace(start, "https://github.com/tokenonaut/UNLOOP"),
                        "Read " + urls, urls.rstrip() + "?data=1", urls.rstrip() + "&extra=1",
                        urls.replace(ENTRY, ENTRY + "?v=12345678"), urls.replace(start, start + "?v=12345678")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                chatgpt_prompt(block.format(invalid + "\n"))

    def test_guide_updates_leave_all_saved_prompts_unchanged(self):
        # Exercise the real export and zip paths without requiring Pandoc in CI.
        original_read = build.read

        def simulate(edit=None):
            def read(path):
                source = original_read(path)
                return source.replace("Unloop", "Updated Unloop", 1) if path == edit else source

            with patch.object(build, "read", read), patch.object(build.subprocess, "run") as pandoc:
                pandoc.return_value.stdout = ""
                return build.generate()

        before = simulate()
        prompt = before["docs/chatgpt.txt"]
        for index, source in enumerate(("site/start.md", SKILL)):
            with self.subTest(source=source):
                after = simulate(source)
                self.assertNotIn("README.md", after)
                for path in before:
                    if path.startswith("docs/chatgpt") and path.endswith(".txt"):
                        self.assertEqual(after[path], prompt)
                self.assertIn(html.escape(prompt.decode()).encode(), after["docs/index.html"])
                with zipfile.ZipFile(io.BytesIO(after["docs/unloop-kit.zip"])) as kit:
                    self.assertEqual(kit.read("unloop/README.md"), (ROOT / "README.md").read_bytes())
                    self.assertEqual(kit.read("unloop/docs/chatgpt.txt"), prompt)
                self.assertNotEqual(before["docs/live.html"], after["docs/live.html"])
                for i, guide in enumerate(GUIDES):
                    tag = Path(guide).stem.encode() + b"-[0-9a-f]{12}"
                    old, new = (re.search(tag, data["docs/unloop-guides.txt"])[0] for data in (before, after))
                    self.assertEqual(old != new, i == index)
                    self.assertIn(new, after["docs/" + guide])

    def test_workflow_download_needs_no_repository_or_followup_fetch(self):
        playbook = (DOCS / "unloop.txt").read_text()
        self.assertNotRegex(playbook, r"(?i)https?://|\b(?:git (?:clone|pull|fetch)|gh repo)\b")
        for role in ("mapper", "challenger", "verifier"):
            self.assertIn("unloop_" + role, playbook)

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

    def test_one_visible_prompt_without_javascript(self):
        markup = (DOCS / "index.html").read_text()
        page = Links()
        page.feed(markup)
        self.assertEqual(page.by_id["raw"]["href"], "chatgpt.txt")
        self.assertEqual(page.by_id["live-link"]["href"], "live.html")
        self.assertNotIn("hidden", page.by_id["prompt"])
        self.assertNotRegex(markup, r"(?:data-mode=|\?profile=|chatgpt-\w+\.txt)")
        panes = re.findall(r"<pre\b[^>]*>(.*?)</pre>", markup, re.S)
        self.assertEqual([html.unescape(text) for text in panes], [(DOCS / "chatgpt.txt").read_text()])
        for name in GUIDES:
            url = page.by_id[Path(name).stem + "-link"]["href"]
            self.assertEqual(url, name)
            self.assertIn("https://tokenonaut.github.io/UNLOOP/" + url, (DOCS / "chatgpt.txt").read_text().splitlines())

    def test_guides_are_static_and_include_the_skill(self):
        for name, source in (("start.html", "AGENTS.md"), ("skills.html", "unloop.txt")):
            markup = (DOCS / name).read_text()
            self.assertNotRegex(markup, r"(?i)<script\b", name)
            self.assertIn("<article", markup, name)
            page = Links()
            page.feed(markup)
            self.assertTrue(all(urlsplit(url).path in ("", "style.css", "live.html", *GUIDES)
                                and not urlsplit(url).netloc for url in page.urls), name)
            for heading in re.findall(r"^## (.+)$", (DOCS / source).read_text(), re.M):
                self.assertIn(heading, markup, name)
        skills = (DOCS / "skills.html").read_text()
        for role in ("unloop_mapper", "unloop_challenger", "unloop_verifier"):
            self.assertIn(role, skills)
            self.assertIn(role_text(role).strip().splitlines()[0], skills)

    def test_sitemap_and_canonical_pages_match(self):
        base = "https://tokenonaut.github.io/UNLOOP/"
        sitemap = ET.parse(DOCS / "sitemap.xml")
        urls = [node.text for node in sitemap.findall(
            "{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        expected, descriptions = [], set()
        for path in DOCS.glob("*.html"):
            page = Links()
            markup = path.read_text()
            page.feed(markup)
            url = base if path.name == "index.html" else base + path.name
            expected.append(url)
            self.assertEqual(page.canonicals, [url])
            self.assertNotRegex(markup, r"(?i)noindex|nofollow")
            if path.name in (*GUIDES, "live.html", "index.html"):
                self.assertEqual(len(page.descriptions), 1)
                descriptions.update(page.descriptions)
        self.assertCountEqual(urls, expected)
        self.assertEqual(len(descriptions), 4)
        self.assertIn('href="sitemap.xml"', (DOCS / "index.html").read_text())

    def test_versioned_guide_urls_survive_text_only_extraction(self):
        page = Links()
        page.feed((DOCS / "live.html").read_text())
        text = " ".join(page.text)
        key, = re.findall(r"Guide set\s+([0-9a-f]{12})\b", text)
        self.assertEqual(re.findall(r"https?://\S+", text),
                         [f"{url}?v={key}" for url in GUIDE_URLS])
        self.assertNotRegex(text, r"(?:start|skills)-[0-9a-f]{12}")
        prompt = (DOCS / "chatgpt.txt").read_text()
        self.assertEqual(re.findall(r"https?://\S+", prompt), [ENTRY, *GUIDE_URLS])

    def test_guide_revisions_and_complete_offline_snapshot(self):
        core = (ROOT / "AGENTS.md").read_text().removeprefix("# Unloop\n").lstrip()
        start = (ROOT / "site/start.md").read_text().replace(GUIDE_URLS[1], "skills.html")
        start = start.replace(ENTRY, "live.html") + "\n" + core
        deep = (DOCS / "unloop.txt").read_text()
        modules = {"dots": (ROOT / "site/dots.md").read_text(),
                   "chatgpt": (ROOT / "site/chatgpt.md").read_text(),
                   "codex": build.split_skill(deep)[1]}
        start = start.replace("@@MODULES@@", build.directory(modules))
        skills = skills_guide(deep)
        prompt = (DOCS / "chatgpt.txt").read_text()
        self.assertIn(ENTRY, prompt.splitlines())
        self.assertIn("both exact Guide revision values", prompt)
        self.assertIn("in your first reply", prompt)
        snapshot = (DOCS / "unloop-guides.txt").read_text()
        live = (DOCS / "live.html").read_text()
        self.assertNotRegex(live, r"(?i)<script\b")
        index = Links()
        index.feed(live)
        key = hashlib.sha256((start + "\0" + skills).encode()).hexdigest()[:12]
        marker = f'Guide set <code>{key}</code>'
        self.assertEqual(live.count(marker), 1)
        self.assertNotIn(key, prompt)
        self.assertEqual([url for url in index.urls if url not in ("#main", "style.css?v=guides")],
                         [path + "?v=" + key for path in GUIDES])
        for path, source in zip(GUIDES, (start, skills), strict=True):
            self.assertIn(f"https://tokenonaut.github.io/UNLOOP/{path}", prompt.splitlines())
            token = Path(path).stem + "-" + hashlib.sha256(source.encode()).hexdigest()[:12]
            markup = (DOCS / path).read_text()
            self.assertEqual(markup.count(marker), 1)
            self.assertNotIn(token, live)
            self.assertRegex(markup, rf"Guide revision <code>{token}</code></p>\s*</article>")
            self.assertEqual(markup.count("Guide revision"), 1)
            self.assertNotIn(token, prompt)
            self.assertNotIn(token, (DOCS / "index.html").read_text())
            text = source.replace("?v=GUIDE_SET", "?v=" + key).replace("](skills.html)", f"]({GUIDE_URLS[1]})")
            text = text.replace("](start.html)", f"]({GUIDE_URLS[0]})")
            text = text.replace("](live.html)", f"]({ENTRY})")
            self.assertIn(text.rstrip() + "\n\nGuide revision " + token, snapshot)
        self.assertEqual(snapshot.count("Guide revision "), 2)

    def test_legacy_downloads_cannot_serve_other_prompts(self):
        prompt = (DOCS / "chatgpt.txt").read_bytes()
        for alias in DOCS.glob("chatgpt-*.txt"):
            self.assertEqual(alias.read_bytes(), prompt, alias)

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
            self.assertFalse(any(name.startswith("unloop/docs/chatgpt-") for name in archive.namelist()))
            for name in ("chatgpt.txt", "unloop.txt", "unloop-guides.txt", "AGENTS.md"):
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
