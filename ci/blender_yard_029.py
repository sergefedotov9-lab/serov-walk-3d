"""One real Serov footprint, manually modeled photo-style exterior; not a measured facade."""
import bpy, json, math, sys, random
from collections import defaultdict
from pathlib import Path
from mathutils import Vector

src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=True)
obj=next(x for x in json.loads(src.read_text())["elements"] if x.get("id")==92841578 and x.get("type")=="way")
assert obj["tags"]["addr:housenumber"]=="238А"
lat,lon=59.60554,60.57373
raw=[Vector(((p["lon"]-lon)*56463,(p["lat"]-lat)*111420)) for p in obj["geometry"][:-1]]
assert len(raw)==4
origin=sum(raw,Vector((0,0)))/4
ring=[p-origin for p in raw]
if sum(a.cross(b) for a,b in zip(ring,ring[1:]+ring[:1]))<0:ring.reverse()
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
rng=random.Random(23829)
pal={
 'Panel 0':('c3b699',.86,0),'Panel 1':('b9ac90',.90,0),'Panel 2':('cfc29f',.82,0),
 'Panel 3':('b7b2a1',.88,0),'Panel 4':('b8ac94',.87,0),'Panel Repairs':('d3cbbb',.86,0),
 'Panel seams':('625d53',.91,0),'Panel weathering':('8a857a',.91,0),
 'Plinth concrete':('7e7469',.94,0),'Bitumen roof':('514e47',.93,0),
 'Rusted metal':('7e4838',.78,.15),'Gray balcony':('8b887c',.75,.19),
 'Green balcony':('697269',.74,.22),'Painted frames':('d5d0ba',.68,.03),
 'Dark frames':('5e5346',.79,.02),'Glazing 0':('446375',.29,.12),
 'Glazing 1':('536b74',.23,.14),'Glazing 2':('283641',.36,.1),
 'Glazing curtains':('8a887d',.56,.02),'Doors':('394642',.67,.08),
 'Vent zinc':('8f9290',.47,.34),'Antenna':('55565b',.58,.40),
 'Dish':('bbb9a7',.51,.17),'Threshold':('6b6b61',.92,0)}
meshes=defaultdict(lambda:([],[],[]))
def rgb(hexv):
 s=[int(hexv[i:i+2],16)/255 for i in (0,2,4)]
 return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in s)
def push(k,poly,uv=None):
 vs,faces,uvs=meshes[k]
 i=len(vs);vs.extend(poly);faces.append(tuple(range(i,i+len(poly))))
 uvs.append(uv or [(0,0),(1,0),(1,1),(0,1)][:len(poly)])
def box(k,aa,bb,skin,skin2,y1,y2,start,axis,normal, repeat=2.8):
 if bb-aa<.002 or y2-y1<.002:return
 def p(x,d,h):
  v=start+axis*x+normal*d
  return (v.x,v.y,h)
 q=[p(x,d,h) for h in (y1,y2) for x,d in ((aa,skin2),(bb,skin2),(bb,skin),(aa,skin))]
 for ix,u,v in [
   ((0,1,2,3),bb-aa,skin-skin2),((4,7,6,5),bb-aa,skin-skin2),
   ((0,4,5,1),y2-y1,bb-aa),((1,5,6,2),y2-y1,skin-skin2),
   ((2,6,7,3),y2-y1,bb-aa),((3,7,4,0),y2-y1,skin-skin2)]:
  if ix==(2,6,7,3):
   uv=[(bb/repeat,y1/repeat),(bb/repeat,y2/repeat),(aa/repeat,y2/repeat),(aa/repeat,y1/repeat)]
  else:uv=[(0,0),(u/repeat,0),(u/repeat,v/repeat),(0,v/repeat)]
  push(k,[q[i] for i in ix],uv)
def tube(k,a,b,r=.025,n=7):
 a,b=Vector(a),Vector(b)
 line=(b-a).normalized()
 x=line.cross(Vector((0,0,1))) if abs(line.z)<.95 else line.cross(Vector((0,1,0)))
 x.normalize();y=line.cross(x)
 rings=[[p+(x*math.cos(j*2*math.pi/n)+y*math.sin(j*2*math.pi/n))*r for j in range(n)] for p in (a,b)]
 for j in range(n):
  l=(j+1)%n;push(k,[rings[0][j],rings[0][l],rings[1][l],rings[1][j]])
def roof_quad(k,h):
 q=[(p.x,p.y,h) for p in ring]
 push(k,q,[(p.x/3,p.y/3) for p in ring])
roof=15.3
roof_quad('Bitumen roof',roof)
for eid,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
 length=(b-a).length;axis=(b-a).normalized();normal=Vector((axis.y,-axis.x))
 def block(k,x1,x2,o,i,z1,z2,repeat=2.8):box(k,x1,x2,o,i,z1,z2,a,axis,normal,repeat)
 def local(x,d,z):
  p=a+axis*x+normal*d
  return p.x,p.y,z
 ward=(normal.y>0.14 and length>45) # northern yard side after Blender→Godot conversion
 n=round(length/3.13);bay=length/n;floor=2.85
 block('Panel seams',0,length,-.075,-.15,.42,roof)
 block('Plinth concrete',-.03,length+.03,.045,-.1,-.28,.61,2.4)
 block('Bitumen roof',-.10,length+.10,.12,-.15,14.95,15.48)
 block('Vent zinc',-.12,length+.12,.14,-.17,15.46,15.53)
 for col in range(n):
  lo=col*bay+.018;hi=(col+1)*bay-.018;mid=(lo+hi)/2
  for row in range(5):
   z=.62+row*floor;top=z+floor-.032
   panel='Panel '+str(rng.randrange(5))
   if rng.random()<.028:panel='Panel Repairs'
   door=ward and row==0 and col%7==3
   has_window=(length>45 or col in (1,max(1,n-2))) and not door
   if door:
    ww=1.28;cz=.42;ch=2.18
   elif has_window:
    ww=(1.34+.20*(col%3==0));cz=z+.75;ch=1.39
   else:
    block(panel,lo,hi,.008,-.064,z,top)
    continue
   x0,x1=mid-ww/2,mid+ww/2
   block(panel,lo,x0,.008,-.056,z,top);block(panel,x1,hi,.008,-.056,z,top)
   block(panel,x0,x1,.007,-.055,z,cz) if cz>z+.03 else None
   block(panel,x0,x1,.008,-.056,cz+ch,top)
   material='Doors' if door else ('Glazing curtains' if rng.random()<.22 else 'Glazing '+str(rng.randrange(3)))
   block(material,x0,x1,-.031,-.072,cz,cz+ch)
   frame='Painted frames' if rng.random()>.20 else 'Dark frames'
   for x in (x0,x1,mid):
    block(frame,x-.023,x+.023,.014,-.028,cz,cz+ch)
   for yy in (cz,cz+ch,cz+ch*.51):
    block(frame,x0,x1,.015,-.029,yy-.026,yy+.026)
   block('Vent zinc',x0-.05,x1+.06,.106,.005,cz-.035,cz)
   if door:
    block('Plinth concrete',mid-1.10,mid+1.10,1.26,-.04,2.57,2.73)
    for i in range(3):block('Threshold',mid-.95,mid+.95,1.41-.28*i,.0,-.24+i*.15,-.09+i*.15)
   balcony=length>45 and row>0 and (col%7 in (1,5) or ward and col%14==3)
   if balcony:
    bw=2.33 if col%7==1 else 2.08
    dep=1.05+(.11 if col%7==1 else 0)
    q=z+.19
    block('Plinth concrete',mid-bw/2,mid+bw/2,dep,-.06,q-.13,q+.047)
    cladding=['Rusted metal','Gray balcony','Green balcony'][(col//7+row)%3]
    block(cladding,mid-bw/2,mid+bw/2,dep+.025,dep-.038,q+.10,q+1.05)
    for sign in (-1,1):
      t=mid+sign*bw/2
      block('Gray balcony',t-.036,t+.036,dep,.03,q+.08,q+1.05)
    if (col+row)%4!=0:
      block('Glazing '+str((row+col)%3),mid-bw/2,mid+bw/2,dep-.027,dep-.066,q+1.06,q+2.35)
      for j in range(5):
       u=mid-bw/2+bw*j/4
       block(frame,u-.021,u+.021,dep+.018,dep-.032,q+1.02,q+2.36)
      for yy in (q+1.04,q+1.62,q+2.34):
       block(frame,mid-bw/2,mid+bw/2,dep+.020,dep-.030,yy-.023,yy+.023)
    if ward and row in (3,4) and col%13==1:
      ox=mid+bw*.48
      # Small elongated dish icon with radial rim; no texture painting.
      tube('Vent zinc',local(ox,dep-.02,q+1.2),local(ox,dep+.29,q+1.43),.022)
      center=Vector(local(ox,dep+.30,q+1.47))
      circle=[Vector(local(ox+.29*math.cos(j*2*math.pi/12),dep+.34,q+1.47+.33*math.sin(j*2*math.pi/12))) for j in range(12)]
      for j in range(12):push('Dish',[center,circle[j],circle[(j+1)%12]])
  # Narrow patterned attic panels with recessed vent openings.
  block('Panel 2',lo,hi,.010,-.065,14.89,15.26)
  if length>45:
   block('Panel seams',mid-.15,mid+.15,.020,.008,14.96,15.16)
 if length>45:
  for col in range(3,n,7):
   mid=(col+.5)*bay
   tube('Vent zinc',local(mid+.96,-1.7,roof),local(mid+.96,-1.7,roof+.78),.16,8)
   tube('Vent zinc',local(mid+.96,-1.7,roof+.78),local(mid+.96,-1.7,roof+.84),.21,8)
   if eid%2==0 and col%14==3:
    tube('Antenna',local(mid,-3.0,roof),local(mid,-3.0,roof+2.1),.027)
    for d in (.36,.68,1.0):tube('Antenna',local(mid-d,-3,roof+1.0+d),local(mid+d,-3,roof+1.0+d),.012,5)
 # Downpipes, with bends kept clear of main doors.
 for x in range(5,round(length),24):
   tube('Vent zinc',local(x,.18,.55),local(x,.18,14.85),.038)
   tube('Vent zinc',local(x,.18,.55),local(x,.32,.28),.038)

for name,(vs,fs,uvs) in meshes.items():
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
 uv=mesh.uv_layers.new(name='SurfaceUV')
 for poly,coords in zip(mesh.polygons,uvs):
   for j,l in enumerate(poly.loop_indices):uv.data[l].uv=coords[j]
 child=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(child)
 c,rough,metal=pal[name]
 m=bpy.data.materials.new(name);m.diffuse_color=(*rgb(c),1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 mesh.materials.append(m);child.select_set(True);bpy.context.view_layer.objects.active=child
# glTF reader needs alpha-less materials, and Godot uses the original shell for collision.
bpy.ops.wm.save_as_mainfile(filepath=str((out/'lenina-238a.blend').resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/'lenina-238a.glb').resolve()),export_format='GLB',export_yup=True,use_selection=True)
report={'id':92841578,'address':'Ленина, 238А','position_xz':[origin.x,-origin.y],'height_m':roof,
        'floor_levels':5,'material_batches':len(meshes),
        'mesh_faces':sum(len(v[1]) for v in meshes.values()),
        'modeled':'Panel seams, window recesses, sills, varied enclosed balconies, doors, awnings, pipes, vents, antennas and dishes. OSM perimeter only; height and individual facade details are estimates based on the visual style reference.',
        'license_note':'No pixels copied from the supplied image; no unrelated roof sign or game scene copied.'}
(out/'lenina-238a.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print('SEROV_YARD_BLENDER_OK',report)
