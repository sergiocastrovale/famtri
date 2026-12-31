#!/usr/bin/env python3
"""Download page images of one Digitarq v2 archive unit (ADVRL, ADVCT, TT, etc.).

Usage:
  python3 -I digitarq_book.py <doc-id> <out-dir> [--start 1] [--end N] [--delay 0.8] [--thumb]

Example (pages 60 to 80 of some unit — replace with your own doc-id):
  python3 -I digitarq_book.py <doc-id> books/my_book --start 60 --end 80

Polite rate limiting prevents HTTP 429; already-downloaded files > 5 KB are skipped.
"""
import json, os, sys, time, urllib.request, urllib.error

BASE = "https://digitarq.arquivos.pt/api"
UA = "Mozilla/5.0 (compatible; family-tree-local-research/1.0)"


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 4 * (attempt + 1)
                print(f"429 rate-limit, sleeping {wait}s...", flush=True)
                time.sleep(wait)
            else:
                raise
    raise RuntimeError(f"Failed JSON fetch: {url}")


def get_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 5 * (attempt + 1)
                print(f"429 rate-limit, sleeping {wait}s...", flush=True)
                time.sleep(wait)
            elif e.code >= 500:
                time.sleep(3)
            else:
                raise
    raise RuntimeError(f"Failed download: {url}")


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    doc_id, out = sys.argv[1], sys.argv[2]
    args = sys.argv[3:]
    start = int(args[args.index("--start") + 1]) if "--start" in args else 1
    end = int(args[args.index("--end") + 1]) if "--end" in args else None
    delay = float(args[args.index("--delay") + 1]) if "--delay" in args else 0.9
    use_thumb = "--thumb" in args
    os.makedirs(out, exist_ok=True)

    # Fetch file list in pages of 50
    first = get_json(f"{BASE}/rdigital/{doc_id}?fromIndex=0&max=50")
    total = first.get("total", 0)
    files = list(first.get("results") or [])
    while len(files) < total:
        time.sleep(delay)
        nxt = get_json(f"{BASE}/rdigital/{doc_id}?fromIndex={len(files)}&max=50")
        batch = nxt.get("results") or []
        if not batch:
            break
        files.extend(batch)

    if end is None or end > len(files):
        end = len(files)
    print(f"{doc_id}: {len(files)} files total; downloading pages {start}..{end}", flush=True)

    for idx in range(start, end + 1):
        f = files[idx - 1]
        fid = f["id"]
        name = f.get("name") or f"{idx:03d}.jpg"
        p = os.path.join(out, f"{idx:03d}_{name}")
        if os.path.exists(p) and os.path.getsize(p) > 5000:
            continue
        ep = f"{BASE}/rdigital/thumb?fileId={fid}" if use_thumb else f"{BASE}/rdigital/dissemination?fileId={fid}"
        data = get_bytes(ep)
        open(p, "wb").write(data)
        print(f"  saved {idx:03d}/{end}: {len(data)} bytes ({name})", flush=True)
        time.sleep(delay)
    print("done", out, flush=True)


if __name__ == "__main__":
    main()
