#!/usr/bin/env python3
"""Deterministic run-of-show validator for session-engineering.

Usage: python3 validate_runofshow.py runofshow.json
Exit code 0 = valid, 1 = invalid, 2 = unreadable input.

Input schema:
{
  "total_minutes": 90,
  "min_contingency_pct": 5,              # optional, default 5
  "outcomes": ["O1", "O2"],              # primary outcome IDs
  "segments": [
    {"id": "S1", "type": "explain", "start": 0, "end": 15, "outcomes": ["O1"]},
    ...
  ]
}
Segment types: any non-blank string; "contingency" counts toward the minimum.
Rules checked: required fields, finite numbers, segments listed in start order,
no overlap, no gap, coverage of 0..total_minutes, minimum contingency, unique
outcome IDs, every outcome covered and every reference declared (when
"outcomes" is given).
"""
import json
import math
import sys

EPS = 1e-9  # minutes; absorbs float rounding such as 0.1 + 0.2


def _number(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    try:
        return math.isfinite(v)
    except OverflowError:
        return False


def _text(v):
    return isinstance(v, str) and bool(v.strip())


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["root must be an object"]
    total = doc.get("total_minutes")
    segs = doc.get("segments")
    if not _number(total) or total <= 0:
        return ["total_minutes must be a positive finite number"]
    if not isinstance(segs, list) or not segs:
        return ["segments must be a non-empty list"]
    pct = doc.get("min_contingency_pct", 5)
    if not _number(pct) or not 0 <= pct <= 100:
        errors.append("min_contingency_pct must be between 0 and 100")
        pct = 5

    declared = "outcomes" in doc
    outcomes = doc.get("outcomes", [])
    if not isinstance(outcomes, list) or not all(_text(o) for o in outcomes):
        errors.append("outcomes must be a list of non-blank strings")
        outcomes, declared = [], False
    elif len(set(outcomes)) != len(outcomes):
        errors.append("outcomes holds a duplicate id")

    ids, clean, covered = set(), [], set()
    previous_start = None
    for i, s in enumerate(segs):
        label = f"segment[{i}]"
        if not isinstance(s, dict):
            errors.append(f"{label} must be an object")
            continue
        sid = s.get("id")
        if not _text(sid):
            errors.append(f"{label}: missing id")
        else:
            label = f"segment {sid!r}"
            if sid in ids:
                errors.append(f"{label}: duplicate id")
            ids.add(sid)
        if not _text(s.get("type")):
            errors.append(f"{label}: type must be a non-blank string")
        refs = s.get("outcomes", [])
        if not isinstance(refs, list) or not all(_text(r) for r in refs):
            errors.append(f"{label}: outcomes must be a list of non-blank strings")
        else:
            covered.update(refs)
            unknown = [r for r in refs if declared and r not in outcomes]
            if unknown:
                errors.append(f"{label}: unknown outcome {unknown}")
        st, en = s.get("start"), s.get("end")
        if not (_number(st) and _number(en)):
            errors.append(f"{label}: start/end must be finite numbers")
            continue
        if previous_start is not None and st < previous_start - EPS:
            errors.append(f"{label}: listed after a segment that starts later")
        previous_start = st
        if st < 0 or en > total + EPS:
            errors.append(f"{label}: outside 0..{total}")
        if en <= st:
            errors.append(f"{label}: end must be greater than start")
            continue
        clean.append((st, en, s))

    clean.sort(key=lambda t: (t[0], t[1]))
    cursor = 0
    for st, en, s in clean:
        if st < cursor - EPS:
            errors.append(f"overlap: {s.get('id')!r} starts at {st} before {cursor}")
        elif st > cursor + EPS:
            errors.append(f"gap: {cursor}..{st} unscheduled before {s.get('id')!r}")
        cursor = max(cursor, en)
    if clean and cursor < total - EPS:
        errors.append(f"gap: {cursor}..{total} unscheduled at end")

    cont = sum(en - st for st, en, s in clean if s.get("type") == "contingency")
    if cont < total * pct / 100.0 - EPS:
        errors.append(
            f"contingency {cont} min below required {total * pct / 100.0:.1f} min ({pct}%)"
        )

    for o in outcomes:
        if o not in covered:
            errors.append(f"outcome {o!r} not covered by any segment")
    return errors


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError, RecursionError) as e:
        print(f"cannot read input: {e}")
        return 2
    errs = validate(doc)
    if errs:
        print("INVALID")
        for e in errs:
            print(f"- {e}")
        return 1
    print("VALID")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
