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
wall=mat("Estimated plaster",(0.62,0.56,0.46),0.84)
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
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"rodina-proxy.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"rodina-proxy.glb").resolve()),export_format="GLB",export_yup=True,use_selection=True)
report={"osm_id":92833049,"name":"Кинотеатр Родина","godot_position_xz":[cx,-cy],"height_m":h,"height_source":height_source,"status":"footprint proxy only, facade and roof geometry not verified","source":"OpenStreetMap contributors; ODbL","visual_reference":"user-provided imagery used only as approximate color reference","integration":"GLB test export; not yet installed in Godot scene"}
(out/"rodina-proxy.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
assert (out/"rodina-proxy.glb").stat().st_size>100
print("BLENDER_EXPORT_OK",json.dumps(report,ensure_ascii=False))
