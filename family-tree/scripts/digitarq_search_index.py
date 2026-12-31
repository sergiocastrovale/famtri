#!/usr/bin/env python3
"""Download Digitarq pages and build labelled contact sheets for reading an index.

Example (baptisms 1855-1875 of some parish, last pages by index):
  python3 -I digitarq_search_index.py <doc-id> books/my_parish_idx --start 170 --end 181 --per-sheet 12
  python3 -I digitarq_search_index.py <doc-id> books/x --pages-last 10 --per-sheet 12

Options:
  --start N --end M   page range (1-based)
  --pages-last K      only the last K pages of the book (often where the index is)
  --per-sheet N       pages per contact sheet (default 12, 4 columns)
  --thumb             download small thumbnails instead of full pages
  --ocr-term WORD     optional: run tesseract OCR on downloaded pages (if installed) and print pages matching
  --delay S           politeness delay (default 0.6s)
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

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
                time.sleep(4 * (attempt + 1))
            else:
                raise
    raise RuntimeError(url)


def get_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
            else:
                raise
    raise RuntimeError(url)


def list_files(doc_id, delay):
    first = get_json(f"{BASE}/rdigital/{doc_id}?fromIndex=0&max=50")
    total = first.get("total", 0)
    files = list(first.get("results") or [])
    while len(files) < total:
        time.sleep(delay)
        batch = get_json(f"{BASE}/rdigital/{doc_id}?fromIndex={len(files)}&max=50")
        if not batch.get("results"):
            break
        files.extend(batch["results"])
    return files


def build_sheets(files, out_dir, per_sheet=12, cols=4, label_fn=None):
    from PIL import Image, ImageDraw
    if not files:
        return []
    rows = (per_sheet + cols - 1) // cols
    TW, TH = 420, 340
    sheets = []
    for si in range(0, len(files), per_sheet):
        batch = files[si:si + per_sheet]
        sheet = Image.new("RGB", (cols * TW, rows * TH), (245, 241, 232))
        d = ImageDraw.Draw(sheet)
        for i, f in enumerate(batch):
            r, c = divmod(i, cols)
            p = os.path.join(out_dir, f["fname"])
            if not os.path.exists(p) or os.path.getsize(p) < 1000:
                continue
            im = Image.open(p).convert("RGB")
            im.thumbnail((TW - 6, TH - 18))
            sheet.paste(im, (c * TW + 3, r * TH + 16))
            d.text((c * TW + 4, r * TH + 2), os.path.splitext(f["fname"])[0], fill=(160, 20, 20))
        out = os.path.join(out_dir, f"sheet_{si // per_sheet + 1:02d}.jpg")
        sheet.save(out, quality=86)
        sheets.append(out)
        print(f"  sheet: {out}", flush=True)
    return sheets


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("doc_id")
    ap.add_argument("out_dir")
    ap.add_argument("--start", type=int)
    ap.add_argument("--end", type=int)
    ap.add_argument("--pages-last", type=int, default=0)
    ap.add_argument("--per-sheet", type=int, default=12)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--thumb", action="store_true")
    ap.add_argument("--ocr-term", help="optional OCR search term")
    ap.add_argument("--delay", type=float, default=0.6)
    a = ap.parse_args()

    os.makedirs(a.out_dir, exist_ok=True)
    print(f"Listing {a.doc_id} ...", flush=True)
    allf = list_files(a.doc_id, a.delay)
    total = len(allf)
    start = a.start or 1
    end = a.end or total
    if a.pages_last:
        start = max(1, total - a.pages_last + 1)
        end = total
    start = max(1, start)
    end = min(total, end)
    print(f"{total} pages; range {start}..{end}", flush=True)

    downloaded = []
    for idx in range(start, end + 1):
        f = allf[idx - 1]
        fid = f["id"]
        name = f.get("name") or f"{idx:03d}.jpg"
        fname = f"{idx:03d}_{name}"
        out = os.path.join(a.out_dir, fname)
        if not (os.path.exists(out) and os.path.getsize(out) > 1000):
            ep = (f"{BASE}/rdigital/thumb?fileId={fid}" if a.thumb else f"{BASE}/rdigital/dissemination?fileId={fid}")
            data = get_bytes(ep)
            open(out, "wb").write(data)
            time.sleep(a.delay)
        downloaded.append({"idx": idx, "fname": fname, "path": out})
    print(f"downloaded {len(downloaded)} pages into {a.out_dir}")

    sheets = build_sheets(downloaded, a.out_dir, a.per_sheet, a.cols)
    print(f"{len(sheets)} contact sheet(s) generated")

    if a.ocr_term:
        if not shutil.which("tesseract"):
            print("tesseract not installed; skipping OCR")
            return
        term = a.ocr_term.lower()
        for f in downloaded:
            try:
                out = subprocess.check_output(["tesseract", f["path"], "stdout", "-l", "por+eng"], stderr=subprocess.DEVNULL, timeout=30).decode("utf-8", "ignore").lower()
                if term in out:
                    print("OCR MATCH:", f["fname"])
            except Exception:
                pass


if __name__ == "__main__":
    main()
