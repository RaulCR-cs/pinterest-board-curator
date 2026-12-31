"""A pin, and reading and writing a board's pins as JSON."""
import json
import os
from dataclasses import dataclass, asdict, field
from pathlib import Path


@dataclass
class Pin:
    id: str
    title: str = ""
    description: str = ""
    alt_text: str = ""
    dominant_color: str = ""
    link: str = ""
    topic: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def text(self) -> str:
        return " ".join(t for t in (self.title, self.description, self.alt_text) if t).lower()

    @classmethod
    def from_api(cls, item: dict) -> "Pin":
        return cls(
            id=str(item["id"]),
            title=item.get("title") or "",
            description=item.get("description") or "",
            alt_text=item.get("alt_text") or "",
            dominant_color=item.get("dominant_color") or "",
            link=item.get("link") or "",
        )


def load(path) -> list[Pin]:
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    names = Pin.__dataclass_fields__
    return [Pin(**{k: v for k, v in r.items() if k in names}) for r in rows]


def save(pins: list[Pin], path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write beside the file, then swap, so a crash can't leave half an export.
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps([asdict(p) for p in pins], indent=1), encoding="utf-8")
    os.replace(tmp, path)
