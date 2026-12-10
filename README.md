# Operating-Skills

Personal operating skills. One folder per skill under `skills/`. Each skill is self-contained, names no product or
machine path, and ships its own eval.

## skills/portcon — two files

    SKILL.md   export one conversation: turns verbatim, every source embedded, gaps named
    eval.py    eight mechanical checks, written to fail

    python eval.py <export.md> --turns <turns.json>     # grade a record
    python eval.py --selftest                            # prove the checker

## skills/writer — two files

Three jobs, one voice: a message he sends, a document he signs, a knowledge artefact he keeps — plus the wiki layout
that files it.

    SKILL.md   the seven laws, the hard bans, the depth contract, the wiki layout, the procedure
    eval.py    twelve checks across four artefact classes

    python eval.py <file.md> --kind message|document|note|wiki [--min-kb 20] [--wiki DIR]
    python eval.py --selftest

Merges what used to be three skills — `eichan` (depth and note architecture), `knowledge-wiki` (index, log, page
shape) and `anirudh-writing-engine` (voice, register, bans) — into one contract, with the checks those skills described
in prose now runnable.

Standard library only, Python 3.9+. Install by copying a skill folder into the skills directory the runtime reads.
