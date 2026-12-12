"""Reproducibly fetch the Serov place=city bounding rectangle using OSM API 0.6."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import hashlib, json, time, urllib.error, urllib.parse, urllib.request
EXTENT=(60.4304676,59.5641516,60.7222083,59.6630965)
API="https://api.openstreetmap.org/api/0.6/map.json"
CACHE=Path(__file__).parent/"cache"
CACHE.mkdir(exist_ok=True)
def four(b):
    w,s,e,n=b; x=(w+e)/2; y=(s+n)/2
    return [(w,s,x,y),(x,s,e,y),(w,y,x,n),(x,y,e,n)]
def key(b):return ",".join(f"{n:.8f}" for n in b)
def get(b,depth=0):
    q=key(b)
    path=CACHE/("osm-"+hashlib.sha256(q.encode()).hexdigest()[:14]+".json")
    url=API+"?"+urllib.parse.urlencode({"bbox":q})
    if not path.exists():
        for attempt in range(3):
            try:
                req=urllib.request.Request(url,headers={"User-Agent":"SerovWalk3D game map geometry import (public OSM data; limited 2 parallel requests)"})
                with urllib.request.urlopen(req,timeout=85) as r: binary=r.read()
                result=json.loads(binary)
                if not isinstance(result.get("elements"),list):raise ValueError("Invalid OSM API response")
                path.with_suffix(".tmp").write_bytes(binary)
                path.with_suffix(".tmp").replace(path)
                break
            except urllib.error.HTTPError as e:
                if e.code==400 and depth<3:
                    body=e.read().decode(errors="replace")
                    if "nodes" not in body.lower():raise
                    print(f"{q}: split ({body[:130]})",flush=True)
                    return sum([get(part,depth+1) for part in four(b)],[])
                if attempt==2 or e.code not in (429, 500,502,503,504):raise
                time.sleep(2**(attempt+1))
            except (TimeoutError,urllib.error.URLError):
                if attempt==2:raise
                time.sleep(2**(attempt+1))
    elements=json.loads(path.read_text())["elements"]
    print(f"{q}: {len(elements):,} elements",flush=True)
    return [{"path":path.name,"bbox":q,"elements":len(elements),"url":url,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}]
if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=2) as pool:
        tiles=sum(pool.map(get,four(EXTENT)),[])
    (CACHE.parent/"sources.json").write_text(json.dumps({"bbox":EXTENT,"copyright":"© OpenStreetMap contributors; ODbL 1.0; https://www.openstreetmap.org/copyright","tiles":tiles},indent=2)+"\n")
