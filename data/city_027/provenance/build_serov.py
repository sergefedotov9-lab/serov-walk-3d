"""Pack authenticated OSM API tiles into city data. No nearby proprietary map imagery."""
import collections
import hashlib
import json
from pathlib import Path
from shapely import constrained_delaunay_triangles, make_valid
from shapely.geometry import LineString, Point, Polygon, box, mapping
from shapely.ops import polygonize_full, unary_union

ROOT=Path(__file__).parent
manifest=json.loads((ROOT/"sources.json").read_text())
bbox=box(*manifest["bbox"])
out=ROOT/"output"
out.mkdir(exist_ok=True)
original=ROOT.parent/"serov-map-audit"/"Serov3D-Godot-0.20"/"data"
db={}
for tile in manifest["tiles"]+manifest.get("supplemental_relations",[]):
 raw=(ROOT/"cache"/tile["path"]).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=tile["sha256"]: raise ValueError(f"Hash mismatch: {tile['path']}")
 for e in json.loads(raw)["elements"]:
  key=(e["type"],e["id"])
  if key not in db or e.get("version",0)>db[key].get("version",0): db[key]=e
  elif e.get("version")==db[key].get("version") and e!=db[key]: raise ValueError(f"OSM same-version conflict: {key}")
nodes={i:(float(e["lon"]),float(e["lat"])) for (t,i),e in db.items() if t=="node"}
ways={i:e for (t,i),e in db.items() if t=="way"}
rels={i:e for (t,i),e in db.items() if t=="relation"}
ls={i:LineString([nodes[n] for n in e["nodes"]]) for i,e in ways.items() if len(e["nodes"])>=2 and all(n in nodes for n in e["nodes"])}
missing=len(ways)-len(ls)
if missing:raise ValueError(f"Incomplete way geometry: {missing}")
counts=collections.Counter()
features=[]
member_shells=set()
unresolved=[]
def pieces(geom,types):
 if geom.is_empty:return
 if geom.geom_type in types:yield geom
 elif hasattr(geom,"geoms"):
  for g in geom.geoms:yield from pieces(g,types)
def category(t,closed=False):
 if "building" in t and t["building"]!="no" and closed:return "building"
 if closed:
  if t.get("natural")=="water" or "water" in t or t.get("landuse") in {"reservoir","basin"}:return "water"
  if t.get("amenity")=="parking" and t.get("parking","surface") not in {"underground","multi-storey","rooftop"}:return "parking"
  if "area:highway" in t or (t.get("highway")=="pedestrian" and t.get("area")=="yes"):return "pavement"
  if t.get("leisure") in {"park","garden","nature_reserve"}:return "park"
  if t.get("natural") in {"wood","scrub","grassland","wetland","sand","beach"} or t.get("landuse") in {"forest","grass","meadow","allotments","recreation_ground","cemetery","farmland","industrial","residential","commercial","retail"}:return "land"
  if t.get("leisure") in {"pitch","playground","sports_centre","stadium","track","ice_rink"}:return "sport"
 if "highway" in t and t.get("area")!="yes":
  return "footway" if t["highway"] in {"footway","path","steps","pedestrian","cycleway","bridleway"} else "road"
 if "railway" in t and t["railway"] in {"rail","light_rail","tram","abandoned","disused","platform"}:return "rail"
 if "waterway" in t and t["waterway"] in {"river","stream","drain","canal","ditch"}:return "waterway"
 if "barrier" in t and t["barrier"] in {"fence","wall","hedge","kerb","chain"}:return "barrier"
 return None
def feature(geom,k,source,id,tags,version):
 features.append({"type":"Feature","id":f"{source}/{id}/{k}","properties":{"source":"openstreetmap","osm_type":source,"osm_id":id,"osm_version":version,"layer":k,"tags":tags},"geometry":mapping(geom)})
 counts[k]+=1
def select_geometry(geom,kind,typescript):
 valid=make_valid(geom) if not geom.is_valid else geom
 parts=list(pieces(valid.intersection(bbox),typescript))
 if not parts:return None
 return unary_union(parts)
for id,r in sorted(rels.items()):
 t=r.get("tags",{})
 if t.get("type")!="multipolygon":continue
 kind=category(t,True)
 if t.get("highway")=="pedestrian":kind="pavement"
 if kind not in {"building","water","parking","pavement","park","land","sport"}:continue
 outer=[m["ref"] for m in r["members"] if m["type"]=="way" and m["role"] in {"","outer"}]
 inner=[m["ref"] for m in r["members"] if m["type"]=="way" and m["role"]=="inner"]
 if not outer or any(i not in ls for i in outer+inner):unresolved.append({"relation":id,"layer":kind,"reason":"missing member geometry"});continue
 shells, cuts, dangles, invalid=polygonize_full([ls[i] for i in outer])
 if shells.is_empty or not (cuts.is_empty and dangles.is_empty and invalid.is_empty):
  unresolved.append({"relation":id,"layer":kind,"reason":"non-closed shell"});continue
 holes, cuts, dangles, invalid=polygonize_full([ls[i] for i in inner])
 if inner and (holes.is_empty or not (cuts.is_empty and dangles.is_empty and invalid.is_empty)):
  unresolved.append({"relation":id,"layer":kind,"reason":"non-closed inner rings"});continue
 shape=select_geometry(unary_union(list(shells.geoms)).difference(unary_union(list(holes.geoms))),kind,{"Polygon"})
 if shape is None:continue
 feature(shape,kind,"relation",id,t,r.get("version"))
 member_shells.update((m,kind) for m in outer)
for id,w in sorted(ways.items()):
 g=ls[id]
 if not g.intersects(bbox):continue
 t=w.get("tags",{})
 closed=w["nodes"][0]==w["nodes"][-1] and len(w["nodes"])>=4
 kind=category(t,closed)
 if not kind or (id,kind) in member_shells:continue
 types={"Polygon"} if kind in {"building","water","parking","pavement","park","land","sport"} else {"LineString"}
 if types=={"Polygon"} and not closed:continue
 geom=select_geometry(Polygon(g.coords) if types=={"Polygon"} else g,kind,types)
 if geom is not None:feature(geom,kind,"way",id,t,w.get("version"))
for (t,id),e in db.items():
 if t!="node":continue
 tags=e.get("tags",{})
 k="point"
 if tags.get("natural")=="tree":k="tree"
 elif tags.get("highway") not in {"street_lamp","crossing","traffic_signals","bus_stop"} and tags.get("amenity") not in {"bench","waste_basket"}:continue
 pt=Point(nodes[id])
 if bbox.covers(pt):feature(pt,k,t,id,tags,e.get("version"))
# GeoJSON retains multipolygons and inner rings. Keep roads and waterways in
# separate semantic layers; widths and bridge deck elevations are not surveyed.
metadata={"bbox":manifest["bbox"],"source":"https://api.openstreetmap.org/api/0.6/map.json","copyright":manifest["copyright"]}
def dump(name,d):
 (out/name).write_text(json.dumps(d,ensure_ascii=False,separators=(",",":"))+"\n")
dump("serov_city.geojson",{"type":"FeatureCollection",**metadata,"features":features})
ext=ways[26300994]; city=make_valid(Polygon(ls[26300994].coords))
if city.is_empty or not city.is_valid:raise ValueError("Invalid city reference ring")
dump("serov_city_place_boundary.geojson",{"type":"Feature","properties":{"osm_type":"way","osm_id":26300994,"tags":ext["tags"],"note":"OSM place=city reference outline; not the municipal district boundary"},"geometry":mapping(city)})
baseline=original/"serov_center_osm.json"
old=json.loads(baseline.read_bytes()) if baseline.exists() else {"elements":[]}
old_count=collections.Counter()
for w in old["elements"]:
 if w["type"]=="way" and w.get("geometry"):
  xy=w["geometry"]
  k=category(w.get("tags",{}),len(xy)>=4 and xy[0]==xy[-1])
  if k:old_count[k]+=1
report={"coverage":{"coordinate_order":"west,south,east,north; WGS84","bbox":manifest["bbox"],"quadrants":len(manifest["tiles"]),"approx_east_west_km":round((manifest["bbox"][2]-manifest["bbox"][0])*56.463,2),"approx_north_south_km":round((manifest["bbox"][3]-manifest["bbox"][1])*111.42,2),"old_terrain_km":[3.21,2.67],"city_osm_outline_way":26300994,"includes_surrounding_area_inside_rectangle":True},"raw_unique":{k:sum(t==k for t,j in db) for k in ("node","way","relation")},"old_map_counts":dict(sorted(old_count.items())),"city_features":dict(sorted(counts.items())),"city_way_coordinates_missing":missing,"unresolved_area_relations":unresolved,"known_limits":["OSM mapping is not a land survey; no road widths, missing objects or local elevations were invented.","The rectangle is not the municipal district; it contains the place=city outline and surroundings.","Building heights missing from OSM remain unknown.","Bridge deck and tunnel elevations are not available.","The old Godot renderer is not optimized for the whole city at once; separately prepare terrain, water and streaming chunks."],**metadata}
(out/"serov_city_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(report,ensure_ascii=False,indent=2))
