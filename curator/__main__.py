"""Command line.

  python -m curator boards                      list my boards (needs a token)
  python -m curator fetch insp                  save a board's pins to data/insp.json (needs a token)
  python -m curator fetch insp --rss chatupaa   the newest ~25 pins from the public feed, saved to data/insp.rss.json, no token
  python -m curator plan data/insp.json -c 5    group pins, reorder, write the plan and a preview
"""
import argparse
import csv
from collections import Counter
from pathlib import Path

from . import pins as pinsio
from .arrange import arrange, clashes
from .colours import family
from .preview import draw
from .topics import load_rules, tag


def cmd_boards(_):
    from .api import boards
    for b in boards():
        print(f"{b['name']:<30} {b['pins'] or '':>5}  id {b['id']}")


def cmd_fetch(a):
    if a.rss:
        from .rss import board_pins
        found = board_pins(a.rss, a.board)
    else:
        from .api import board_pins
        found = board_pins(a.board)
    out = Path(a.out or f"data/{a.board}{'.rss' if a.rss else ''}.json")
    if not found and out.exists():
        raise SystemExit(f"Got no pins back, so {out} was left as it was. If the board really is empty, move that file first.")
    pinsio.save(found, out)
    print(f"Saved {len(found)} pins to {out}")


def keep_old_plan(stem, ids):
    """Rename a saved plan that holds pins this run doesn't have, so it isn't overwritten.

    Without the json there's no telling which pins the other files hold, so keep them too.
    """
    exts = ("json", "csv", "png")
    old = [e for e in exts if Path(f"{stem}.plan.{e}").exists()]
    if not old or ("json" in old and Counter(p.id for p in pinsio.load(f"{stem}.plan.json")) <= ids):
        return
    n = 1
    while any(Path(f"{stem}.old{n}.plan.{e}").exists() for e in exts):
        n += 1
    for e in old:
        Path(f"{stem}.plan.{e}").rename(f"{stem}.old{n}.plan.{e}")
    print(f"The last plan had other pins, kept it as {stem}.old{n}.plan.*")

def cmd_plan(a):
    src = Path(a.file)
    board = pinsio.load(src)
    by = a.by
    if by == "auto":
        with_text = sum(1 for p in board if p.text.strip())
        by = "topic" if with_text >= len(board) / 2 else "color"
    if a.retag or by == "color":
        for p in board:
            p.topic = ""
    if by == "color":
        for p in board:
            p.topic = family(p.dominant_color)
    else:
        tag(board, load_rules(a.topics) if a.topics else None)
    key = lambda p: p.topic
    plan = arrange(board, key, a.columns)
    before, after = clashes(board, key, a.columns), clashes(plan, key, a.columns)

    ids = Counter(p.id for p in board)
    if Counter(p.id for p in plan) != ids:
        raise SystemExit("The plan lost or repeated a pin, nothing written.")
    stem = src.with_suffix("")
    keep_old_plan(stem, ids)
    pinsio.save(plan, f"{stem}.plan.json")
    with open(f"{stem}.plan.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["position", "was", "pin_id", "group", "title"])
        was = {id(p): n for n, p in enumerate(board, 1)}  # by row, a pin can be listed twice
        for n, p in enumerate(plan, 1):
            w.writerow([n, was[id(p)], p.id, p.topic, p.title or p.alt_text[:60]])
    draw(board, plan, a.columns, f"{stem}.plan.png", before, after)

    print(f"{len(board)} pins, {a.columns} columns, grouped by {by}")
    for topic, n in Counter(p.topic for p in board).most_common():
        print(f"  {topic:<12} {n}")
    print(f"Neighbors in the same group: {before} now, {after} after")
    print(f"Wrote {stem}.plan.csv, {stem}.plan.json and {stem}.plan.png")


def column_count(s):
    n = int(s)
    if n < 1:
        raise argparse.ArgumentTypeError(f"columns has to be at least 1, not {n}")
    return n

def main():
    ap = argparse.ArgumentParser(prog="curator")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("boards").set_defaults(fn=cmd_boards)
    f = sub.add_parser("fetch")
    f.add_argument("board")
    f.add_argument("--out")
    f.add_argument("--rss", metavar="USER", help="read the public RSS feed of USER's board instead of the API")
    f.set_defaults(fn=cmd_fetch)
    p = sub.add_parser("plan")
    p.add_argument("file")
    p.add_argument("-c", "--columns", type=column_count, default=5)
    p.add_argument("--by", choices=["auto", "topic", "color"], default="auto",
                   type=lambda s: "color" if s == "colour" else s,
                   help="group by words (topic) or dominant color; auto picks color when most pins have no text")
    p.add_argument("--topics", help="your own topics.json")
    p.add_argument("--retag", action="store_true", help="ignore topics already in the file")
    p.set_defaults(fn=cmd_plan)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
