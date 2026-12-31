import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from curator.arrange import arrange, clashes, neighbors
from curator.colours import family
from curator import pins
from curator.pins import Pin
from curator import rss
from curator.topics import load_rules, topic_for


def ident(x):
    return x


class Colors(unittest.TestCase):
    def test_group_name_uses_american_spelling(self):
        self.assertEqual(family("#808080"), "gray")


class Neighbors(unittest.TestCase):
    def test_row_start_has_no_left(self):
        self.assertEqual(neighbors(5, 5), [0])
        self.assertEqual(neighbors(6, 5), [5, 1])
        self.assertEqual(neighbors(0, 5), [])


class Arrange(unittest.TestCase):
    def test_keeps_every_item(self):
        items = list("aaabbbcccdd")
        self.assertEqual(sorted(arrange(items, ident, 4)), sorted(items))

    def test_no_clashes_when_possible(self):
        rng = random.Random(1)
        for _ in range(200):
            topics = "abcdefgh"[: rng.randint(3, 8)]
            items = [rng.choice(topics) for _ in range(rng.randint(10, 60))]
            biggest = max(items.count(t) for t in set(items))
            if biggest > len(items) // 3:
                continue
            for cols in (3, 4, 5, 6):
                self.assertEqual(clashes(arrange(items, ident, cols), ident, cols), 0, (items, cols))

    def test_order_inside_a_topic_is_kept(self):
        items = [("a", 1), ("b", 1), ("a", 2), ("a", 3), ("b", 2), ("c", 1)]
        out = arrange(items, lambda x: x[0], 3)
        self.assertEqual([n for t, n in out if t == "a"], [1, 2, 3])

    def test_too_many_of_one_topic_still_finishes(self):
        items = list("aaaaaaaab")
        out = arrange(items, ident, 3)
        self.assertEqual(len(out), 9)
        self.assertLess(clashes(out, ident, 3), clashes(items, ident, 3))


    def test_a_clean_board_is_left_alone(self):
        items = list("ABABACAC")
        self.assertEqual(clashes(items, ident, 5), 0)
        self.assertEqual(arrange(items, ident, 5), items)

class Topics(unittest.TestCase):
    rules = load_rules()

    def test_alt_text(self):
        self.assertEqual(topic_for("a man wearing black wide leg trousers", self.rules), "trousers")
        self.assertEqual(topic_for("Close up of gold rings stacked on a hand", self.rules), "jewellery")
        self.assertEqual(topic_for("waves breaking on a rocky coastline at sunset", self.rules), "sea")

    def test_unknown(self):
        self.assertEqual(topic_for("", self.rules), "other")

    def test_pin_text(self):
        p = Pin(id="1", title="Fit", alt_text="Leather jacket")
        self.assertEqual(topic_for(p.text, self.rules), "jacket")


class Colours(unittest.TestCase):
    def test_families(self):
        from curator.colours import family, rgb_to_hex
        self.assertEqual(family("#0f0f12"), "black")
        self.assertEqual(family("#6f5e4f"), "brown")
        self.assertEqual(family("#d3c1ac"), "tan")
        self.assertEqual(family("#99adb6"), "blue")
        self.assertEqual(family("#e0e2de"), "white")
        self.assertEqual(family(""), "unknown")
        self.assertEqual(rgb_to_hex("rgb(111, 94, 79)"), "#6f5e4f")


class Rss(unittest.TestCase):
    def test_reads_pin_ids_and_thumbnails(self):
        xml = ('<rss><channel><item><title> </title><link>https://au.pinterest.com/pin/abc123/</link>'
               '<description>&lt;a href="x"&gt;&lt;img src="https://i.pinimg.com/236x/a.jpg"&gt;&lt;/a&gt;</description>'
               '</item></channel></rss>')
        self.assertEqual(rss.parse(xml), [{"id": "abc123", "title": "", "image": "https://i.pinimg.com/236x/a.jpg"}])

    def test_dominant_colour_is_the_biggest_area(self):
        import io
        from PIL import Image
        img = Image.new("RGB", (10, 10), (20, 20, 20))
        img.paste((200, 30, 30), (0, 0, 3, 3))
        buf = io.BytesIO(); img.save(buf, "PNG")
        self.assertEqual(rss.dominant(buf.getvalue()), "#141414")


class Fetch(unittest.TestCase):
    def saved_to(self, rss_user):
        from argparse import Namespace
        from unittest import mock
        from curator import __main__ as cli
        target = "curator.rss.board_pins" if rss_user else "curator.api.board_pins"
        with mock.patch(target, return_value=[Pin(id="1")]), mock.patch.object(cli.pinsio, "save") as save, mock.patch("builtins.print"):
            cli.cmd_fetch(Namespace(board="insp", rss=rss_user, out=None))
        return save.call_args.args[1].as_posix()

    def test_the_short_feed_does_not_overwrite_a_full_pull(self):
        self.assertEqual(self.saved_to(None), "data/insp.json")
        self.assertEqual(self.saved_to("someone"), "data/insp.rss.json")


class BadReplies(unittest.TestCase):
    """A reply that isn't what was asked for must stop the run, so a good export stays."""

    def api_pins(self, body):
        from unittest import mock
        from curator import api
        session = mock.Mock()
        session.get.return_value = mock.Mock(status_code=200, json=lambda: body)
        with mock.patch.object(api, "_session", return_value=session):
            return api.board_pins("123")

    def test_api_reply_without_a_list_of_pins_stops(self):
        for body in ({}, {"message": "try later"}, [], {"items": None}, {"items": ["x"]}, {"items": [{}]}):
            with self.subTest(body=body), self.assertRaises(SystemExit):
                self.api_pins(body)

    def test_an_empty_board_is_still_a_good_reply(self):
        self.assertEqual(self.api_pins({"items": []}), [])

    def test_a_page_that_is_not_a_feed_stops(self):
        for text in ("<html></html>", "<rss></rss>", "not xml <",
                     "<rss><channel><item><title>no link</title></item></channel></rss>"):
            with self.subTest(text=text), self.assertRaises(SystemExit):
                rss.parse(text)

    def test_no_pins_does_not_replace_a_saved_export(self):
        import os
        import tempfile
        from argparse import Namespace
        from unittest import mock
        from curator import __main__ as cli
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "insp.json")
            cli.pinsio.save([Pin(id="1")], out)
            with mock.patch("curator.api.board_pins", return_value=[]), mock.patch("builtins.print"):
                with self.assertRaises(SystemExit):
                    cli.cmd_fetch(Namespace(board="insp", rss=None, out=out))
            self.assertEqual([p.id for p in cli.pinsio.load(out)], ["1"])


class Save(unittest.TestCase):
    def test_a_save_that_fails_halfway_keeps_the_old_file(self):
        def half_then_fail(path, text, **kwargs):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text[: len(text) // 2])
            raise OSError("disk full")

        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "pins.json"
            pins.save([Pin(id="1")], out)
            with mock.patch.object(Path, "write_text", half_then_fail), self.assertRaises(OSError):
                pins.save([Pin(id="2")], out)
            self.assertEqual([p.id for p in pins.load(out)], ["1"])


class Preview(unittest.TestCase):
    def test_picture_uses_the_burgundy_background(self):
        import tempfile
        from pathlib import Path
        from PIL import Image
        from curator.preview import draw
        pins = [Pin(id=str(i), dominant_color="#444444", topic="ab"[i % 2]) for i in range(4)]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "plan.png"
            draw(pins, pins, 2, out, 0, 0)
            with Image.open(out) as img:
                self.assertEqual(img.convert("RGB").getpixel((0, 0)), (239, 223, 227))


if __name__ == "__main__":
    unittest.main()
