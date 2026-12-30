"""Compile the shared worker rules and one brief into each native Codex role."""
import json
import re
import tomllib
from pathlib import Path

SKILL_FILE = Path(".agents/skills/unloop/SKILL.md")
NAMES = ("unloop_mapper", "unloop_challenger", "unloop_verifier")
UNEXPECTED_MARKUP = re.compile(r"^[ \t]*(?:#{1,6}(?=[ \t]|$)|(?:=+|-+)[ \t]*$|```|~~~|<)", re.M)


def role_file(name):
    if name not in NAMES:
        raise ValueError("unknown Unloop role")
    return Path(".codex/agents") / (name + ".toml")


def compile_roles(markdown):
    """Parse the fixed structure of the bundled skill, never a project under review."""
    parts = re.split(r"^## (Worker rules|Worker briefs)$", markdown, flags=re.M)
    if parts[1::2] != ["Worker rules", "Worker briefs"]:
        raise ValueError("expected one Worker rules section followed by Worker briefs")
    rules, briefs = parts[2].strip(), parts[4].strip()
    if not rules or UNEXPECTED_MARKUP.search(rules):
        raise ValueError("Worker rules must contain only shared instructions")
    blocks = re.split(r"^### `([a-z_]+)`$", briefs, flags=re.M)
    if blocks[0].strip() or tuple(blocks[1::2]) != NAMES:
        raise ValueError("missing, duplicate or out-of-order worker brief")
    roles = {}
    for name, body in zip(NAMES, blocks[2::2], strict=True):
        description, _, steps = body.strip().partition("\n\n")
        if not steps.strip() or "\n" in description or UNEXPECTED_MARKUP.search(body):
            raise ValueError(f"expected a description and instructions for {name}")
        instructions = f"{rules}\n\n{description}\n\n{steps.strip()}\n"
        # Literal TOML strings preserve the method exactly, including backslashes.
        if "'''" in instructions:
            raise ValueError("unsupported TOML delimiter in worker instructions")
        config = ("# Generated from .agents/skills/unloop/SKILL.md by tools/build.py\n"
                  f'name = "{name}"\ndescription = {json.dumps(description, ensure_ascii=False)}\n'
                  f"developer_instructions = '''\n{instructions}'''\n")
        if tomllib.loads(config)["developer_instructions"] != instructions:
            raise ValueError(f"role text changed in TOML for {name}")
        roles[name] = config
    return roles
