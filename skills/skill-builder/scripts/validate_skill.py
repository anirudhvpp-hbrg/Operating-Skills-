#!/usr/bin/env python3
"""Structural check of one skill folder. It says nothing about whether the skill is any good.

    python validate_skill.py <skill-dir> [<skill-dir> ...]

FAIL: no SKILL.md, broken front matter, name that is not the folder name, description
missing or over 1024 characters, a referenced file that is absent, a Python file that
does not compile. WARN: no trigger wording in the description, no evaluator or tests.
Input/output contracts and semantic quality are not checked.
Exit 0 no FAIL, 1 a FAIL, 2 usage error.
"""
import pathlib
import re
import sys

# Paths the skill says it ships: under its own folders, or its evaluator.
REFERENCE = re.compile(r"(?<![\w/.\-])((?:(?:references|scripts|tests|evals|assets)/[\w.\-/]+\.\w+)|eval\.py)\b")
TRIGGER = re.compile(r"(?i)\b(use (when|before|for|after)|invoke when|when the user)\b")


def front_matter(text):
    m = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        return None
    fields = {}
    for line in m.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            fields[key.strip()] = value.strip().strip("\"'")
    return fields


def validate(folder):
    """Return (failures, warnings)."""
    folder = pathlib.Path(folder)
    fails, warns = [], []
    doc = folder / "SKILL.md"
    try:
        text = doc.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return [f"cannot read SKILL.md: {e}"], warns
    meta = front_matter(text)
    if meta is None:
        return ["SKILL.md has no front matter"], warns
    name, desc = meta.get("name", ""), meta.get("description", "")
    if name != folder.resolve().name:
        fails.append(f"name {name!r} is not the folder name {folder.resolve().name!r}")
    if not desc:
        fails.append("description is missing")
    elif len(desc) > 1024:
        fails.append(f"description is {len(desc)} characters; the limit is 1024")
    elif not TRIGGER.search(desc):
        warns.append("description does not say when to use the skill")
    for ref in sorted(set(REFERENCE.findall(text))):
        if not (folder / ref).is_file():
            fails.append(f"referenced file is missing: {ref}")
    for script in sorted(folder.rglob("*.py")):
        try:
            compile(script.read_bytes(), str(script), "exec")
        except (SyntaxError, ValueError) as e:
            fails.append(f"{script.relative_to(folder)} does not compile: {e}")
    if not ((folder / "eval.py").is_file() or (folder / "tests").is_dir() or (folder / "evals").is_dir()):
        warns.append("no eval.py, tests/ or evals/")
    return fails, warns


def main(argv):
    if not argv or any(not pathlib.Path(a).is_dir() for a in argv):
        print(__doc__, file=sys.stderr)
        return 2
    failed = False
    for arg in argv:
        fails, warns = validate(arg)
        failed = failed or bool(fails)
        print(f"{'FAIL' if fails else 'PASS'}  {arg}")
        for line in fails:
            print(f"  fail: {line}")
        for line in warns:
            print(f"  warn: {line}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
