"""Pack complete geographic reference; make a legacy Godot-compatible subset.

The GeoJSON retains all layers, multipolygons and holes. The Overpass-shaped
file is what GeoDataLoader.parse_overpass_json consumes. The old runtime may not
draw all layers. Companion source audit reports what the import cannot render.
"""
import json,gzip,math,zipfile
from collections import Counter,defaultdict
from pathlib import Path
from shapely import constrained_delaunay_triangles
from shapely.geometry import shape, Point
ROOT=Path(__file__).parent
OUTPUT=ROOT/"output"
src=json.loads((OUTPUT/"serov_city.geojson").read_bytes())
counts=Counter()
degraded=[]
elems=[]
seq=-6553600
used=set()
index=defaultdict(list)
dims=500
def new_id():
 global seq
 seq-=1
 return seq
def emit(id, t, geom, props):
 if (t,id) in used:raise ValueError((t,id))
 used.add((t,id))
 tags=dict(props["tags"])
 tags["serov:layer"]=props["layer"]
 if props["osm_type"]=="relation" or id!=props["osm_id"]:tags["serov:source_id"]=f"{props['osm_type']}/{props['osm_id']}"
 if props["layer"]=="pavement":
  tags["highway"]="pedestrian"
  tags["area"]="yes"
 if t=="node":
  pts=[geom.coords[0]]
  item={"type":t,"id":id,"lon":pts[0][0],"lat":pts[0][1],"tags":tags}
 else:
  pts=list(geom.coords) if geom.geom_type=="LineString" else list(geom.exterior.coords)
  item={"type":t,"id":id,"geometry":[{"lon":p[0],"lat":p[1]} for p in pts],"tags":tags}
 itemnum=len(elems)
 elems.append(item)
 xs=[(p[0]-60.57373)*56463 for p in pts]
 zs=[(59.60554-p[1])*111420 for p in pts]
 for x in range(math.floor(min(xs)/dims),math.floor(max(xs)/dims)+1):
  for z in range(math.floor(min(zs)/dims),math.floor(max(zs)/dims)+1):
   index[f"{x},{z}"].append(itemnum)
 counts[props["layer"]]+=1
for f in src["features"]:
 props=f["properties"]
 g=shape(f["geometry"])
 if g.geom_type=="Point":
  emit(props["osm_id"],"node",g,props)
  continue
 primary=props["osm_id"] if props["osm_type"]=="way" else None
 parts=list(g.geoms) if g.geom_type in {"MultiLineString","MultiPolygon"} else [g]
 for part in parts:
  if part.geom_type=="Polygon" and part.interiors:
   if props["layer"]=="building":
    degraded.append({"feature":f["id"],"reason":"Godot legacy importer does not support building holes; outer shell used only in compatible dataset"})
    from shapely.geometry import Polygon
    part=Polygon(part.exterior)
   else:
    triangles=list(constrained_delaunay_triangles(part).geoms)
    for t in triangles:
     emit(new_id(),"way",t,props)
    continue
  emit(primary if primary is not None else new_id(),"way",part,props)
  primary=None
for id in (92665178,92833049):
 assert ("way",id) in used,f"Missing landmark {id}"
 found=next(w for w in elems if w["type"]=="way" and w["id"]==id)
 assert found["tags"]["serov:layer"]=="building" and len(found["geometry"])>=4
def save(name,data):
 raw=json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n"
 (OUTPUT/name).write_text(raw)
 return len(raw)
n=save("serov_city_osm.json",{"version":0.6,"generator":"serov-walk OpenStreetMap geometry pack","copyright":src["copyright"],"extent":src["bbox"],"elements":elems})
save("serov_city_cell_index.json",{"projection":"x=(lon−60.57373)×56463, z=(59.60554−lat)×111420","cell_size_m":dims,"record_location":"serov_city_osm.json#elements","cells":index})
save("serov_city_engine_audit.json",{"legacy_engine_records_by_type":counts,"wall_geometry_adjustments":degraded,"landmark_way_ids":[92665178,92833049],"indexing":"Bounding-box assignment; deduplicate element array indices when reading multiple cells."})
with zipfile.ZipFile(OUTPUT/"serov-city-geodata.zip","w",zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 for name in ("serov_city_osm.json","serov_city_cell_index.json","serov_city_engine_audit.json","serov_city_audit.json","serov_city_place_boundary.geojson"):
  z.write(OUTPUT/name,name)
 for name in ("sources.json","README.md","fetch_serov.py","fetch_relations.py","build_serov.py","pack_godot.py"):
  z.write(ROOT/name,"provenance/"+name)
with gzip.open(OUTPUT/"serov_city.geojson.gz","wb",compresslevel=7) as f:
 f.write((OUTPUT/"serov_city.geojson").read_bytes())
print(f"{len(elems):,} engine-compatible records; {len(index):,} cells; {n:,} JSON characters")
