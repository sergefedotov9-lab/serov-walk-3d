"""Original meshes after photographic reference, no embedded reference images."""
import bpy, math, sys
from pathlib import Path
from math import sin, cos, pi
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def m(name,c,r=.65,metal=0):
    a=bpy.data.materials.new(name); a.use_nodes=True
    v=a.node_tree.nodes.get('Principled BSDF')
    v.inputs['Base Color'].default_value=(*c,1);v.inputs['Roughness'].default_value=r;v.inputs['Metallic'].default_value=metal
    return a
cream=m('Cathedral lime plaster',(.86,.855,.805))
trim=m('Cathedral white plaster relief',(.95,.936,.873))
mortar=m('Cathedral shadow recess',(.29,.304,.327))
base=m('Slate plinth',(.235,.227,.217))
roof=m('Weathered dark metal roofs',(.175,.137,.116),.53,.39)
gold=m('Gold leaf domes',(.77,.48,.108),.26,.66)
rib=m('Gold leaf seams',(.83,.56,.165),.36,.62)
glass=m('Narrow blue gray glazing',(.054,.092,.116),.26,.18)
black=m('Iron grilles',(.055,.058,.052),.71,.19)
oak=m('Stained oak portal',(.20,.088,.036),.59)
brass=m('Brass fittings',(.65,.39,.09),.32,.52)
def apply(o,ma):
    o.data.materials.append(ma)
    return o
def geom(n,vs,fs,ma,smooth=False):
    a=bpy.data.meshes.new(n);a.from_pydata(vs,[],fs);a.update();o=bpy.data.objects.new(n,a);bpy.context.collection.objects.link(o);apply(o,ma)
    if smooth:
        for f in a.polygons:f.use_smooth=True
    return o
def box(n,p,d,ma):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=n;o.dimensions=d;return apply(o,ma)
def lathe(n,x,y,profile,ma,k=40,smooth=True):
    vs=[(x+r*cos(a*2*pi/k),y+r*sin(a*2*pi/k),z) for r,z in profile for a in range(k)]
    fs=[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(len(profile)-1) for i in range(k)]
    return geom(n,vs,fs,ma,smooth)
def cyl(n,x,y,z0,z1,r,ma,k=32):
    return lathe(n,x,y,[(0,z0),(r,z0),(r,z1),(0,z1)],ma,k)
def arch(n,T,w,z0,s,dep,ma):
    # vertical panel capped by a semicircle; local u, depth, up
    r=w/2; pts=[(-r,z0),(r,z0)]+[(r*cos(i*pi/20),s+r*sin(i*pi/20)) for i in range(21)]
    N=len(pts);vs=[T(u,h,z) for h in (0,dep) for u,z in pts]
    return geom(n,vs,[tuple(range(N-1,-1,-1)),tuple(range(N,N*2))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)],ma)
def molding(n,T,r,s,low,bw,ma):
    # Two thin nested facade arches including the vertical pilasters.
    sections=24;vs=[];fs=[]
    for i in range(sections+1):
        a=i*pi/sections
        for rad in (r-bw,r):vs.append(T(rad*cos(a),0,s+rad*sin(a)))
        if i: fs.append((2*i-2,2*i-1,2*i+1,2*i))
    geom(n,vs,fs,ma)
    if low<s:
        for u in (-r+bw/2,r-bw/2): arch(n+' pilaster',lambda a,d,z:T(a+u,d,z),bw,low,s,.025,ma)
def cross(x,y,z,sz):
    cyl('Cross socket',x,y,z,z+.43*sz,.088*sz,brass,12)
    box('Finial cross mast',(x,y,z+.95*sz),(.078*sz,.078*sz,1.58*sz),gold)
    for dz,w in [(1.26,.88),(1.54,.48),(.60,.54)]:
        ob=box('Orthodox crossbar',(x,y,z+dz*sz),(w*sz,.073*sz,.067*sz),gold)
        if dz==.60:ob.rotation_euler.y=-.32
def run_drum(x,y,z,r,h,central=False):
    cyl('Drum octagonal base',x,y,z-.32,z+.42,r*1.14,trim,16)
    cyl('White drum',x,y,z,z+h,r,cream,40)
    for dz,rad,th in [(.22,1.07,.15),(.47,1.03,.10),(h-.46,1.075,.18),(h-.20,1.115,.20),(h,1.13,.14)]:
        cyl('Carved drum cornice',x,y,z+dz-th,z+dz,rad*r,trim,40)
    for i in range(8):
        a=i*pi/4
        def T(u,d,v):
            rr=r+d
            return (x+cos(a)*rr-sin(a)*u,y+sin(a)*rr+cos(a)*u,v)
        w=r*(.43 if central else .53)
        lo=z+.57;hi=z+h-.85-w/2
        arch('Drum window recess',lambda u,d,v:T(u,.014+d,v),w*1.11,lo-.10,hi,.045,mortar)
        arch('Tall drum window',lambda u,d,v:T(u,.077+d,v),w,lo,hi,.04,glass)
        molding('Drum window ornament',lambda u,d,v:T(u,.113+d,v),w*.67,hi,lo,.075,trim)
        cyl('Round engaged column',x+(r-.012)*cos(a+pi/8),y+(r-.012)*sin(a+pi/8),z+.31,z+h-.40,.10 if central else .12,trim,12)
    R=r*1.10
    p=[(R,z+h-.01),(R*1.028,z+h+.11)]
    rise=R*(1.07 if central else .95)
    for i in range(1,21):
        a=(pi/2)*i/20
        p.append((max(.035,R*(cos(a)**1.11)),z+h+.1+sin(a)*rise))
    lathe('Low gilded helmet dome',x,y,p,gold,48)
    vs=[];fs=[]
    for i in range(16):
        a=i*pi/8;k=len(vs)
        for rr,zz in p:
            for d in (-.009,.009):
                vs.append((x+(rr+.013)*cos(a+d),y+(rr+.013)*sin(a+d),zz+.009))
        for j in range(len(p)-1):
            t=k+2*j;fs.append((t,t+1,t+3,t+2))
    geom('Raised radial gold seams',vs,fs,rib,True)
    top=p[-1][1]
    cyl('Finial ball',x,y,top,top+.23,.13,brass,16)
    cross(x,y,top+.22,1.06 if central else .78)
# Architectural model in local east/north metres. Domes and windows from 2026 photos;
# measurements above the OSM ground footprint are proportional estimates.
box('Cathedral slate foundation',(0,0,.42),(21.22,21.14,.96),base)
box('Main cubic nave',(0,0,6.42),(20.67,20.60,11.86),cream)
box('Horizontal metal roof under gables',(0,0,12.37),(20.7,20.62,.24),roof)
for i in range(4):
    a=pi*i/2; nx,ny=cos(a),sin(a);tx,ty=-ny,nx
    def front(u,d,v):return (nx*(10.34+d)+tx*u,ny*(10.34+d)+ty*u,v)
    for u0,width,s in [(-6.34,5.55,11.75),(0,7.44,12.44),(6.34,5.55,11.75)]:
        def face(u,d,z):
            return front(u+u0,d,z)
        arch('Zakomara wall',lambda u,d,z:face(u,d-.36,z),width,1.05,s,.68,cream)
        arch('Dark edge of vaulted roof',lambda u,d,z:face(u,d-.72,z),width+.26,11.65,s,.94,roof)
        arch('White tympanum',lambda u,d,z:face(u,d+.34,z),width-.10,11.65,s,.035,cream)
        for delta,protrusion,bw in [(0,.45,.26),(.41,.44,.17),(.73,.43,.13)]:
            molding('Nested facade archivolt',lambda u,d,z:face(u,d+protrusion,z),width*.5-delta,s,1.10,bw,trim)
        positions=(-1.27,0,1.27) if u0==0 else (0,)
        for u in positions:
            g=lambda k,d,v:face(k+u,d+.40,v)
            arch('Deep cathedral window',g,.52,8.52,10.43,.048,mortar)
            arch('Lead glass lancet',lambda k,d,v:g(k,d+.055,v),.33,8.67,10.28,.031,glass)
            for b in (9.13,9.67):
                o=box('Window muntin',g(0,.097,b),(.34,.06,.035),black);o.rotation_euler.z=a+pi/2
    if i in (0,3):
        arch('Side apse',lambda u,d,v:front(u,d-.17,v),5.55,0,4.52,2.38,cream)
        arch('Curved side roof',lambda u,d,v:front(u,d-.19,v),5.74,4.36,4.55,2.60,roof)
        arch('White apse tympanum',lambda u,d,v:front(u,d+2.42,v),5.42,4.38,4.54,.09,cream)
    if i==2:
        arch('West entrance narthex',lambda u,d,v:front(u,d-.14,v),5.85,0,4.88,2.15,cream)
        arch('Dark curved entry roof',lambda u,d,v:front(u,d-.22,v),6.12,4.75,4.92,2.48,roof)
        arch('Entry white gable',lambda u,d,v:front(u,d+2.26,v),5.78,4.55,4.85,.08,cream)
        arch('Dark portal recess',lambda u,d,v:front(u,d+2.36,v),1.87,.96,2.83,.07,base)
        arch('Double wooden cathedral door',lambda u,d,v:front(u,d+2.45,v),1.58,1.0,2.78,.036,oak)
        for u in (-.12,.12):box('Brass portal handle',front(u,2.52,2.0),(.09,.022,.22),brass)
        for j in range(6):
            box('Granite entrance stair',front(0,2.58+.29*j,(.94-.148*j)*.5),(.52,4.6-.015*j,.94-.148*j),base)
        for u in (-2.25,2.25):
            for d in (2.53,3.98):
                box('Entry rail newel',front(u,d,1.03),(.065,.065,1.35),black)
            b=box('Sloped entry handrail',front(u,3.25,1.38),(1.66,.073,.073),black); b.rotation_euler.y=-.28
run_drum(0,0,13.4,3.55,6.7,True)
for x in (-5.85,5.85):
    for y in (-5.78,5.78):run_drum(x,y,12.42,2.12,5.16)
# Combine by material to limit draw calls (rather than a node per molding).
for ma in list(bpy.data.materials):
    group=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.data.materials and o.data.materials[0]==ma]
    if not group:continue
    bpy.ops.object.select_all(action='DESELECT')
    for o in group:o.select_set(True)
    bpy.context.view_layer.objects.active=group[0];bpy.ops.object.join()
    bpy.context.object.name=ma.name
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.export_scene.gltf(filepath=str(out/'preobrazhensky-cathedral.glb'),export_format='GLB',export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'preobrazhensky-cathedral.blend'))
print('SQUARE033_BLENDER_OK',sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type=='MESH'))
