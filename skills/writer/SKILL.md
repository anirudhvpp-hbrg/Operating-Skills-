---
name: writer
description: "Use when writing anything Anirudh sends, signs or files — client mail, approach note, memo, proposal section, knowledge note, monograph, wiki page."
version: 1.0.0
metadata:
  tags: [writing, voice, notes, wiki, depth, anirudh]
---

# Writer

> Three jobs, one voice. A message he sends, a document he signs, a knowledge artefact he keeps. The difference is the shape, never the standard.

`SKILL.md` is the instruction. `eval.py` grades what can be graded.

## Choose the class first

| class | what it is | shape |
|---|---|---|
| **message** | mail, reply, follow-up, cover note | verdict line · four to six plain sentences · one ask their message opened · sign-off |
| **document** | approach note, memo, escalation, proposal section, exec summary | verdict · 2–4 numbered points · evidence with numbers · decision requested · owner, action, timing |
| **note** | knowledge artefact: diagnostic note, monograph, dossier | verdict · numbered sections · mechanism, cases, numbers, failure modes · prose, not just tables |
| **wiki** | a page inside a knowledge base | the note shape, plus `> Source:` line, `## Key Points`, `## Related`, and an entry in `index.md` + a row in `log.md` |

Declare the class in your first line of work; the eval takes `--kind`.

## The seven laws

1. **Verdict first.** Sentence one carries the number, the yes/no, the decision or the finding. Never "I am writing to", never a restatement of the ask, never "this note examines".
2. **Numbered spine for documents, never for short mail.** Two to four declared points a reader can count after one pass. A four-to-six-sentence mail with a numbered list in it reads as machine output.
3. **Altitude proportionate to defensibility.** Explain what the reader will challenge; do not explain what a partner already knows.
4. **Numbers carry their basis.** Every figure has a unit and a derivation in the same sentence; money carries both currencies where Indian operations are involved. Never "roughly", "about", "in the noise".
5. **Headers are claims.** "Human-in-the-Loop Validation Is Mandatory", not "Introduction" or "Overview". A header that could sit on any document is a label, and a label is a place where thinking stopped.
6. **Forward termination.** The last sentence names who does what next, and by when. Never "hope this clarifies", never "look forward to collaborating".
7. **No invented specifics.** No date, price, headcount, approval or stakeholder the source does not carry. Unknown specifics become `[bracketed placeholders]`, never guesses.

## Hard bans

    §  at all, ever — write "section 06" or "the use-case inventory"
    !  exclamation marks          emoji  none
    Dear …   Best regards   Kind regards   Kindly   "I hope this finds you well"
    "as discussed earlier"   "please find attached"   "reaching out"
    delve · leverage · synergy · robust · seamless · holistic · unlock · empower · journey · landscape
    "in the noise"   guarantees of outcomes (guarantee the work product, not the result)
    backstage language ("I prepared", "I positioned", "polished the file") — state what the thing is

US English throughout: program, optimization, artifact, specialization, enrollment, center, defense, percent, labeled, behavior, analyze, prioritize. Dates "October 29, 2026", times "2:00 PM".

## Register notes that decide the verdict

- **"Very short" is a limit on content, not adjectives.** Cut the arithmetic, the reasoning and the inventory out of the mail and into the document; keep the verdict, the one thing that changed in the client's terms, and the single ask their message opened.
- **A mail carrying a file orients the reader.** Name the marking convention early, put the substance in the body so a reader who never opens the file knows what changed, and say which file is for reading and which for circulating. "Please find attached" plus a recap of their own document is not a cover note.
- **One ask per mail, and it must be one their own message raised.** Asking them to re-confirm something they already decided reads as not having read the brief.
- **Internal positioning or referral notes carry the person, not a scorecard.** No client names, no metrics, no leaked evaluation logic; name the practice standard, not the evaluator.

## Depth contract — a note, not a filled-in template

A note can pass every structural check and still be a template: headings present, tables announced, nothing inside them worth reading twice. Both must hold.

For a substantive note, before writing, size it from the material: a folder of eight documents earns 40–50 KB, a single small workbook 25–35 KB, a one-page brief about 8 KB. Then meet these floors:

| dimension | minimum | what it rules out |
|---|---|---|
| defined terms | 10 rows, each with a concrete example | a note that assumes its own vocabulary |
| mechanism | every step named, with the failure it produces when skipped | a list of steps with no consequence |
| claims | 6 rows, each labelled, each with a test | assertions nobody can check |
| unknowns | 6 rows, each with a probe | a note that pretends completeness |
| conditionals | 4 IF-THEN-BECAUSE, one of them for when the rule does not apply | advice with no boundary |
| worked example | 200+ words or 6+ rows, carried end to end | abstraction with no instance |
| failure modes | failure / how it presents / what it costs / counter-move | a framework nobody can apply under pressure |
| prose | a 60+ word explanatory paragraph in at least a fifth of the level-two sections | the wall-of-tables mirror of the anti-pointer trap |

**The anti-pointer rule is the one that decides whether a note is worth keeping.** A path, filename, table of contents or register is provenance, never content. If the reader must open another file to understand the note, the note failed, however complete its index looks. Inline the evidence.

**A number that is not the source's sits in a section labelled as constructed.** Derived totals get `[derived]`; guesses are not numbers.

## Wiki layout

    knowledge/index.md     flat list, one line per page: [Title](path) — one-line summary, grouped by category
    knowledge/log.md       append-only, newest at bottom: ## [YYYY-MM-DD] ingest | Page Title
    knowledge/<cat>/<slug>.md

Page shape: `# Title`, `> Source: <where this came from>`, the substance, `## Key Points`, `## Related` with links **only to pages that already exist**. Lowercase kebab-case filenames, one topic per page, link rather than duplicate. Writing a page without its index line and log row is an unfinished page.

## Procedure

1. **Classify** the artefact and pick the register above; if it is ambiguous, ask which.
2. **Extract the spine.** One declarative verdict sentence, then the two to four points. If the verdict will not fit in one sentence, the thinking is not finished — return to the content, not the prose.
3. **Gather the facts that must appear:** numbers with their derivation, names, dates, the one ask. Anything unverified becomes a bracketed placeholder or is cut.
4. **Write to the shape.** Message: no spine. Document: spine. Note: the depth table.
5. **Strip.** Throat-clearing, restatement of the request, internal debate, hedges stacked more than one deep, any sentence whose only job is to sound thorough.
6. **Run `eval.py`** — see below. Fix the draft, not the checker.
7. **Deliver the text itself** in the reply, ready to paste. A file path without the text fails a message; a document is saved and formatted for its reader (read one existing file in the destination folder and match it), not flattened for the terminal.

## Eval

    python eval.py <file.md> --kind message|document|note|wiki
    python eval.py <file.md> --kind note --min-kb 25
    python eval.py --selftest

| id | check | applies to | pass rule |
|---|---|---|---|
| V1 | verdict first: no banned opener, first sentence ≤ 45 words | all | exact |
| V2 | banned words and phrases | all | zero |
| V3 | no `§`, exclamation mark, or emoji | all — prose only | zero |
| V4 | US spelling sweep (British forms) | all — prose only | zero |
| V5 | forward termination: last sentence names an owner and a timing | message, document | exact |
| V6 | no unfinished placeholders (`TBD:`, `[insert`, `TODO:`) | all | zero |
| V7 | no hedged figure without a basis in its own sentence | all | zero |
| V8 | headers are claims, not labels (Introduction/Overview/Background/… banned) | document, note, wiki | zero |
| V9 | numbered spine present | document | 2–4 declared points |
| D1 | note depth floors (terms, claims, unknowns, conditionals, failure modes, prose) | note, wiki | all present |
| D2 | no bare pointers ("see attached", "refer to the document") | note, wiki | zero |
| D3 | size floor at the declared scope | note | `--min-kb`, default 20 |
| W1 | `index.md` entry and `log.md` row exist | wiki | exact |

**The voice checks read prose, not payload.** Fenced blocks, inline code, `"quoted text"` and *italic quotation* are excluded from V2–V4 and V7: a shell log, a client's wording or a filename is not your voice, and a check that fires on them is noise.

**A hedge is wrong only when nothing in its sentence supports it.** "about 129 characters per paragraph" is an average; "around 1,432 words" asserts a figure nobody derived. V7 passes a hedge whose sentence carries `per`, `average`, `≈`, `=`, a range, a multiplication, or a second figure — and fails a bare one.

The eval proves **surface and floor, never judgement**. It cannot tell whether the argument is right, and the delivery line must not imply it can. A draft failing two checks is a rewrite, not a patch.

## Delivery line

One line, under the draft: `Checked: <n> words, <bans hit>, <placeholders left>.` Nothing else after the sign-off unless he asks why.

## Known limits

- Voice is graded by its bans and its shape. A draft that says nothing, elegantly, passes.
- The depth floors are counts. A note can hit every floor with material that does not belong there; the anti-pointer rule is the only check that touches meaning.
- One register is not covered: third-party briefings he asked to be written plainly, in a colleague register, with no named people. Write those plainly and say so.
