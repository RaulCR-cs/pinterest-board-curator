"""Read my own boards and pins through the Pinterest API (v5).

The token comes from PINTEREST_TOKEN in a .env file next to this repo and is never printed.
"""
import os

import requests
from dotenv import load_dotenv

from .pins import Pin

BASE = "https://api.pinterest.com/v5"


def _session() -> requests.Session:
    load_dotenv()
    token = os.environ.get("PINTEREST_TOKEN")
    if not token:
        raise SystemExit("PINTEREST_TOKEN is missing. Put it in .env (see .env.example).")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {token}"
    return s


def _pages(s: requests.Session, url: str, params: dict | None = None):
    params = dict(params or {}, page_size=100)
    while True:
        r = s.get(url, params=params, timeout=30)
        if r.status_code == 401:
            raise SystemExit("Pinterest said 401: the token is wrong or expired. Make a new one.")
        r.raise_for_status()
        try:
            body = r.json()
        except ValueError:
            body = None
        items = body.get("items") if isinstance(body, dict) else None
        if not isinstance(items, list) or not all(isinstance(i, dict) and i.get("id") for i in items):
            raise SystemExit("Pinterest sent a reply I can't read, so nothing was saved. Try again later.")
        yield from items
        if not body.get("bookmark"):
            return
        params["bookmark"] = body["bookmark"]


def boards() -> list[dict]:
    s = _session()
    return [{"id": b["id"], "name": b["name"], "pins": b.get("pin_count")}
            for b in _pages(s, f"{BASE}/boards")]


def board_pins(board: str) -> list[Pin]:
    """Pins on one board, newest first. `board` can be the board's id or its name."""
    s = _session()
    board_id = board
    if not board.isdigit():
        match = [b for b in _pages(s, f"{BASE}/boards") if b["name"].lower() == board.lower()]
        if not match:
            raise SystemExit(f"No board called {board!r} on this account.")
        board_id = match[0]["id"]
    return [Pin.from_api(item) for item in _pages(s, f"{BASE}/boards/{board_id}/pins")]
