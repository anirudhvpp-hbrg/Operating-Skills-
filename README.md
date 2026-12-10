# Operating-Skills

Personal operating skills. One folder per skill under `skills/`.

## skills/portcon — two files

    SKILL.md   the instruction: recover the turns, embed every source, name every gap
    eval.py    the check: eight mechanical tests that are written to fail

Exports one conversation into a single detailed Markdown record — every user turn verbatim, the
work in order, the actual content of every source it touched, and a gaps table for what could not
be read.

    python eval.py <export.md> --turns <turns.json>     # score a record
    python eval.py --selftest                            # prove the checker itself

`turns.json` is `[{"role","ts","content"}]`, dumped from whatever session store the runtime has.
Standard library only, Python 3.9+. Install by copying `skills/portcon` into the skills directory
the runtime reads.

Deliberately not here: a spec file, a scorer, tiers, reviewer sub-agents, gates. They measured the
record instead of producing it.
