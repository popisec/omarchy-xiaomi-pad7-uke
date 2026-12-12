#!/usr/bin/env python3
"""Offline albums for the uke Navidrome plugin (stdlib only).

  nd-dl.py list          -> one JSON line: {"albums": [album.json, ...]}
  nd-dl.py get <albumId> -> downloads the album; prints PROGRESS/DONE/ERROR lines
  nd-dl.py rm <albumId>  -> deletes the album folder
  nd-dl.py coverlist     -> one line per cached cover: <size>/<coverArtId>
  nd-dl.py covers K...   -> fetches covers K = <size>/<coverArtId> (4 at a time); prints OK K / FAIL K

Files: $ND_OFFLINE_DIR (default ~/Music/navidrome)/<albumId>/NN-<songId>.opus (Opus 160 kbit/s transcoded by the
server), cover.jpg and album.json. Cover cache: $ND_COVER_DIR (default ~/.cache/uke-navidrome/covers)/<size>/<id>.img.
album.json is written last, so its presence means the album is complete. Credentials come from
~/.config/omarchy/navidrome.json (salted token, never the password) and are never printed.
"""
import concurrent.futures, json, os, re, shutil, sys, time, urllib.parse, urllib.request

HOME = os.path.expanduser("~")
CONFIG = os.path.join(HOME, ".config/omarchy/navidrome.json")
ROOT = os.environ.get("ND_OFFLINE_DIR") or os.path.join(HOME, "Music/navidrome")
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
COVERS = os.environ.get("ND_COVER_DIR") or os.path.join(HOME, ".cache/uke-navidrome/covers")
COVER_KEY = re.compile(r"^(200|640)/([A-Za-z0-9_-]{1,96})$")   # the two sizes Service.coverUrl asks for


def out(*parts):
    print(" ".join(str(p) for p in parts), flush=True)


def config():
    with open(CONFIG, encoding="utf-8") as f:
        c = json.load(f)
    if not c.get("server") or not c.get("token"):
        raise RuntimeError("not signed in")
    return c


def url(c, method, **params):
    q = {"u": c["user"], "t": c["token"], "s": c["salt"], "v": "1.16.1", "c": "uke-navidrome", "f": "json"}
    q.update(params)
    return c["server"].rstrip("/") + "/rest/" + method + "?" + urllib.parse.urlencode(q)


def api(c, method, **params):
    with urllib.request.urlopen(url(c, method, **params), timeout=30) as r:
        body = json.load(r)["subsonic-response"]
    if body.get("status") != "ok":
        raise RuntimeError((body.get("error") or {}).get("message", "server error"))
    return body


def fetch(c, dest, method, **params):
    """Downloads to dest.part and renames; a Subsonic error (JSON/XML instead of audio) is an error, not a file."""
    part = dest + ".part"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url(c, method, **params), timeout=30) as r, open(part, "wb") as f:
                ctype = r.headers.get("Content-Type", "")
                if "json" in ctype or "xml" in ctype:
                    raise RuntimeError("server refused " + method)
                shutil.copyfileobj(r, f, 1 << 16)
            os.replace(part, dest)
            return
        except RuntimeError:
            raise
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def album_dir(album_id):
    if not ID_RE.match(album_id):
        raise RuntimeError("bad album id")
    return os.path.join(ROOT, album_id)


def cmd_list():
    albums = []
    if os.path.isdir(ROOT):
        for name in sorted(os.listdir(ROOT)):
            p = os.path.join(ROOT, name, "album.json")
            try:
                with open(p, encoding="utf-8") as f:
                    albums.append(json.load(f))
            except (OSError, ValueError):
                pass  # half-downloaded album: no manifest yet
    print(json.dumps({"root": ROOT, "albums": albums}, ensure_ascii=False), flush=True)


def cmd_get(album_id):
    d = album_dir(album_id)
    c = config()
    album = api(c, "getAlbum", id=album_id)["album"]
    songs = album.get("song") or []
    os.makedirs(d, exist_ok=True)
    total = len(songs)
    out("PROGRESS", album_id, 0, total)
    for i, s in enumerate(songs):
        ext = "opus"   # transcoded by the server: ~4x smaller than FLAC over a ~50 kB/s link
        if not ID_RE.match(str(s.get("id", ""))):
            raise RuntimeError("bad song id")
        path = os.path.join(d, "%02d-%s.%s" % (i + 1, s["id"], ext))
        if not os.path.exists(path):  # resume: finished files are kept
            fetch(c, path, "stream", id=s["id"], format="opus", maxBitRate=160)
        s["path"] = path
        out("PROGRESS", album_id, i + 1, total)
    cover = None
    if album.get("coverArt"):
        try:
            cover = os.path.join(d, "cover.jpg")
            if not os.path.exists(cover):
                fetch(c, cover, "getCoverArt", id=album["coverArt"], size=600)
        except Exception:
            cover = None  # music without a cover is still music
    album["cover"] = cover
    album["dir"] = d
    album["downloaded"] = int(time.time())
    tmp = os.path.join(d, "album.json.part")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(album, f, ensure_ascii=False)
    os.replace(tmp, os.path.join(d, "album.json"))
    out("DONE", album_id, total)


def cmd_rm(album_id):
    d = album_dir(album_id)
    if os.path.isdir(d):
        shutil.rmtree(d)
    out("REMOVED", album_id)


def cmd_coverlist():
    for size in ("200", "640"):
        d = os.path.join(COVERS, size)
        if os.path.isdir(d):
            for name in os.listdir(d):
                if name.endswith(".img"):
                    print(size + "/" + name[:-4])
    sys.stdout.flush()


def cmd_covers(keys):
    c = config()

    def one(key):
        m = COVER_KEY.match(key)
        if not m:
            return "FAIL", key
        dest = os.path.join(COVERS, m.group(1), m.group(2) + ".img")
        if not os.path.exists(dest):
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            try:
                fetch(c, dest, "getCoverArt", id=m.group(2), size=m.group(1))
            except Exception:
                return "FAIL", key
        return "OK", key

    # ~1.7 s per request over Tailscale (26-oct): four in flight hide most of the latency.
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for f in concurrent.futures.as_completed([pool.submit(one, k) for k in keys]):
            out(*f.result())     # as each one lands, so the grid fills in progressively


def main(argv):
    try:
        if argv[:1] == ["list"]:
            cmd_list()
        elif len(argv) == 2 and argv[0] == "get":
            cmd_get(argv[1])
        elif len(argv) == 2 and argv[0] == "rm":
            cmd_rm(argv[1])
        elif argv[:1] == ["coverlist"]:
            cmd_coverlist()
        elif len(argv) >= 2 and argv[0] == "covers":
            cmd_covers(argv[1:])
        else:
            out("ERROR", "-", "usage: nd-dl.py list | get <albumId> | rm <albumId> | coverlist | covers <size>/<id>...")
            return 2
    except Exception as e:
        out("ERROR", argv[1] if len(argv) > 1 else "-", str(e).replace("\n", " "))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
