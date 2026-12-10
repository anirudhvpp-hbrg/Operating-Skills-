#!/usr/bin/env python3
"""Find the portcon source session and dump it to JSON, without guessing the store path.

usage:
    python find_session.py --list [--contains TEXT] [--db PATH]
    python find_session.py --id SESSION_ID --out session.json [--db PATH]
    python find_session.py --selftest

Why this exists: the harness keeps a 0-byte `state.db` under HERMES_HOME, and the live
store is elsewhere. Reading the stub returns zero rows with no error, which reads as an
empty conversation rather than a wrong path. This script probes both, refuses a 0-byte
file, and finds the thread by a distinctive substring instead of trusting `started_at`
recency (background and delegated sessions start later than the thread being ported).

The dump keeps `active` and `compacted` so replayed user turns after a compaction can be
deduplicated by their opening text, and `api_len` so injected skill bodies are visible
as the long user turns they are.
"""
import argparse
import datetime
import json
import os
import pathlib
import sqlite3
import sys
import tempfile

CANDIDATES = [
    r"C:\Users\aniru\Documents\MitraData\MitraHermesAgent\state.db",
]


def resolve(db=None):
    cands = [db] if db else list(CANDIDATES)
    home = os.environ.get("HERMES_HOME")
    if home:
        cands.append(os.path.join(home, "state.db"))
    for c in cands:
        if not c:
            continue
        p = pathlib.Path(c)
        if not p.exists():
            continue
        size = p.stat().st_size
        if size < 1_000_000:
            print(f"SKIP {p} ({size} bytes) - too small to be the session store", file=sys.stderr)
            continue
        return p
    raise SystemExit("no session store found; pass --db or set HERMES_HOME")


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
        "select id, role, timestamp, content, tool_name, api_content, active, compacted "
        "from messages where session_id=? order by timestamp", (sid,)).fetchall()
    if not rows:
        raise SystemExit(f"session {sid} has no rows - wrong id, or you opened the stub store")
    recs, seen = [], set()
    for mid, role, ts, content, tool, api, active, compacted in rows:
        key = (role, (content or "")[:120])
        if dedupe and role == "user" and key in seen:
            continue
        seen.add(key)
        recs.append({
            "id": mid, "role": role,
            "ts": datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S") if ts else None,
            "content": content, "tool": tool,
            "api_len": len(api or ""), "active": active, "compacted": compacted,
        })
    pathlib.Path(out).write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
    users = sum(1 for r in recs if r["role"] == "user")
    texts = sum(1 for r in recs if r["role"] == "assistant" and (r["content"] or "").strip())
    print(f"{len(recs)} rows -> {out}  (user {users}, assistant-with-text {texts}, "
          f"first {recs[0]['ts']}, last {recs[-1]['ts']})")


def selftest():
    """Prove discovery-by-substring and the 0-byte refusal on a throwaway store."""
    d = pathlib.Path(tempfile.mkdtemp())
    stub, live = d / "state.db", d / "real.db"
    stub.write_bytes(b"")
    c = sqlite3.connect(live)
    c.execute("create table sessions(id text, started_at real)")
    c.execute("create table messages(id int, session_id text, role text, timestamp real, "
              "content text, tool_name text, api_content text, active int, compacted int)")
    c.executemany("insert into messages values (?,?,?,?,?,?,?,?,?)", [
        (1, "S1", "user", 100.0, "port this thread please", None, "x", 1, 0),
        (2, "S1", "assistant", 101.0, "done", None, None, 1, 0),
        (3, "S2", "user", 200.0, "unrelated later session", None, None, 1, 0),
    ])
    c.commit()
    c.close()
    got = resolve(str(live))
    assert got.name == "real.db", got
    try:
        resolve(str(stub))
        raise AssertionError("a 0-byte store must be refused")
    except SystemExit:
        pass
    con = connect(got)
    rows = con.execute("select session_id from messages where content like ? group by 1",
                       ("%port this%",)).fetchall()
    assert rows == [("S1",)], rows
    con.close()
    print("selftest: discovery, stub refusal and substring match all PASS")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--contains")
    ap.add_argument("--id")
    ap.add_argument("--out")
    ap.add_argument("--dedupe", action="store_true", help="drop replayed user turns by opening text")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    store = resolve(a.db)
    print(f"store {store} ({store.stat().st_size:,} bytes)")
    c = connect(store)
    if a.list or not a.id:
        return list_sessions(c, a.contains)
    dump(c, a.id, a.out or "session.json", a.dedupe)


if __name__ == "__main__":
    main()
