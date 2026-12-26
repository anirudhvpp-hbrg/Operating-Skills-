# Operating-Skills

Personal operating skills. One folder per skill under `skills/`. Each skill is self-contained, names no product or
machine path, and ships its own eval.

Check the whole repository:

```bash
python3 -m unittest discover -s tests
python3 skills/skill-builder/scripts/validate_skill.py skills/*/
```

The second command checks structure only: front matter, referenced files and whether Python files compile.

## skills/portcon — two files

Export one conversation: turns verbatim, every source embedded, gaps named.

    python eval.py <export.md> --turns <turns.json>     # eight checks
    python eval.py --selftest

## skills/writer — two files

Three jobs, one voice: a message he sends, a document he signs, a knowledge artefact he keeps, plus the wiki layout
that files it. Merges eichan, knowledge-wiki and anirudh-writing-engine.

    python eval.py <file.md> --kind message|document|note|wiki [--min-kb 20] [--wiki DIR]
    python eval.py --selftest

## skills/appdeveloper — two files

Seven stages, two sign-offs before any code, then a build proven on an installed artifact. Windows MSI and
Android APK/AAB.

    python eval.py <project-dir> [--kind msi|apk]        # nine checks over the stage tree
    python eval.py --selftest

## skills/skill-builder — two files

Build, audit, repair, compose, evaluate and migrate reusable AI capabilities. `SKILL.md` is the operational core;
`references/construction-spec.md` is the full construction contract, read by section on demand. No scripts yet:
the Tier 0 utilities in the spec are not built.

## skills/session-engineering — SKILL.md plus validator

Context-adaptive design of keynotes, briefings, workshops, masterclasses and decision sessions: run of show,
artifact plan, facilitator preparation.

    python scripts/validate_runofshow.py <runofshow.json>   # gaps, overlaps, contingency, outcome coverage
    python -m unittest discover -s tests                    # 13 tests

Design cases in `evals/development-cases.json` are not yet run.

Each eval is written to fail: `--selftest` builds conforming artefacts, proves they pass, then damages them and
proves each damage is caught. Standard library only, Python 3.9+. Install by copying a skill folder into the skills
directory the runtime reads.
