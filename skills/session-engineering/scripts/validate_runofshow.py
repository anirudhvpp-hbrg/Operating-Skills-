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
Segment types: any string; "contingency" and "break" are special.
Rules checked: required fields, numeric sanity, ordering, no overlap, no gap,
coverage of 0..total_minutes, minimum contingency, every outcome covered.
"""
import json
import sys


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["root must be an object"]
    total = doc.get("total_minutes")
    segs = doc.get("segments")
    outcomes = doc.get("outcomes", [])
    if not isinstance(total, (int, float)) or isinstance(total, bool) or total <= 0:
        errors.append("total_minutes must be a positive number")
        return errors
    if not isinstance(segs, list) or not segs:
        errors.append("segments must be a non-empty list")
        return errors
    pct = doc.get("min_contingency_pct", 5)
    if not isinstance(pct, (int, float)) or isinstance(pct, bool) or not 0 <= pct <= 100:
        errors.append("min_contingency_pct must be between 0 and 100")
        pct = 5

    ids, clean = set(), []
    for i, s in enumerate(segs):
        label = f"segment[{i}]"
        if not isinstance(s, dict):
            errors.append(f"{label} must be an object")
            continue
        sid = s.get("id")
        label = f"segment {sid!r}" if sid else label
        if not sid or not isinstance(sid, str):
            errors.append(f"{label}: missing id")
        elif sid in ids:
            errors.append(f"{label}: duplicate id")
        else:
            ids.add(sid)
        st, en = s.get("start"), s.get("end")
        ok = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (st, en))
        if not ok:
            errors.append(f"{label}: start/end must be numbers")
            continue
        if st < 0 or en > total:
            errors.append(f"{label}: outside 0..{total}")
        if en <= st:
            errors.append(f"{label}: end must be greater than start")
            continue
        clean.append((st, en, s))

    clean.sort(key=lambda t: (t[0], t[1]))
    cursor = 0
    for st, en, s in clean:
        if st < cursor:
            errors.append(f"overlap: {s.get('id')!r} starts at {st} before {cursor}")
        elif st > cursor:
            errors.append(f"gap: {cursor}..{st} unscheduled before {s.get('id')!r}")
        cursor = max(cursor, en)
    if clean and cursor < total:
        errors.append(f"gap: {cursor}..{total} unscheduled at end")

    cont = sum(en - st for st, en, s in clean if s.get("type") == "contingency")
    if total > 0 and cont < total * pct / 100.0 - 1e-9:
        errors.append(
            f"contingency {cont} min below required {total * pct / 100.0:.1f} min ({pct}%)"
        )

    covered = set()
    for _, _, s in clean:
        o = s.get("outcomes", [])
        if isinstance(o, list):
            covered.update(x for x in o if isinstance(x, str))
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
    except (OSError, ValueError) as e:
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
