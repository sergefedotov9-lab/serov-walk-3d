"""Build the offline consumer edition and optionally supplement it with open Microsoft footprints."""
import csv, gzip, io, json, math, sys, urllib.request
from pathlib import Path
from shapely.geometry import shape, Polygon, LineString, box, mapping
from shapely.ops import transform
from shapely.strtree import STRtree

P=Path(sys.argv[1])
OUT=Path(sys.argv[2])
OUT.mkdir(parents=True,exist_ok=True)
S,W,N,E=59.598,60.558,59.613,60.589
LAT,LON=59.60554,60.57373
INDEX="https://bfppub.blob.core.windows.net/%24web/2026-11-12/dataset-links.csv"
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"SerovWalk3D offline build"}),timeout=120)
def quad(lat,lon):
    x=int((lon+180)/360*512)
    y=int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*512)
    return "".join(str(((x>>i)&1)+2*((y>>i)&1)) for i in range(8,-1,-1))
def metric(g):
    return transform(lambda x,y: ((x-LON)*56463,(y-LAT)*111420),g)
def geom(el):
    return [(v["lon"],v["lat"]) for v in el.get("geometry",[]) if "lon" in v and "lat" in v]

raw=json.loads((P/"data/serov_center_osm.json").read_text())
obstacles=[]
for el in raw["elements"]:
    t=el.get("tags",{}); pts=geom(el)
    if t.get("building") not in (None,"no") and len(pts)>=4 and pts[0]==pts[-1]:
        g=metric(Polygon(pts))
        if g.is_valid: obstacles.append(g.buffer(1.0))
    elif t.get("highway") and len(pts)>=2:
        obstacles.append(metric(LineString(pts)).buffer(5))
    elif t.get("natural")=="water" and len(pts)>=4 and pts[0]==pts[-1]:
        g=metric(Polygon(pts))
        if g.is_valid: obstacles.append(g)
tree=STRtree(obstacles)
bounds=box(W,S,E,N)
keys={quad(lat,lon) for lat in (S,N) for lon in (W,E)}
features=[]; report={"quadkeys":sorted(keys),"candidate_count":0,"added":0,"height_estimates":0,"status":"not_available"}
try:
    with get(INDEX) as r:
        rows=list(csv.DictReader(io.TextIOWrapper(r,encoding="utf-8-sig")))
    selected=[]
    for row in rows:
        loc=str(row.get("Location","")).lower()
        key=str(row.get("QuadKey","")).zfill(9)
        if "russia" in loc and key in keys:
            selected.append(row["Url"])
    if not selected: raise RuntimeError("No matching Microsoft Russia tile in index")
    seen=set()
    for url in sorted(set(selected)):
        with get(url) as r, gzip.GzipFile(fileobj=r) as gz:
            for line in gz:
                f=json.loads(line); g=shape(f["geometry"])
                if g.geom_type!="Polygon" or not g.is_valid or len(g.interiors) or not bounds.covers(g): continue
                m=metric(g)
                if m.area<12 or m.area>5000: continue
                report["candidate_count"]+=1
                if len(tree.query(m,predicate="intersects")): continue
                k=g.wkb
                if k in seen: continue
                seen.add(k)
                props=f.get("properties") or {}
                confidence=props.get("confidence")
                if isinstance(confidence,(int,float)) and 0<=confidence<0.7: continue
                tags={"building":"yes","source":"Microsoft Global ML Building Footprints"}
                h=props.get("height")
                if isinstance(h,(int,float)) and 2.5<=h<=100:
                    tags["height"]=round(h,2)
                    report["height_estimates"]+=1
                features.append({"type":"Feature","geometry":mapping(g),"properties":tags})
    # Remove overlaps among the supplemental polygons as well.
    accepted=[]
    if features:
        gs=[shape(f["geometry"]) for f in features]
        st=STRtree(gs)
        keep=set()
        for i in sorted(range(len(gs)),key=lambda i:(-gs[i].area,i)):
            if any(int(j) in keep for j in st.query(gs[i],predicate="intersects")): continue
            keep.add(i)
            accepted.append(features[i])
        features=accepted
    report["added"]=len(features)
    report["height_estimates"]=sum("height" in f["properties"] for f in features)
    report["status"]="integrated" if features else "no_nonoverlapping_candidates"
except Exception as exc:
    features=[]
    report.update(status="unavailable",error=str(exc),added=0,height_estimates=0)
(OUT/"microsoft-report.json").write_text(json.dumps(report,indent=2))
(P/"data/microsoft_buildings.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features},separators=(",",":")))
credit=P/"data/ATTRIBUTION.txt"
if features:
    with credit.open("a") as f: f.write("\nMicrosoft Global ML Building Footprints — CDLA Permissive 2.0\nhttps://github.com/microsoft/GlobalMLBuildingFootprints\nhttps://cdla.dev/permissive-2-0/\nSatellite-derived outlines and heights are estimates, not surveys.\n")

f=P/"scripts/main.gd"
s=f.read_text()
a=s.index("    if FileAccess.file_exists(TERRAIN_CACHE):",s.index("func _ready()"))
b=s.index("\nfunc setup_scene()",a)
s=s[:a]+'''    setup_scene()
    setup_ui()
    if builder.terrain == null:
        status.text = "Не удалось открыть встроенный рельеф."
        return
    var bundled: Dictionary = LOADER.parse_overpass_json(FileAccess.get_file_as_string("res://data/serov_center_osm.json"))
    if not valid_map(bundled):
        status.text = "Не удалось открыть встроенный город."
        return
    var supplemental: Dictionary = LOADER.parse_geojson(FileAccess.get_file_as_string("res://data/microsoft_buildings.geojson"))
    for building in supplemental.get("buildings",[]):
        building["height_source"] = "Microsoft estimated height" if building.get("height_source","") == "OSM height" else "estimated"
        bundled.buildings.append(building)
    apply_map(bundled,"Серов · Северный Урал")
    hide_menu()
'''+s[b:]
# Keep attribution accessible; remove developer buttons and source readouts from consumer UI.
lines=s.splitlines()
remove=["Карта: центр","Карта: город","Импорт карты","Тестовая сцена","Импорт рельефа","Убрать рельеф","Спутник · Это Место","Топокарта · Это Место","Источники DEM"]
s="\n".join(line for line in lines if not ("make_button(grid," in line and any(x in line for x in remove)))+"\n"
anchor='    var close := make_button(grid,"Гулять",hide_menu)'
assert anchor in s
s=s.replace(anchor,'    make_button(grid,"Об игре",func(): status.text = FileAccess.get_file_as_string("res://data/ATTRIBUTION.txt"))\n'+anchor)
s=s.replace('    source_label.text = data_source','    source_label.text = "Серов · Северный Урал"')
a=s.index('    status.text = "%d зданий')
b=s.index("    show_menu()",a)
s=s[:a]+'    status.text = "Свободная прогулка по центру города."\n'+s[b:]
s=s.replace('    http = HTTPRequest.new()\n    http.timeout = 70.0\n    http.request_completed.connect(request_complete)\n    add_child(http)\n','')
f.write_text(s)
print("UNIFIED_OFFLINE_READY",json.dumps(report))
