"""Give each pin a topic from the words in its title, description and alt text.

Pinterest writes alt text for some images ("a man sitting in a chair next to a black dog"), so a
pin with no title can still match. On my insp board only a few pins had any text, which is why
colours.py exists. The topic list is plain JSON, so I can add words when a pin lands in "other".
The first topic with a matching word wins, so put narrow topics first.
"""
import json
import re
from pathlib import Path

DEFAULT = Path(__file__).with_name("topics.json")


def load_rules(path=DEFAULT) -> dict[str, list[str]]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def topic_for(text: str, rules: dict[str, list[str]]) -> str:
    words = set(re.findall(r"[a-z]+", text.lower()))
    for topic, keys in rules.items():
        for key in keys:
            if " " in key:
                if key in text.lower():
                    return topic
            elif key in words or (key.endswith("*") and any(w.startswith(key[:-1]) for w in words)):
                return topic
    return "other"


def tag(pins, rules=None):
    rules = rules or load_rules()
    for p in pins:
        if not p.topic:
            p.topic = topic_for(p.text, rules)
    return pins
