# Operating-Skills

Personal operating skills for Anirudh. One folder per skill under `skills/`. Each skill is self-contained: everything it needs lives inside its own directory, so it can be dropped into any harness (Hermes, Claude Code, Codex) on any machine.

## skills/portcon

Ports a conversation into a durable Capability Ledger under the v10 (slim) specification: conversation entity, every material source, five altitudes, two strata, measured fidelity, reference closure.

Invoke `/portcon` with nothing (reconstructs the current thread), or with a path, session, date or title, `tier: full | standard | lite`, or `resume: <path>`.

    skills/portcon/SKILL.md                                        invocation and runtime wiring; the spec is the authority
    skills/portcon/references/capability_ledger_spec_v10_slim.yaml canonical spec: rules R1-R21, build protocol, gates M1-M7, tiers
    skills/portcon/references/capability-ledger.json               same v10.0.0 rule set in long form; consult for full rule wording
    skills/portcon/references/state-db-and-review-lessons.md       trap register for state.db extraction, recall scoring, reviewer rounds
    skills/portcon/scripts/find_session.py                         locates the live session store by phrase, refuses the 0-byte decoy
    skills/portcon/scripts/score_recall.py                         claim-tuple recall scorer, with rotated-value decoy
    skills/portcon/scripts/debug_recall_misses.py                  reports the window each missed tuple was tested against
    skills/portcon/agents/openai.yaml                              agent card

Install by copying `skills/portcon` into the harness skills directory — Hermes: `Documents/MitraData/MitraHermesAgent/skills/mitra/`, Claude Code: `~/.claude/skills/`.

Output is a ledger `.md` written under `<home>\Dropbox\0. MITRA ALL\1. Mitra Persistent Memory\Sessions History`, mirrored byte-identical to `<home>\Downloads\Mitra Artifacts`. The filename date is the conversation's start date, never the export date.

Two rules that matter:

- **No absolute path to a spec copy is load-bearing.** The bundled YAML is canonical whenever no apex copy is reachable, which is the normal case. An owner-supplied apex copy wins only if it is present.
- **A divergent sibling exists** at `~/.claude/skills/portcon/` — a different lineage carrying Markdown specs and a verbatim/base64 "Source Content Preservation Override". Same trigger name, different rules. This repo's version is the one to edit; do not merge the two blindly.
