---
name: portcon
description: "Use when /portcon, 'export this conversation', 'port this thread' — writes one detailed Markdown record of a conversation with every source it touched embedded."
version: 11.0.0
metadata:
  tags: [conversation, export, ledger, portcon]
---

# /portcon

> Exports one conversation as a detailed Markdown record: what was asked, what was done, what was said, and the actual content of every source it touched — so a reader never has to reopen those sources.

Two files. `SKILL.md` is the instruction. `eval.py` is the check that the record is real.

## The job

Produce **one** Markdown file that a reader who was not present can follow end to end:

1. every user instruction, verbatim and in order;
2. what was done in response — the decisions, the rejects, the artefacts, with the numbers and paths that actually arose;
3. every accessible source the conversation touched, **embedded** (its content in the file), or listed as a gap with the reason;
4. what is missing, named rather than smoothed over.

It is not a summary. A summary drops the detail that makes the record usable, and it cannot be checked.

## What it must survive

These are the failure modes this skill exists to prevent. The eval tests them.

| failure | what it looks like | what stops it |
|---|---|---|
| Lossy record | the reader cannot tell what was asked | user turns verbatim, in order, all of them |
| Reference instead of content | "see the spec at `spec.yaml`" | every accessible source is embedded, not pointed at |
| Silent gap | a source that could not be read simply vanishes | a gap row per source: what, why, what would settle it |
| Invented fidelity | a confident account of a file nobody opened | label every claim `[read]`, `[inferred]`, `[unavailable]` |
| Prose paraphrase of numbers | "roughly 34 KB" for a known 10,764 | numbers carried as numbers, in the same sentence as their label |
| Unverified write | "saved to X" with no file at X | re-read the file, report its true path and byte size |

## Inputs

- nothing → the current conversation
- a phrase, session id, date or title → that conversation
- `sources: <paths|urls>` → embed these even if the thread only named them

If the runtime has a session store, read it. If it does not, work from the live context and say so in the header.

## Procedure

**1. Fix the boundary.** Record the start and end timestamps and the turn count before writing anything. A record that does not say what it covers cannot be checked.

**2. Recover the turns.** Take user and assistant text from the store, not from memory. Keep user turns byte-for-byte: typos are evidence of what he actually typed. Assistant turns are trimmed only where a tool dump would swamp the record, and the trim is disclosed.

**3. Build the source census before writing prose.** Walk the thread for every path, URL, file name and artefact it touched. Each row gets one disposition:

    embedded      its content is in the export
    read-only     opened, too large to embed — state size, and what was taken
    gap           not accessible — name it and say why
    named-only    mentioned but never opened, and marked as such

A source is never dropped. A source is never "covered" by pointing at it.

**4. Open the sources.** Read the real files. `[read]` means the content is in the export. If a file is missing, that is a gap row, not a deletion from the census.

**5. Write the record** in the structure below. Reasoning is yours; text inside quotes and code blocks is not.

**6. Run the eval.** `python eval.py <export.md> --turns <turns.json>` — see below. Fix the record, not the checker.

**7. Re-read the file you wrote** and report its true path and byte size. Never report a path you did not produce.

## Output structure

Fixed headings, in this order. Nothing before the H1.

    # YYMMDD — <what the conversation actually did>
    ## Header            — span, turns, model, runtime, what was read, what was not
    ## 1. What was asked  — every user turn, verbatim, numbered
    ## 2. What was done   — the work, decisions, rejects, artefacts, in order, with numbers
    ## 3. Sources         — the census table, then the embedded content per source
    ## 4. Gaps            — one row per source not embedded: what, why, what would settle it
    ## 5. Numbers         — the figures that matter, each with where it came from
    ## 6. Eval            — the eval output, pasted, and its verdict

`YYMMDD` is the conversation's **start** date, never today's. A multi-day thread uses the earliest date.

## Rules

- **Verbatim means verbatim.** Quoted user text is not cleaned, corrected or summarised. If he wrote "conversaion", the record says "conversaion".
- **Embed, don't reference.** A path, filename or URL is provenance, never a substitute for the content. If it cannot be embedded, it is a gap.
- **Every number carries its basis.** `170 rows` is fine; `about 170 rows` is not, unless the source itself said "about".
- **No adjective fidelity.** "comprehensive", "complete", "full" describe nothing and are banned from the header and the eval section.
- **Credentials are never embedded.** Password, token, key or login: name the message and say it was redacted. Do not write the value into the record to prove it is gone.
- **A miss is a miss.** When a source cannot be read, the record says so in the gaps table. Nothing is inferred into a fact.
- **The eval is not optional.** A record shipped without its eval output is unverified and must be called that.

## Eval

`eval.py` is the mechanical half of this skill: it checks what can be checked, and it is written to fail.

    python eval.py <export.md> --turns <turns.json>          # checks a record
    python eval.py --selftest                                 # proves the checker itself

`turns.json` is the conversation dump — a list of `{role, ts, content}`. If the runtime has no store, produce it from the live context, or omit it and the turn checks report `skipped` rather than passing.

What it checks:

| id | check | pass rule |
|---|---|---|
| C1 | the file exists and is non-empty | > 2 KB |
| C2 | the seven headings are present, in order | exact |
| C3 | every user turn appears verbatim | 100% |
| C4 | every assistant text turn is represented | at least 90%, misses listed |
| C5 | figures from the user turns survive | at least 95%, misses listed |
| C6 | every source the user named is embedded or in the gaps table | 100% |
| C7 | no placeholders left in the record's prose | zero `[pending]`, `TODO:`, `{{...}}` |
| C8 | every figure in the Numbers table traces to a source, or is tagged `[derived]` | 100% |

C1–C3 and C6–C8 are fatal: a record that fails one is not shipped, it is fixed. C4 and C5 print their misses and their rate; below the floor the record goes back to step 5.

Three details that decide whether this eval is honest or theatre:

- **C8 exists because C5 cannot see an invented number.** C5 only proves the thread's own figures survived; a figure rotated to a value that appears nowhere in the sources passes C5 and fails C8.
- **Fenced blocks are payload, not prose.** C7 reads the record with fenced blocks removed, and a fence opens on a run of three or more backticks that closes only on a run at least as long — otherwise an embedded file containing its own fences leaks into the checks. When you embed such a file, fence it with four backticks.
- **Only the user's turns define sources.** A path inside an assistant reply or a tool dump is output, not a request; demanding it be embedded makes every record fail on noise.

The eval proves **presence and coverage, never truth**. It cannot tell whether the reasoning is right, and the record must not imply that it does.

## Delivery

Six lines, no more:

1. path and byte size — re-read from disk;
2. span and turn count;
3. sources: embedded / read-only / gap counts;
4. the eval verdict with its two weakest rates;
5. what the record deliberately does not contain;
6. the one thing that would settle the largest gap.

## Known limits

- **One store schema.** `--turns` expects a JSON dump; producing that dump from a SQLite store is a two-line `select`, written per runtime, not shipped here:

      select role, timestamp, content from messages where session_id = ? order by timestamp

  Adapt the column names, not the logic. Dump `role`, `ts`, `content` into a list and pass the path.
- **Numbers, not meaning.** C5 catches a dropped figure; it cannot catch a figure in the wrong sentence.
- **Size.** A thread that opened twenty PDFs produces a large record by design. There is no tier system: the honest alternative to a huge file is a named gap, not a silent cut.
