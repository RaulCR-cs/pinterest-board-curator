"""Read a public board without the API, from the RSS feed Pinterest keeps for every board.

The feed only has the newest 25 or so pins and no colours, so each colour comes from the pin's thumbnail.
"""
import io
import re
import xml.etree.ElementTree as ET

import requests
from PIL import Image

from .pins import Pin

HEADERS = {"User-Agent": "Mozilla/5.0 (pinterest-board-curator)"}


def parse(xml_text: str) -> list[dict]:
    out = []
    for item in ET.fromstring(xml_text).iter("item"):
        link = item.findtext("link") or ""
        pin_id = re.search(r"/pin/([^/]+)/?", link)
        image = re.search(r'<img src="([^"]+)"', item.findtext("description") or "")
        out.append({"id": pin_id.group(1) if pin_id else link,
                    "title": (item.findtext("title") or "").strip(),
                    "image": image.group(1) if image else ""})
    return out


def dominant(image_bytes: bytes) -> str:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB").resize((64, 64))
    pal = img.quantize(5)
    count, index = max(pal.getcolors())
    r, g, b = pal.getpalette()[index * 3:index * 3 + 3]
    return f"#{r:02x}{g:02x}{b:02x}"


def board_pins(user: str, board: str) -> list[Pin]:
    """Newest pins first, like the API."""
    s = requests.Session()
    s.headers.update(HEADERS)
    r = s.get(f"https://www.pinterest.com/{user}/{board}.rss", timeout=30)
    if r.status_code == 404:
        raise SystemExit(f"No public board at pinterest.com/{user}/{board}. Secret boards have no feed.")
    r.raise_for_status()
    pins = []
    for item in parse(r.text):
        colour = ""
        if item["image"]:
            img = s.get(item["image"], timeout=30)
            if img.ok:
                colour = dominant(img.content)
        pins.append(Pin(id=item["id"], title=item["title"], dominant_color=colour))
    return pins
