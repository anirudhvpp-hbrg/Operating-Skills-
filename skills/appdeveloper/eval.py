#!/usr/bin/env python3
"""Check an app project's stage tree and build. Shape, not function.

    python eval.py <project-dir> [--kind msi|apk]
    python eval.py --selftest

Nine checks, per SKILL.md. The tree it expects is conventional:

    BRIEF.md            the stage-1 brief with R-IDs and acceptance checks
    screens/            the screen spec (.md) and the clickable wireframe (.html)
    src/                application source
    installer/          a .wxs (Windows) or Android build.gradle
    EVIDENCE.md         measured footprint and labelled results
    assets/             the logo, carried not hotlinked
    dist/               the built .msi / .apk

Exit 0 pass, 1 fail, 2 usage. --selftest builds a clean project, proves it
passes, then damages it eight ways and proves each damage is caught.
"""
import argparse
import pathlib
import re
import sys
import tempfile
import zipfile

SRC_EXT = {".py", ".rs", ".kt", ".java", ".ts", ".tsx", ".js", ".jsx", ".cs", ".dart", ".go"}
SECRETS = (r"C:\\Users\\", "sk-", "ghp_", "AKIA", "-----BEGIN")
LABELS = ("SIM", "SRC", "ART", "REAL")


# Only a named disk figure is a budget. RAM, cache and artifact sizes in the same file are not.
_VALUE = r"(-?\d+(?:\.\d+)?)\s*(MB|GB)\b"
BUDGET_RES = (
    re.compile(r"(?i)(?<!RAM )\b(?:disk|installed[- ]size|install[- ]size|installed|footprint)\s+budget\b"
               r"[\s:=|*]*(?:(?:is|of|under|≤|<=)\s*)?" + _VALUE),
    re.compile(r"(?i)(?:≤|<=)\s*" + _VALUE + r"\s+installed\b"),
)
MSI_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
PACKAGE_MEMBER = {".apk": "AndroidManifest.xml", ".aab": "base/manifest/AndroidManifest.xml"}


def disk_budgets(text):
    """Every distinct declared disk budget, in MB (1 GB = 1000 MB)."""
    return sorted({float(m.group(1)) * (1000 if m.group(2).upper() == "GB" else 1)
                   for rx in BUDGET_RES for m in rx.finditer(text)})


def is_package(path):
    """Container check only: it rules out renamed or empty files, not a broken build."""
    try:
        if path.suffix.lower() == ".msi":
            with path.open("rb") as f:
                return f.read(len(MSI_MAGIC)) == MSI_MAGIC
        with zipfile.ZipFile(path) as z:
            return PACKAGE_MEMBER[path.suffix.lower()] in z.namelist()
    except (OSError, KeyError, zipfile.BadZipFile):
        return False


def zip_bytes(member, size=100):
    import io
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(member, b"0" * size)
    return buf.getvalue()


def find(root, *patterns):
    for pat in patterns:
        hits = [p for p in root.rglob(pat) if p.is_file()]
        if hits:
            return hits
    return []


def read(p, limit=400_000):
    try:
        return p.read_text(encoding="utf-8", errors="replace")[:limit]
    except OSError:
        return ""


def version_of(text):
    m = re.search(r"\b(\d+\.\d+\.\d+)\b", text)
    return m.group(1) if m else None


def check(root, kind):
    rows, fatal = [], []

    def add(cid, ok, detail, is_fatal=True):
        rows.append((cid, "PASS" if ok else "FAIL", detail))
        if not ok and is_fatal:
            fatal.append(cid)

    brief = (find(root, "BRIEF.md", "*brief*.md") or [None])[0]
    spec = find(root, "screens/*.md", "screens/*.MD") or find(root, "*spec*.md")
    wire = find(root, "screens/*.html", "*wireframe*.html")
    src_files = [p for p in root.rglob("*") if p.is_file() and p.suffix in SRC_EXT
                 and "node_modules" not in p.parts]
    wxs = find(root, "*.wxs")
    gradle = [p for p in find(root, "build.gradle", "build.gradle.kts") if p.parent.name == "app"
              or "android" in str(p.parent).lower()] or find(root, "build.gradle", "build.gradle.kts")
    evid = (find(root, "EVIDENCE.md", "*evidence*.md") or [None])[0]
    logo = find(root, "*logo*.png", "*logo*.svg", "BRAND.md")
    wanted = {".msi"} if kind == "msi" else {".apk", ".aab"}
    arte = [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in wanted]

    # A1
    have = {"brief": brief, "screens": spec, "wireframe": wire, "src": src_files[:1],
            "installer": (wxs or gradle), "evidence": evid}
    missing = [k for k, v in have.items() if not v]
    add("A1", not missing, f"missing: {missing}" if missing else "all six present")

    # A2 — R-IDs, each with an acceptance check
    brief_text = read(brief) if brief else ""
    ids = sorted(set(re.findall(r"R-\d+", brief_text)))
    weak = [ln for ln in brief_text.splitlines()
            if re.search(r"R-\d+", ln) and not re.search(r"(?i)\b(pass|check|accept|verify|measure)\b", ln)]
    add("A2", len(ids) >= 5 and not weak,
        f"{len(ids)} R-IDs" + (f", {len(weak)} without a check" if weak else ", all with a check"))

    # A3 — no code before the sign-off artefacts
    if src_files:
        ok = bool(spec) and bool(wire)
        add("A3", ok, f"source present ({len(src_files)} files); spec={bool(spec)} wireframe={bool(wire)}")
    else:
        add("A3", True, "no source yet — nothing to gate")

    # A4 — one version, one owner
    inst_text = read(wxs[0]) if wxs else (read(gradle[0]) if gradle else "")
    v_brief, v_inst = version_of(brief_text), version_of(inst_text)
    ok = bool(v_brief) and v_brief == v_inst
    add("A4", ok, f"brief {v_brief} vs installer {v_inst}")

    # A5 — upgrade possible
    if kind == "msi":
        ok = bool(re.search(r"MajorUpgrade", inst_text))
        add("A5", ok, "WiX MajorUpgrade present" if ok else "no MajorUpgrade element")
    else:
        ok = bool(re.search(r"versionCode\s*[\s=]?\s*\d+", inst_text))
        add("A5", ok, "versionCode present" if ok else "no versionCode")

    # A6 — one declared disk budget; every artifact is a real package and fits it
    declared = disk_budgets(read(evid) if evid else "")
    fake = [p.name for p in arte if not is_package(p)]
    used = max((p.stat().st_size for p in arte), default=0) / 1e6
    if len(declared) != 1 or declared[0] <= 0:
        why = "none" if not declared else f"ambiguous or not positive: {declared} MB"
        add("A6", False, f"EVIDENCE.md needs one 'Disk budget N MB' line; found {why}")
    elif not arte or fake:
        add("A6", False, "no artifact" if not arte else f"not a {kind} package: {fake}")
    else:
        add("A6", used <= declared[0], f"largest artifact {used:.1f} MB against declared {declared[0]:g} MB")

    # A7 — no user paths or secrets in source
    hits = []
    for p in src_files:
        t = read(p, 200_000)
        for s in SECRETS:
            if s in t:
                hits.append(f"{p.name}:{s[:8]}")
    add("A7", not hits, f"{len(hits)} leak(s): {hits[:3]}" if hits else "clean")

    # A8 — self-check exists, results are labelled
    src_blob = " ".join(read(p, 60_000) for p in src_files[:40])
    has_doctor = bool(re.search(r"(?i)(--doctor|--smoke|def doctor|doctor\(|self_check|selfTest)", src_blob))
    labs = {l: (read(evid) if evid else "").count(l) for l in LABELS}
    add("A8", has_doctor and any(labs.values()),
        f"self-check {has_doctor}, labels {labs}")

    # A9 — the logo is carried and referenced
    if not logo:
        add("A9", False, "no logo asset in the tree")
    else:
        name = logo[0].name
        referenced = any(name in read(p, 200_000) for p in (src_files + wire + ([brief] if brief else []))[:60])
        hotlink = any(re.search(r"https?://[^\s\"']*logo", read(p, 200_000), re.I)
                      for p in (src_files + wire)[:60])
        add("A9", referenced and not hotlink,
            f"logo {name} referenced={referenced}, hotlinked={hotlink}")

    return rows, fatal


def report(rows, fatal):
    for cid, status, detail in rows:
        print(f"{cid:<3} {status}  {detail}")
    bad = [r[0] for r in rows if r[1] == "FAIL"]
    print("\nVERDICT: " + ("PASS" if not bad else f"FAIL — {', '.join(bad)}"))
    return 0 if not bad else 1


def make_project(root, kind="msi"):
    (root / "screens").mkdir(parents=True)
    (root / "src").mkdir()
    (root / "installer").mkdir()
    (root / "assets").mkdir()
    (root / "dist").mkdir()
    (root / "BRIEF.md").write_text(
        "# Brief\n\nVersion 1.0.0\n\n"
        "| R-ID | requirement | acceptance check |\n|---|---|---|\n"
        "| R-01 | import a folder | accept: 50 files import, hash matches |\n"
        "| R-02 | search the index | verify: query returns ranked hits |\n"
        "| R-03 | export results | check: CSV row count equals the index count |\n"
        "| R-04 | run offline | pass: no network call in a session |\n"
        "| R-05 | update in place | verify: old build replaced, data kept |\n",
        encoding="utf-8")
    (root / "screens" / "spec.md").write_text("# Screens\n\nMain, Search, Export.\n", encoding="utf-8")
    (root / "screens" / "wireframe.html").write_text(
        '<html><img src="../assets/mitra-logo.png"></html>', encoding="utf-8")
    (root / "src" / "app.py").write_text(
        "def doctor():\n    print('versions, paths, model state')\n", encoding="utf-8")
    if kind == "msi":
        (root / "installer" / "app.wxs").write_text(
            '<Wix><Package Version="1.0.0"/><MajorUpgrade/></Wix>', encoding="utf-8")
        (root / "dist" / "app-1.0.0.msi").write_bytes(MSI_MAGIC + b"0" * 2_000_000)
    else:
        (root / "installer" / "build.gradle").write_text(
            'android { defaultConfig { versionName "1.0.0"\n versionCode 1 } }', encoding="utf-8")
        (root / "dist" / "app-1.0.0.apk").write_bytes(zip_bytes("AndroidManifest.xml", 2_000_000))
    (root / "EVIDENCE.md").write_text(
        "# Evidence\n\nDisk budget 60 MB, RAM budget 200 MB.\nMeasured: SIM 0, SRC 12, ART 1, REAL 0.\n",
        encoding="utf-8")
    (root / "assets" / "mitra-logo.png").write_bytes(b"\x89PNG\r\n\x1a\n")


def selftest():
    tmp = pathlib.Path(tempfile.mkdtemp())
    good = tmp / "good"
    make_project(good)
    rows, fatal = check(good, "msi")
    bad = [r for r in rows if r[1] == "FAIL"]
    print(f"clean project  {'PASS' if not bad else 'FAIL ' + str([r[0] for r in bad])}")
    assert not bad, bad

    def damaged(name, mutate, expect):
        d = tmp / name.replace(" ", "_")
        if d.exists():
            return None
        make_project(d)
        mutate(d)
        rows, _ = check(d, "msi")
        failed = {r[0] for r in rows if r[1] == "FAIL"}
        print(f"  damage: {name:24} caught={sorted(failed) if failed else 'NOTHING'}")
        assert expect in failed, f"{name}: expected {expect}, got {failed}"

    damaged("no acceptance checks",
            lambda d: (d / "BRIEF.md").write_text("# Brief\n\nVersion 1.0.0\n\nR-01 widget\nR-02 gadget\n", encoding="utf-8"),
            "A2")
    damaged("code before wireframe",
            lambda d: (d / "screens" / "wireframe.html").unlink(),
            "A3")
    damaged("version mismatch",
            lambda d: (d / "installer" / "app.wxs").write_text('<Wix><Package Version="1.2.0"/><MajorUpgrade/></Wix>', encoding="utf-8"),
            "A4")
    damaged("no major upgrade",
            lambda d: (d / "installer" / "app.wxs").write_text('<Wix><Package Version="1.0.0"/></Wix>', encoding="utf-8"),
            "A5")
    damaged("blown footprint",
            lambda d: (d / "dist" / "app-1.0.0.msi").write_bytes(MSI_MAGIC + b"0" * 90_000_000),
            "A6")
    damaged("secret in source",
            lambda d: (d / "src" / "app.py").write_text("KEY = 'sk-abc123'\n", encoding="utf-8"),
            "A7")
    damaged("no self-check",
            lambda d: (d / "src" / "app.py").write_text("print('hi')\n", encoding="utf-8"),
            "A8")
    damaged("hotlinked logo",
            lambda d: (d / "screens" / "wireframe.html").write_text(
                '<html><img src="https://example.com/logo.png"></html>', encoding="utf-8"),
            "A9")

    # negative: an apk project passes with the android installer shape
    apk = tmp / "apkgood"
    make_project(apk, kind="apk")
    rows, _ = check(apk, "apk")
    bad = [r for r in rows if r[1] == "FAIL"]
    print(f"clean apk      {'PASS' if not bad else 'FAIL ' + str([r[0] for r in bad])}")
    assert not bad, bad

    print("selftest PASS: 2 clean projects pass; 8 damages caught")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="eval.py")
    ap.add_argument("project", nargs="?")
    ap.add_argument("--kind", choices=["msi", "apk"], default="msi")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.project:
        ap.print_help()
        return 2
    root = pathlib.Path(a.project)
    if not root.is_dir():
        print(f"no directory at {root}")
        return 1
    rows, fatal = check(root, a.kind)
    return report(rows, fatal)


if __name__ == "__main__":
    sys.exit(main())
