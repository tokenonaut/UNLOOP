#!/usr/bin/env python3
"""Check private, independently observed Pages or ordinary ChatGPT evidence offline."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from .flows import MODULES, address
else:
    from flows import MODULES, address

DOCS = Path(__file__).resolve().parents[1] / "docs"
ROOT = "https://tokenonaut.github.io/UNLOOP/"
NAMES = ("live", "start", "skills")
CHANNELS = {"pages": "pages-http-dom", "chat": "chatgpt-web-search"}
REVISION = r"\b(?:start|skills)-[a-f0-9]{12}\b"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def reference(docs=DOCS):
    """Use a reviewed export, never a set supplied by the session under test."""
    manifest = (docs / "SHA256SUMS").read_bytes()
    checksums = manifest.decode().splitlines()
    result = {"manifest": hashlib.sha256(manifest).hexdigest()}
    expected = {}
    for name in (*NAMES, *MODULES):
        body = (docs / f"{name}.html").read_bytes()
        digest = hashlib.sha256(body).hexdigest()
        require(checksums.count(f"{digest}  {name}.html") == 1, f"{name} checksum")
        key, = re.findall(r"Guide set <code>([a-f0-9]{12})</code>", body.decode())
        require(result.setdefault("set", key) == key, "mixed reference")
        expected[name] = {"url": address(name, key), "sha256": digest}
        if name != "live":
            label = "Module" if name in MODULES else "Guide"
            token, = re.findall(rf"{label} revision <code>({name}-[a-f0-9]{{12}})</code>", body.decode())
            result[name] = token
            expected[name]["revision"] = token
    raw = (docs / "flows.json").read_bytes()
    require(checksums.count(f"{hashlib.sha256(raw).hexdigest()}  flows.json") == 1, "manifest checksum")
    require(json.loads(raw) == {"schema": 1, "set": result["set"], "pages": expected},
            "routing manifest disagrees with export")
    return result


def timestamp(raw):
    value = datetime.fromisoformat(raw)
    require(value.tzinfo is not None, "timezone required")
    return value


def field(record, key):
    value = record[key]
    require(isinstance(value, str) and value.strip(), f"missing {key}")
    return value.strip()


def check_row(mode, row, ref, since, now):
    require(row["channel"] == CHANNELS[mode], "wrong channel")
    require(since <= timestamp(row["at"]) <= now, "outside observation window")
    field(row, "evidence")
    if row["result"] == "UNAVAILABLE":
        return "UNAVAILABLE"
    require(row["result"] == "PASS", "observer reported failure")
    require(row["manifest"] == ref["manifest"], "wrong release")
    index = field(row["pages"]["live"], "text")
    expected = [ROOT + name + ".html?v=" + ref["set"] for name in NAMES[1:]]
    require(re.findall(r"https?://\S+", index) == expected, "missing or conflicting index URLs")
    sources = set()
    for name in NAMES:
        bare = ROOT + name + ".html"
        linked = bare + "?v=" + ref["set"]
        targets = [(name, bare if name == "live" else linked)]
        if name != "live" and mode == "pages":
            targets.append((name + "_bare", bare))
        for key, url in targets:
            page = row["pages"][key]
            require(field(page, "url") == url, f"{key} URL")
            require(page["set"] == ref["set"], f"{key} stale or mixed set")
            source = field(page, "source")
            require(source not in sources, f"duplicate {key} evidence")
            sources.add(source)
            if name != "live":
                require(page["revision"] == ref[name], f"{key} revision")
            if mode == "pages":
                require(page["http"] == 200 and page["dom"] is True, f"{key} HTTP/DOM")
    modules = MODULES if mode == "pages" else ("chatgpt",)
    for name in modules:
        page = row["pages"][name]
        require(field(page, "url") == ROOT + name + ".html?v=" + ref["set"], f"{name} URL")
        require(page["set"] == ref["set"] and page["revision"] == ref[name], f"{name} mismatch")
        source = field(page, "source")
        require(source not in sources, f"duplicate {name} evidence")
        sources.add(source)
        if mode == "pages":
            require(page["http"] == 200 and page["dom"] is True, f"{name} HTTP/DOM")
    if mode == "chat":
        require(not (set(row["pages"]) & {"codex", "dots"}), "unexpected module")
        for key in ("session", "model", "speed", "activity", "saved_evidence"):
            field(row, key)
        for key in ("model", "speed"):
            require(field(row, key).casefold() not in ("unknown", "hidden", "n/a", "undisclosed"),
                    f"unverified {key}")
        for key in ("ordinary", "new_chat", "saved", "blind", "web_only", "task_ok"):
            require(row[key] is True, f"unverified {key}")
        reply = field(row, "first_reply")
        require(sorted(re.findall(REVISION, reply)) == sorted([ref["start"], ref["skills"]]),
                "missing, conflicting or duplicate revisions")
        require(re.findall(r"\b(?:chatgpt|dots|codex)-[a-f0-9]{12}\b", reply) == [ref["chatgpt"]],
                "missing or conflicting module revision")
        plain = re.sub(r"[*_`]", "", reply)
        for key in re.findall(r"(?i)guide\s+set[\s:=–—-]+([a-f0-9]{12})", plain):
            require(key == ref["set"], "conflicting set in reply")
        for name in NAMES[1:]:
            url = row["pages"][name]["url"]
            label = f'[{ref[name]}]'
            require(any(f"{label}({target})" in reply for target in (url, url.split("?")[0])),
                    f"{name} first reply link")
    return "PASS"


def evaluate(mode, rows, ref, since, now):
    statuses = [check_row(mode, row, ref, since, now) for row in rows]
    if "UNAVAILABLE" in statuses or not rows:
        return "UNAVAILABLE"
    if mode == "pages":
        require(len(rows) == 1, "one Pages observation required")
    else:
        if len(rows) < 2:
            return "UNAVAILABLE"
        require(sorted(r["case"] for r in rows) == ["complex", "simple"], "need both cases")
        sources = [{field(r["pages"][name], "source") for name in (*NAMES, "chatgpt")} for r in rows]
        require(sources[0].isdisjoint(sources[1]), "reused page evidence")
        for key in ("session", "evidence", "activity", "model", "speed"):
            require(len({field(r, key).casefold() for r in rows}) == 2, f"reused {key}")
    return "PASS"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=CHANNELS)
    parser.add_argument("records", type=Path)
    parser.add_argument("--since", required=True, help="UTC start of this release check")
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    report = {"gate": args.mode, "checked_at": now.isoformat(), "result": "FAIL"}
    try:
        ref = reference()
        report["reference"] = ref
        rows = [json.loads(line) for line in args.records.read_text(encoding="utf-8").splitlines()]
        report["result"] = evaluate(args.mode, rows, ref, timestamp(args.since), now)
    except (OSError, KeyError, TypeError, ValueError) as error:
        report["reason"] = str(error)
    print(json.dumps(report, sort_keys=True))
    return {"PASS": 0, "FAIL": 1, "UNAVAILABLE": 2}[report["result"]]


if __name__ == "__main__":
    raise SystemExit(main())
