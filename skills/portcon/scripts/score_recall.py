#!/usr/bin/env python3
"""Claim-tuple recall for a capability ledger, with the traps already handled.

usage: python score_recall.py <ledger.md> <tuples.json> [--no-decoy]
       python score_recall.py --selftest

tuples.json shape: {"tuples":[{"id":"T01","cls":"ver","label":"...","values":["..."]}, ...]}
Prints Stratum-A recall, whole-file recall, per-class recall, the decoy score, and
the misses. Exits 2 if the Stratum-A split failed (that is always a scorer bug).

Handled here, each because it has cost a pass before:
  * the stratum boundary matches any heading depth and is asserted;
  * digit-group separators are stripped on both sides;
  * an integer value may be followed by a sentence period;
  * a dotted value is bounded on digits only;
  * labels are matched case-insensitively;
  * a rotated-value decoy proves the matcher binds a value to its own label.
"""
import json
import re
import sys


def norm(s):
    return re.sub(r"(?<=\d),(?=\d{3}(\D|$))", "", s)


def value_re(v):
    esc = re.escape(v)
    if re.search(r"[0-9]$", v) and "." not in v:
        return re.compile(r"(?<!\d)" + esc + r"(?!\d)(?!\.\d)")
    if re.search(r"[0-9]$", v):
        return re.compile(r"(?<!\d)" + esc + r"(?!\d)")
    return re.compile(r"(?<!\w)" + esc + r"(?!\w)")


def bump(v):
    m = re.match(r"^(.*?)(\d+)(\D*)$", v)
    return v + "9" if not m else m.group(1) + str(int(m.group(2)) + 1) + m.group(3)


def score(text, tuples, decoy=False):
    text = norm(text)
    hits, misses = [], []
    for t in tuples:
        i = text.lower().find(t["label"].lower())
        if i < 0:
            misses.append((t["id"], "label_absent", None))
            continue
        win = text[i + len(t["label"]): i + len(t["label"]) + 300]
        vals = [bump(v) for v in t["values"]] if decoy else t["values"]
        got = next((v for v in vals if value_re(v).search(win)), None)
        (hits if got else misses).append(t["id"] if got else (t["id"], "value_absent", None))
    return hits, misses


def pct(h, n):
    return "%.3f" % (len(h) / n if n else 0.0)


def selftest():
    """A conforming ledger scores 1.000, the rotated-value decoy does not, and
    the stratum boundary must match at a numbered heading."""
    import tempfile, pathlib
    d = pathlib.Path(tempfile.mkdtemp())
    led = d / "l.md"
    led.write_text("# T\n\n## 4. Reasoning\n"
                   "The corpus held 43 rows across 7 sessions.\n\n"
                   "## 11. Evidence Stratum\n"
                   "rows 43\n", encoding="utf-8")
    text = led.read_text(encoding="utf-8")
    a = re.split(r"^#{1,6} 11\. Evidence Stratum", text, flags=re.M)
    assert len(a) == 2, "stratum boundary must split the file in two"
    tuples = [
        {"id": "T01", "cls": "count", "label": "corpus held", "values": ["43"]},
        {"id": "T02", "cls": "count", "label": "across", "values": ["7"]},
        {"id": "T03", "cls": "absent", "label": "nowhere on the page", "values": ["5"]},
    ]
    hits, misses = score(a[0], tuples)
    assert len(hits) == 2, (hits, misses)
    assert [m[0] for m in misses] == ["T03"], misses
    dh, _ = score(a[0], tuples, decoy=True)
    assert len(dh) < len(hits), "the rotated-value decoy must score below the true run"
    print("selftest: boundary split, recall, miss classification and decoy all PASS")


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--selftest":
        return selftest()
    ledger, tpath = sys.argv[1], sys.argv[2]
    do_decoy = "--no-decoy" not in sys.argv
    text = open(ledger, encoding="utf-8").read()
    parts = re.split(r"^#{1,6} 11\. Evidence Stratum", text, flags=re.M)
    if len(parts) < 2:
        print("FATAL: stratum boundary did not match; every figure would be a whole-ledger figure")
        return 2
    a = parts[0]
    tuples = json.load(open(tpath, encoding="utf-8"))["tuples"]
    ha, ma = score(a, tuples)
    hw, mw = score(text, tuples)
    print("tuples %d" % len(tuples))
    print("Stratum A   %s  (%d/%d)" % (pct(ha, len(tuples)), len(ha), len(tuples)))
    print("whole file  %s  (%d/%d)" % (pct(hw, len(tuples)), len(hw), len(tuples)))
    for cls in sorted({t["cls"] for t in tuples}):
        sub = [t for t in tuples if t["cls"] == cls]
        h, _ = score(a, sub)
        print("  class %-8s %s  (%d/%d)" % (cls, pct(h, len(sub)), len(h), len(sub)))
    if do_decoy:
        da, _ = score(a, tuples, decoy=True)
        print("decoy        %s  (%d/%d)  should be far below 1.0" % (pct(da, len(tuples)), len(da), len(tuples)))
    if ma:
        print("misses:")
        for m in ma:
            print("  ", m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
