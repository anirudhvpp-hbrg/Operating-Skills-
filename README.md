# Operating-Skills

Personal operating skills. One folder per skill under `skills/`. Each skill is runtime-agnostic: no product, no user account, no machine path, standard library only.

## skills/portcon — four files

    SKILL.md     invocation and runtime wiring; the spec is the authority
    spec.yaml    v10 slim spec: rules R1-R21, build protocol, gates M1-M7, tiers
    portcon.py   find / score / debug / selftest
    (this README)

Ports a conversation into a durable Capability Ledger: conversation entity, every material source, five altitudes, two strata, measured fidelity, reference closure.

Invoke `/portcon` with nothing (current thread), or with a path, session, date or title, `tier: full | standard | lite`, or `resume: <path>`.

## Tools

    python portcon.py selftest                                   prove all three on throwaway fixtures
    python portcon.py find --contains "<a phrase from the thread>"   locate the session in a SQLite store
    python portcon.py find --id SESSION --out turns.json --dedupe    dump its turns
    python portcon.py score LEDGER.md TUPLES.json                claim-tuple recall, with decoy
    python portcon.py debug LEDGER.md TUPLES.json                the window behind every miss

## Configuration

The invocation wins; then these, each with a working default:

    PORTCON_LEDGER_ROOT    where ledgers are written     (default ./portcon-ledgers)
    PORTCON_MIRROR_ROOT    optional byte-identical mirror (default none)
    PORTCON_HANDOFF_ROOT   where resume handoffs go      (default ./handoffs)
    PORTCON_SESSION_DB     the SQLite session store      (default: state.db / sessions.db searched upward)

The ledger re-reads the file it wrote before reporting a path or size, and never confirms a path it did not produce.

## Install

Copy `skills/portcon` into whatever skill directory the runtime reads — a project `.agents/skills/`, `~/.claude/skills/`, or a harness-specific folder. Python 3.9+, no dependencies.

## Two rules before editing

- **The spec is authoritative, not SKILL.md.** Rules, gates, tiers and review prompts live in `spec.yaml`; SKILL.md only wires it.
- **A divergent sibling copy may exist elsewhere**, carrying Markdown specs and a verbatim/base64 preservation override. Same trigger name, different rules — never merge the two blindly.
