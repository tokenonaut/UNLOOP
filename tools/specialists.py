"""Export an explicitly selected skill's worker guidance to a single review role."""
import hashlib
import re
from pathlib import Path


MAX_SOURCE_BYTES = 64 * 1024
MAX_ROLE_BYTES = 4096
MAX_ROLE_SKILLS = 4


def _read(path):
    name = path.parent.name
    if (path.name != "SKILL.md" or name == "unloop" or len(name) > 64
            or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)):
        raise ValueError("expected a specialist path ending in slug/SKILL.md")
    try:
        if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
            raise ValueError("expected an existing regular skill file without symlinks")
        with path.open("rb") as stream:
            data = stream.read(MAX_SOURCE_BYTES + 1)
        if len(data) > MAX_SOURCE_BYTES:
            raise ValueError("specialist source exceeds 64 KiB")
        body = data.decode("utf-8").replace("\r\n", "\n")
    except (OSError, UnicodeError) as error:
        raise ValueError("cannot read UTF-8 specialist source") from error

    if body.startswith("---\n"):
        meta, end, body = body[4:].partition("\n---\n")
        declared = re.findall(r"^name[ \t]*:(.*)$", meta, re.M)
        if not end or [value.strip() for value in declared] != [name]:
            raise ValueError("expected one plain frontmatter name matching the skill directory")

    # This intentionally small format rejects ambiguous Markdown rather than
    # promoting a heading from a code sample or exporting a later section.
    if ("\x00" in body or "\r" in body or "```" in body or "~~~" in body
            or re.search(r"(?m)^[ \t]*(?:<|(?:=+|-+)[ \t]*$)", body)):
        raise ValueError("use plain Markdown with ATX headings in specialist skills")
    headings = re.findall(r"^ {0,3}##[ \t]+Worker[ \t]+rules(?:[ \t]+#+)?[ \t]*$", body, re.M)
    if headings != ["## Worker rules"]:
        raise ValueError("expected exactly one '## Worker rules' heading")
    after = re.split(r"^## Worker rules$", body, maxsplit=1, flags=re.M)[1]
    rules = re.split(r"^ {0,3}#{1,2}(?=[ \t]|$)", after, maxsplit=1, flags=re.M)[0].strip()
    if not rules:
        raise ValueError("empty specialist worker rules")
    return name, rules


def load_specialists(specs, roles):
    """Read trusted ROLE=path bindings once. Never discover skills from the project."""
    result = {role: [] for role in roles}
    sources, known = {}, {}
    for spec in specs:
        if not isinstance(spec, str):
            raise ValueError("expected ROLE=path/to/slug/SKILL.md")
        role, sep, filename = spec.partition("=")
        if role not in result or not sep or not filename:
            raise ValueError("expected a known role and an explicit skill path")
        path = Path(filename).absolute()
        if path not in sources:
            sources[path] = _read(path)
        name, rules = sources[path]
        if known.setdefault(name, rules) != rules:
            raise ValueError(f"conflicting worker rules for {name}")
        items = result[role]
        if any(item["name"] == name for item in items):
            continue
        raw = rules.encode("utf-8")
        used = sum(len(item["guidance"].encode("utf-8")) for item in items)
        if len(items) >= MAX_ROLE_SKILLS or used + len(raw) > MAX_ROLE_BYTES:
            raise ValueError(f"specialist guidance exceeds the budget for {role}")
        items.append({"name": name, "revision": hashlib.sha256(raw).hexdigest()[:12], "guidance": rules})
    return result
