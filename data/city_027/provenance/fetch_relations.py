"""Resolve incomplete OSM multipolygons that intersect an already cached city map."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib,json,time,urllib.error,urllib.request
ROOT=Path(__file__).parent
manifest_path=ROOT/"sources.json"
manifest=json.loads(manifest_path.read_text())
audit=json.loads((ROOT/"output"/"serov_city_audit.json").read_text())
ids=[item["relation"] for item in audit["unresolved_area_relations"] if item["reason"]=="missing member geometry"]
def run(id):
 filename=f"relation-{id}.json"
 path=ROOT/"cache"/filename
 url=f"https://api.openstreetmap.org/api/0.6/relation/{id}/full.json"
 if not path.exists():
  for attempt in range(3):
   try:
    req=urllib.request.Request(url,headers={"User-Agent":"SerovWalk3D map geometry import"})
    with urllib.request.urlopen(req,timeout=30) as resp: raw=resp.read()
    data=json.loads(raw)
    if not any(x["type"]=="relation" and x["id"]==id for x in data["elements"]):raise ValueError("Invalid relation response")
    path.write_bytes(raw)
    break
   except (ValueError,urllib.error.URLError,TimeoutError) as err:
    if attempt==2:
     print(f"{id}: {err}",flush=True);return None
    time.sleep(2**attempt)
 print(f"{id}: {path.stat().st_size:,} bytes",flush=True)
 return {"relation":id,"path":filename,"url":url,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
with ThreadPoolExecutor(max_workers=2) as pool:
 recorded={x["relation"]:x for x in manifest.get("supplemental_relations",[])}
 for item in pool.map(run,sorted(set(ids))):
  if item is not None:recorded[item["relation"]]=item
manifest["supplemental_relations"]=list(recorded.values())
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
