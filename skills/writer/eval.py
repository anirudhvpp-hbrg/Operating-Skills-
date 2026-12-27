#!/usr/bin/env python3
"""Grade a Writer artefact. Surface and floor only — never judgement.

    python eval.py FILE.md --kind message|document|note|wiki [--min-kb N] [--wiki DIR]
    python eval.py --selftest

Checks, per SKILL.md. A check that cannot fail is worthless, so --selftest builds a
clean artefact of each kind, proves it passes, then damages the drafts and proves the
damage is caught.
"""
import argparse
import datetime
import pathlib
import re
import sys

BANNED_OPENERS = (
    "i am writing", "i'm writing", "this note", "this document", "the purpose of this",
    "hope this", "hoping this", "following up", "further to", "as per our", "please find",
    "we are pleased", "i wanted to", "just wanted", "thank you for your",
)
BANNED = (
    r"\bdelve\b", r"\bleverage\b", r"\bsynerg", r"\brobust\b", r"\bseamless\b", r"\bholistic\b",
    r"\bunlock\b", r"\bempower", r"\bjourney\b", r"\blandscape\b", r"\bin the noise\b",
    r"\bi hope this finds you well\b", r"\bas discussed earlier\b", r"\bplease find attached\b",
    r"\breaching out\b", r"\bbest regards\b", r"\bkind regards\b", r"\bkindly\b", r"\bdear\s",
    r"\bguarantee[ds]?\b", r"\bpositioned\b", r"\bpolished\b",
)
BRITISH = {
    r"\bprogramme\b": "program", r"\boptimis": "optimiz", r"\borganis": "organiz",
    r"\bartifact\b": None, r"\bspecialis": "specializ", r"\benrolment\b": "enrollment",
    r"\bcentre\b": "center", r"\bdefence\b": "defense", r"\bbehaviour": "behavior",
    r"\banalyse": "analyze", r"\bprioritis": "prioritiz", r"\blabelled\b": "labeled",
    r"\bmodelling\b": "modeling", r"\bcolour": "color", r"\bfavour": "favor",
    r"\bcancelled\b": "canceled", r"\brecognis": "recogniz", r"\bminimis": "minimiz",
}
LABEL_HEADERS = {"introduction", "overview", "background", "summary", "conclusion",
                 "context", "details", "notes", "discussion", "about", "purpose"}
HEDGED_NUMBER = re.compile(r"(?i)\b(about|roughly|around|approximately|circa|some)\s+\$?\d")
POINTERS = (r"(?i)see (the )?attach", r"(?i)refer to the (document|file|deck|attached)",
            r"(?i)as per the (file|document|attached)", r"(?i)details are in the (file|document)")
PLACEHOLDER = ("TODO:", "TBD:", "[insert", "[TBC]", "XXX")
OWNER = re.compile(r"(?i)\b(i|we|you|he|she|they|[A-Z][a-z]+)\b")
TIMING = re.compile(r"(?i)\b(by|before|today|tomorrow|tonight|this week|next week|"
                    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|eod|"
                    r"on your confirmation|within \d+)\b")
SPINE = re.compile(r"(?m)^\s{0,3}\d+\.\s+\S")
H2 = re.compile(r"(?m)^##\s+(.+)$")


def strip_fences(text):
    """Fenced blocks carry other people's text — a shell log, a Jenkins console. A ban
    that fires on embedded source is noise, not a finding."""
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


def strip_quotes(text):
    """Words inside quotation marks are someone else's, not the author's voice: a client
    phrase may be quoted without failing the bans."""
    text = re.sub(r'"[^"\n]{1,400}"|\u201c[^\u201d\n]{1,400}\u201d', "", text)
    return re.sub(r"\*[^*\n]{1,200}\*", "", text)   # italic quotations keep their punctuation


def first_sentence(text):
    body = re.sub(r"(?m)^#.*$", "", text).strip()
    body = re.sub(r"(?m)^>.*$", "", body).strip()
    m = re.search(r"[.!?](?=\s|$)", body)
    return (body[: m.end()] if m else body).strip()


SIGNOFF = {"regards", "regards,", "best", "thanks", "thank you", "anirudh", "ani"}


def last_line(text):
    """The last real sentence, not the signature: a sign-off is not a forward step."""
    for line in reversed(text.strip().splitlines()):
        t = line.strip()
        if not t or t.startswith(("#", "|", "---")) or t.lower() in SIGNOFF or len(t.split()) < 6:
            continue
        return t
    return ""


def section(text, *names):
    """Return the body of the first heading whose title matches one of names."""
    parts = re.split(r"(?m)^(##{1,3})\s+(.+)$", text)
    for i in range(1, len(parts) - 1, 3):
        title = parts[i + 1].strip().lower()
        if any(n in title for n in names):
            return parts[i + 2]
    return ""


def table_rows(block):
    rows = [l for l in block.splitlines() if l.strip().startswith("|")]
    return max(0, len([r for r in rows if not re.match(r"^\s*\|[\s\-:|]+\|?\s*$", r)]) - 1)


def bullets(block):
    return len([l for l in block.splitlines() if re.match(r"^\s*(?:[-*]|\d+\.)\s+\S", l)])


def long_paragraphs(text):
    n = 0
    for block in re.split(r"\n\s*\n", text):
        b = block.strip()
        if b and not b.startswith(("#", "|", "-", "*", ">", "```", "1.")) and len(b.split()) >= 60:
            n += 1
    return n


def check(text, kind, min_kb=20, wiki=None):
    rows, fatal = [], []

    def add(cid, ok, detail, applies=True, is_fatal=True):
        if not applies:
            return
        rows.append((cid, "PASS" if ok else "FAIL", detail))
        if not ok and is_fatal:
            fatal.append(cid)

    # V1 verdict first
    fs = first_sentence(text)
    low = fs.lower()
    bad_open = [o for o in BANNED_OPENERS if low.startswith(o) or low.startswith("**" + o)]
    words = len(fs.split())
    add("V1", not bad_open and words <= 45,
        f"first sentence {words} words" + (f", banned opener {bad_open}" if bad_open else ""))

    # V2 banned vocabulary
    mine = strip_quotes(re.sub(r"`[^`\n]+`", "", strip_fences(text)))   # inline code is payload
    hits = [p.strip("\\b") for p in BANNED if re.search(p, mine, re.I)]
    add("V2", not hits, f"banned tokens: {hits}" if hits else "none")

    # V3 punctuation
    punct = []
    if "§" in mine:
        punct.append("section sign")
    if "!" in mine:
        punct.append("exclamation")
    if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", mine):
        punct.append("emoji")
    add("V3", not punct, f"found: {punct}" if punct else "clean")

    # V4 US spelling
    brit = [k.strip("\\b") for k in BRITISH if BRITISH[k] and re.search(k, mine, re.I)]
    add("V4", not brit, f"British forms: {brit}" if brit else "US spelling")

    # V5 forward termination
    if kind in ("message", "document"):
        tail = last_line(text)
        ok = bool(OWNER.search(tail)) and bool(TIMING.search(tail))
        add("V5", ok, f"closing line: {tail[:90]!r}")

    # V6 placeholders
    ph = [p for p in PLACEHOLDER if p in text]
    add("V6", not ph, f"unfinished: {ph}" if ph else "none")

    # V7 hedged numbers — a hedge is wrong only when the sentence gives no basis for it.
    # "about 129 characters per paragraph" is an average and is correct writing; "around
    # 1,432 words" with nothing beside it asserts a figure nobody derived.
    BASED = re.compile(r"(?i)(\bper\b|\baverage\b|\u2248|=|\bderived\b|\b\d+\s*(?:-|\u2013|to)\s*\d+|"
                       r"\b\d[\d,.]*\s*(?:×|x)\s*\d)")
    bad = []
    for sent in re.split(r"(?<=[.!?])\s+", mine):
        for m in HEDGED_NUMBER.finditer(sent):
            figures = re.findall(r"\d[\d,.]*", sent)
            if not BASED.search(sent) and len(figures) < 2:
                bad.append(sent.strip()[:80])
                break
    add("V7", not bad, f"{len(bad)} unbased hedge(s): {bad[:2]}" if bad else "none")

    # V8 headers are claims
    if kind in ("document", "note", "wiki"):
        labels = [h.strip() for h in H2.findall(text) if h.strip().lower().strip(":") in LABEL_HEADERS]
        add("V8", not labels, f"label headers: {labels}" if labels else "claims")

    # V9 numbered spine
    if kind == "document":
        n = len(SPINE.findall(text))
        add("V9", 2 <= n <= 4, f"{n} declared points")

    # D1 depth floors
    if kind in ("note", "wiki"):
        terms = table_rows(section(text, "defined term", "definition", "concept ledger",
                                   "glossary", "vocabular", "terms")) \
            or bullets(section(text, "defined term", "definition", "concept ledger",
                               "glossary", "vocabular", "terms"))
        claims = table_rows(section(text, "claim")) or bullets(section(text, "claim"))
        unknow = table_rows(section(text, "unknown", "open question")) or bullets(section(text, "unknown", "open question"))
        cond = len(re.findall(r"(?i)\bif\b[^\n.]{3,80}\bthen\b", text))
        fails = table_rows(section(text, "failure mode", "failure"))
        prose = long_paragraphs(text)
        h2 = max(1, len(H2.findall(text)))
        need_prose = max(1, h2 // 5)
        ok = terms >= 10 and claims >= 6 and unknow >= 6 and cond >= 4 and fails >= 1 and prose >= need_prose
        add("D1", ok, f"terms {terms}/10, claims {claims}/6, unknowns {unknow}/6, "
                      f"conditionals {cond}/4, failure rows {fails}/1, prose {prose}/{need_prose}")

        # D2 bare pointers
        ptr = [p for p in POINTERS if re.search(p, text)]
        add("D2", not ptr, f"bare pointers: {ptr}" if ptr else "none")

        # D3 size floor
        kb = len(text.encode("utf-8")) / 1024
        add("D3", kb >= min_kb, f"{kb:.1f} KB against {min_kb} KB floor")

    # W1 wiki integration
    if kind == "wiki" and wiki:
        root = pathlib.Path(wiki)
        idx, log = root / "index.md", root / "log.md"
        name = pathlib.Path(wiki).name  # unused; page name comes from the caller
        page = None
        for p in root.rglob("*.md"):
            if p.name not in ("index.md", "log.md") and text.strip()[:200] == p.read_text(encoding="utf-8", errors="replace").strip()[:200]:
                page = p
                break
        in_idx = bool(idx.exists() and page and page.name in idx.read_text(encoding="utf-8"))
        today = datetime.date.today().isoformat()
        in_log = bool(log.exists() and today in log.read_text(encoding="utf-8"))
        add("W1", in_idx and in_log, f"index entry {in_idx}, log row for {today} {in_log}")

    return rows, fatal


def report(rows, fatal):
    for cid, status, detail in rows:
        print(f"{cid:<4} {status}  {detail}")
    soft = [r[0] for r in rows if r[1] == "FAIL"]
    print("\nVERDICT: " + ("PASS" if not soft else f"FAIL — {', '.join(soft)}"))
    return 0 if not soft else 1


GOOD_MESSAGE = """Shared the revised Level 2 track outline for your review.

The only change is the assessment weighting: labs now carry 60 percent and the written check 40, which matches what your L&D team asked for on the 28 October call. The session count, the tool list and the mentor bench are unchanged.

[reviewer name] can walk your team through it on [date]. Tell me which of the two dates works by Thursday and I will send the calendar invite.

Regards,
Anirudh
"""

GOOD_DOCUMENT = """# The Pilot Cohort Should Run at 30 Learners, Not 50

Thirty learners is the right size for the first cohort: 50 breaks the lab bench, and the bench is what the program is selling.

1. Bench capacity caps a live session at 32 seats, measured across the last four runs. A 50-learner cohort splits every lab into two rooms and halves the hands-on time per person.
2. The assessment load scales with submissions, not hours: 50 learners means 50 capstone reviews inside nine working days, which no mentor bench of three can clear at the current 40-minute review standard.
3. Cost per learner falls by 11 percent at 50, but the failure cost of a cohort that cannot lab together is far larger than the 11 percent it saves.

We will send the revised cohort plan and the room booking by Friday.

Regards,
Anirudh
"""

GOOD_NOTE = """# Lab Capacity Is the Binding Constraint on Cohort Size, Not Price

The program cannot run 50 learners in one cohort because the bench supports 32 live seats; every other limit is downstream of that.

## Defined terms

| term | meaning | example |
|---|---|---|
| bench | concurrent live lab seats | 32 seats across two rooms |
| cohort | one intake of learners | the October intake of 30 |
| seat-hour | one learner in one lab hour | 30 learners x 4 hours = 120 seat-hours |
| capstone | the graded end artefact | a deployed agent with a readout |
| review standard | time allowed per capstone | 40 minutes |
| bench hour | one room-hour of lab time | 8 bench hours per day |
| load | concurrent learners per bench hour | 30 learners over 4 hours |
| split | one cohort across two rooms | 25 and 25 |
| throughput | capstones cleared per day | 12 per day at three mentors |
| buffer | spare seats kept for support | 2 seats |

## Mechanism

Each step below fails in a named way when skipped: booking the room first locks the seat count before the bench is measured, and the cohort is then sized by real estate rather than by the lab; counting learners before counting mentors makes the review queue invisible until week two; and setting price before seat count prices a product that cannot be delivered. The failure is not a delay, it is a cohort that cannot lab together, which is the one thing the program sells.

If a client insists on 50 seats, then the cohort must split into two intakes, because the bench cannot be expanded inside a nine-day window. If the program has no graded capstone, then the review load disappears and 50 becomes feasible. If the bench can add a third room, then 50 seats fit without splitting, because the seat count and not the room is the cap. If mentors review in pairs, then throughput halves, because two reviewers read the same capstone and neither may close it alone.

## Claims

| claim | label | test |
|---|---|---|
| bench supports 32 seats | measured | count seats in both rooms |
| review takes 40 minutes | measured | time five capstones |
| 50 learners need 50 reviews | constructed | 1 review per learner |
| three mentors clear 12 per day | measured | 12 x 40 minutes = 8 hours |
| price falls 11 percent at 50 | constructed | compare the two quotes |
| split halves hands-on time | inferred | compare seat-hours per learner |

## Unknowns

| unknown | probe |
|---|---|
| whether the second room is free in November | ask facilities for the calendar |
| whether mentors will work overtime | ask the bench lead |
| whether the client will accept two intakes | put both options in the note |
| real review time per capstone | time the next ten |
| whether seats can be added | ask for a quote on a third room |
| effect on completion rate | compare the last two cohorts |

## Failure modes

| failure | how it presents | what it costs | counter-move |
|---|---|---|---|
| room booked first | seats fixed by real estate | a cohort that cannot lab | measure the bench first |
| mentors counted late | review queue appears in week two | capstones returned late | count mentors before learners |
| price set early | margin lost on a split | two intakes at one price | price per seat after sizing |
| no buffer | support seats gone | one absence blocks a lab | keep two seats free |

## Worked example

Take the October intake of 30 learners with 4 lab hours a day and three mentors. The bench offers 8 bench hours, so 30 learners consume 120 seat-hours, which fits inside 8 bench hours only if two sessions run in parallel across both rooms. The grading load is 30 capstones at 40 minutes, or 20 hours of review, which three mentors clear in 7 hours of their own day; add a 20 percent rework allowance and it lands at 8.5 hours, still inside one working day. At 50 learners the same arithmetic gives 200 seat-hours, which needs a third room that does not exist, and 33 hours of review, which spills into a second day and delays the next lab. That is the whole argument for 30: nothing else in the design changes at 50, and the two things that do change are the two the program is actually selling.

We will confirm the November room booking with facilities before Friday.
"""


def selftest():
    good = [
        ("message", GOOD_MESSAGE, {}),
        ("document", GOOD_DOCUMENT, {}),
        ("note", GOOD_NOTE, {"min_kb": 3}),
    ]
    for kind, text, kw in good:
        rows, fatal = check(text, kind, **kw)
        bad = [r for r in rows if r[1] == "FAIL"]
        print(f"clean {kind:9} {'PASS' if not bad else 'FAIL ' + str([r[0] for r in bad])}")
        assert not bad, (kind, bad)

    damages = [
        ("banned word", "message", GOOD_MESSAGE.replace("unchanged.", "unchanged and seamless."), "V2"),
        ("banned opener", "message", "I am writing to share the revised outline.\n\nTell me if it works.\n\nRegards,\nAnirudh\n", "V1"),
        ("no forward step", "message", GOOD_MESSAGE.replace(" by Thursday", ""), "V5"),
        ("british spelling", "document", GOOD_DOCUMENT.replace("program is selling", "programme is selling"), "V4"),
        ("hedged number", "document", GOOD_DOCUMENT.replace("caps a live session at 32 seats", "caps a live session at about 32 seats"), "V7"),
        ("hedged average ok", "note", GOOD_NOTE.replace("or 20 hours of review", "or about 20 hours of review, an average of 40 minutes per capstone"), None),
        ("label header", "note", GOOD_NOTE.replace("## Mechanism", "## Overview"), "V8"),
        ("bare pointer", "note", GOOD_NOTE.replace("Each step below fails", "See the attached for detail. Each step below fails"), "D2"),
        ("thin note", "note", "# A note\n\n## Defined terms\n\n| a | b |\n|---|---|\n| x | y |\n\nNothing else.\n", "D1"),
        ("no spine", "document", GOOD_DOCUMENT.replace("1. Bench", "Bench").replace("2. The assessment", "The assessment").replace("3. Cost", "Cost"), "V9"),
    ]
    caught = 0
    for name, kind, text, expect in damages:
        rows, fatal = check(text, kind, min_kb=3 if kind == "note" else 20)
        failed = {r[0] for r in rows if r[1] == "FAIL"}
        hit = bool(failed) if expect is None else expect in failed
        caught += hit
        print(f"  damage: {name:17} caught={sorted(failed) if failed else 'NOTHING'}")
        if expect is not None:
            assert hit, f"{name} was not caught by {expect}"

    # the negative case: an embedded quote may mention a banned word without failing
    quoted = GOOD_DOCUMENT.replace("We will send", 'The client wrote "please find attached" in their mail.\n\nWe will send')
    rows, _ = check(quoted, "document")
    print("  negative: quoted ban    ", "V2 failed (wrong)" if any(r[0] == "V2" and r[1] == "FAIL" for r in rows) else "correctly ignored")

    print(f"selftest PASS: 3 clean artefacts pass; {caught} damages caught")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="eval.py")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--kind", choices=["message", "document", "note", "wiki"], default="document")
    ap.add_argument("--min-kb", type=float, default=20)
    ap.add_argument("--wiki")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.file:
        ap.print_help()
        return 2
    p = pathlib.Path(a.file)
    try:
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print(f"input error: cannot read {p}: {e}", file=sys.stderr)
        return 2
    if not text.strip():
        print(f"input error: {p} is empty", file=sys.stderr)
        return 2
    rows, fatal = check(text, a.kind, a.min_kb, a.wiki)
    return report(rows, fatal)


if __name__ == "__main__":
    sys.exit(main())
