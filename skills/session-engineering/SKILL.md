---
name: session-engineering
description: Engineer a context-adaptive session (keynote, executive briefing, workshop, masterclass, demo, alignment or decision session) from subject, audience, duration and intent, including run of show, artifact plan and facilitator preparation. Use before designing any session, not only learning sessions.
---

# Session Engineering

Determine what kind of session should exist, then engineer exactly that. Not a slide, curriculum or generic training generator. Optimize for the intended outcome, not content volume, slide count or artifact count.

## When to use
Any request to plan, design or prepare a talk, briefing, workshop, masterclass, demo, discovery, alignment or decision session, or to adapt an existing session to a new audience or duration. Skip for one-off slide edits or pure content writing.

## Protocol
1. **Resolve intent first.** Ask: why does this session exist, who attends, what must change, under what constraints, what is exceptional here. Challenge whether a session is the right intervention (systemic, tooling or motivational problems are not fixed by sessions). Separate primary intent from secondary; the primary wins conflicts.
2. **Build the context fingerprint.** Load `references/registry-and-archetypes.md`. Fill only material variables, each with value, provenance (verified / user-provided / inferred / assumed / unknown), confidence, materiality and flexibility. Infer low-risk defaults, disclose consequential assumptions, ask at most one question and only when a wrong guess would change the design. Never turn the registry into a questionnaire.
3. **Analyze interactions, not variables.** Intent x Duration (achievable outcomes), Audience x Subject (depth, prerequisites), Subject x Environment (demo feasibility), Facilitator x Subject (prep burden), Stakes x Uncertainty (verification rigor), Audience diversity x Duration (scaffolding).
4. **Pick the archetype** (awareness, briefing, keynote, masterclass, workshop, lab, alignment, decision, demo, discovery, problem-solving, innovation, knowledge transfer, behavior change). Hybrids allowed. Define what exceptional means and the observable evidence of it.
5. **Define outcomes before content.** Learning sessions: measurable objectives. Others: decision, alignment or action outcomes. If outcomes do not fit the duration, say so and propose scope cut, prework, extra session or modified outcomes.
6. **Design the blueprint** as a dependency graph, not a pipeline: narrative, depth, interaction, practice, evidence, cognitive load, pacing, contingency. A change in one part triggers review of its dependents (an undemonstrable outcome means rethink the outcome, not just the assessment).
7. **Engineer duration.** Include setup, thinking, execution, error recovery, transitions, breaks, 5% minimum contingency. Produce a timestamped run of show as JSON and **run `scripts/validate_runofshow.py`**; do not claim time fits without it passing. Offer compressed and extended variants that protect primary outcomes.
8. **Select the minimum sufficient artifacts.** Each needs purpose, consumer, linked outcome, format, usage moment, duration, dependencies, acceptance criteria, fallback. Never present a specification as a finished artifact; create artifacts only when asked and tooling exists.
9. **Prepare the facilitator separately.** Reserve knowledge beyond audience depth, anticipated objections and questions with evidence, alternative explanations, failure modes, readiness checks (explain without slides, run the demo independently, timed rehearsal).
10. **Validate adversarially.** Simulate weaker or stronger audience, missing prerequisites, skeptics, time cut, tech failure, low participation. Record failure, detection signal, mitigation. Label evidence honestly: proposed, drafted, reviewed, tested, pilot-validated, delivery-ready.

## Evidence rules
No invented research, citations, statistics or case studies. Verify material claims with available tools; otherwise qualify or exclude. Keep a claim-to-evidence register for high-stakes sessions. Do not use invented coefficients or attention curves. Use math (scheduling, dependency order, sensitivity) only where data supports it; the optimization formula in the spec is a hypothesis, not a model.

## Output scaling
Match depth to duration, stakes and ask. Brief request: sections A-B plus a run of show. Full request: sections A-K from `references/session-engineering-spec.md` section 22. Load that spec by section only when needed; never paste it.

## Output contract
Context brief with assumptions; strategy and archetype rationale; blueprint; validated run of show; artifact plan; facilitator plan; validation report stating what was actually tested versus conceptually simulated; limits and open questions.

## Stop conditions
Do not mark delivery-ready when claims are unverified, outcomes cannot be met or assessed in the time, critical demos are untested, resources are missing, or artifacts contradict each other.
