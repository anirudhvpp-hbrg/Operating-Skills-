"""Regressions for the skill evaluators. Run: python3 -m unittest discover -s tests"""
import contextlib
import copy
import importlib.util
import io
import json
import pathlib
import tempfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent / "skills"


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ros = load("session-engineering/scripts/validate_runofshow.py", "ros")
portcon = load("portcon/eval.py", "portcon_eval")
appdev = load("appdeveloper/eval.py", "appdev_eval")
writer = load("writer/eval.py", "writer_eval")
skillcheck = load("skill-builder/scripts/validate_skill.py", "validate_skill")


def quiet(fn, *a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = fn(*a)
    return code, buf.getvalue()


GOOD = json.loads((ROOT / "session-engineering/tests/fixtures/good-60min.json").read_text())


class RunOfShow(unittest.TestCase):
    def errors(self, mutate):
        d = copy.deepcopy(GOOD)
        mutate(d)
        return ros.validate(d)

    def test_rejected_without_a_traceback(self):
        nan, inf = float("nan"), float("inf")
        cases = {
            "outcomes null": lambda d: d.update(outcomes=None),
            "dict outcome": lambda d: d.update(outcomes=[{"id": "O1"}]),
            "dict segment outcome": lambda d: d["segments"][0].update(outcomes=[{}]),
            "numeric segment outcomes": lambda d: d["segments"][0].update(outcomes=5),
            "reversed schedule": lambda d: d["segments"].reverse(),
            "missing type": lambda d: d["segments"][0].pop("type"),
            "blank type": lambda d: d["segments"][0].update(type="  "),
            "nan total": lambda d: d.update(total_minutes=nan),
            "inf total": lambda d: d.update(total_minutes=inf),
            "nan start": lambda d: d["segments"][1].update(start=nan),
            "nan end": lambda d: d["segments"][1].update(end=nan),
            "huge integer": lambda d: d.update(total_minutes=10**400),
            "nan percent": lambda d: d.update(min_contingency_pct=nan),
            "blank id": lambda d: d["segments"][0].update(id=" "),
            "duplicate outcome": lambda d: d.update(outcomes=["O1", "O1", "O2"]),
            "blank outcome": lambda d: d.update(outcomes=["O1", "O2", ""]),
            "unknown reference": lambda d: d["segments"][0].update(outcomes=["O1", "O9"]),
        }
        for name, mutate in cases.items():
            with self.subTest(name):
                self.assertNotEqual(self.errors(mutate), [])

    def test_float_rounding_is_not_a_gap_or_overlap(self):
        doc = {"total_minutes": 0.3, "min_contingency_pct": 0, "segments": [
            {"id": "a", "type": "x", "start": 0, "end": 0.1 + 0.2},
        ]}
        self.assertEqual(ros.validate(doc), [])


class Portcon(unittest.TestCase):
    def run_cli(self, turns_bytes, with_turns=True, export=portcon.GOOD.encode()):
        with tempfile.TemporaryDirectory() as t:
            e, j = pathlib.Path(t, "e.md"), pathlib.Path(t, "t.json")
            e.write_bytes(export)
            if turns_bytes is not None:
                j.write_bytes(turns_bytes)
            return quiet(portcon.main, [str(e)] + (["--turns", str(j)] if with_turns else []))

    def test_bad_turns_are_usage_errors(self):
        bad = [b"{}", b'{"turns": null}', b'"text"', b"[1]", b'[{"role": "boss", "content": "x"}]',
               b'[{"role": "user", "content": 7}]', b"[]", b"", b"{nope", b"\xff\xfe", None]
        for payload in bad:
            with self.subTest(payload):
                code, out = self.run_cli(payload)
                self.assertEqual(code, 2, out)

    def test_both_accepted_shapes_pass(self):
        for payload in (portcon.TURNS, {"turns": portcon.TURNS}):
            code, out = self.run_cli(json.dumps(payload).encode())
            self.assertEqual(code, 0, out)

    def test_turn_checks_are_skipped_not_passed_without_turns(self):
        _code, out = self.run_cli(None, with_turns=False)
        for cid in ("C3", "C4", "C5", "C6"):
            self.assertRegex(out, rf"{cid}\s+SKIP")

    def test_unreadable_export_is_a_usage_error(self):
        self.assertEqual(self.run_cli(b"[]", with_turns=False, export=b"\xff\xfe\xfa")[0], 2)


class AppBudget(unittest.TestCase):
    def a6(self, evidence, artifacts=None, kind="msi"):
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            appdev.make_project(root, kind)
            (root / "EVIDENCE.md").write_text(evidence + "\nSRC 1\n", encoding="utf-8")
            if artifacts is not None:
                for old in (root / "dist").iterdir():
                    old.unlink()
                for name, data in artifacts.items():
                    (root / "dist" / name).write_bytes(data)
            rows, _ = appdev.check(root, kind)
            return next(status for cid, status, _ in rows if cid == "A6")

    def msi(self, size):
        return appdev.MSI_MAGIC + b"0" * (size - len(appdev.MSI_MAGIC))

    def test_only_the_disk_budget_counts(self):
        text = "Disk budget 60 MB, RAM budget 200 MB. Cache usage 10 MB. APK size 12 MB."
        self.assertEqual(self.a6(text, {"a.msi": self.msi(12_000_000)}), "PASS")

    def test_accepted_forms(self):
        for text in ("Disk budget: 0.5 GB", "| Disk budget | 60 MB |", "Budget: ≤ 500 MB installed (target 300)",
                     "Footprint budget: 60.5 MB"):
            with self.subTest(text):
                self.assertEqual(self.a6(text, {"a.msi": self.msi(1000)}), "PASS")

    def test_rejected_budgets(self):
        for text in ("RAM budget 200 MB", "Disk budget -60 MB", "Disk budget 0 MB",
                     "Disk budget 60 MB\nDisk budget 90 MB", "it weighs 12 MB"):
            with self.subTest(text):
                self.assertEqual(self.a6(text), "FAIL")

    def test_boundary(self):
        self.assertEqual(self.a6("Disk budget 1 MB", {"a.msi": self.msi(1_000_000)}), "PASS")
        self.assertEqual(self.a6("Disk budget 1 MB", {"a.msi": self.msi(1_000_001)}), "FAIL")

    def test_every_artifact_must_be_a_real_package(self):
        budget = "Disk budget 60 MB"
        self.assertEqual(self.a6(budget, {"a.msi": b"0" * 100}), "FAIL")
        self.assertEqual(self.a6(budget, {"a.msi": self.msi(100), "b.msi": b""}), "FAIL")
        plain_zip = io.BytesIO()
        with zipfile.ZipFile(plain_zip, "w") as z:
            z.writestr("readme.txt", "x")
        self.assertEqual(self.a6(budget, {"a.apk": plain_zip.getvalue()}, "apk"), "FAIL")
        self.assertEqual(self.a6(budget, {"a.apk": appdev.zip_bytes("AndroidManifest.xml")}, "apk"), "PASS")
        self.assertEqual(self.a6(budget, {"a.aab": appdev.zip_bytes("base/manifest/AndroidManifest.xml")}, "apk"), "PASS")


class Writer(unittest.TestCase):
    def test_bad_input_is_reported_not_raised(self):
        with tempfile.TemporaryDirectory() as t:
            latin = pathlib.Path(t, "a.md")
            latin.write_bytes(b"caf\xe9 \xff")
            empty = pathlib.Path(t, "b.md")
            empty.write_text("  \n")
            for target in (latin, empty, pathlib.Path(t)):
                with self.subTest(target.name):
                    self.assertEqual(quiet(writer.main, [str(target)])[0], 2)


class SkillStructure(unittest.TestCase):
    def test_every_shipped_skill_passes(self):
        for folder in sorted(p for p in ROOT.iterdir() if p.is_dir()):
            with self.subTest(folder.name):
                self.assertEqual(skillcheck.validate(folder)[0], [])

    def test_broken_skills_fail(self):
        with tempfile.TemporaryDirectory() as t:
            skill = pathlib.Path(t, "demo")
            skill.mkdir()
            self.assertTrue(skillcheck.validate(skill)[0])
            doc = skill / "SKILL.md"
            for text in ("no front matter", "---\nname: other\ndescription: Use when x.\n---\n",
                         "---\nname: demo\n---\n",
                         "---\nname: demo\ndescription: Use when x.\n---\nRun `scripts/gone.py`.\n"):
                with self.subTest(text):
                    doc.write_text(text)
                    self.assertTrue(skillcheck.validate(skill)[0])
            doc.write_text("---\nname: demo\ndescription: Use when x.\n---\nBody.\n")
            self.assertEqual(skillcheck.validate(skill)[0], [])


if __name__ == "__main__":
    unittest.main()
