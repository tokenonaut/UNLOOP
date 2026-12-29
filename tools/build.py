#!/usr/bin/env python3
"""Build a static Pages tree and a deterministic, explicitly allowlisted source kit."""
import argparse
import csv
import hashlib
import html
import io
import re
import subprocess
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SKILL = ".agents/skills/unloop/SKILL.md"
PROFILE_LIMITS = {"full": 5000, "lite": 1500, "dynamic": 1500}
PLAYBOOK_URL = "https://tokenonaut.github.io/UNLOOP/unloop.txt"
PAPERS = ["research/" + name + ".md" for name in ("identity", "cognition", "orchestration", "method")]
REVIEW_DATES = {
    "https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions": "2026-12-30",
}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def chatgpt_prompt(markdown, profile):
    """Extract one copyable prompt, including its final newline."""
    if profile not in PROFILE_LIMITS:
        raise ValueError(f"unknown ChatGPT profile: {profile}")
    marker = f"<!-- unloop:{profile} -->"
    block = re.search(rf"^{marker}\n```text\n(.*?)^```$", markdown, re.M | re.S)
    if markdown.count(marker) != 1 or not block or not block[1].strip():
        raise ValueError(f"expected one nonempty {profile} prompt in README.md")
    limit = PROFILE_LIMITS[profile]
    if len(block[1]) > limit:
        raise ValueError(f"{profile} exceeds {limit:,} characters")
    return block[1]


def chatgpt_profiles(markdown, playbook):
    profiles = {key: chatgpt_prompt(markdown, key) for key in PROFILE_LIMITS}
    if not profiles["full"].endswith(playbook):
        raise ValueError("Full must end with the exact playbook from " + SKILL)
    for key, prompt in profiles.items():
        urls = re.findall(r"https?://\S+", prompt, re.I)
        expected = [] if key == "lite" else [PLAYBOOK_URL]
        if urls != expected:
            raise ValueError(f"unexpected workflow links in {key}: {urls}")
    return profiles


def export_sources():
    urls = {}
    for filename in PAPERS + ["SETUP.md", "MAINTAINING.md"]:
        for label, url in re.findall(r"\[([^\]]+)\]\((https://[^)]+)\)", read(filename)):
            if url.startswith("https://tokenonaut.github.io/UNLOOP/"):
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


def article(title, md, home):
    fragment = subprocess.run(["pandoc", "-f", "gfm-raw_html", "-t", "html5", "--wrap=none",
                               "--no-highlight"], input=md, capture_output=True, text=True, check=True).stdout
    head = home.split('<main id="main"')[0].replace(
        "Unloop · An agent orchestration field guide", html.escape(title) + " · Unloop")
    head = re.sub(r'<script defer src="app\.js[^"]*"></script>', "", head)
    head = head.replace('href="#install"', 'href="index.html#install"')
    tail = home[home.index("<footer>"):]
    return (head + '<main id="main" class="wrap"><article class="article">'
            + '<a href="index.html">← Unloop</a>' + fragment + "</article></main>\n" + tail)


def generate():
    data = {}

    def add(name, value):
        data["docs/" + name] = value.encode("utf-8") if isinstance(value, str) else value

    core = read("AGENTS.md")
    deep = read(SKILL).split("\n---\n", 1)[1].lstrip()
    profiles = chatgpt_profiles(read("README.md"), deep)
    for key, prompt in profiles.items():
        add(f"chatgpt-{key}.txt", prompt)
    add("chatgpt.txt", profiles["lite"])  # Preserve the original short, offline URL.
    add("AGENTS.md", core)
    add("unloop.txt", deep)
    add(".nojekyll", "")
    for name in ("style.css", "app.js"):
        add(name, read("site/" + name))
    home = read("site/index.html")
    for key, text in {**profiles, "deep": deep, "core": core}.items():
        placeholder = f"@@{key.upper()}@@"
        if home.count(placeholder) != 1:
            raise ValueError("expected one prompt placeholder: " + placeholder)
        home = home.replace(placeholder, html.escape(text))
    add("index.html", home)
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
