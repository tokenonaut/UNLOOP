#!/usr/bin/env python3
"""Preview or install Unloop in a local project without replacing existing files."""
import argparse
import os
import sys
import tempfile
from pathlib import Path

if __package__:
    from .roles import NAMES, SKILL_FILE as SKILL, compile_roles, role_file
else:
    from roles import NAMES, SKILL_FILE as SKILL, compile_roles, role_file

ROOT = Path(__file__).resolve().parents[1]
ROLES = [role_file(name) for name in NAMES]


def preflight(target, entries):
    missing = []
    skill = (ROOT / SKILL).read_bytes()
    expected = {role_file(name): config.encode("utf-8")
                for name, config in compile_roles(skill.decode("utf-8")).items()}
    for rel in entries:
        body = skill if rel == SKILL else (ROOT / rel).read_bytes()
        if rel in expected and body != expected[rel]:
            raise ValueError(f"stale bundled role: {rel}. Rebuild the kit before installing.")
        path = target
        for part in rel.parts:
            path = path / part
            if path.is_symlink() or (path.exists() and path != target / rel and not path.is_dir()):
                raise ValueError(f"invalid or linked destination component: {path}")
        if path.exists():
            if not path.is_file() or path.read_bytes() != body:
                raise ValueError(f"existing file differs: {path}. Review and merge manually.")
        else:
            missing.append((path, body))
    return missing


def _write(f, body):
    if f.write(body) != len(body):
        raise OSError("short write while preparing an installation")
    f.flush()
    os.fsync(f.fileno())


def _apply(target, files):
    # Stage beside the final path. Hard links publish complete files only, with
    # create-if-absent semantics even if the destination changes after preflight.
    staged, published, dirs = [], [], []
    try:
        for path, body in files:
            parent = target
            for part in path.relative_to(target).parts[:-1]:
                parent /= part
                if not parent.exists():
                    parent.mkdir()
                    dirs.append(parent)
                if parent.is_symlink() or not parent.is_dir():
                    raise ValueError(f"invalid destination directory: {parent}")
            with tempfile.NamedTemporaryFile(dir=parent, prefix=".unloop-", delete=False) as f:
                temp = Path(f.name)
                staged.append((temp, path, body))
                _write(f, body)
        for temp, path, body in staged:
            signature = temp.stat()
            os.link(temp, path)
            published.append((path, signature, body))
        for temp, _, _ in staged:
            temp.unlink()
    except BaseException as error:
        leftovers = []
        for path, signature, body in reversed(published):
            try:
                # A replacement or edited file belongs to the project now.
                if (path.is_symlink() or not os.path.samestat(path.stat(), signature)
                        or path.read_bytes() != body):
                    leftovers.append(path)
                else:
                    path.unlink()
            except FileNotFoundError:
                continue
            except OSError:
                leftovers.append(path)
        for temp, _, _ in staged:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                leftovers.append(temp)
        for directory in reversed(dirs):
            try:
                directory.rmdir()  # Never remove an occupied directory.
            except OSError:
                if directory.exists():
                    leftovers.append(directory)
        if leftovers:
            raise OSError(f"{error}. Review remaining paths: " + ", ".join(map(str, leftovers))) from error
        raise


def install(destination, core=False, apply=False):
    target = destination.resolve(strict=True)
    if not target.is_dir():
        raise ValueError("the destination must be an existing project directory")
    # Publish the skill last, after all roles and any requested core.
    entries = [*ROLES] + ([Path("AGENTS.md")] if core else []) + [SKILL]
    files = preflight(target, entries)
    if apply:
        _apply(target, files)
    return [str(p.relative_to(target)) for p, _ in files]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("project", type=Path)
    parser.add_argument("--include-core", action="store_true", help="also add AGENTS.md if absent")
    parser.add_argument("--apply", action="store_true", help="write new files after the preflight")
    args = parser.parse_args(argv)
    try:
        changed = install(args.project, args.include_core, args.apply)
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))
    print("Added" if args.apply else "Would add", len(changed), "file(s)")
    for item in changed:
        print(item)


if __name__ == "__main__":
    main()
