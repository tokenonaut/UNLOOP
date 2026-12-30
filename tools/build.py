#!/usr/bin/env python3
"""Build a static Pages tree and a deterministic, explicitly allowlisted source kit."""
import argparse
import csv
import hashlib
import html
import io
import re
import subprocess
import tomllib
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SKILL = ".agents/skills/unloop/SKILL.md"
PAGES = "https://tokenonaut.github.io/UNLOOP/"
GUIDES = [PAGES + "start.html", PAGES + "skills.html"]
GUIDE_DESCRIPTIONS = {
    "start": "Choose the user's language, test competing explanations and verify the outcome with Unloop.",
    "skills": "Use the Unloop orchestration skill to delegate, recover and verify with mapper, challenger and verifier briefs.",
}
ROLES = ("unloop_mapper", "unloop_challenger", "unloop_verifier")
PAPERS = ["research/" + name + ".md" for name in ("identity", "cognition", "orchestration", "method")]
REVIEW_DATES = {
    "https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions": "2026-12-30",
}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def chatgpt_prompt(markdown):
    """Export the single copyable prompt with both direct Pages links."""
    marker = "<!-- unloop:chatgpt -->"
    block = re.search(rf"^{marker}\n```text\n(.*?)^```$", markdown, re.M | re.S)
    if markdown.count(marker) != 1 or not block or not block[1].strip():
        raise ValueError("expected one nonempty ChatGPT prompt in README.md")
    prompt = block[1]
    if len(prompt) > 400:
        raise ValueError("keep the ChatGPT prompt within 400 characters")
    urls = re.findall(r"https?://\S+", prompt, re.I)
    if len(urls) != 2 or not all(
        re.fullmatch(re.escape(base) + r"\?v=[0-9a-f]{8}", url) and url in prompt.splitlines()
        for base, url in zip(GUIDES, urls)
    ):
        raise ValueError("put the two versioned Pages URLs on separate lines in the ChatGPT prompt")
    return prompt


def skills_guide(playbook):
    """Publish the actual skill and all three role briefs without additional lookups."""
    heading, body = playbook.split("\n", 1)
    links = " · ".join(f"[{role.removeprefix('unloop_').title()}](#{role})" for role in ROLES)
    sections = [heading, f"[Instructions](start.html) · [Recovery](#4-recover) · {links}",
                body.strip(), "## Worker briefs",
                "These instructions apply only to the assigned worker. The lead retains "
                "responsibility for the result. If no workers are available, use the "
                "questions above to check your own work."]
    for name in ROLES:
        role = tomllib.loads(read(f".codex/agents/{name}.toml"))
        if role["name"] != name:
            raise ValueError(f"unexpected role name in {name}.toml")
        sections.extend([f"### `{name}`", role["developer_instructions"].strip()])
    return "\n\n".join(sections) + "\n"


def export_sources():
    urls = {}
    for filename in PAPERS + ["SETUP.md", "MAINTAINING.md"]:
        for label, url in re.findall(r"\[([^\]]+)\]\((https://[^)]+)\)", read(filename)):
            if url.startswith(PAGES):
                continue  # Local project downloads are not external references.
            if url not in urls:
                urls[url] = [label, set()]
            urls[url][1].add(filename)
    stream = io.StringIO()
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(["link_label", "domain", "url", "mentioned_in", "review_date"])
    for url, (label, chapters) in sorted(urls.items()):
        out.writerow([label, urlsplit(url).netloc, url, " | ".join(sorted(chapters)),
                      REVIEW_DATES.get(url, "2026-12-29")])
    return stream.getvalue()


def kit(files):
    stream = io.BytesIO()
    allowlist = read("site/kit-files.txt").splitlines()
    if len(allowlist) != len(set(allowlist)):
        raise ValueError("duplicate kit member")
    with zipfile.ZipFile(stream, "w") as archive:
        for name in sorted(allowlist):
            path = ROOT / name
            if (not name or path.resolve() != path or not path.is_relative_to(ROOT)
                    or Path(name).is_absolute() or ".." in Path(name).parts or "\\" in name):
                raise ValueError(f"unsafe source: {name}")
            raw = files[name] if name in files else path.read_bytes()
            info = zipfile.ZipInfo("unloop/" + name, (2026, 12, 29, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return stream.getvalue()


def guide_digest(markdown):
    return hashlib.sha256(markdown.encode("utf-8")).hexdigest()


def revision(name, markdown):
    return name + "-" + guide_digest(markdown)[:12]


def refresh_links(readme, guides):
    """Keep the visible revision out of the URLs used for a blind retrieval check."""
    prompt = chatgpt_prompt(readme)
    updated = prompt
    for base, md in zip(GUIDES, guides.values(), strict=True):
        updated = re.sub(re.escape(base) + r"\?v=[0-9a-f]{8}", base + "?v=" + guide_digest(md)[-8:], updated)
    return readme.replace(prompt, updated, 1)


def article(title, md, home, *, guide=None):
    fragment = subprocess.run(["pandoc", "-f", "gfm-raw_html", "-t", "html5", "--wrap=none",
                               "--no-highlight"], input=md, capture_output=True, text=True, check=True).stdout
    head = home.split('<main id="main"')[0].replace(
        "Unloop · An agent orchestration field guide", html.escape(title) + " · Unloop")
    head = re.sub(r'<script defer src="app\.js[^"]*"></script>', "", head)
    if guide:
        # Keep the agent's reading path within the two static documents.
        head = head.split("<header>")[0]
        head = re.sub(r'<meta name="description" content="[^"]*">',
                      f'<meta name="description" content="{html.escape(GUIDE_DESCRIPTIONS[guide])}">', head)
        fragment += f'<p class="note">Guide revision <code>{revision(guide, md)}</code></p>\n'
        return (head + '<main id="main" class="wrap"><article class="article">' + fragment
                + "</article></main>\n</body></html>\n")
    head = head.replace('href="#install"', 'href="index.html#install"')
    tail = home[home.index("<footer>"):]
    return (head + '<main id="main" class="wrap"><article class="article">'
            + '<a href="index.html">← Unloop</a>' + fragment + "</article></main>\n" + tail)


def generate():
    data = {}
    pages = []

    def add(name, value):
        if name.endswith(".html"):
            url = PAGES + ("" if name == "index.html" else name)
            pages.append(url)
            value = value.replace("</head>", f'<link rel="canonical" href="{url}">\n</head>', 1)
        data["docs/" + name] = value.encode("utf-8") if isinstance(value, str) else value

    core = read("AGENTS.md")
    deep = read(SKILL).split("\n---\n", 1)[1].lstrip()
    start = read("site/start.md").replace(GUIDES[1], "skills.html")
    start += "\n" + core.removeprefix("# Unloop\n").lstrip()
    guides = {"start": start, "skills": skills_guide(deep)}
    data["README.md"] = refresh_links(read("README.md"), guides).encode("utf-8")
    prompt = chatgpt_prompt(data["README.md"].decode("utf-8"))
    add("chatgpt.txt", prompt)
    # Keep existing public bookmarks working without maintaining alternate prompts.
    for alias in ("chatgpt-full.txt", "chatgpt-lite.txt", "chatgpt-dynamic.txt"):
        add(alias, prompt)
    add("AGENTS.md", core)
    add("unloop.txt", deep)
    add(".nojekyll", "")
    for name in ("style.css", "app.js"):
        add(name, read("site/" + name))
    home = read("site/index.html")
    if home.count("@@PROMPT@@") != 1:
        raise ValueError("expected one prompt placeholder in site/index.html")
    home = home.replace("@@PROMPT@@", html.escape(prompt))
    for name, md in guides.items():
        home = home.replace(f'href="{name}.html"', f'href="{name}.html?v={guide_digest(md)[-8:]}"')
    add("index.html", home)
    for name, md in guides.items():
        title = "Instructions" if name == "start" else "Skills"
        add(name + ".html", article(title, md, home, guide=name))
    # Keep one portable snapshot in sync with the two live articles, including their revisions.
    snapshot = "\n\n".join(f"{md.rstrip()}\n\nGuide revision {revision(name, md)}"
                           for name, md in guides.items())
    for filename in ("start.html", "skills.html"):
        snapshot = snapshot.replace(f"]({filename})", f"]({PAGES}{filename})")
    add("unloop-guides.txt", snapshot + "\n")
    report = read("site/summary.md")
    for path in PAPERS:
        report += "\n---\n\n" + re.sub(r"^(#+) ", r"#\1 ", read(path), flags=re.M)
    add("research.md", report)
    links = ("[Markdown](research.md) · [Benchmark data](model-evidence.csv) · "
             "[Source index](sources.csv) · [Local pilot](lab.html#pilot-results-on-one-synthetic-incident)\n\n")
    contents = ("[Models](#gemini-4-neon-and-gpt-63-astra-in-agent-workflows) · "
                "[Fixation](#when-agents-stick-to-a-failing-plan) · "
                "[Delegation](#when-delegation-helps) · "
                "[Evaluation](#what-to-measure-before-changing-the-prompt)\n\n")
    add("research.html", article("Research", report.replace("## Findings in brief",
                                     contents + links + "## Findings in brief"), home))
    # SETUP.md links from the repository root. Its exported page lives in docs/.
    setup = read("SETUP.md").replace("](docs/", "](")
    add("setup.html", article("Setup", setup, home))
    add("example.html", article("Incident guide", read("examples/field-guide.md"), home))
    pilot = read("lab/pilot/README.md").replace("# Pilot results", "### Pilot results")
    add("lab.html", article("Evaluation", read("site/lab.md").replace("@@KIT@@", "[Download the kit](unloop-kit.zip)") + "\n" + pilot, home))
    add("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{html.escape(url)}</loc></url>\n" for url in pages)
        + "</urlset>\n")
    for label in ("baseline", "core", "team"):
        add(label + ".json", read("lab/pilot/" + label + ".json"))
    add("model-evidence.csv", read("research/model-evidence.csv"))
    data["research/sources.csv"] = export_sources().encode("utf-8")
    add("sources.csv", data["research/sources.csv"])
    add("unloop-kit.zip", kit(data))
    add("SHA256SUMS", "".join(hashlib.sha256(raw).hexdigest() + "  " + name[5:] + "\n"
                             for name, raw in sorted(data.items()) if name.startswith("docs/")))
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check for differences without writing")
    args = parser.parse_args()
    outputs = generate()
    for path, payload in outputs.items():
        dest = ROOT / path
        if args.check:
            if not dest.is_file() or dest.read_bytes() != payload:
                raise SystemExit("missing or stale output: " + path)
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(payload)
    extra = {str(f.relative_to(ROOT)) for f in (ROOT / "docs").rglob("*") if f.is_file()} - outputs.keys()
    if extra:
        raise SystemExit(f"unlisted public files: {sorted(extra)}")
    print("Verified" if args.check else "Built", len(outputs), "outputs")


if __name__ == "__main__":
    main()
