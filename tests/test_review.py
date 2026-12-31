"""Tests on made-up data. Run: python -m unittest"""

import json
import struct
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from photo_organizer.review import Review, build_groups, dhash, hamming, pick_best, read_bmp_gray, serve

START = datetime(2026, 3, 14, 12, 0, 0)


def bmp(rows, bits=24, top_down=False):
    """A tiny BMP of the given brightness rows (list of lists), as grey pixels."""
    height, width = len(rows), len(rows[0])
    size = bits // 8
    stride = ((bits * width + 31) // 32) * 4
    body = b""
    for row in (rows if top_down else rows[::-1]):
        line = b"".join(bytes([v, v, v] + ([255] if size == 4 else [])) for v in row)
        body += line + b"\0" * (stride - len(line))
    header = b"BM" + struct.pack("<IHHI", 54 + len(body), 0, 0, 54)
    dib = struct.pack("<IiiHHIIiiII", 40, width, -height if top_down else height, 1, bits, 0, len(body), 0, 0, 0, 0)
    return header + dib + body


GRADIENT = [[(x * 28 + y) % 256 for x in range(9)] for y in range(8)]


class BmpTests(unittest.TestCase):
    def test_reads_pixels_in_order_for_both_row_directions_and_depths(self):
        for bits in (24, 32):
            for top_down in (False, True):
                self.assertEqual(read_bmp_gray(bmp(GRADIENT, bits, top_down)), GRADIENT)

    def test_rows_with_padding(self):
        rows = [[10, 20, 30], [40, 50, 60]]  # 3 pixels wide = 9 bytes, padded to 12
        self.assertEqual(read_bmp_gray(bmp(rows)), rows)


class HashTests(unittest.TestCase):
    def test_same_picture_same_hash_and_a_flip_is_far(self):
        a = dhash(GRADIENT)
        self.assertEqual(a, dhash([row[:] for row in GRADIENT]))
        flipped = dhash([row[::-1] for row in GRADIENT])
        self.assertEqual(hamming(a, a), 0)
        self.assertGreater(hamming(a, flipped), 20)

    def test_a_slight_brightness_change_barely_moves_it(self):
        brighter = [[min(255, v + 6) for v in row] for row in GRADIENT]
        self.assertLessEqual(hamming(dhash(GRADIENT), dhash(brighter)), 4)


def item(uuid, seconds, hash_, score=None):
    return {"uuid": uuid, "date": START + timedelta(seconds=seconds), "hash": hash_, "score": score,
            "name": uuid + ".HEIC", "path": None, "people": 0, "labels": []}


class GroupTests(unittest.TestCase):
    def test_close_in_time_and_alike_form_a_group(self):
        groups = build_groups([item("a", 0, 0b1111), item("b", 5, 0b1110), item("c", 9, 0b1111)], window=60, max_distance=4)
        self.assertEqual([[i["uuid"] for i in g] for g in groups], [["a", "b", "c"]])

    def test_far_apart_in_time_never_group(self):
        groups = build_groups([item("a", 0, 5), item("b", 600, 5)], window=120, max_distance=64)
        self.assertEqual(groups, [])

    def test_different_looking_photos_do_not_group(self):
        far = (1 << 40) - 1
        self.assertEqual(build_groups([item("a", 0, 0), item("b", 3, far)], window=60, max_distance=16), [])

    def test_a_chain_of_moments_makes_one_group_and_singles_are_dropped(self):
        shots = [item("a", 0, 1), item("b", 50, 1), item("c", 100, 1), item("lone", 1000, 1)]
        groups = build_groups(shots, window=60, max_distance=2)
        self.assertEqual([[i["uuid"] for i in g] for g in groups], [["a", "b", "c"]])

    def test_unreadable_pictures_are_left_out(self):
        self.assertEqual(build_groups([item("a", 0, None), item("b", 1, None)]), [])

    def test_groups_are_in_time_order(self):
        shots = [item("y1", 500, 7), item("y2", 505, 7), item("x1", 0, 3), item("x2", 5, 3)]
        groups = build_groups(shots, window=60, max_distance=0)
        self.assertEqual([g[0]["uuid"] for g in groups], ["x1", "y1"])


class BestTests(unittest.TestCase):
    def test_the_highest_score_wins_and_no_score_loses(self):
        group = [item("a", 0, 1, 0.2), item("b", 1, 1, 0.9), item("c", 2, 1, None)]
        self.assertEqual(pick_best(group)["uuid"], "b")

    def test_a_tie_goes_to_the_earliest(self):
        group = [item("a", 0, 1, 0.5), item("b", 1, 1, 0.5)]
        self.assertEqual(pick_best(group)["uuid"], "a")

    def test_no_scores_at_all_suggests_the_first(self):
        self.assertEqual(pick_best([item("a", 0, 1), item("b", 1, 1)])["uuid"], "a")


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        folder = Path(self.tmp.name)
        for name in ("a", "b"):
            (folder / f"{name}.jpg").write_bytes(b"\xff\xd8fake" + name.encode())
        shots = [item("a", 0, 1, 0.9), item("b", 4, 1, 0.1)]
        for s in shots:
            s["path"] = str(folder / f"{s['uuid']}.jpg")
        self.state = folder / "state" / "album.json"
        self.review = Review("Test album", [shots], self.state)
        self.server, port = serve(self.review)
        self.base = f"http://127.0.0.1:{port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def get(self, path):
        with urllib.request.urlopen(self.base + path) as r:
            return r.status, r.read(), r.headers.get_content_type()

    def post(self, path, body):
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode(), method="POST")
        with urllib.request.urlopen(req) as r:
            return r.status

    def test_suggests_the_best_and_serves_the_page_and_pictures(self):
        status, body, kind = self.get("/api/state")
        state = json.loads(body)
        self.assertEqual(state["choices"], {"a": "keep", "b": "drop"})
        self.assertEqual([c["suggested"] for c in state["groups"][0]["items"]], [True, False])
        self.assertEqual(self.get("/")[2], "text/html")
        self.assertEqual(self.get("/thumb/a")[2], "image/jpeg")

    def test_a_choice_is_saved_and_survives_a_restart(self):
        self.post("/api/choice", {"uuid": "b", "choice": "keep"})
        self.post("/api/position", {"position": 0})
        again = Review("Test album", self.review.groups, self.state)
        self.assertEqual(again.choices["b"], "keep")

    def test_rejects_unknown_photos_bad_choices_and_path_tricks(self):
        for body in ({"uuid": "zzz", "choice": "drop"}, {"uuid": "a", "choice": "delete"}):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                self.post("/api/choice", body)
            self.assertEqual(caught.exception.code, 400)
        for path in ("/thumb/../../etc/passwd", "/thumb/zzz", "/nothing"):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                self.get(path)
            self.assertEqual(caught.exception.code, 404)

    def test_finish_signals_and_lists_what_to_drop(self):
        self.assertFalse(self.review.finished.is_set())
        self.post("/api/finish", {})
        self.assertTrue(self.review.finished.wait(2))
        self.assertEqual(self.review.dropped(), ["b"])


if __name__ == "__main__":
    unittest.main()
