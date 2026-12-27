---
name: appdeveloper
description: "Use when building, packaging or reviewing a Windows MSI or Android APK/AAB app — including 'show me the design first' and mid-design changes."
version: 2.0.0
metadata:
  tags: [windows, msi, android, apk, tauri, build, packaging]
---

# appdeveloper

> Seven stages, two sign-offs before any code, then a build that is proven on an installed artifact — not on a clean compile.

`SKILL.md` is the instruction. `eval.py` checks a stage tree and a build.

## When to use

Any request to design, build, package or review a Windows (MSI/MSIX) or Android (APK/AAB) app, and any mid-design change: a rename, a new screen, a feature added after the brief.

## The seven stages

| stage | artefact | stop |
|---|---|---|
| 1. Brief | problem, R-IDs with acceptance checks, footprint budget, OUT list | **sign-off** |
| 2. Stack | one choice per layer with its trade-off and its measured size | — |
| 3. Architecture | component diagram, data path, failure modes | — |
| 4. Screens | screen spec: every screen, every state, every control | **sign-off** |
| 5. Wireframe | clickable HTML, rendered PNGs, palette, logo placement | **sign-off** |
| 6. Build | v0.0.1 = update path + `doctor`, then vertical slices | — |
| 7. Ship | installer, install verification on a clean run, evidence | — |

**No app code before stages 4 and 5 are signed off.** If a stage is skipped because the request was vague, say which one you skipped and why, in one line, in the delivery.

## Footprint contract

Default, and a default is not a law: **≤ 500 MB installed (target 300, models included), ≤ 1.5 GB peak RAM (target 1.0)**. The build fails when either is exceeded. He can lift the cap in the stage-1 brief — when he does, replace the cap with an optimisation pass at final build carrying before/after size and RAM.

Size models from **measured file sizes**, never from parameters × bits. A model file that has not been downloaded does not have a size.

## On-device models

- Under 1 B parameters, chosen by an eval on the target hardware, shipped as a separate data package, recorded in a ledger, with a **no-model fallback** that still does the job badly rather than not at all.
- One model for both platforms → ONNX Runtime. Android-primary PyTorch → ExecuTorch. Chat LLM → llama.cpp GGUF. Vision/3D → thin MSI + separate runtime pack + model pack, because CUDA extensions are per architecture and TensorRT engines are per GPU.
- Check every dependency licence before a shared or client release; several vision packages are non-commercial.

## Packaging

- **Windows:** WiX MSI. Tauri `--bundles msi`, electron-builder, or a WiX project for MAUI/Flutter.
- **Android:** APK for testing, AAB for Play. `--split-per-abi` when size matters. Ship the MSI and the AAB before adding slices.
- **Update path first.** v0.0.1 is the updater plus a `doctor`/`--smoke` self-check that prints versions, paths and model state. A build without it is a demo.
- Version is single-sourced: one manifest owns it, the installer reads it, and no second literal lives anywhere.

## Installing and verifying (the three rules that cannot be skipped)

1. **An `msiexec` exit code proves nothing.** `0` is returned by a real install *and* by a maintenance-mode run that copied no files. Confirm files, hashes and a window; on a maintenance-mode log, uninstall and reinstall clean.
2. **`/l*v` needs a native Windows path.** An MSYS `/c/...` path fails with 1622 before installing anything.
3. **Verify against the package's own hashes and the app's own self-check**, then read the ARP key and any file association the install made. A per-user MSI can be fully installed, working, and still absent from Settings > Apps.

## Evidence and claims

- Label every result **SIM / SRC / ART / REAL**. `SIM` = modelled, `SRC` = read from a source, `ART` = an artefact exists, `REAL` = a real input went through the real thing on the target.
- Write "imports" or "kernel runs" until a real input has gone through a real model. "Runs SF3D" needs weights fetched and one inference done.
- A spike is never the app. Asked "is it built?", sentence one names the level reached — designed, spiked, built, installed in a sandbox, or installed for real — then what exists and what remains.
- Re-edit earlier notes after a build session: stale environment claims ("no MSVC", "hardest install") mislead the next session.

## Design delivery (when he asks to see it first)

One pass, in the chat, numbered: what it does · the key design decision · stack and its trade-off · component diagram · screens and controls table · palette table with logo placement · size/RAM budget · OUT list · build order. Attach the clickable wireframe and its rendered PNGs.

Brand: the MITRA lockup — logo top-left, app name beside it — in the title bar, sidebar, Android top bar and icon. Copy the logo into the app's assets; never hotlink. Palette: navy #0B2A55 primary, saffron #F26B1D the single primary action, amber #F9A825 warnings, blue #1E8FD8 progress, red #E8432A errors only, green #1F9D6B passed checks.

## Before stage 1, and around the stages

- **Search for an app that already does this** before designing a new one. Extending is a real stage-2 option, not a fallback.
- **Re-check any package before naming it in a spec.** Registry names drift, OS support changes: verify on the target, not from memory of a playbook.
- **Utility features** (hash, QR, CSV/JSON transforms, image convert, PDF merge/split, media trim) are usually a native API or a few lines. Three traps: pdf-lib cannot encrypt, ffmpeg.wasm is 62 MB, in-browser bcrypt is false comfort.
- **Mid-design change** (rename, added editor, export): add the R-IDs, add the screen and its states to the wireframe, update the diagram, rename the folder and the artefact copy, re-render, re-check the PNGs, re-ask sign-off with open decisions numbered and defaults in brackets.
- **Structured model output** (diagram to Mermaid, forms, tables): constrain the model to a JSON schema and let code emit the syntax, then validate with the real parser and check every generated label against the source, so invented nodes get flagged rather than shipped.

## Code style

Stage 6 follows the ponytail ladder: skip it, stdlib, native platform, installed dependency, one line, then the minimum. No unrequested abstraction, fewest files, shortest diff, `ponytail:` comments naming a shortcut's ceiling and its upgrade path, and one runnable check per non-trivial path. Never simplify away validation at a trust boundary, data-loss handling, security, accessibility, or anything an R-ID requires. Event buses, CQRS and feature flags enter only when an R-ID demands them.

## Eval

    python eval.py <project-dir> [--kind msi|apk]
    python eval.py --selftest

| id | check | pass rule |
|---|---|---|
| A1 | the stage tree exists: brief, screens, source, installer, evidence | all present |
| A2 | the brief carries R-IDs, each with an acceptance check | at least 5, all with a check |
| A3 | no code before the sign-off artefacts | if source exists, spec and wireframe exist |
| A4 | one version, one owner | the same version in brief, manifest and installer |
| A5 | upgrade is possible | WiX `MajorUpgrade` / Android `versionCode` |
| A6 | one `Disk budget N MB` (or GB) line, and every artefact is a real package that fits it | one declared disk figure; MSI/APK/AAB container; artefact ≤ it |
| A7 | no user paths or secrets in source | zero `C:\\Users\\`, `sk-`, `ghp_` |
| A8 | evidence exists and the self-check does | a `doctor`/`--smoke` entry point, at least one labelled result |
| A9 | the brand asset is carried, not hotlinked | a logo file in the tree, referenced from source or wireframe |

The eval proves **shape, not function**. It cannot tell whether the app works; only an install on a clean run can, and that is stage 7's job.

## Known limits

- The eval reads a conventional tree. A project laid out differently reports A1 on every run until the tree is named.
- Footprint is checked against the **declared** budget. A build that never declared one cannot be measured by it.
- One platform at a time. A shared codebase is two runs, `--kind msi` and `--kind apk`.
