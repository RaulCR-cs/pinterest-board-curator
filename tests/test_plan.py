"""Planning a smaller fetch must not wipe out the plan of a bigger one."""
import contextlib
import csv
import io
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock

from curator import pins as pinsio
from curator.__main__ import cmd_plan, main


def board(*ids):
    return [pinsio.Pin(id=str(i), dominant_color="#000000" if i % 2 else "#ffffff") for i in ids]


class Plan(unittest.TestCase):
    def run_plan(self, src, ids):
        pinsio.save(board(*ids), src)
        args = Namespace(file=str(src), by="color", retag=False, topics=None, columns=3)
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_plan(args)

    def saved(self, folder):
        return sorted(sorted(int(p.id) for p in pinsio.load(f)) for f in folder.glob("*.plan.json"))

    def test_a_pin_listed_twice_keeps_both_old_positions(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "insp.json"
            ids = [1, 2, 1]
            self.run_plan(src, ids)
            with open(Path(d) / "insp.plan.csv", newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(sorted(int(r["was"]) for r in rows), [1, 2, 3])
            for r in rows:
                self.assertEqual(int(r["pin_id"]), ids[int(r["was"]) - 1])

    def test_old_plan_with_an_extra_copy_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "insp.json"
            self.run_plan(src, [1, 2, 1])
            self.run_plan(src, [1, 2])
            self.assertEqual(self.saved(Path(d)), [[1, 1, 2], [1, 2]])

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

    def test_csv_and_picture_left_without_the_json_are_kept(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "insp.json"
            (Path(d) / "insp.plan.csv").write_text("old csv")
            (Path(d) / "insp.plan.png").write_text("old png")
            self.run_plan(src, range(1, 7))
            self.assertEqual((Path(d) / "insp.old1.plan.csv").read_text(), "old csv")
            self.assertEqual((Path(d) / "insp.old1.plan.png").read_text(), "old png")

    def test_a_taken_backup_name_is_skipped_before_anything_moves(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "insp.json"
            self.run_plan(src, range(1, 7))
            (Path(d) / "insp.old1.plan.csv").write_text("earlier")
            self.run_plan(src, range(20, 26))
            self.assertEqual((Path(d) / "insp.old1.plan.csv").read_text(), "earlier")
            kept = sorted(int(p.id) for p in pinsio.load(Path(d) / "insp.old2.plan.json"))
            self.assertEqual(kept, list(range(1, 7)))
            self.assertTrue((Path(d) / "insp.old2.plan.csv").exists())

    def test_columns_below_one_are_turned_down(self):
        for n in ("0", "-1"):
            err = io.StringIO()
            with mock.patch("sys.argv", ["curator", "plan", "none.json", "-c", n]), \
                    contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as stop:
                main()
            self.assertEqual(stop.exception.code, 2)
            self.assertIn("at least 1", err.getvalue())

    def test_same_or_more_pins_just_updates(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "insp.json"
            self.run_plan(src, range(1, 7))
            self.run_plan(src, range(1, 9))
            self.assertEqual(self.saved(Path(d)), [list(range(1, 9))])


if __name__ == "__main__":
    unittest.main()
