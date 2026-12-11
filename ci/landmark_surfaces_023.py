"""Add terrain-conforming landmark surfaces to 0.23 from independent OSM.
User screenshots establish visual targets only; do not extract imagery or coordinates."""
import json,sys,math,urllib.request,urllib.parse
from pathlib import Path
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import triangulate
from shapely.strtree import STRtree
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
data=json.loads((p/"data/serov_center_osm.json").read_text())
LAT,LON=59.60554,60.57373
def xy(v):return ((float(v["lon"])-LON)*56463,(LAT-float(v["lat"]))*111420)
def points(e):return [xy(v) for v in e.get("geometry",[]) if "lon" in v and "lat" in v]
def poly(e):
    c=points(e)
    if len(c)>=4 and c[0]==c[-1]:
        g=Polygon(c)
        if g.is_valid and g.area>0:return g
def lines(e):
    c=points(e)
    if len(c)>=2:return LineString(c)
roads=[];buildings=[];lenina=[];rounds=[]
for e in data["elements"]:
    t=e.get("tags",{})
    if t.get("building") not in (None,"no"):
        g=poly(e)
        if g is not None:buildings.append(g)
    if t.get("highway"):
        g=lines(e)
        if g is None:continue
        roads.append(g)
        if "ленина" in t.get("name","").lower():lenina.append(g)
        if t.get("junction")=="roundabout" and poly(e) is not None:rounds.append((e,poly(e)))
report={"roundabout_surfaces":[],"sports_surfaces":[],"errors":[],"note":"OSM geometry only; surface color and inset estimates inspired by user screenshots. Not surveyed."}
# Request only the missing sports polygons and roundabout ways in the independent map.
query='[out:json][timeout:35];(way["leisure"="pitch"](59.598,60.558,59.613,60.589);way["junction"="roundabout"](59.598,60.558,59.613,60.589););out geom;'
extra=[]
for url in ["https://maps.mail.ru/osm/tools/overpass/api/interpreter","https://overpass-api.de/api/interpreter","https://overpass.kumi.systems/api/interpreter"]:
    try:
        req=urllib.request.Request(url,data=urllib.parse.urlencode({"data":query}).encode(),headers={"User-Agent":"SerovWalk3D/0.23 geographic reference","Content-Type":"application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req,timeout=45) as r:j=json.load(r)
        if j.get("remark") or not isinstance(j.get("elements"),list):raise ValueError("Incomplete OSM response")
        extra=j["elements"];report["source"]=url;break
    except Exception as e:report["errors"].append(str(e))
seen={e["id"] for e,g in rounds}
for e in extra:
    if e.get("tags",{}).get("junction")=="roundabout" and e["id"] not in seen and poly(e) is not None:
        rounds.append((e,poly(e)));seen.add(e["id"])
features=[]
bt=STRtree(buildings)
def near_lenina(g,d=180):return bool(lenina) and min(g.distance(l) for l in lenina)<=d
def add_surface(g,color,offset,kind,osm_id):
    if g.is_empty or not g.is_valid or g.geom_type!="Polygon":return False
    # Subdivide large triangles to follow the terrain. Use only covered triangles.
    triangles=[]
    for tri in triangulate(g):
        if not g.covers(tri):continue
        a,b,c=list(tri.exterior.coords)[:3]
        n=max(1,min(60,math.ceil(max(math.dist(a,b),math.dist(a,c),math.dist(b,c))/3)))
        def pt(i,j):return [round(a[0]+(b[0]-a[0])*i/n+(c[0]-a[0])*j/n,3),round(a[1]+(b[1]-a[1])*i/n+(c[1]-a[1])*j/n,3)]
        for i in range(n):
            for j in range(n-i):
                triangles.append([pt(i,j),pt(i+1,j),pt(i,j+1)])
                if i+j<n-1:triangles.append([pt(i+1,j),pt(i+1,j+1),pt(i,j+1)])
    if not triangles:return False
    features.append({"kind":kind,"osm_id":osm_id,"color":color,"offset":offset,"triangles":triangles})
    return True
# Ring centerline is not the inner curb: conservatively inset by 7 m.
for e,g in rounds:
    if not near_lenina(g,18) or not 150<=g.area<=12000:continue
    island=g.buffer(-7)
    if island.geom_type!="Polygon" or island.area<60 or len(bt.query(island,predicate="intersects")):continue
    if add_surface(island,"667e48",.11,"roundabout_grass",e["id"]):
        report["roundabout_surfaces"].append({"osm_id":e["id"],"area_m2":round(island.area,1),"inset_m":7})
# Sports fields only when explicitly mapped and no buildings intersect.
sports={}
for e in data["elements"]+extra:
    if e.get("tags",{}).get("leisure")=="pitch":sports[e["id"]]=e
for e in sports.values():
    t=e["tags"];g=poly(e)
    if g is None or not near_lenina(g) or not 60<=g.area<=15000 or len(bt.query(g,predicate="intersects")):continue
    sport=t.get("sport","")
    color="446e55" if sport in ("soccer","football") else ("a35f50" if sport in ("basketball","tennis") else "85847a")
    if not add_surface(g,color,.12,"pitch",e["id"]):continue
    report["sports_surfaces"].append({"osm_id":e["id"],"sport":sport,"area_m2":round(g.area,1)})
    # Estimate markings only on a clearly rectangular mapped soccer pitch.
    rect=g.minimum_rotated_rectangle
    if sport not in ("soccer","football") or g.area/rect.area<.9:continue
    a,b,c,d=list(rect.exterior.coords)[:4]
    if math.dist(a,b)<math.dist(b,c):a,b,c,d=b,c,d,a
    length,width=math.dist(a,b),math.dist(a,d)
    if length<20 or width<12:continue
    def q(u,v):return (a[0]+(b[0]-a[0])*u+(d[0]-a[0])*v,a[1]+(b[1]-a[1])*u+(d[1]-a[1])*v)
    outline=Polygon([q(.025,.025),q(.975,.025),q(.975,.975),q(.025,.975)])
    mark=outline.boundary.buffer(.065).intersection(g)
    center=LineString([q(.5,.025),q(.5,.975)]).buffer(.065).intersection(g)
    circle=Point(q(.5,.5)).buffer(min(width*.16,9.15)).boundary.buffer(.065).intersection(g)
    for markgeom in (mark,center,circle):
        for part in ([markgeom] if markgeom.geom_type=="Polygon" else getattr(markgeom,"geoms",[])):
            add_surface(part,"e1e2d9",.145,"estimated_pitch_marking",e["id"])
# The original geometry is not changed. The overlay contains independent attributed shapes.
report["mesh_parts"]=len(features);report["triangles"]=sum(len(x["triangles"]) for x in features)
(p/"data/landmark-surfaces-023.json").write_text(json.dumps(features,separators=(",",":")))
(out/"landmark-report-023.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
(p/"data/landmark-report-023.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
with (p/"data/ATTRIBUTION.txt").open("a") as doc:doc.write("\nLandmark surfaces: © OpenStreetMap contributors (ODbL), estimated visual treatments; https://www.openstreetmap.org/copyright\n")
# Keep the mesh in one node, with no collision or modification of existing city geometry.
(p/"scripts/landmark_surfaces_023.gd").write_text('''extends Node3D

func populate(builder: Node3D) -> void:
    var raw: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://data/landmark-surfaces-023.json"))
    if not raw is Array:
        return
    for part in raw:
        var st := SurfaceTool.new()
        st.begin(Mesh.PRIMITIVE_TRIANGLES)
        for tri in part["triangles"]:
            for pt in tri:
                var position_on_ground: Vector3 = builder.call("on_ground",Vector3(float(pt[0]),0.0,float(pt[1])),float(part["offset"]))
                st.set_normal(Vector3.UP)
                st.add_vertex(position_on_ground)
        var mesh := st.commit()
        if mesh == null:
            continue
        var mat := StandardMaterial3D.new()
        mat.albedo_color=Color.from_string(str(part["color"]),Color.GRAY)
        mat.roughness=0.95
        mat.cull_mode=BaseMaterial3D.CULL_DISABLED
        var node := MeshInstance3D.new()
        node.mesh=mesh
        node.material_override=mat
        node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        add_child(node)
    print("LANDMARK_SURFACES_023 ",get_child_count())
''')
main=p/"scripts/main.gd";s=main.read_text()
anchor='    apply_map(bundled,"Серов · Северный Урал")'
if s.count(anchor)!=1:raise RuntimeError("Unexpected city startup: refusing blind patch")
if "func on_ground(" not in (p/"scripts/world_builder.gd").read_text():raise RuntimeError("Terrain API missing")
s=s.replace(anchor,anchor+'''
    var landmark_layer: Node3D = load("res://scripts/landmark_surfaces_023.gd").new()
    builder.add_child(landmark_layer)
    landmark_layer.call("populate",builder)''')
main.write_text(s)
print("LANDMARK_REPORT_023",json.dumps(report,ensure_ascii=False),flush=True)
