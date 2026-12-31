# pinterest-board-curator

[![tests](https://github.com/RaulCR-cs/pinterest-board-curator/actions/workflows/tests.yml/badge.svg)](https://github.com/RaulCR-cs/pinterest-board-curator/actions/workflows/tests.yml)

![Banner](assets/banner.png)

Side note: I made the banner above in Blender, from this project's own numbers. No AI images.

A small tool for my own Pinterest boards. It sorts pins into groups, then works out an order with fewer pins from the same group next to, or right under, each other. I save in bursts, so my boards end up with runs of gray and black fits one after another.

## On my insp board

"insp" has 310 pins. I read 309 of them off the board page (one wouldn't load). Only 16 had a title or alt text worth using, so the tool grouped them by color instead of by words.

In five columns, 109 pairs of neighbors shared a color group before the reorder and 0 after. That's from a saved run: I kept the finished plan but not the original pin list.

![Before and after, first 20 rows](assets/insp-plan.png)

Each square is one pin, filled with its main color. A dark bar joins two neighbors in the same group. The picture uses no pin images.

## How it works

1. Every pin gets a group. If it has text, its title, description and alt text are checked against the word lists in `curator/topics.json` (suit, trousers, sea and so on). If not, its main color goes into a named bucket: black, charcoal, gray, white, brown, tan, red, yellow, green, blue or purple. `--by auto` uses color when most pins have no text.
2. Each spot goes to the group that's furthest behind its share, as long as it doesn't match the pin to the left or above. A group with 30 of 300 pins gets about one spot in ten, so small groups show up all the way down instead of piling up at the end.
3. A second pass swaps spots wherever a swap removes a clash. Pins inside a group keep their order, so newer pins stay near the top.
4. If the new order has no fewer clashes than the board already has, the tool keeps the board as it is.

The tool treats the board as rows of N columns. Pinterest's real grid has pins of different heights, so "above" is close but not exact.

## Run it

```
pip install -r requirements.txt
cp .env.example .env        # then add your Pinterest token
python -m curator boards
python -m curator fetch insp
python -m curator plan data/insp.json -c 5
```

My API access still isn't approved, so `fetch` can also read a board's public RSS feed, no token needed:

```
python -m curator fetch insp --rss chatupaa
python -m curator plan data/insp.rss.json -c 5
```

The feed only has the newest 25 or so pins and no colors, so the tool takes each pin's color from its thumbnail. Reading the whole board still needs the API.

`plan` writes three files next to the input: a CSV with each pin's new spot, old spot, id and group, the same plan as JSON, and the before and after picture. If the last plan there had pins this run doesn't, it's renamed to `.old1.plan.*` first so nothing gets lost.

Tests: `python -m unittest discover -s tests -t .`

## Project layout
```
curator/
  __main__.py    the command line: boards, fetch, plan
  api.py         reads my boards and pins from the Pinterest API
  rss.py         reads a public board's RSS feed, no token
  pins.py        a pin, saved and loaded as JSON
  topics.py      groups pins by text, using topics.json
  colours.py     groups pins by color
  arrange.py     the ordering and the swap pass
  preview.py     draws the before and after picture
tests/           unit tests, run on every push
assets/          banner and the insp board picture
```

## Limits

- I haven't found a Pinterest API call that changes the order of pins on a board, so for now the plan is a list I follow by hand.
- My Pinterest developer app is still waiting for approval, so `boards` and plain `fetch` haven't run against the live API yet. The insp numbers above come from the board page.
- Board data stays in `data/`, which git ignores. See [PRIVACY.md](PRIVACY.md).
