"""Review similar shots from one album, a group at a time, side by side.

Finds photos taken close together that also look alike and shows each group in your
browser (served only on this Mac). The photo Photos scores highest is suggested to keep
and the rest to drop. Click to change that, move through the groups, and press Finish.
Only then does anything happen in Photos, and Photos asks you to confirm.

Videos are left out. Nothing leaves your computer.
"""

import argparse
import http.server
import json
import mimetypes
import pathlib
import struct
import subprocess
import sys
import tempfile
import threading
import webbrowser
from datetime import timedelta

from photo_organizer import config

CONFIG = config.load()
STATE_DIR = config.data_folder() / "review-state"
WINDOW_SECONDS = CONFIG["review"]["seconds"]  # photos further apart than this are never grouped
MAX_DISTANCE = CONFIG["review"]["similar"]  # out of 64 bits; higher groups more loosely


# ---------- comparing pictures ----------

def read_bmp_gray(data):
    """Pixel brightness rows (top to bottom) from a 24 or 32 bit BMP, as sips writes it."""
    offset = struct.unpack_from("<I", data, 10)[0]
    width, height = struct.unpack_from("<ii", data, 18)
    bits = struct.unpack_from("<H", data, 28)[0]
    if bits not in (24, 32):
        raise ValueError(f"unsupported BMP depth {bits}")
    top_down = height < 0
    height = abs(height)
    size = bits // 8
    stride = ((bits * width + 31) // 32) * 4
    rows = []
    for y in range(height):
        start = offset + y * stride
        row = []
        for x in range(width):
            b, g, r = data[start + x * size: start + x * size + 3]
            row.append((299 * r + 587 * g + 114 * b) // 1000)
        rows.append(row)
    return rows if top_down else rows[::-1]


def dhash(rows):
    """A 64 bit fingerprint of how brightness changes across a picture shrunk to 9 x 9."""
    value = 0
    for row in rows[:8]:
        for x in range(8):
            value = (value << 1) | (1 if row[x] > row[x + 1] else 0)
    return value


def hamming(a, b):
    return bin(a ^ b).count("1")


def picture_hash(path):
    """The fingerprint of an image file (any format the Mac can open), or None if it cannot be read."""
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / "small.bmp"
        result = subprocess.run(
            ["sips", "-s", "format", "bmp", "-z", "9", "9", str(path), "--out", str(out)],
            capture_output=True,
        )
        if result.returncode or not out.exists():
            return None
        try:
            return dhash(read_bmp_gray(out.read_bytes()))
        except (ValueError, struct.error, IndexError):
            return None


# ---------- grouping ----------

def build_groups(items, window=WINDOW_SECONDS, max_distance=MAX_DISTANCE):
    """Groups of 2 or more photos taken within `window` seconds of each other that look alike.

    items: dicts with "uuid", "date" and "hash" (None when the picture could not be read).
    Returns lists of items, groups in time order and photos in time order.
    """
    items = sorted((i for i in items if i["hash"] is not None), key=lambda i: i["date"])
    parent = list(range(len(items)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, first in enumerate(items):
        for j in range(i + 1, len(items)):
            if items[j]["date"] - first["date"] > timedelta(seconds=window):
                break
            if hamming(first["hash"], items[j]["hash"]) <= max_distance:
                parent[find(j)] = find(i)
    groups = {}
    for i, item in enumerate(items):
        groups.setdefault(find(i), []).append(item)
    return sorted((g for g in groups.values() if len(g) > 1), key=lambda g: g[0]["date"])


def pick_best(group):
    """The photo to suggest keeping: the highest score Photos gave it, the earliest on a tie."""
    return max(group, key=lambda i: (i["score"] if i["score"] is not None else -1.0, -group.index(i)))


# ---------- the page ----------

PAGE = """<!doctype html><meta charset="utf-8"><title>Review similar shots</title>
<style>
 body{font:15px -apple-system,system-ui,sans-serif;margin:0;background:#111;color:#eee}
 header{display:flex;gap:16px;align-items:center;padding:10px 16px;background:#1b1b1b;position:sticky;top:0}
 header b{font-size:16px} .sp{flex:1} button{font:inherit;padding:6px 12px;border-radius:6px;border:1px solid #555;background:#2a2a2a;color:#eee;cursor:pointer}
 button.primary{background:#2d7d46;border-color:#2d7d46} .row{display:flex;flex-wrap:wrap;gap:12px;padding:16px;justify-content:center}
 .card{width:min(30vw,420px);border:4px solid #2d7d46;border-radius:8px;overflow:hidden;background:#000;cursor:pointer;position:relative}
 .card.drop{border-color:#b33;opacity:.45} .card img{width:100%;display:block;max-height:68vh;object-fit:contain;background:#000}
 .tag{position:absolute;top:8px;left:8px;padding:2px 8px;border-radius:12px;font-size:12px;background:#2d7d46}
 .card.drop .tag{background:#b33} .sug{position:absolute;top:8px;right:8px;background:#caa022;color:#000;padding:2px 8px;border-radius:12px;font-size:12px}
 .info{padding:6px 8px;font-size:12px;color:#aaa;background:#181818} .hint{color:#999;font-size:13px;padding:0 16px}
</style>
<header><b id="title"></b><span id="pos"></span><span class="sp"></span><span id="tally"></span>
<button id="prev">&larr; Back</button><button id="next">Next &rarr;</button><button id="all">Keep all</button>
<button class="primary" id="finish">Finish</button></header>
<div class="hint">Click a photo to switch it between keep (green) and drop (red). Keys: &larr; &rarr; move, 1-9 toggle, K keep all.</div>
<div class="row" id="row"></div>
<script>
let S, i = 0;
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e };
const post = (u, b) => fetch(u, {method: 'POST', body: JSON.stringify(b || {})});
async function load() { S = await (await fetch('/api/state')).json(); i = Math.min(S.position || 0, S.groups.length - 1); draw() }
function tally() { let k = 0, d = 0; for (const g of S.groups) for (const p of g.items) (S.choices[p.uuid] === 'drop' ? d++ : k++); return [k, d] }
function draw() {
  document.getElementById('title').textContent = S.album;
  if (!S.groups.length) { document.getElementById('row').textContent = 'No groups of similar shots were found.'; return }
  const g = S.groups[i];
  document.getElementById('pos').textContent = `Group ${i + 1} of ${S.groups.length}`;
  const [k, d] = tally(); document.getElementById('tally').textContent = `keep ${k} · drop ${d}`;
  const row = document.getElementById('row'); row.textContent = '';
  g.items.forEach((p, n) => {
    const c = el('div', 'card' + (S.choices[p.uuid] === 'drop' ? ' drop' : ''));
    const img = el('img'); img.src = '/thumb/' + p.uuid; img.alt = p.name; c.appendChild(img);
    c.appendChild(el('span', 'tag', (n + 1) + ' · ' + (S.choices[p.uuid] === 'drop' ? 'DROP' : 'KEEP')));
    if (p.suggested) c.appendChild(el('span', 'sug', 'suggested'));
    const bits = [p.time, p.name, p.score == null ? '' : 'score ' + p.score.toFixed(2), p.people ? p.people + ' people' : '', p.labels.join(', ')];
    c.appendChild(el('div', 'info', bits.filter(Boolean).join(' · ')));
    c.onclick = () => toggle(p.uuid); row.appendChild(c);
  });
  post('/api/position', {position: i});
}
async function setChoice(u, v) { S.choices[u] = v; await post('/api/choice', {uuid: u, choice: v}) }
async function toggle(u) { await setChoice(u, S.choices[u] === 'drop' ? 'keep' : 'drop'); draw() }
async function keepAll() { for (const p of S.groups[i].items) await setChoice(p.uuid, 'keep'); draw() }
const go = d => { i = Math.max(0, Math.min(S.groups.length - 1, i + d)); draw() };
document.getElementById('prev').onclick = () => go(-1); document.getElementById('next').onclick = () => go(1);
document.getElementById('all').onclick = keepAll;
document.getElementById('finish').onclick = async () => {
  const [k, d] = tally();
  if (!confirm(`Finish? ${d} photos will be offered for deletion in Photos (you confirm there). ${k} are kept.`)) return;
  await post('/api/finish'); document.body.textContent = 'Done. Go back to the Terminal window.'
};
addEventListener('keydown', e => {
  if (!S || !S.groups.length) return;
  if (e.key === 'ArrowRight') go(1); else if (e.key === 'ArrowLeft') go(-1);
  else if (e.key.toLowerCase() === 'k') keepAll();
  else if (/^[1-9]$/.test(e.key)) { const p = S.groups[i].items[+e.key - 1]; if (p) toggle(p.uuid) }
});
load();
</script>"""


# ---------- the local server ----------

class Review:
    """The review's state: the groups, the choices made so far, and where you are."""

    def __init__(self, album, groups, state_file):
        self.album = album
        self.groups = groups
        self.state_file = state_file
        self.lookup = {p["uuid"]: p for g in groups for p in g}
        self.finished = threading.Event()
        saved = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
        self.position = saved.get("position", 0)
        self.suggested = {pick_best(g)["uuid"] for g in groups}
        self.choices = {u: ("keep" if u in self.suggested else "drop") for u in self.lookup}
        self.choices.update({u: c for u, c in saved.get("choices", {}).items() if u in self.lookup})

    def save(self):
        self.state_file.parent.mkdir(exist_ok=True)
        self.state_file.write_text(json.dumps({"choices": self.choices, "position": self.position}), encoding="utf-8")

    def as_json(self):
        def card(p):
            return {
                "uuid": p["uuid"], "name": p["name"], "time": p["date"].strftime("%H:%M:%S"),
                "score": p["score"], "people": p["people"], "labels": p["labels"][:3],
                "suggested": p["uuid"] in self.suggested,
            }
        return {
            "album": self.album, "position": self.position, "choices": self.choices,
            "groups": [{"items": [card(p) for p in g]} for g in self.groups],
        }

    def dropped(self):
        return [u for u, c in self.choices.items() if c == "drop"]


def make_handler(review):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, body=b"", kind="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self.reply(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
            elif self.path == "/api/state":
                self.reply(200, json.dumps(review.as_json()).encode("utf-8"))
            elif self.path.startswith("/thumb/"):
                photo = review.lookup.get(self.path[len("/thumb/"):])
                if not photo or not photo["path"] or not pathlib.Path(photo["path"]).is_file():
                    self.reply(404)
                    return
                kind = mimetypes.guess_type(photo["path"])[0] or "image/jpeg"
                self.reply(200, pathlib.Path(photo["path"]).read_bytes(), kind)
            else:
                self.reply(404)

        def do_POST(self):
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            except ValueError:
                self.reply(400)
                return
            if self.path == "/api/choice":
                if body.get("uuid") in review.lookup and body.get("choice") in ("keep", "drop"):
                    review.choices[body["uuid"]] = body["choice"]
                    review.save()
                    self.reply(200, b"{}")
                else:
                    self.reply(400)
            elif self.path == "/api/position":
                if isinstance(body.get("position"), int):
                    review.position = body["position"]
                    review.save()
                self.reply(200, b"{}")
            elif self.path == "/api/finish":
                review.finished.set()
                self.reply(200, b"{}")
            else:
                self.reply(404)

    return Handler


def serve(review, port=0):
    """Start the page on this computer only. Returns (server, port)."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), make_handler(review))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


# ---------- reading Photos ----------

def read_photos(label_text):
    """(album label, [photo dicts]) for the album the answer names. Videos are not included."""
    import osxphotos
    from osxphotos.utils import get_system_library_path

    from photo_organizer.export import find, label

    default = pathlib.Path.home() / "Pictures" / "Photos Library.photoslibrary"
    db = osxphotos.PhotosDB(dbfile=get_system_library_path() or str(default))
    albums = {label(a): a for a in db.album_info}
    matches = find(list(albums), label_text)
    if len(matches) != 1:
        return None, matches
    items, videos = [], 0
    for p in albums[matches[0]].photos:
        if p.hidden or p.intrash or p.shared:
            continue
        if p.ismovie:
            videos += 1
            continue
        derivatives = p.path_derivatives or []
        path = derivatives[0] if derivatives else p.path
        score = getattr(p.score, "overall", None) if p.score else None
        items.append({
            "uuid": p.uuid, "date": p.date, "name": p.original_filename, "path": path, "hash": None,
            "score": score, "people": len(p.persons or []), "labels": list(p.labels or []),
        })
    print(f"{len(items)} photos read; {videos} videos left out.")
    return matches[0], items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("album", nargs="?", help="album name; asked for if left out")
    parser.add_argument("--seconds", type=int, default=WINDOW_SECONDS, help="most seconds apart for the same moment")
    parser.add_argument("--similar", type=int, default=MAX_DISTANCE, help="how alike pictures must look (0-64, higher is looser)")
    args = parser.parse_args()

    answer = args.album or input("Which album? Type its name, or part of it > ").strip()
    if not answer:
        return 0
    print("Reading your library. This can take a few minutes...")
    chosen, items = read_photos(answer)
    if chosen is None:
        print("No album has that name." if not items else "More than one album matches. Type one in full:")
        for name in items[:15]:
            print(f"    {name}")
        return 1

    print("Comparing pictures...")
    for item in items:
        item["hash"] = picture_hash(item["path"]) if item["path"] else None
    unreadable = sum(1 for i in items if i["hash"] is None)
    if unreadable:
        print(f"{unreadable} photos could not be read for comparison and are left out.")
    groups = build_groups(items, args.seconds, args.similar)
    total = sum(len(g) for g in groups)
    print(f"{len(groups)} groups of similar shots ({total} photos).")
    if not groups:
        return 0

    review = Review(chosen, groups, STATE_DIR / (chosen.replace("/", "_") + ".json"))
    server, port = serve(review)
    print(f"Opening http://127.0.0.1:{port} in your browser. Press Finish there when you are done (Ctrl+C here to stop; your choices are saved).")
    webbrowser.open(f"http://127.0.0.1:{port}")
    try:
        review.finished.wait()
    except KeyboardInterrupt:
        print("\nStopped. Your choices are saved; run it again to carry on.")
        return 0
    server.shutdown()

    from photo_organizer.audit import DELETE_ALBUM, add_to, ask, delete_from_photos, find_assets

    dropped = review.dropped()
    print()
    print(f"{len(dropped)} photos were marked to drop.")
    present, problem = find_assets(dropped)
    if problem:
        print(problem)
    else:
        dropped = [u for u in dropped if u in present]
        print(f"{len(dropped)} of them are still in Photos.")
    if not dropped:
        return 0
    deleted = False
    if ask(f"Delete the {len(dropped)} photos from Photos now? Photos will ask you to confirm"):
        problem = delete_from_photos(dropped)
        deleted = problem is None
        if problem:
            print(problem)
    if not deleted and ask(f'Put them in an album called "{DELETE_ALBUM}" instead?'):
        failed = add_to(DELETE_ALBUM, dropped)
        print(f'Done. {failed} could not be found in Photos. Open "{DELETE_ALBUM}", press Cmd+A, then Cmd+Delete.')
    return 0


if __name__ == "__main__":
    sys.exit(main())
