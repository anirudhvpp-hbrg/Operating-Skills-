# Operating-Skills

Personal operating skills. One folder per skill under `skills/`. Each skill is self-contained and runtime-agnostic: it names no product, no user account and no machine path, so it can be dropped into any agent runtime — or run by a person — without editing.

## skills/portcon

Ports a conversation into a durable Capability Ledger under the v10 specification: conversation entity, every material source, five altitudes, two strata, measured fidelity, reference closure.

Invoke `/portcon` with nothing (reconstructs the current thread), or with a path, session, date or title, `tier: full | standard | lite`, or `resume: <path>`.

    SKILL.md                                             invocation and runtime wiring; the spec is the authority
    references/capability_ledger_spec_v10_slim.yaml       canonical spec: rules R1-R21, build protocol, gates M1-M7, tiers
    references/capability-ledger.json                     same v10 rule set in long form; consult for full rule wording
    scripts/score_recall.py                               claim-tuple recall scorer, with rotated-value decoy
    scripts/debug_recall_misses.py                        reports the window each missed tuple was tested against
    adapters/find_session.py                              SQLite session-store discovery, 0-byte stub refusal, thread dump
    adapters/sqlite-session-store-and-review-lessons.md    per-port trap register; extend after each port
    agents/openai.yaml                                    agent card

## Configuration

Nothing is hardcoded. The invocation wins first; otherwise these optional environment variables, each with a working default:

    PORTCON_LEDGER_ROOT    where ledgers are written        (default ./portcon-ledgers)
    PORTCON_MIRROR_ROOT    optional byte-identical mirror   (default none)
    PORTCON_HANDOFF_ROOT   where resume handoffs go         (default ./handoffs)
    PORTCON_SESSION_DB     the SQLite session store         (default: state.db / sessions.db searched upward)

The ledger re-reads the file it wrote before reporting a path or size, and never confirms a path it did not produce.

## Install

Copy `skills/portcon` into whatever skill directory the runtime reads — a project `.agents/skills/`, `~/.claude/skills/`, or a harness-specific skills folder. The scripts need only the Python standard library.

## Two rules worth knowing before editing

- **The spec is authoritative, not SKILL.md.** Rules, gates, tiers and review prompts live in `capability_ledger_spec_v10_slim.yaml`; SKILL.md only wires it. A user-named apex copy of the spec wins if it is reachable; otherwise the bundled YAML is canonical, and that is not a degraded state.
- **A divergent sibling copy may exist** in another runtime's skill directory, carrying Markdown specs and a verbatim/base64 "Source Content Preservation Override". Same trigger name, different rules. Never merge the two blindly: that override and the embed-don't-reference law disagree about whether `extracted_essence` is ever acceptable for an accessible prose source.
