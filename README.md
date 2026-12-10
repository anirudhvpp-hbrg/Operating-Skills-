# Operating-Skills

Personal operating skills. One folder per skill under `skills/`. Each skill is self-contained, names no product or
machine path, and ships its own eval.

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

Each eval is written to fail: `--selftest` builds conforming artefacts, proves they pass, then damages them and
proves each damage is caught. Standard library only, Python 3.9+. Install by copying a skill folder into the skills
directory the runtime reads.
