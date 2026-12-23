"""Planning a smaller fetch must not wipe out the plan of a bigger one."""
import contextlib
import io
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from curator import pins as pinsio
from curator.__main__ import cmd_plan


def board(*ids):
    return [pinsio.Pin(id=str(i), dominant_color="#000000" if i % 2 else "#ffffff") for i in ids]


class Plan(unittest.TestCase):
    def run_plan(self, src, ids):
        pinsio.save(board(*ids), src)
        args = Namespace(file=str(src), by="colour", retag=False, topics=None, columns=3)
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_plan(args)

    def saved(self, folder):
        return sorted(sorted(int(p.id) for p in pinsio.load(f)) for f in folder.glob("*.plan.json"))

    def test_old_plan_with_other_pins_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "insp.json"
            self.run_plan(src, range(1, 13))
            self.run_plan(src, range(20, 26))
            self.run_plan(src, range(30, 34))
            self.assertEqual(self.saved(Path(d)), [list(range(1, 13)), list(range(20, 26)), list(range(30, 34))])
            self.assertEqual(sorted(int(p.id) for p in pinsio.load(Path(d) / "insp.plan.json")), list(range(30, 34)))
            self.assertEqual(len(list(Path(d).glob("*.plan.csv"))), 3)
            self.assertEqual(len(list(Path(d).glob("*.plan.png"))), 3)

    def test_same_or_more_pins_just_updates(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "insp.json"
            self.run_plan(src, range(1, 7))
            self.run_plan(src, range(1, 9))
            self.assertEqual(self.saved(Path(d)), [list(range(1, 9))])


if __name__ == "__main__":
    unittest.main()
