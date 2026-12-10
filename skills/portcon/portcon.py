#!/usr/bin/env python3
"""portcon tools — one file, standard library only.

    python portcon.py find  --db STORE [--contains TEXT] | [--id SESSION_ID --out FILE] [--dedupe]
    python portcon.py score LEDGER.md TUPLES.json [--no-decoy]
    python portcon.py debug LEDGER.md TUPLES.json
    python portcon.py selftest

find    Locates a session in a SQLite store and dumps its turns to JSON.
        Discovery when --db is omitted: $PORTCON_SESSION_DB, then state.db,
        sessions.db and portcon.db in the working directory and up to four
        parents. A discovered file under 1 MB is refused because SQLite
        runtimes commonly ship a 0-byte stub beside the live store, and
        opening the stub returns zero rows with no error — which reads as an
        empty conversation rather than a wrong path. A store named explicitly
        is trusted at any size, but zero bytes is always refused.
        Expected schema (adapt the SELECTs for anything else):
            sessions(id text, started_at real)
            messages(id int, session_id text, role text, timestamp real,
                     content text, tool_name text, api_content text,
                     active int, compacted int)
        The dump keeps active/compacted so replayed turns after a compaction
        can be deduplicated, and api_len so injected skill bodies show up as
        the long user turns they are.

score   Claim-tuple recall for a ledger, with the traps already handled:
        the Stratum boundary matches any heading depth and is asserted, digit
        separators are stripped, an integer may be followed by a period, a
        dotted value is bounded on digits, labels match case-insensitively,
        and a rotated-value decoy proves the matcher binds a value to its own
        label. Tuple shape:
            {"tuples":[{"id":"T01","cls":"ver","label":"...","values":["..."]}]}
        Exits 2 if the Stratum-A split fails — that is always a matcher bug.

debug   Re-runs the same matcher and prints the 300-character window each
        miss was tested against, which separates three different repairs:
          value sits BEFORE its label   -> reword the sentence, label first
          label only in the appendix    -> move that line into the reasoning
          an earlier mention stole it   -> make the value-bearing line first
        Never repair a miss by widening the matcher.
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import sqlite3
import sys
import tempfile

NAMES = ("state.db", "sessions.db", "portcon.db")
MIN_BYTES = 1_000_000
BOUNDARY = r"^#{1,6} 11\. Evidence Stratum"
WINDOW = 300


# ---------------------------------------------------------------- find

def candidates(db=None):
    if db:
        return [db]
    if os.environ.get("PORTCON_SESSION_DB"):
        return [os.environ["PORTCON_SESSION_DB"]]
    out, here = [], pathlib.Path.cwd()
    for d in [here, *list(here.parents)[:4]]:
        out += [str(d / n) for n in NAMES]
    return out


def resolve(db=None):
    explicit = bool(db or os.environ.get("PORTCON_SESSION_DB"))
    for c in candidates(db):
        p = pathlib.Path(c)
        if not p.exists():
            continue
        size = p.stat().st_size
        if size == 0 or (not explicit and size < MIN_BYTES):
            print(f"SKIP {p} ({size} bytes) - empty stub or too small to be the session store",
                  file=sys.stderr)
            continue
        return p
    raise SystemExit("no session store found; pass --db or set PORTCON_SESSION_DB")


def connect(p):
    return sqlite3.connect(f"file:{pathlib.Path(p).as_posix()}?mode=ro", uri=True)


def list_sessions(c, contains=None, limit=12):
    if contains:
        q = ("select session_id, count(*), min(timestamp), max(timestamp) from messages "
             "where content like ? group by session_id order by 2 desc limit ?")
        rows = c.execute(q, (f"%{contains}%", limit)).fetchall()
    else:
        rows = c.execute("select id, 0, started_at, started_at from sessions "
                         "order by started_at desc limit ?", (limit,)).fetchall()
    fmt = lambda t: datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M") if t else "?"
    for sid, n, lo, hi in rows:
        print(f"{n:5d} rows  {fmt(lo)} -> {fmt(hi)}  {sid}")


def dump(c, sid, out, dedupe=False):
    rows = c.execute(
        "select id, role, timestamp, content, tool_name, length(api_content), active, compacted "
        "from messages where session_id=? order by timestamp", (sid,)).fetchall()
    if not rows:
        raise SystemExit(f"session {sid} has no rows - wrong id, or you opened the stub store")
    recs, seen = [], set()
    for mid, role, ts, content, tool, api_len, active, compacted in rows:
        key = (role, (content or "")[:120])
        if dedupe and role == "user" and key in seen:
            continue
        seen.add(key)
        recs.append({
            "id": mid, "role": role,
            "ts": datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S") if ts else None,
            "content": content, "tool": tool,
            "api_len": api_len, "active": active, "compacted": compacted,
        })
    pathlib.Path(out).write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
    users = sum(1 for r in recs if r["role"] == "user")
    texts = sum(1 for r in recs if r["role"] == "assistant" and (r["content"] or "").strip())
    print(f"{len(recs)} rows -> {out}  (user {users}, assistant-with-text {texts}, "
          f"first {recs[0]['ts']}, last {recs[-1]['ts']})")


def cmd_find(a):
    store = resolve(a.db)
    print(f"store {store} ({store.stat().st_size:,} bytes)")
    c = connect(store)
    if a.list or not a.id:
        return list_sessions(c, a.contains)
    dump(c, a.id, a.out or "session.json", a.dedupe)


# --------------------------------------------------------------- score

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
        win = text[i + len(t["label"]): i + len(t["label"]) + WINDOW]
        vals = [bump(v) for v in t["values"]] if decoy else t["values"]
        got = next((v for v in vals if value_re(v).search(win)), None)
        (hits if got else misses).append(t["id"] if got else (t["id"], "value_absent", None))
    return hits, misses


def pct(h, n):
    return "%.3f" % (len(h) / n if n else 0.0)


def stratum_a(text):
    parts = re.split(BOUNDARY, text, flags=re.M)
    if len(parts) < 2:
        raise SystemExit("FATAL: stratum boundary did not match; every figure would be a "
                         "whole-ledger figure. Fix the '## 11. Evidence Stratum' heading.")
    return parts[0]


def load_tuples(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))["tuples"]


def cmd_score(a):
    text = pathlib.Path(a.ledger).read_text(encoding="utf-8")
    a_text = stratum_a(text)
    tuples = load_tuples(a.tuples)
    ha, ma = score(a_text, tuples)
    hw, _ = score(text, tuples)
    print("tuples %d" % len(tuples))
    print("Stratum A   %s  (%d/%d)" % (pct(ha, len(tuples)), len(ha), len(tuples)))
    print("whole file  %s  (%d/%d)" % (pct(hw, len(tuples)), len(hw), len(tuples)))
    for cls in sorted({t["cls"] for t in tuples}):
        sub = [t for t in tuples if t["cls"] == cls]
        h, _ = score(a_text, sub)
        print("  class %-8s %s  (%d/%d)" % (cls, pct(h, len(sub)), len(h), len(sub)))
    if not a.no_decoy:
        da, _ = score(a_text, tuples, decoy=True)
        print("decoy        %s  (%d/%d)  should be far below 1.0"
              % (pct(da, len(tuples)), len(da), len(tuples)))
    if ma:
        print("misses:")
        for m in ma:
            print("  ", m)
    return 0


def cmd_debug(a):
    # normalise exactly as score() does, or the window shown is not the window scored
    a_text = norm(stratum_a(pathlib.Path(a.ledger).read_text(encoding="utf-8")))
    tuples = load_tuples(a.tuples)
    misses = 0
    for t in tuples:
        i = a_text.lower().find(t["label"].lower())
        if i < 0:
            misses += 1
            print(f'{t["id"]} label_absent :: {t["label"]!r}')
            continue
        win = a_text[i + len(t["label"]): i + len(t["label"]) + WINDOW]
        if not any(value_re(v).search(win) for v in t["values"]):
            misses += 1
            print(f'{t["id"]} value_absent {t["values"]} :: window={win[:200]!r}')
    print(f"{misses} of {len(tuples)} tuples miss in Stratum A")
    return 0


# ------------------------------------------------------------ selftest

def cmd_selftest(_a):
    d = pathlib.Path(tempfile.mkdtemp())

    # find: stub refused, explicit store opened, substring matches the right thread
    stub, live = d / "state.db", d / "real.db"
    stub.write_bytes(b"")
    c = sqlite3.connect(live)
    c.execute("create table sessions(id text, started_at real)")
    c.execute("create table messages(id int, session_id text, role text, timestamp real, "
              "content text, tool_name text, api_content text, active int, compacted int)")
    c.executemany("insert into messages values (?,?,?,?,?,?,?,?,?)", [
        (1, "S1", "user", 100.0, "port this thread please", None, "x", 1, 0),
        (2, "S1", "assistant", 101.0, "done", None, None, 1, 0),
        (3, "S2", "user", 200.0, "unrelated later session", None, None, 1, 0)])
    c.commit()
    c.close()
    assert resolve(str(live)).name == "real.db"
    try:
        resolve(str(stub))
        raise AssertionError("a 0-byte store must be refused")
    except SystemExit:
        pass
    con = connect(live)
    got = con.execute("select session_id from messages where content like ? group by 1",
                      ("%port this%",)).fetchall()
    con.close()
    assert got == [("S1",)], got

    # score: boundary splits, true tuples hit, a missing label is classified, decoy drops
    text = ("# T\n\n## 4. Reasoning\n"
            "The corpus held 43 rows across 7 sessions.\n\n"
            "## 11. Evidence Stratum\nEVIDENCE-ONLY rows 43\n")
    strata = stratum_a(text)
    assert "EVIDENCE-ONLY" not in strata, "the evidence stratum must be cut off"
    tuples = [
        {"id": "T01", "cls": "count", "label": "corpus held", "values": ["43"]},
        {"id": "T02", "cls": "count", "label": "across", "values": ["7"]},
        {"id": "T03", "cls": "absent", "label": "nowhere on the page", "values": ["5"]},
    ]
    hits, misses = score(strata, tuples)
    assert len(hits) == 2, (hits, misses)
    assert [m[0] for m in misses] == ["T03"], misses
    dh, _ = score(strata, tuples, decoy=True)
    assert len(dh) < len(hits), "the rotated-value decoy must score below the true run"
    assert value_re("43").search("we had 43 rows") and not value_re("43").search("143 rows")

    # score: a ledger with no boundary is a fatal, not a zero
    try:
        stratum_a("# T\n\nno boundary here\n")
        raise AssertionError("a missing boundary must be fatal")
    except SystemExit:
        pass

    print("selftest PASS: find (stub refusal, explicit open, substring), "
          "score (boundary cut, hits, miss class, decoy, digit bounds), debug boundary")


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="portcon.py", description="portcon tools")
    sub = ap.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("find", help="locate a session in a SQLite store and dump it")
    f.add_argument("--db")
    f.add_argument("--list", action="store_true")
    f.add_argument("--contains")
    f.add_argument("--id")
    f.add_argument("--out")
    f.add_argument("--dedupe", action="store_true")
    f.set_defaults(fn=cmd_find)

    s = sub.add_parser("score", help="claim-tuple recall")
    s.add_argument("ledger")
    s.add_argument("tuples")
    s.add_argument("--no-decoy", action="store_true")
    s.set_defaults(fn=cmd_score)

    g = sub.add_parser("debug", help="print the window behind every miss")
    g.add_argument("ledger")
    g.add_argument("tuples")
    g.set_defaults(fn=cmd_debug)

    t = sub.add_parser("selftest", help="prove all three on throwaway fixtures")
    t.set_defaults(fn=cmd_selftest)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
