#!/usr/bin/env python3
"""Build a static Pages tree and a deterministic, explicitly allowlisted source kit."""
import argparse
import csv
import hashlib
import html
import io
import json
import re
import subprocess
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from .flows import MODULES, address
    from .roles import NAMES as ROLES, SKILL_FILE, compile_roles, role_file
else:
    from flows import MODULES, address
    from roles import NAMES as ROLES, SKILL_FILE, compile_roles, role_file

ROOT = Path(__file__).resolve().parents[1]
SKILL = SKILL_FILE.as_posix()
PAGES = "https://tokenonaut.github.io/UNLOOP/"
LIVE = PAGES + "live.html"
GUIDES = [PAGES + "start.html", PAGES + "skills.html"]
CONTRACTS = {
    "dots": "A persistent task with a native Activity surface",
    "chatgpt": "An ordinary conversation with native source inspection",
    "codex": "A project worktree with its native command runner",
}
GUIDE_DESCRIPTIONS = {
    **CONTRACTS,
    "live": "Open the current Unloop instructions and orchestration skill together in each new chat.",
    "start": "Choose the user's language, test competing explanations and verify the outcome with Unloop.",
    "skills": "Use the Unloop orchestration skill to delegate, recover and verify with mapper, challenger and verifier briefs.",
}
PAPERS = ["research/" + name + ".md" for name in ("identity", "cognition", "orchestration", "method")]
REVIEW_DATES = {
    "https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions": "2026-12-30",
}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def chatgpt_prompt(markdown):
    """Keep deployment details out of the one prompt saved by users."""
    marker = "<!-- unloop:chatgpt -->"
    block = re.search(rf"^{marker}\n```text\n(.*?)^```$", markdown, re.M | re.S)
    if markdown.count(marker) != 1 or not block or not block[1].strip():
        raise ValueError("expected one nonempty ChatGPT prompt in README.md")
    prompt = block[1]
    if len(prompt) > 400:
        raise ValueError("keep the ChatGPT prompt within 400 characters")
    urls = re.findall(r"https?://\S+", prompt, re.I)
    if urls != [LIVE, *GUIDES] or not all(url in prompt.splitlines() for url in urls):
        raise ValueError("put the permanent Pages index and both fallback URLs on separate lines")
    return prompt


def split_skill(playbook):
    begin, end = "### Project execution in Codex", "## 2. Choose a work structure"
    if playbook.count(begin) != 1 or playbook.count(end) != 1:
        raise ValueError("ambiguous Codex module")
    before, tail = playbook.split(begin)
    module, after = tail.split(end)
    return before + end + after, "# Project execution in Codex" + module.rstrip() + "\n"


def directory(modules):
    return "\n".join(f"- {CONTRACTS[name]} — `{PAGES}{name}.html?v=GUIDE_SET` "
                     f"(`{revision(name, modules[name])}`)" for name in MODULES)


def skills_guide(playbook):
    """Publish the actual skill and all three role briefs without additional lookups."""
    playbook, _ = split_skill(playbook)
    heading, body = playbook.split("\n", 1)
    links = " · ".join(f"[{role.removeprefix('unloop_').title()}](#{role})" for role in ROLES)
    sections = [heading, "[Instructions](start.html) · [Current guide index](live.html) · "
                "[Skill inheritance](#skill-inheritance) · "
                f"[Recovery](#4-recover) · [Worker rules](#worker-rules) · {links}", body.strip()]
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


def article(title, md, home, *, guide=None, set_id=None):
    fragment = subprocess.run(["pandoc", "-f", "gfm-raw_html", "-t", "html5", "--wrap=none",
                               "--no-highlight"], input=md, capture_output=True, text=True, check=True).stdout
    head = home.split('<main id="main"')[0].replace(
        "Unloop · An agent orchestration field guide", html.escape(title) + " · Unloop")
    head = re.sub(r'<script defer src="app\.js[^"]*"></script>', "", head)
    if guide:
        # Keep the index and guides script-free and independent of site navigation.
        head = head.split("<header>")[0]
        head = re.sub(r'<meta name="description" content="[^"]*">',
                      f'<meta name="description" content="{html.escape(GUIDE_DESCRIPTIONS[guide])}">', head)
        fragment += f'<p class="note">Guide set <code>{set_id}</code></p>\n'
        if guide == "start":
            fragment = fragment.replace("?v=GUIDE_SET", "?v=" + set_id)
        if guide != "live":
            label = "Module" if guide in MODULES else "Guide"
            fragment += f'<p class="note">{label} revision <code>{revision(guide, md)}</code></p>\n'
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
    for name, config in compile_roles(deep).items():
        data[role_file(name).as_posix()] = config.encode("utf-8")
    start = read("site/start.md").replace(GUIDES[1], "skills.html").replace(LIVE, "live.html")
    modules = {"dots": read("site/dots.md"), "chatgpt": read("site/chatgpt.md"),
               "codex": split_skill(deep)[1]}
    if start.count("@@MODULES@@") != 1:
        raise ValueError("expected one module directory")
    start = start.replace("@@MODULES@@", directory(modules))
    start += "\n" + core.removeprefix("# Unloop\n").lstrip()
    guides = {"start": start, "skills": skills_guide(deep)}
    prompt = chatgpt_prompt(read("README.md"))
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
    add("index.html", home)
    # Rotate the two public cache keys together, without editing any saved URL.
    set_id = guide_digest(start + "\0" + guides["skills"])[:12]
    live = read("site/live.md")
    for url in GUIDES:
        # Keep relative links for offline copies and expose the URL to text-only readers.
        target = url.removeprefix(PAGES) + "?v=" + set_id
        live = live.replace(f"]({url})", f"]({target}) `{PAGES}{target}`")
    add("live.html", article("Current guides", live, home, guide="live", set_id=set_id))
    for name, md in guides.items():
        title = "Instructions" if name == "start" else "Skills"
        add(name + ".html", article(title, md, home, guide=name, set_id=set_id))
    for name, md in modules.items():
        add(name + ".html", article(name.title(), md, home, guide=name, set_id=set_id))
    manifest = {"schema": 1, "set": set_id, "pages": {}}
    for name, md in {"live": live, **guides, **modules}.items():
        raw = data[f"docs/{name}.html"]
        entry = {"url": address(name, set_id), "sha256": hashlib.sha256(raw).hexdigest()}
        if name != "live":
            entry["revision"] = revision(name, md)
        manifest["pages"][name] = entry
    add("flows.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    # Keep one portable snapshot in sync with the two live articles, including their revisions.
    snapshot = "\n\n".join(f"{md.rstrip()}\n\nGuide revision {revision(name, md)}"
                           for name, md in guides.items())
    for filename in ("live.html", "start.html", "skills.html"):
        snapshot = snapshot.replace(f"]({filename})", f"]({PAGES}{filename})")
    snapshot = snapshot.replace("?v=GUIDE_SET", "?v=" + set_id)
    for name, md in modules.items():
        snapshot += f"\n\n{md.rstrip()}\n\nModule revision {revision(name, md)}"
    add("unloop-guides.txt", snapshot + f"\n\nGuide set {set_id}\n")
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
