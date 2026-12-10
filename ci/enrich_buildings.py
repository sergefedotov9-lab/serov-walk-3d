"""Conservative Overture enrichment: keep existing OSM geometry and known height/levels."""
import json,sys,math,subprocess
from pathlib import Path
from shapely.geometry import Polygon,shape
from shapely.strtree import STRtree
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
report={"status":"unavailable","matched":0,"height_added":0,"levels_added":0}
target=out/"overture-building-input.geojson"
try:
    subprocess.run(["overturemaps","download","--bbox=60.558,59.598,60.589,59.613","-f","geojson","--type=building","-o",str(target)],check=True,timeout=240)
    features=json.loads(target.read_text())["features"]
    shapes=[]; props=[]
    for f in features:
        g=shape(f["geometry"])
        if g.geom_type!="Polygon" or not g.is_valid or g.area<=0: continue
        shapes.append(g); props.append(f.get("properties") or {})
    if not shapes: raise ValueError("No valid Overture buildings")
    index=STRtree(shapes)
    file=p/"data/serov_center_osm.json"
    raw=json.loads(file.read_text())
    changes=[]
    for el in raw["elements"]:
        t=el.get("tags",{})
        if t.get("building") in (None,"no") or t.get("height") or t.get("building:levels"): continue
        pts=[(v["lon"],v["lat"]) for v in el.get("geometry",[]) if "lon" in v and "lat" in v]
        if len(pts)<4 or pts[0]!=pts[-1]: continue
        g=Polygon(pts)
        if not g.is_valid or g.area<=0: continue
        candidates=[]
        for i in index.query(g,predicate="intersects"):
            other=shapes[int(i)]
            score=g.intersection(other).area/g.union(other).area
            if score>=0.85: candidates.append((score,int(i)))
        if not candidates: continue
        candidates.sort(reverse=True)
        if len(candidates)>1 and candidates[0][0]-candidates[1][0]<0.05: continue
        score,i=candidates[0]; a=props[i]
        report["matched"]+=1
        h=a.get("height"); n=a.get("num_floors")
        if isinstance(h,(int,float)) and not isinstance(h,bool) and math.isfinite(h) and 2.0<=h<=100:
            t["height"]=round(h,2)
            report["height_added"]+=1
        elif isinstance(n,(int,float)) and not isinstance(n,bool) and math.isfinite(n) and 1<=n<=30:
            t["building:levels"]=int(n)
            report["levels_added"]+=1
        else: continue
        t["serov:height_source"]="Overture Maps (source/accuracy varies)"
        changes.append({"osm_id":el["id"],"overture_id":a.get("id"),"overlap":round(score,4),"height":t.get("height"),"levels":t.get("building:levels"),"sources":a.get("sources")})
    file.write_text(json.dumps(raw,ensure_ascii=False,separators=(",",":")))
    (p/"data/overture-height-provenance.json").write_text(json.dumps(changes,ensure_ascii=False,indent=2))
    report["status"]="processed"
    report["candidate_count"]=len(shapes)
    with (p/"data/ATTRIBUTION.txt").open("a") as f:
        f.write("\nOverture Maps buildings, ODbL: https://docs.overturemaps.org/attribution/ ; height provenance in data/overture-height-provenance.json. Heights/levels may be estimated.\n")
except Exception as exc:
    report["error"]=str(exc)
(out/"overture-report.json").write_text(json.dumps(report,indent=2))
print("OVERTURE_REPORT",json.dumps(report),flush=True)
