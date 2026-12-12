"""Headless Blender proof of the Serov OSM -> GLB workflow.
This is a footprint-derived proxy, not a reconstruction from panorama pixels.
Run: blender -b -t 2 -P tools/blender_rodina.py -- map.json output
"""
import bpy
import json
import sys
import math
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

args=sys.argv[sys.argv.index("--")+1:]
source,out=Path(args[0]),Path(args[1])
out.mkdir(parents=True,exist_ok=True)
data=json.loads(source.read_text())
record=next(e for e in data["elements"] if e.get("type")=="way" and e.get("id")==92833049)
coords=record["geometry"]
tags=record.get("tags",{})
lat0,lon0=59.60554,60.57373
xy=[((v["lon"]-lon0)*56463,(v["lat"]-lat0)*111420) for v in coords]
if xy[0]==xy[-1]:xy.pop()
xy=[v for i,v in enumerate(xy) if i==0 or v!=xy[i-1]]
assert len(xy)>=3 and len(set(xy))==len(xy)
cx=sum(v[0] for v in xy)/len(xy);cy=sum(v[1] for v in xy)/len(xy)
ring=[(x-cx,y-cy) for x,y in xy]
if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(ring,ring[1:]+ring[:1]))<0:ring.reverse()
try:
    h=float(str(tags.get("height","")).strip().removesuffix("m").strip())
    if not 2.5<=h<=60:raise ValueError()
    height_source="OSM height"
except (ValueError,TypeError):
    h=6.0; height_source="illustrative estimate, not surveyed"
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
def mat(name,color,roughness):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    shader=m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*color,1)
    shader.inputs["Roughness"].default_value=roughness
    return m
wall=mat("Rodina cladding",(0.62,0.56,0.46),0.84)
roof=mat("Estimated red-orange roof",(0.38,0.11,0.055),0.87)
n=len(ring)
verts=[(x,y,z) for z in (0,h) for x,y in ring]
faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
# Triangulate concave roof and floor independently; indices retain the original footprint.
vectors=[Vector((x,y,0)) for x,y in ring]
for tri in tessellate_polygon([vectors]):
    ids=tuple(v if isinstance(v,int) else min(range(n),key=lambda i:(vectors[i]-v).length_squared) for v in tri)
    a,b,c=[ring[i] for i in ids]
    if (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])<0:ids=ids[::-1]
    faces.append(tuple(i+n for i in ids))
    faces.append(ids[::-1])
mesh=bpy.data.meshes.new("Rodina footprint proxy")
mesh.from_pydata(verts,[],faces);mesh.update()
obj=bpy.data.objects.new("Rodina_92833049_proxy",mesh)
bpy.context.collection.objects.link(obj)
mesh.materials.append(wall);mesh.materials.append(roof)
for face in mesh.polygons:face.material_index=1 if all(i>=n for i in face.vertices) else 0
uv=mesh.uv_layers.new(name="UVMap")
for face in mesh.polygons:
    for li in face.loop_indices:
        v=mesh.vertices[mesh.loops[li].vertex_index].co
        if abs(face.normal.z)>0.5:u,w=v.x/3,v.y/3
        else:u,w=(v.x if abs(face.normal.y)>abs(face.normal.x) else v.y)/3,v.z/3
        uv.data[li].uv=(u,w)
# 2024 photos establish the colors and arrangement, not the measurements.
# OSM footprint side facing the mapped Lenina centreline is the south edge.
front_ends=sorted(ring,key=lambda pt:pt[1])[:2]
front_ends.sort()
u0,u1=[Vector((x,y,0.0)) for x,y in front_ends]
along=(u1-u0).normalized()
outward=Vector((along.y,-along.x,0.0))
front_len=(u1-u0).length
def srgb(hexstr):
    vals=[int(hexstr[j:j+2],16)/255 for j in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in vals)
accents={}
def rectangular(a,b,low,high,depth,thick,label,color,rough):
    base=u0+outward*depth
    corners=[base+along*d+Vector((0,0,z)) for d,z in ((a,low),(b,low),(b,high),(a,high))]
    box_vertices,box_faces,keymat=accents.setdefault(label,([],[],mat(label,srgb(color),rough))) if label not in accents else accents[label]
    idx=len(box_vertices);box_vertices.extend(corners+[v-outward*thick for v in corners])
    box_faces.extend(tuple(idx+i for i in q) for q in [(0,1,2,3),(7,6,5,4),(0,4,5,1),(3,2,6,7),(0,3,7,4),(1,5,6,2)])
def diagonal(x0,z0,x1,z1):
    label="Rodina cream lattice"
    if label not in accents: accents[label]=([],[],mat(label,srgb("eddcb5"),.75))
    vs,fs,_=accents[label]
    p0=u0+along*x0+outward*.22+Vector((0,0,z0))
    p1=u0+along*x1+outward*.22+Vector((0,0,z1))
    side=(p1-p0).normalized().cross(outward)*.16
    i=len(vs); vs.extend((p0-side,p1-side,p1+side,p0+side));fs.append((i,i+1,i+2,i+3))
rectangular(.0,front_len,.06,2.38,.075,.08,"Rodina charcoal base","353536",.89)
rectangular(-.06,front_len+.06,2.34,2.62,1.52,1.65,"Rodina gray canopy","c2c8ce",.72)
rectangular(.28,front_len-.28,2.62,5.86,.13,.16,"Rodina red front","9e293a",.66)
rectangular(.03,front_len-.03,5.81,5.98,.19,.25,"Rodina red trim","a9303e",.66)
rectangular(front_len*.33,front_len*.67,3.54,5.12,.21,.10,"Rodina cream lattice","eddcb5",.75)
rectangular(front_len*.345,front_len*.655,3.73,4.93,.26,.08,"Rodina sign backing","962638",.64)
for start in (1.2,5.1,front_len-9.0,front_len-5.0):
    diagonal(start,2.90,start+3.45,5.63)
    diagonal(start,5.63,start+3.45,2.90)
for x in (4.0,8.7,13.4,16.0,18.6,23.5,28.2):
    sill=.16 if x in (13.4,16.0,18.6) else .68
    rectangular(x-.85,x+.85,sill,2.05,.11,.08,"Rodina gray frames","a9b5b9",.68)
    rectangular(x-.73,x+.73,sill+.09,1.95,.139,.04,"Rodina glazing","566f7f",.28)
for label,(vs,fs,m) in accents.items():
    part=bpy.data.meshes.new(label);part.from_pydata(vs,[],fs);part.update()
    child=bpy.data.objects.new(label,part)
    bpy.context.collection.objects.link(child)
    child.data.materials.append(m)
    child.select_set(True)
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"rodina-proxy.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"rodina-proxy.glb").resolve()),export_format="GLB",export_yup=True,use_selection=True)
report={"osm_id":92833049,"name":"Кинотеатр Родина","godot_position_xz":[cx,-cy],"height_m":h,"height_source":height_source,"status":"footprint retained; decorated facade illustrative, roof geometry not measured","source":"OpenStreetMap contributors; ODbL","visual_reference":"July 2024 SerovGlobus facade photos; approximate front accents and cladding, no source pixels baked","integration":"GLB test export; not yet installed in Godot scene"}
(out/"rodina-proxy.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
assert (out/"rodina-proxy.glb").stat().st_size>100
print("BLENDER_EXPORT_OK",json.dumps(report,ensure_ascii=False))
