"""Download every page image of one Archeevo archive unit (e.g. a parish register).
Usage: python3 -I archeevo_book.py <description-id> <out-dir> [--base https://archeevo.amap.pt/api] [--pages 100-120 | --every 20]
--pages reads part of a book; --every 20 takes samples, to find the year before reading.
Works on any archive running Archeevo (AMAP Guimarães, many Portuguese district archives)."""
import json,sys,os,time,urllib.request,urllib.parse
did,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True)
base=sys.argv[sys.argv.index("--base")+1] if "--base" in sys.argv else "https://archeevo.amap.pt/api"
d=json.load(urllib.request.urlopen(f"{base}/descriptions/{did}/digitalobjects",timeout=60))
files=[f for o in d for f in o["Files"]]
print(did,len(files),"files",flush=True)
arg=lambda k: sys.argv[sys.argv.index(k)+1] if k in sys.argv else None
lo,hi=(int(x) for x in (arg("--pages") or f"1-{len(files)}").split("-")); step=int(arg("--every") or 1)
for i,f in enumerate(files,1):
    if not lo<=i<=hi or (i-lo)%step: continue
    p=f"{out}/{i:03d}.jpg"
    if os.path.exists(p) and os.path.getsize(p)>10000: continue
    u=f"{base}/storage/storageobject?objectId="+urllib.parse.quote(f["DisseminationURL"],safe="")
    for t in range(3):
        try:
            open(p,"wb").write(urllib.request.urlopen(u,timeout=90).read()); break
        except Exception as e: time.sleep(5)
    time.sleep(0.4)
print("done",out,flush=True)
