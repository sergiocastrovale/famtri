#!/usr/bin/env python3
"""Sync named people's portraits from Immich into images/<key>.jpg.

Environment:
  IMMICH_URL      e.g. http://127.0.0.1:2283  (default)
  IMMICH_API_KEY  read-only API key (never stored here)

Usage (fictional example names — replace with your own):
  python3 -I immich_sync.py --list
  python3 -I immich_sync.py --map "Ines=p-ines" --map "Duarte=p-duarte" --map "Rui=p-rui"
  python3 -I immich_sync.py --map "Ines=p-ines" --map "Rui=p-rui" --all   # sync every --map given
  python3 -I immich_sync.py --map "Avo paterno=p-avo" --images images
  python3 -I immich_sync.py --asset <asset-id> --out p-avo --crop x1,y1,x2,y2

`--list` prints Immich person id, name and thumbnail availability.
For people with several photos, the default thumbnail is used unless --asset is given.
"""
import argparse
import io
import json
import os
import sys
import urllib.parse
import urllib.request

BASE = os.environ.get("IMMICH_URL", "http://127.0.0.1:2283").rstrip("/")
KEY = os.environ.get("IMMICH_API_KEY", "").strip()
IMG_DIR = os.path.join(os.getcwd(), "images")  # run from the project root


def api(path, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        BASE + path,
        data=data,
        method=method,
        headers={"x-api-key": KEY, "Accept": "application/json", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def get_bytes(path):
    req = urllib.request.Request(BASE + path, headers={"x-api-key": KEY})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def save_image(key, raw, out_dir):
    from PIL import Image
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.thumbnail((420, 525))
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, key + ".jpg")
    im.save(out, quality=90)
    print(f"  saved {out} ({im.width}x{im.height})")
    return out


def main():
    ap = argparse.ArgumentParser(description="Sync Immich portraits into images/")
    ap.add_argument("--map", action="append", default=[], help="Immich person name=output key (e.g. 'Ines=p-ines')")
    ap.add_argument("--list", action="store_true", help="list Immich people")
    ap.add_argument("--asset", help="Immich asset id (for --out crop)")
    ap.add_argument("--out", help="output key for --asset")
    ap.add_argument("--crop", help="crop fractions/percent x1,y1,x2,y2 or 'auto' with --asset")
    ap.add_argument("--images", default=IMG_DIR, help="images directory (default: project images/)")
    ap.add_argument("--list-assets", metavar="NAME", help="list assets for a named Immich person")
    a = ap.parse_args()

    if not KEY:
        sys.exit("IMMICH_API_KEY is not set. Export it in the shell, e.g. export IMMICH_API_KEY=...")

    if a.list:
        d = api("/api/people")
        people = d.get("people", d) if isinstance(d, dict) else d
        for p in people:
            if p.get("name"):
                print(f"{p.get('id')}\t{p.get('name')}\tthumbnail={p.get('thumbnailPath')}")
        return

    if a.list_assets:
        d = api("/api/people")
        people = d.get("people", d) if isinstance(d, dict) else d
        pid = next((p["id"] for p in people if p.get("name") == a.list_assets), None)
        if not pid:
            sys.exit("person not found")
        res = api("/api/search/metadata", "POST", {"personIds": [pid], "size": 30})
        for it in res.get("assets", {}).get("items", []):
            print(it.get("id"), it.get("originalFileName"), (it.get("fileCreatedAt") or "")[:10])
        return

    if a.asset:
        if not a.out:
            sys.exit("--asset requires --out <key>")
        raw = get_bytes(f"/api/assets/{a.asset}/thumbnail?size=preview")
        if a.crop and a.crop != "auto":
            from PIL import Image
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            w, h = im.size
            x1, y1, x2, y2 = [float(v) for v in a.crop.split(",")]
            c = im.crop((int(w * x1), int(h * y1), int(w * x2), int(h * y2)))
            b = io.BytesIO(); c.save(b, "JPEG", quality=92)
            raw = b.getvalue()
        save_image(a.out, raw, a.images)
        return

    if not a.map:
        sys.exit("No --map given. Use --list to inspect names, or --map 'Name=key'.")

    d = api("/api/people")
    people = d.get("people", d) if isinstance(d, dict) else d
    by_name = {p.get("name"): p for p in people if p.get("name")}
    for spec in a.map:
        if "=" not in spec:
            sys.exit(f"bad --map {spec!r}; use Name=key")
        name, key = spec.split("=", 1)
        p = by_name.get(name)
        if not p:
            print(f"! person {name!r} not found in Immich (try --list)")
            continue
        try:
            raw = get_bytes(f"/api/people/{p['id']}/thumbnail")
            save_image(key, raw, a.images)
        except Exception as e:
            print(f"! error for {name}: {e}")


if __name__ == "__main__":
    main()
