"""Model Serov's palace on OSM way 92665178 using photographs as visual reference only."""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=True)
data=json.loads(src.read_text())
record=next(o for o in data["elements"] if o["type"]=="way" and o["id"]==92665178)
assert record["tags"]["addr:housenumber"]=="1"
ring=[((v["lon"]-60.57373)*56463,(v["lat"]-59.60554)*111420) for v in record["geometry"]]
if math.dist(ring[0],ring[-1])<.001:ring.pop()
# Fixed south-front reference axis, using original front edge of the OSM polygon.
west,nose,east=map(Vector,(ring[0],ring[-1],ring[-2]))
origin=west.lerp(east,.5)
along=(east-west).normalized()
outside=Vector((along.y,-along.x))
ring=[Vector((x,y))-origin for x,y in ring]
if sum(a.x*b.y-b.x*a.y for a,b in zip(ring,ring[1:]+ring[:1]))<0:ring.reverse()
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
def rgb(value):
    s=[int(value[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4 for x in s)
def material(key,color,rough):
    m=bpy.data.materials.new(key)
    m.diffuse_color=(*rgb(color),1)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=rough
    return m
palette={
    'DKM plaster':('c3af8d',.87),'DKM limestone bands':('ddd7c9',.8),
    'DKM metal roof':('6b4540',.7),'DKM dark plinth':('484544',.86),
    'DKM window glass':('4b6376',.29),'DKM mullions':('26323a',.67),
}
batches={key:([],[]) for key in palette}
def add(key,vs,fs):
    points,faces=batches[key];i=len(points); points.extend(vs);faces.extend(tuple(i+j for j in f) for f in fs)
def prism(key,poly,lo,hi):
    n=len(poly); raw=[Vector((v.x,v.y,0)) for v in poly]
    side=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    for tri in tessellate_polygon([raw]):
        ids=tuple(v if isinstance(v,int) else min(range(n),key=lambda j:(raw[j]-v).length_squared) for v in tri)
        a,b,c=[poly[i] for i in ids]
        if (b-a).cross(c-a)<0:ids=ids[::-1]
        side.extend((tuple(i+n for i in ids),ids[::-1]))
    add(key,[(v.x,v.y,h) for h in (lo,hi) for v in poly],side)
def rectangle(key,x0,x1,outside_edge,inside_edge,z0,z1):
    poly=[along*x+outside*d for x,d in ((x0,inside_edge),(x0,outside_edge),(x1,outside_edge),(x1,inside_edge))]
    prism(key,poly,z0,z1)
prism('DKM plaster',ring,0,10.6)
prism('DKM dark plinth',ring,0,.54)
prism('DKM metal roof',ring,10.6,10.76)
# Photo-observed hierarchy: stepped end towers, taller twin center towers,
# cream vertical trim and a sign zone rather than a copied photograph.
rectangle('DKM plaster',-25,25,.07,-8,10.5,15.1)
rectangle('DKM limestone bands',-25.3,25.3,.28,-8.1,14.95,15.38)
rectangle('DKM limestone bands',-55,55,.19,-.12,9.95,10.35)
for x in (-39,-15.8,15.8,39):
    hi=18.0 if abs(x)<20 else 14.2
    rectangle('DKM plaster',x-3.85,x+3.85,.61,-3.0,0,hi)
    rectangle('DKM metal roof',x-3.98,x+3.98,.70,-3.06,hi,hi+.12)
    for h in (10.05,hi-2.85):
        rectangle('DKM limestone bands',x-4.03,x+4.03,.82,-.15,h,h+.34)
    for dx in (-2.85,2.85):
        rectangle('DKM limestone bands',x+dx-.24,x+dx+.24,.70,.58,.52,hi-.12)

def windows(x,z,w,h,depth):
    rectangle('DKM limestone bands',x-w/2-.16,x+w/2+.16,depth+.025,depth-.08,z-.12,z+h+.13)
    rectangle('DKM window glass',x-w/2,x+w/2,depth+.085,depth-.035,z,z+h)
    for u in (-w/2,-w/6,w/6,w/2):
        rectangle('DKM mullions',x+u-.035,x+u+.035,depth+.12,depth+.028,z,z+h)
    for y in range(math.ceil(h/.82)+1):
        cy=z+min(y*.82,h)
        rectangle('DKM mullions',x-w/2,x+w/2,depth+.12,depth+.028,cy-.025,cy+.025)
for x in (-39,-15.8,15.8,39):
    windows(x,.75,1.52,8.5,.62)
    if abs(x)<20: windows(x,11.0,1.6,2.6,.62)
    else: windows(x,10.6,1.45,1.8,.62)
for x in (-52,-47,-32,-28,-24,-8,0,8,24,28,32,47,52):
    for y in ((2.0,5.25,8.6) if abs(x)<12 else (2.05,5.5,8.1)):
        windows(x,y,1.72,1.68,.04)
for x in (-5.25,-2.62,0,2.62,5.25):
    windows(x,.16,2.1,2.23,.045)
for x in (-11.6,11.6):
    rectangle('DKM limestone bands',x-.26,x+.26,.19,-.11,.6,12.25)
rectangle('DKM limestone bands',-6.7,6.7,1.35,-.2,8.12,8.5)
rectangle('DKM limestone bands',-8.2,8.2,1.85,-.2,2.62,2.96)
for key,(vs,fs) in batches.items():
    mesh=bpy.data.meshes.new(key);mesh.from_pydata(vs,[],fs);mesh.update()
    child=bpy.data.objects.new(key,mesh)
    bpy.context.collection.objects.link(child)
    child.data.materials.append(material(key,*palette[key]))
    child.select_set(True)
    bpy.context.view_layer.objects.active=child
bpy.ops.wm.save_as_mainfile(filepath=str((out/'dkm-serov.blend').resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/'dkm-serov.glb').resolve()),export_format='GLB',export_yup=True,use_selection=True)
meta={'osm_id':92665178,'address':'Кузьмина, 1','name':'Дворец культуры металлургов',
      'position_xz':[origin.x,-origin.y], 'grade_anchor':'south facade midpoint','shell_m':10.6,
      'sign_rotation':math.atan2(outside.x,-outside.y),
      'limitations':'OSM footprint and photo-based architectural interpretation; no measured height, rear details or photo textures.',
      'refs':['https://commons.wikimedia.org/wiki/File:Серов._Дворец_культуры_металлургов._2026_г.jpg','https://commons.wikimedia.org/wiki/File:Serov_CulturePalace_0195.jpg']}
(out/'dkm-serov.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
print('DKM_BLENDER_OK',meta['position_xz'],len(batches))
