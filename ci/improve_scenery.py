"""Improve street-level scenery on the unified offline edition.
Tree positions in this file are estimates, not mapped or measured trees.
"""
from pathlib import Path
import json, math, random, sys
from shapely.geometry import Polygon, Point, LineString, shape, box
from shapely.ops import transform
from shapely.strtree import STRtree
from PIL import Image, ImageDraw

p=Path(sys.argv[1])
out=Path(sys.argv[2])
rng=random.Random(60554)
LAT,LON=59.60554,60.57373
def xy(v):
    return ((v["lon"]-LON)*56463,(LAT-v["lat"])*111420)
def to_local(g):
    return transform(lambda x,y: ((x-LON)*56463,(LAT-y)*111420),g)
raw=json.loads((p/"data/serov_center_osm.json").read_text())
ms=json.loads((p/"data/microsoft_buildings.geojson").read_text())
obstacles=[]; avenues=[]; parks=[]
for el in raw["elements"]:
    t=el.get("tags",{})
    pts=[xy(v) for v in el.get("geometry",[]) if "lon" in v and "lat" in v]
    if t.get("building") not in (None,"no") and len(pts)>=4 and pts[0]==pts[-1]:
        g=Polygon(pts)
        if g.is_valid: obstacles.append(g.buffer(4))
    elif t.get("highway") and len(pts)>=2:
        g=LineString(pts)
        if g.length<1: continue
        kind=t["highway"]
        default=1.5 if kind in ("footway","path","cycleway","steps") else 7 if kind in ("primary","secondary","tertiary") else 5
        try: width=float(t.get("width",default))
        except (ValueError,TypeError): width=default
        width=max(1,min(35,width))
        obstacles.append(g.buffer(width/2+2.2))
        if kind in ("residential","primary","secondary","tertiary","living_street","service") and t.get("bridge") not in ("yes","viaduct") and t.get("tunnel")!="yes":
            avenues.append((g,width))
    elif len(pts)>=4 and pts[0]==pts[-1]:
        g=Polygon(pts)
        if not g.is_valid: continue
        if t.get("natural")=="water" or t.get("amenity")=="parking": obstacles.append(g.buffer(2))
        elif t.get("leisure")=="park" or t.get("natural")=="wood" or t.get("landuse")=="forest": parks.append(g)
    if el.get("type")=="node" and t.get("natural")=="tree":
        obstacles.append(Point(xy(el)).buffer(5))
for f in ms["features"]:
    obstacles.append(to_local(shape(f["geometry"])).buffer(4))
index=STRtree(obstacles)
trees=[]; grid={}
bounds=box((60.558-LON)*56463,(LAT-59.613)*111420,(60.589-LON)*56463,(LAT-59.598)*111420)
def add(q):
    if len(trees)>=850 or not bounds.covers(q) or len(index.query(q,predicate="intersects")): return
    x,z=q.x,q.y
    ix,iz=int(x//8),int(z//8)
    for a in range(ix-1,ix+2):
        for b in range(iz-1,iz+2):
            if any(math.hypot(x-u,z-v)<8 for u,v in grid.get((a,b),[])): return
    grid.setdefault((ix,iz),[]).append((x,z))
    trees.append(dict(lat=LAT-z/111420,lon=LON+x/56463,height=round(rng.uniform(6,13),2),species="Betula" if rng.random()<.30 else "",leaf_type="needleleaved" if rng.random()<.15 else "broadleaved"))
# Start near the walking origin so the capped scenery remains visible.
avenues.sort(key=lambda t:t[0].distance(Point(0,0)))
for line,width in avenues:
    for dist in range(9,int(line.length)-9,20):
        q=line.interpolate(dist); a=line.interpolate(dist-1); b=line.interpolate(dist+1)
        dx,dz=b.x-a.x,b.y-a.y
        norm=math.hypot(dx,dz)
        if norm<.1: continue
        for sign in (-1,1):
            offset=width/2+4.0+rng.random()*1.5
            add(Point(q.x-sign*dz/norm*offset,q.y+sign*dx/norm*offset))
for park in sorted(parks,key=lambda g:g.distance(Point(0,0))):
    x0,z0,x1,z1=park.bounds
    for x in range(int(x0),int(x1),13):
        for z in range(int(z0),int(z1),13):
            q=Point(x+rng.uniform(-3,3),z+rng.uniform(-3,3))
            if park.contains(q): add(q)
(p/"data/estimated_street_trees.json").write_text(json.dumps(trees,separators=(",",":")))
assert trees,"No estimated street vegetation positions accepted"

# Original alpha-cutout leaf cluster, not a photograph or third-party asset.
im=Image.new("RGBA",(512,512)); d=ImageDraw.Draw(im)
for _ in range(1200):
    x,y=rng.gauss(256,100),rng.gauss(240,85)
    if ((x-256)/244)**2+((y-245)/222)**2>1: continue
    r=rng.uniform(3,10); ang=rng.random()*math.tau
    pts=[(x+math.cos(ang+i*math.tau/6)*r,y+math.sin(ang+i*math.tau/6)*r*.72) for i in range(6)]
    t=rng.randint(0,38)
    d.polygon(pts,fill=(48+t,77+t,30+t//2,255))
im.save(p/"assets/materials/leaf_cluster.png")
f=p/"scripts/main.gd"
s=f.read_text()
anchor='    apply_map(bundled,"Серов · Северный Урал")'
assert anchor in s
s=s.replace(anchor,'''    var estimated: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://data/estimated_street_trees.json"))
    if estimated is Array:
        for t in estimated:
            LOADER.add_point(bundled,LOADER.local_point(float(t.lat),float(t.lon)),{"natural":"tree","height":t.height,"species":t.species,"leaf_type":t.leaf_type})
'''+anchor)
s=s.replace('    environment.fog_density = 0.0007','    environment.fog_density = 0.00035\n    environment.fog_sky_affect = 0.0')
s=s.replace('    environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC','    environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC\n    environment.tonemap_exposure = 0.85')
s=s.replace('sky_material.sky_top_color = Color("6395ca")','sky_material.sky_top_color = Color("467db4")')
s=s.replace('Color("c4d2df")','Color("a7bdd3")')
s=s.replace('    environment.ambient_light_energy = 0.65','    environment.ambient_light_energy = 0.48')
s=s.replace('0.25 if night else 0.65','0.25 if night else 0.48')
s=s.replace('sun.light_energy = 1.15','sun.light_energy = 1.0').replace('0.08 if night else 1.15','0.08 if night else 1.0')
s=s.replace('sun.rotation_degrees = Vector3(-47,-38,0)','sun.rotation_degrees = Vector3(-38,-48,0)')
s=s.replace('sun.directional_shadow_max_distance = 130.0','sun.directional_shadow_max_distance = 160.0')
f.write_text(s)
f=p/"scripts/world_builder.gd"
s=f.read_text()
anchor='            add_detail("crown_light" if i%3==0 else "crown",Transform3D(Basis.from_scale(Vector3(width,h*0.28,width)),pos+offset))'
assert anchor in s
s=s.replace(anchor,'''            if quality == 0:
                add_detail("crown_light" if i%3==0 else "crown",Transform3D(Basis.from_scale(Vector3(width,h*0.28,width)),pos+offset))
            else:
                for card in range(3):
                    var rot := Basis(Vector3.UP,phase+float(card)*PI/3.0)*Basis(Vector3.RIGHT,0.2*sin(phase+card))
                    add_detail("foliage_card",Transform3D(rot*Basis.from_scale(Vector3(width*1.65,h*0.48,1.0)),pos+offset))''')
anchor='            "crown", "crown_light":'
assert anchor in s
s=s.replace(anchor,'''            "foliage_card":
                var leaf := QuadMesh.new()
                leaf.size=Vector2.ONE
                mesh=leaf
                mat=flat_material(key,Color.WHITE,0.95)
                mat.albedo_texture=load("res://assets/materials/leaf_cluster.png")
                mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
                mat.alpha_scissor_threshold=0.4
                mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
'''+anchor)
s=s.replace('["crown","crown_light","trunk","birch_trunk","needle"]','["crown","crown_light","trunk","birch_trunk","needle","foliage_card"]')
f.write_text(s)
with (p/"data/ATTRIBUTION.txt").open("a") as f: f.write("\nEstimated street vegetation: procedural placement, not surveyed or satellite-verified.\n")
(out/"scenery-report.json").write_text(json.dumps({"estimated_trees":len(trees),"placement":"estimated road verges and mapped parks, excluding known obstacles","leaf_texture":"original procedural alpha cutout"},indent=2))
print("SCENERY_READY",len(trees))
