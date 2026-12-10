"""Print the scorer's own window for every miss, so a wording defect is fixed as wording.

usage: python debug_recall_misses.py <ledger.md> <tuples.json>

Run this the moment a recall figure comes back lower than the ledger deserves. It
re-runs the same matcher as score_recall.py and prints, per miss, either
label_absent (no such phrase before the stratum boundary) or value_absent with the
300-character window that was actually examined. That window is the difference
between three very different repairs:

  value sits BEFORE the label   -> reword the ledger sentence (label first)
  label only in the appendix    -> move that fact's line into the reasoning stratum
  a different earlier mention    -> the first occurrence is stealing the match;
                                   make the value-bearing line the first hit

Never repair a miss by widening the matcher or by pasting the label into the
fidelity section: both are needle-insertion scored as recall.
"""
import importlib.util
import json
import re
import sys
from pathlib import Path


here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("score_recall", here / "score_recall.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    ledger, tpath = Path(sys.argv[1]), Path(sys.argv[2])
    text = ledger.read_text(encoding="utf-8")
    parts = re.split(r"^#{1,6} 11\. Evidence Stratum", text, flags=re.M)
    if len(parts) < 2:
        print("FATAL: stratum boundary did not match; fix the heading before reading any figure")
        return 2
    a = parts[0]
    tuples = json.loads(tpath.read_text(encoding="utf-8"))["tuples"]
    misses = 0
    for t in tuples:
        i = a.lower().find(t["label"].lower())
        if i < 0:
            misses += 1
            print(f'{t["id"]} label_absent :: {t["label"]!r}')
            continue
        win = a[i + len(t["label"]): i + len(t["label"]) + 300]
        if not any(S.value_re(v).search(win) for v in t["values"]):
            misses += 1
            print(f'{t["id"]} value_absent {t["values"]} :: window={win[:200]!r}')
    print(f"{misses} of {len(tuples)} tuples miss in Stratum A")
    return 0


if __name__ == "__main__":
    sys.exit(main())
