import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from validate_runofshow import validate  # noqa: E402

GOOD = {
    "total_minutes": 60,
    "outcomes": ["O1", "O2"],
    "segments": [
        {"id": "S1", "type": "explain", "start": 0, "end": 20, "outcomes": ["O1"]},
        {"id": "S2", "type": "practice", "start": 20, "end": 50, "outcomes": ["O2"]},
        {"id": "S3", "type": "contingency", "start": 50, "end": 54, "outcomes": []},
        {"id": "S4", "type": "close", "start": 54, "end": 60, "outcomes": ["O1"]},
    ],
}


def mutated(fn):
    d = copy.deepcopy(GOOD)
    fn(d)
    return validate(d)


class RunOfShow(unittest.TestCase):
    def test_known_good(self):
        self.assertEqual(validate(GOOD), [])

    def test_overlap(self):
        e = mutated(lambda d: d["segments"][1].update(start=18))
        self.assertTrue(any("overlap" in x for x in e))

    def test_gap_middle(self):
        e = mutated(lambda d: d["segments"][1].update(start=25))
        self.assertTrue(any("gap" in x for x in e))

    def test_gap_end(self):
        e = mutated(lambda d: d["segments"][3].update(end=58))
        self.assertTrue(any("unscheduled at end" in x for x in e))

    def test_exceeds_total(self):
        e = mutated(lambda d: d["segments"][3].update(end=65))
        self.assertTrue(any("outside" in x for x in e))

    def test_insufficient_contingency(self):
        e = mutated(lambda d: d["segments"][2].update(type="explain"))
        self.assertTrue(any("contingency" in x for x in e))

    def test_uncovered_outcome(self):
        e = mutated(lambda d: d["outcomes"].append("O3"))
        self.assertTrue(any("'O3'" in x for x in e))

    def test_duplicate_id(self):
        e = mutated(lambda d: d["segments"][1].update(id="S1"))
        self.assertTrue(any("duplicate" in x for x in e))

    def test_zero_length_segment(self):
        e = mutated(lambda d: d["segments"][0].update(end=0))
        self.assertTrue(any("greater than start" in x for x in e))

    def test_bad_total(self):
        self.assertTrue(validate({"total_minutes": 0, "segments": [{}]}))
        self.assertTrue(validate({"total_minutes": True, "segments": [{}]}))

    def test_non_object_root(self):
        self.assertTrue(validate([]))

    def test_non_numeric_times(self):
        e = mutated(lambda d: d["segments"][0].update(start="0"))
        self.assertTrue(any("numbers" in x for x in e))

    def test_empty_segments(self):
        self.assertTrue(validate({"total_minutes": 30, "segments": []}))


if __name__ == "__main__":
    unittest.main()
