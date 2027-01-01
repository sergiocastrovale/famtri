"""Download every page image of one Archeevo archive unit (e.g. a parish register).
Usage: python3 -I archeevo_book.py <description-id> <out-dir> [--base https://archeevo.amap.pt/api] [--pages 100-120 | --every 20]
--pages reads part of a book; --every 20 takes samples, to find the year before reading.
Cut-off files are fetched again. The last line lists the pages that could not be fetched: run the same command again until there are none.
Works on any archive running Archeevo (AMAP Guimarães, many Portuguese district archives)."""
import json,sys,os,time,urllib.request,urllib.parse
did,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True)
base=sys.argv[sys.argv.index("--base")+1] if "--base" in sys.argv else "https://archeevo.amap.pt/api"
d=json.load(urllib.request.urlopen(f"{base}/descriptions/{did}/digitalobjects",timeout=60))
files=[f for o in d for f in o["Files"]]
print(did,len(files),"files",flush=True)
arg=lambda k: sys.argv[sys.argv.index(k)+1] if k in sys.argv else None
lo,hi=(int(x) for x in (arg("--pages") or f"1-{len(files)}").split("-")); step=int(arg("--every") or 1)
def whole(p):
    """True for a complete JPEG: a download that was cut off has no end marker."""
    if not os.path.exists(p) or os.path.getsize(p)<10000: return False
    with open(p,"rb") as h: h.seek(-64,2); return b"\xff\xd9" in h.read()
lost=[]
for i,f in enumerate(files,1):
    if not lo<=i<=hi or (i-lo)%step: continue
    p=f"{out}/{i:03d}.jpg"
    if whole(p): continue
    u=f"{base}/storage/storageobject?objectId="+urllib.parse.quote(f["DisseminationURL"],safe="")
    for t in range(4):
        try:
            b=urllib.request.urlopen(u,timeout=90).read()
            with open(p,"wb") as h: h.write(b)
            if whole(p): break
        except Exception as e: pass
        time.sleep(5*(t+1))
    else: lost.append(i)
    time.sleep(0.4)
print("done",out,f"MISSING: {lost}" if lost else "no pages missing",flush=True)
if lost: sys.exit(1)
