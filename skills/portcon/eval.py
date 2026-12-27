#!/usr/bin/env python3
"""Mechanical check for a portcon export. Presence and coverage only, never truth.

    python eval.py EXPORT.md --turns turns.json
    python eval.py --selftest

turns.json: [{"role":"user"|"assistant", ... , "content": "..."}]

Checks (pass rules are fixed in SKILL.md, before any run):
  C1 file exists and is > 2 KB                       fatal
  C2 the seven headings are present, in order        fatal
  C3 every user turn appears verbatim (100%)         fatal
  C4 assistant text turns represented (>= 90%)
  C5 numbers from the user turns survive (>= 95%)
  C6 every source named in the thread is embedded
     in the sources section or listed under Gaps     fatal
  C7 no placeholders left                            fatal
  C8 every figure in the Numbers table traces to a
     source, or is tagged [derived]                  fatal

Exit: 0 pass, 1 fail, 2 usage error. A checker that cannot fail is worthless,
so --selftest builds a good record, proves it passes, then damages it five ways
and proves each damage is caught.
"""
import argparse
import json
import pathlib
import re
import sys

HEADINGS = [
    "## Header",
    "## 1. What was asked",
    "## 2. What was done",
    "## 3. Sources",
    "## 4. Gaps",
    "## 5. Numbers",
    "## 6. Eval",
]
TITLE_RE = re.compile(r"^# \d{6} — .+", re.M)
# A placeholder is a value, not a mention: "a `TODO` inside a fence must pass" is prose.
PLACEHOLDERS = ("[pending]", "[TODO]", "TODO:", "TBD:", "{{", "}}")
# A source is a path with an extension, a home-relative path, or a URL. Anything else
# ("a:\\n" out of an escaped string) is noise and must not enter the census.
PATH_RE = re.compile(
    r"(?:[A-Za-z]:[\\/][^\s`\"'<>|*?]*\.[A-Za-z0-9]{1,6}"
    r"|~/[\w./\-]*\.[A-Za-z0-9]{1,6}"
    r"|/[\w.\-]+(?:/[\w.\-]+)*\.[A-Za-z0-9]{1,6}"
    r"|https?://[^\s`\"'<>)\]]+)"
)


def strip_fences(text):
    """Drop fenced blocks. An opening run of N backticks closes only on a run of N or
    more: an embedded file that itself contains ``` (a skill that documents fences) must
    not be able to leak its payload into the prose the checks read."""
    out, i = [], 0
    for line in text.splitlines(keepends=True):
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if i == 0 and m:
            fence, i = m.group(1), 1
            continue
        if i == 1:
            m2 = re.match(r"^\s*(`{3,}|~{3,})\s*$", line)
            if m2 and len(m2.group(1)) >= len(fence) and m2.group(1)[0] == fence[0]:
                i = 0
            continue
        out.append(line)
    return "".join(out)


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def section(text, start, end=None):
    i = text.find(start)
    if i < 0:
        return ""
    j = text.find(end, i + len(start)) if end else len(text)
    return text[i: j if j >= 0 else len(text)]


def ints_from(turns):
    seen = []
    for t in turns:
        if t.get("role") != "user":
            continue
        for m in re.finditer(r"\d{2,}", t.get("content") or ""):
            v = m.group(0)
            if v not in seen:
                seen.append(v)
    return seen


def sources_from(turns):
    """Sources the owner named. Only user turns: a path inside an assistant reply or a
    tool dump is output, not a request, and demanding it be embedded would make every
    record fail on noise."""
    seen = []
    for t in turns:
        if t.get("role") != "user":
            continue
        for m in PATH_RE.finditer(t.get("content") or ""):
            v = m.group(0).rstrip(".,;:")
            if len(v) > 3 and "\\n" not in v and "\\t" not in v and v not in seen:
                seen.append(v)
    return seen


def check(text, turns):
    """Return (rows, fatal_failed). rows = [(id, status, detail, rate_or_None)]."""
    rows, fatal = [], []

    def add(cid, ok, detail, rate=None, is_fatal=False):
        rows.append((cid, "PASS" if ok else "FAIL", detail, rate))
        if not ok and is_fatal:
            fatal.append(cid)

    # C1
    size = len(text.encode("utf-8"))
    add("C1", size > 2048, f"{size:,} bytes", is_fatal=True)

    # C2 — headings present, in order, and a title line before them
    pos, ordered = -1, True
    for h in HEADINGS:
        i = text.find("\n" + h)
        if i < 0:
            ordered = False
            add("C2", False, f"missing heading: {h}", is_fatal=True)
            break
        if i < pos:
            ordered = False
            break
        pos = i
    else:
        add("C2", bool(TITLE_RE.search(text)) and ordered,
            "7 headings in order" + ("" if TITLE_RE.search(text) else " but no '# YYMMDD — ' title"),
            is_fatal=True)

    nt = norm(text)
    if turns is None:  # no --turns: say so; an absent input must not read as a pass
        for cid in ("C3", "C4", "C5", "C6"):
            rows.append((cid, "SKIP", "needs --turns", None))
    turns_given, turns = turns is not None, turns or []

    # C3 / C4
    users = [t for t in turns if t.get("role") == "user" and norm(t.get("content"))]
    miss_u = [norm(t["content"])[:60] for t in users if norm(t["content"]) not in nt]
    if turns_given:
        add("C3", not miss_u, f"{len(users) - len(miss_u)}/{len(users)} user turns verbatim",
        1 - len(miss_u) / len(users) if users else 1.0, is_fatal=True)

    asst = [t for t in turns if t.get("role") == "assistant" and norm(t.get("content"))]
    miss_a = [norm(t["content"])[:60] for t in asst if norm(t["content"])[:200] not in nt]
    rate_a = 1 - len(miss_a) / len(asst) if asst else 1.0
    if turns_given:
        add("C4", rate_a >= 0.90, f"{len(asst) - len(miss_a)}/{len(asst)} assistant turns represented", rate_a)

    # C5
    nums = ints_from(turns)
    miss_n = [v for v in nums if not re.search(r"(?<!\d)" + re.escape(v) + r"(?!\d)", nt)]
    rate_n = 1 - len(miss_n) / len(nums) if nums else 1.0
    if turns_given:
        add("C5", rate_n >= 0.95, f"{len(nums) - len(miss_n)}/{len(nums)} figures survive; missing {miss_n[:8]}", rate_n)

    # C6 — a named source counts only if it is in the sources section or the gaps table
    src_text = section(text, "## 3. Sources", "## 4. Gaps") + section(text, "## 4. Gaps", "## 5. Numbers")
    srcs = sources_from(turns)
    miss_s = [s for s in srcs if s not in src_text]
    if turns_given:
        add("C6", not miss_s, f"{len(srcs) - len(miss_s)}/{len(srcs)} named sources embedded or gapped; missing {miss_s[:5]}",
        is_fatal=True)

    # C7 — fenced blocks are source payloads, not prose: a skill that documents the word
    # "TODO" must not fail its own record.
    prose = strip_fences(text)
    found = [p for p in PLACEHOLDERS if p in prose]
    add("C7", not found, f"placeholders found: {found}" if found else "none", is_fatal=True)

    # C8 — every figure in the Numbers table traces to a source, or is tagged [derived].
    # C5 only proves the thread's numbers survived; C8 is the check that catches an
    # invented one, which is the failure a reader cannot see.
    src_blob = " ".join((t.get("content") or "") for t in turns) + " " + src_text
    figures = section(text, "## 5. Numbers", "## 6. Eval")
    invented = []
    for line in figures.splitlines():
        if "[derived]" in line or line.startswith("| figure") or set(line) <= set("|- "):
            continue
        for m in re.finditer(r"\d{2,}", line):
            v = m.group(0)
            if not re.search(r"(?<!\d)" + re.escape(v) + r"(?!\d)", src_blob):
                invented.append(v)
                break
    add("C8", not invented, f"{len(invented)} figure(s) in the Numbers table trace to nothing: {invented[:6]}",
        is_fatal=True)

    return rows, fatal


ROLES = ("user", "assistant", "system", "tool")


def load_turns(path):
    """Read and validate turns.json once. Raises ValueError with a message for the user."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as e:
        raise ValueError(f"cannot read {path}: {e}") from None
    except (json.JSONDecodeError, RecursionError) as e:
        raise ValueError(f"{path} is not valid JSON: {e}") from None
    if isinstance(data, dict):
        data = data.get("turns")
    if not isinstance(data, list) or not data:
        raise ValueError(f'{path}: expected a non-empty list of turns, or {{"turns": [...]}}')
    for i, t in enumerate(data):
        if not isinstance(t, dict):
            raise ValueError(f"{path}: turn {i} is not an object")
        if t.get("role") not in ROLES:
            raise ValueError(f"{path}: turn {i} has role {t.get('role')!r}; expected one of {ROLES}")
        if not isinstance(t.get("content"), str):
            raise ValueError(f"{path}: turn {i} content must be a string")
    return data


def report(rows, fatal):
    w = max(len(r[0]) for r in rows)
    for cid, status, detail, rate in rows:
        rt = f"  {rate:6.1%}" if rate is not None else "        "
        print(f"{cid:<{w}}  {status}  {rt}  {detail}")
    verdict = "PASS" if not [r for r in rows if r[1] == "FAIL" and r[0] in
                             ("C1", "C2", "C3", "C6", "C7", "C8")] and not [
        r for r in rows if r[0] in ("C4", "C5") and r[1] == "FAIL"] else "FAIL"
    if fatal:
        print(f"\nVERDICT: FAIL — fatal: {', '.join(fatal)}")
    else:
        soft = [r[0] for r in rows if r[1] == "FAIL"]
        print("\nVERDICT: " + ("PASS" if not soft else f"FAIL — below floor: {', '.join(soft)}"))
    return 0 if verdict == "PASS" and not [r for r in rows if r[1] == "FAIL"] else 1


GOOD = """# 261211 — a fixture conversation about a widget

## Header
span 10:00-10:05, 3 turns, model x, runtime y. `[read]` one file, `[unavailable]` one.

## 1. What was asked
1. "build the widget with 12 slots please"
2. "check /work/widget.py and /work/missing.txt"

## 2. What was done
Built it. 12 slots, 3 bolts.

## 3. Sources
| source | disposition |
|---|---|
| /work/widget.py | embedded |

/work/widget.py
```python
SLOTS = 12
```

## 4. Gaps
| source | why |
|---|---|
| /work/missing.txt | file not present |

## 5. Numbers
| figure | where |
|---|---|
| 12 slots | user turn 1 |
| 3 bolts | build output |

## 6. Eval
C1-C7 as printed.
""" + ("filler line to pass the size floor\n" * 80)

TURNS = [
    {"role": "user", "content": "build the widget with 12 slots please"},
    {"role": "assistant", "content": "Built it. 12 slots, 3 bolts."},
    {"role": "user", "content": "check /work/widget.py and /work/missing.txt"},
]


def selftest():
    base, fatal = check(GOOD, TURNS)
    ok_base = not [r for r in base if r[1] == "FAIL"]
    print(f"clean record: {'PASS' if ok_base else 'FAIL'}  (fatal {fatal})")
    assert ok_base, base

    cases = {
        "dropped user turn": (GOOD.replace('"build the widget with 12 slots please"', '"(dropped)"'), "C3"),
        "missing heading":   (GOOD.replace("## 5. Numbers", "## 5. Figures"), "C2"),
        "placeholder left":  (GOOD.replace("C1-C7 as printed.", "C1-C7 [pending]"), "C7"),
        "source dropped":    (GOOD.replace("| /work/missing.txt | file not present |", "| (row removed) | file not present |"), "C6"),
        "tiny file":         ("# 261211 — x\n", "C1"),
        "placeholder in code": (GOOD.replace("```python", "```python\nTODO: documented below"), None),
    }
    caught = 0
    for name, (text, expect) in cases.items():
        rows, fatal = check(text, TURNS)
        failed = {r[0] for r in rows if r[1] == "FAIL"}
        hit = bool(failed) if expect is None else expect in failed
        caught += hit
        print(f"  damage: {name:20} caught={sorted(failed) if failed else 'NOTHING'}")
        if expect is None and name == "placeholder in code":
            assert not failed, "a fenced TODO must not fail C7"
        else:
            assert hit, f"{name} was not caught"

    # the rotated check: a wrong figure in the Numbers table, quotes untouched
    rot = GOOD.replace("Built it. 12 slots, 3 bolts.", "Built it. 13 slots, 3 bolts.") \
              .replace("| 12 slots |", "| 13 slots |")
    rows, _ = check(rot, TURNS)
    print(f"  damage: rotated number     caught={[r[0] for r in rows if r[1]=='FAIL']}")
    assert any(r[0] == "C8" and r[1] == "FAIL" for r in rows), "an invented figure must fail C8"

    print(f"selftest PASS: clean record passes; {caught + 1} damages caught, including an invented figure")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="eval.py")
    ap.add_argument("export", nargs="?")
    ap.add_argument("--turns")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.export:
        ap.print_help()
        return 2
    p = pathlib.Path(a.export)
    if not p.exists():
        print(f"C1 FAIL  no file at {p}")
        print("\nVERDICT: FAIL — fatal: C1")
        return 1
    try:
        turns = load_turns(pathlib.Path(a.turns)) if a.turns else None
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError, ValueError) as e:
        print(f"input error: {e}", file=sys.stderr)
        return 2
    rows, fatal = check(text, turns)
    return report(rows, fatal)


if __name__ == "__main__":
    sys.exit(main())
