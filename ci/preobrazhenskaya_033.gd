extends RefCounted

const JETS = preload("res://assets/shaders/square_jets_033.gdshader")
const WATER = preload("res://assets/shaders/square_water_033.gdshader")
const FOUNTAIN := Vector3(-11.25,0,13.04)
const DECK := Color("928577")
const STONE := Color("655d55")
const WOOD := Color("906b49")
const METAL := Color("303e3f")
var root:Node3D
var b
var surfaces:Dictionary={}
var colors:Dictionary={}

func make(parent:Node3D,builder:RefCounted,bounds:Rect2)->void:
    b=builder
    var props:Array=[]
    # Dimensions and small-object positions are estimates fitted to the mapped walks.
    for row in [
        [-67.8,20.2,0.12],[-59.9,19.5,0.12],[-51.6,18.5,0.12],
        [-45.6,-51.9,0.43],[23.1,-50.6,-0.43],[12.9,-56.0,-0.45],
        [30.4,66.1,0.08],[13.2,68.3,0.15],[-25.8,66.5,-0.25],
        [19.9,43.9,0.11],[32.3,43.1,0.11],[51.8,62.2,0.08],
        [30.0,-36.0,-0.81],[38.1,-45.0,0.81],[-55.5,46.6,-0.5]
    ]:
        if bounds.has_point(Vector2(row[0],row[1])):props.append(row)
    var owns_basin:=bounds.has_point(Vector2(FOUNTAIN.x,FOUNTAIN.z))
    var owns_rotunda:=bounds.has_point(Vector2(34.85,-40.12))
    var owns_beds:=bounds.has_point(Vector2(-17.0,60.0))
    var grove:Array=[]
    # Groups inside the lawns, leaving the radial walks and cathedral approach open.
    for row in [
        [-70,-44,7.8,0],[-65,-56,6.6,0],[-56,-59,7.2,0],[-47,-62,5.9,1],
        [-11,-70,8.0,0],[4,-72,8.2,0],[18,-74,7.1,0],[29,-70,5.8,1],
        [-71,4,7.2,0],[-65,10,5.9,1],[-74,32,7.0,0],[-72,46,6.0,0],
        [-57,71,7.2,0],[-35,76,6.6,0],[-15,79,6.4,0],[8,77,5.5,0],
        [54,16,5.7,1],[56,25,4.4,1],[55,52,5.0,1],[57,57,4.0,1],
        [65,56,4.0,1],[69,61,3.8,1],[91,54,4.2,1],[94,58,4.0,1],
        [113,24,7.4,0],[115,42,7.5,0],[94,70,6.0,0],[106,71,6.8,0],
        [31,60,1.3,0],[24,54,1.3,0],[33,51,1.25,0],[33,28,1.3,0]
    ]:
        if bounds.has_point(Vector2(row[0],row[1])):grove.append(row)
    if props.is_empty() and grove.is_empty() and not owns_basin and not owns_rotunda and not owns_beds:return
    root=Node3D.new()
    root.name="PreobrazhenskayaSquare033"
    parent.add_child(root)
    for i in range(props.size()):
        var row:Array=props[i]
        var p:=Vector3(float(row[0]),0,float(row[1]))
        bench(b.on_ground(p),float(row[2]))
        if i%2==0:
            var q:Vector3=b.on_ground(p+Vector3(1.7,0,-0.38))
            bin(q)
        if i%2==0:
            lamp(b.on_ground(p+Vector3(-1.5,0,-0.75)))
    for row in grove:
        var p:Vector3=b.on_ground(Vector3(float(row[0]),0,float(row[1])))
        plant(p,float(row[2]),int(row[3])==1)
    if owns_basin:
        fountain()
    if owns_rotunda:
        rotunda()
    if owns_beds:
        flowerbed(Vector3(-49,0,56.15),6.70,0)
        flowerbed(Vector3(-26.6,0,-10.0),2.15,1)
        flowerbed(Vector3(15.8,0,2.4),3.6,2)
        flowerbed(Vector3(26.0,0,24.0),4.8,1)
        flowerbed(Vector3(28.7,0,54.3),4.4,0)
    for key in surfaces:
        var arr:Array=surfaces[key]
        var mm:=MultiMesh.new()
        mm.transform_format=MultiMesh.TRANSFORM_3D
        mm.mesh=arr[0]
        mm.instance_count=arr.size()-1
        for i in range(1,arr.size()):
            mm.set_instance_transform(i-1,arr[i])
        var mesh:=MultiMeshInstance3D.new()
        mesh.name="Square_"+key
        mesh.multimesh=mm
        root.add_child(mesh)
    root.set_meta("bench_count",props.size())

func mat(c:Color)->StandardMaterial3D:
    if colors.has(c):return colors[c]
    var m:=StandardMaterial3D.new()
    m.albedo_color=c
    m.roughness=0.76
    colors[c]=m
    return m

func piece(kind:String,c:Color,p:Vector3,s:Vector3,yaw:float=0.0)->void:
    var key:=kind+c.to_html(false)
    if not surfaces.has(key):
        var mesh:PrimitiveMesh
        if kind=="leaf":
            var canopy:=QuadMesh.new()
            var leaf:=StandardMaterial3D.new()
            leaf.albedo_texture=preload("res://assets/materials/leaf_cluster.png")
            leaf.albedo_color=c
            leaf.cull_mode=BaseMaterial3D.CULL_DISABLED
            leaf.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
            leaf.alpha_scissor_threshold=.43
            leaf.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
            canopy.material=leaf
            mesh=canopy
        elif kind=="box": mesh=BoxMesh.new()
        else:
            var tube:=CylinderMesh.new()
            tube.top_radius=0.5
            tube.bottom_radius=0.5
            tube.height=1.0
            tube.radial_segments=10
            tube.rings=0
            mesh=tube
        if kind!="leaf":mesh.material=mat(c)
        surfaces[key]=[mesh]
    surfaces[key].append(Transform3D(Basis(Vector3.UP,yaw)*Basis.from_scale(s),p))

func orient(p:Vector3,o:Vector3,y:float)->Vector3:
    return p+o.rotated(Vector3.UP,y)

func plant(p:Vector3,h:float,conifer:bool)->void:
    var trunk_h:=h*(.78 if conifer else .65)
    piece("cyl",Color("7d7262"),p+Vector3.UP*trunk_h*.5,Vector3(h*.032,trunk_h,h*.032))
    var phase:=sin(p.x*.458+p.z*.151)*PI
    var c:=Color("8eae99") if conifer else Color("b0bda1")
    if conifer:
        for i in range(7):
            var t:=float(i)/6.0
            var hh:=lerpf(1.0,.62,t)*h*.44
            var r:=lerpf(.72,.20,t)*h
            for j in range(4):
                piece("leaf",c,p+Vector3.UP*h*lerpf(.31,.88,t),Vector3(r,hh,1),phase+j*PI/4+i*.31)
    else:
        for i in range(7):
            var a:=phase+i*2.399963
            var rr:=h*.19*sin(i*1.013)
            var o:=Vector3(cos(a)*rr,h*(.63+.043*i),sin(a)*rr)
            var sz:=h*(.52-.021*i)
            for j in range(3):piece("leaf",c,p+o,Vector3(sz,sz*.88,1),a+j*PI/3)

func bench(p:Vector3,y:float)->void:
    for side in [-0.71,0.71]:
        for d in [-0.17,0.17]:piece("box",METAL,orient(p,Vector3(side,0.22,d),y),Vector3(.085,.45,.07),y)
        piece("box",METAL,orient(p,Vector3(side,.65,-.20),y),Vector3(.052,.51,.055),y)
        piece("box",METAL,orient(p,Vector3(side,.62,.005),y),Vector3(.05,.058,.40),y)
    for i in range(5):piece("box",WOOD.lightened(i*.016),orient(p,Vector3(0,.445,-.215+.091*i),y),Vector3(1.86,.047,.080),y)
    for i in range(3):piece("box",WOOD,orient(p,Vector3(0,.622+.092*i,-.192),y),Vector3(1.86,.072,.052),y)

func bin(p:Vector3)->void:
    piece("cyl",METAL,p+Vector3.UP*.285,Vector3(.33,.56,.33))
    piece("cyl",STONE,p+Vector3.UP*.55,Vector3(.37,.042,.37))
    piece("cyl",Color("232725"),p+Vector3.UP*.577,Vector3(.279,.02,.279))

func lamp(p:Vector3)->void:
    piece("cyl",METAL,p+Vector3.UP*.095,Vector3(.292,.19,.292))
    piece("cyl",METAL,p+Vector3.UP*1.72,Vector3(.084,3.35,.084))
    piece("box",METAL,p+Vector3(.28,3.36,0),Vector3(.61,.037,.08))
    piece("box",METAL,p+Vector3(.52,3.32,0),Vector3(.34,.096,.18))
    piece("box",Color("f1e4c3"),p+Vector3(.52,3.266,0),Vector3(.26,.021,.12))

func rad(p:Vector3,r:float,h:float,a:float)->Vector3:
    return p+Vector3(cos(a)*r,h,sin(a)*r)

func ring(p:Vector3,inner:float,outer:float,h0:float,h1:float,ma:Material,drape:bool=false,n:int=72)->MeshInstance3D:
    var st:SurfaceTool=b.start_surface()
    for i in range(n):
        var a:=TAU*float(i)/n
        var z:=TAU*float(i+1)/n
        var A:=rad(p,inner,h0,a)
        var B:=rad(p,outer,h1,a)
        var C:=rad(p,outer,h1,z)
        var D:=rad(p,inner,h0,z)
        if drape:
            b.drape_quad(st,A,D,C,B,h0,2.0)
        elif inner<=0.001 and h0==h1:
            b.tri(st,A,B,C,Vector2(A.x,A.z),Vector2(B.x,B.z),Vector2(C.x,C.z),Vector3.UP)
        else:
            var normal:Vector3=(C-A).cross(B-A).normalized()
            b.quad(st,A,B,C,D,B.distance_to(C),maxf(A.distance_to(B),.001),normal)
    return b.finish(root,st,ma)

func round_collision(p:Vector3,r:float,h:float)->void:
    var body:=StaticBody3D.new()
    var c:=CollisionShape3D.new()
    var shape:=CylinderShape3D.new()
    shape.radius=r
    shape.height=h
    c.shape=shape
    body.position=p
    body.add_child(c)
    root.add_child(body)

func fountain()->void:
    var deck:=ring(FOUNTAIN,8.0,17.92,.048,.048,b.square_pavers_033(),true)
    deck.name="FountainPavedForecourt033"
    ring(FOUNTAIN,13.25,13.47,.056,.056,mat(DECK),true)
    ring(FOUNTAIN,16.9,17.15,.056,.056,mat(DECK.lightened(.18)),true)
    var h:float=b.elevation(FOUNTAIN)
    for i in range(48):h=maxf(h,b.elevation(rad(FOUNTAIN,8.70,0,TAU*i/48.0)))
    var p:=Vector3(FOUNTAIN.x,h,FOUNTAIN.z)
    var basin:=ring(p,8.12,8.70,.47,.47,mat(STONE))
    basin.name="GraniteFountain033"
    ring(p,8.07,8.12,.18,.47,mat(STONE.darkened(.21)))
    ring(p,8.7,8.72,.47,-1.7,mat(STONE.darkened(.12)))
    ring(p,8.35,8.40,.48,.48,mat(DECK.lightened(.08)))
    var water:=ShaderMaterial.new()
    water.shader=WATER
    var w:=ring(p,0,8.10,.31,.31,water)
    w.name="AnimatedWater033"
    round_collision(p+Vector3.UP*.22,8.66,.47)
    var jets:=ShaderMaterial.new()
    jets.shader=JETS
    var stream:SurfaceTool=b.start_surface()
    for i in range(34):
        var a:=TAU*i/34.0
        arc_jet(stream,p,rad(Vector3.ZERO,7.36,.34,a),rad(Vector3.ZERO,4.92,.32,a),.78+.21*sin(a*7),.032,float(i))
    for i in range(12):
        var a:=TAU*i/12.0
        arc_jet(stream,p,rad(Vector3.ZERO,1.52,.34,a),rad(Vector3.ZERO,2.25,.32,a),2.12+.17*sin(a*3),.038,float(i+34))
    for i in range(5):
        var a:=TAU*i/5.0
        arc_jet(stream,p,rad(Vector3.ZERO,.21,.34,a),rad(Vector3.ZERO,.86,.31,a),3.05+.23*sin(a),.045,float(i+46))
    var fx:MeshInstance3D=b.finish(root,stream,jets)
    fx.name="FountainJets033"
    fx.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    for i in range(14):
        var a:=TAU*i/14.0
        if i in [1,4,8,11]:continue
        for j in range(3):
            bench(b.on_ground(rad(FOUNTAIN,14.72,0,a+(j-1)*.119)),-a-PI/2-(j-1)*.119)
        if i%2==0:
            lamp(b.on_ground(rad(FOUNTAIN,16.31,0,a+.04)))
            bin(b.on_ground(rad(FOUNTAIN,14.95,0,a+.15)))

func arc_jet(st:SurfaceTool,p:Vector3,s:Vector3,e:Vector3,h:float,r:float,seed:float)->void:
    var axis:Vector3=(e-s).cross(Vector3.UP).normalized()
    for k in range(18):
        var t0:=float(k)/18.0
        var t1:=float(k+1)/18.0
        var a:=p+s.lerp(e,t0)+Vector3.UP*(4.0*h*t0*(1.0-t0))
        var c:=p+s.lerp(e,t1)+Vector3.UP*(4.0*h*t1*(1.0-t1))
        var normal:=axis.cross(c-a).normalized()
        for d in [axis,normal]:
            b.tri(st,a-d*r,c-d*r,c+d*r,Vector2(t0,seed),Vector2(t1,seed),Vector2(t1,seed+0.4),normal)
            b.tri(st,a-d*r,c+d*r,a+d*r,Vector2(t0,seed),Vector2(t1,seed+0.4),Vector2(t0,seed+0.4),normal)

func rotunda()->void:
    var g:=Vector3(34.85,0,-40.12)
    var p:Vector3=b.on_ground(g,.12)
    var pale:=Color("e2dacf")
    var iron:=Color("56515a")
    ring(g,0,4.31,.063,.063,b.square_pavers_033(),true)
    ring(p,0,3.07,.15,.15,mat(DECK))
    ring(p,3.07,3.09,.15,-.35,mat(DECK))
    for i in range(8):
        var a:=TAU*i/8.0+PI/8.0
        piece("cyl",pale,rad(p,2.73,1.91,a),Vector3(.33,3.36,.33))
        piece("box",pale,rad(p,2.73,.30,a),Vector3(.46,.22,.46),-a)
        piece("box",pale,rad(p,2.73,3.55,a),Vector3(.44,.16,.44),-a)
    var top:=ring(p,2.37,3.15,3.65,3.65,mat(pale))
    top.name="Rotunda033"
    ring(p,3.15,3.15,3.58,3.93,mat(pale))
    ring(p,2.37,3.0,3.99,3.99,mat(iron))
    for i in range(8):
        var a:=TAU*i/8.0+PI/8.0
        for j in range(11):
            var r0:=2.62*cos(j*PI/22.0)
            var r1:=2.62*cos((j+1)*PI/22.0)
            var y0:=3.9+1.54*sin(j*PI/22.0)
            var y1:=3.9+1.54*sin((j+1)*PI/22.0)
            var start:=rad(p,r0,y0,a)
            var finish:=rad(p,r1,y1,a)
            var axis:Vector3=(finish-start).normalized()
            var basis:=Basis.looking_at(axis,Vector3.LEFT if absf(axis.dot(Vector3.UP))>.99 else Vector3.UP)
            var k:="box"+iron.to_html(false)
            piece("box",iron,(start+finish)*.5,Vector3.ONE)
            surfaces[k][-1]=Transform3D(basis*Basis.from_scale(Vector3(.047,.054,start.distance_to(finish)+.015)),(start+finish)*.5)
    piece("cyl",iron,p+Vector3.UP*5.45,Vector3(.23,.18,.23))

func flowerbed(g:Vector3,r:float,style:int)->void:
    ring(g,0,r,.060,.060,mat(Color("524636")),true,48)
    ring(g,r-.16,r+.04,.08,.08,mat(DECK),true,48)
    var flowers: Array[Color]=[Color("c69f69"),Color("e1c3ba"),Color("a35b72")]
    for i in range(roundi(r*28.0)):
        var a:=i*2.399963
        var rr:float=sqrt(fmod(float(i)*.618033988,1.0))*r*.88
        var p:Vector3=b.on_ground(rad(g,rr,0,a),.078)
        var s:=.75+.25*sin(i*1.133)
        piece("cyl",Color("455a2c"),p+Vector3.UP*(.077*s),Vector3(.16,.18,.16)*s)
        piece("cyl",flowers[(style+(1 if (i%7==0) else 0))%3],p+Vector3.UP*(.19*s),Vector3(.118,.055,.118)*s)
