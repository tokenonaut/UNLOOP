"""Offline conformance model. Inputs come from a trusted observer, never task text."""
import hashlib
import json
import re
from dataclasses import dataclass

ROOT = "https://tokenonaut.github.io/UNLOOP/"
MODULES = ("dots", "chatgpt", "codex")
SKILLS = ("search-first", "tdd-workflow", "verification-loop")


@dataclass(frozen=True, kw_only=True)
class Surface:
    # Each signal refers to a native contract available for this assignment.
    persistent_task: bool = False
    activity: bool = False
    conversation: bool = False
    sources: bool = False
    worktree: bool = False
    runner: bool = False
    unknown: bool = False


def select(cap):
    if type(cap) is not Surface or cap.unknown or any(type(v) is not bool for v in vars(cap).values()):
        return None
    signals = (cap.persistent_task and cap.activity, cap.conversation and cap.sources,
               cap.worktree and cap.runner)
    return MODULES[signals.index(True)] if sum(signals) == 1 else None


@dataclass(frozen=True)
class Binding:
    skill: str
    origin: str
    plugin: str
    enabled: bool
    readable: bool


def workflow(cap, bindings=(), *, existing_plan=False):
    """Report observed eligibility separately from execution and independent review."""
    name = select(cap)
    verified = set()
    if name == "codex" and isinstance(bindings, (list, tuple, set, frozenset)):
        for b in bindings:
            if (type(b) is Binding and b.origin == "affaan-m/ECC" and b.plugin == "ecc@ecc"
                    and b.enabled is True and b.readable is True and isinstance(b.skill, str)):
                verified.add(b.skill)
    eligible = [s for s in SKILLS if s in verified]
    state = "unavailable" if not eligible else "partial" if len(eligible) < len(SKILLS) else "available"
    return dict(module=name, ecc=state if name == "codex" else "inapplicable",
                optional_plan=existing_plan is True and "plan-orchestrate" in verified,
                ordinary=[s for s in SKILLS if s not in verified] if name == "codex" else [],
                eligible=eligible, execution="UNVERIFIED")


def worker(cap, assigned, current, *, review_only):
    """Generation binds set, scope, role and specialist revisions. Never inherit a parent tool."""
    if review_only is not True or not isinstance(assigned, str) or not assigned.strip() or assigned != current:
        return None
    return select(cap)


def address(name, key):
    return ROOT + name + ".html" + ("" if name == "live" else "?v=" + key)


def verify(cap, reviewed_manifest, read):
    """Replay exact raw captures against a separately reviewed release. No network or execution."""
    manifest = json.loads(reviewed_manifest)
    key, pages = manifest["set"], manifest["pages"]
    names = ("live", "start", "skills", *MODULES)
    if manifest["schema"] != 1 or not re.fullmatch("[a-f0-9]{12}", key) or set(pages) != set(names):
        raise ValueError("unexpected manifest")
    for name in names:
        if pages[name]["url"] != address(name, key):
            raise ValueError("unexpected URL")
    module = select(cap)
    for name in [*names[:3], *([module] if module else [])]:
        entry = pages[name]
        raw = read(entry["url"])
        if raw is None:
            raise FileNotFoundError(name)
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError(f"{name} content differs")
        body = raw.decode("utf-8")
        if re.findall(r'Guide set <code>([^<]*)</code>', body) != [key]:
            raise ValueError(f"{name} mixed set")
        if name != "live":
            tag = "Module" if name in MODULES else "Guide"
            token = entry["revision"]
            if (not re.fullmatch(name + "-[a-f0-9]{12}", token)
                    or re.findall(tag + r' revision <code>([^<]*)</code>', body) != [token]):
                raise ValueError(f"{name} revision mismatch")
        if name == "start":
            for item in MODULES:
                url, token = pages[item]["url"], pages[item]["revision"]
                binding = f"<code>{url}</code> (<code>{token}</code>)"
                if body.count(binding) != 1 or body.count(url) != 1 or body.count(token) != 1:
                    raise ValueError("ambiguous module binding")
    return module
