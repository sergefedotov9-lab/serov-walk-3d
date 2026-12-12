extends RefCounted

var surfaces: Dictionary={}
var world: Node3D
var b
var rng:=RandomNumberGenerator.new()
var paint: Dictionary={
    "trunk":Color("66513c"),"bark_light":Color("b1a08a"),
    "leaf_gold":Color("b8833a"),"leaf_olive":Color("89723b"),"leaf_copper":Color("9c6533"),
    "court_trim":Color("a77a57"),"court_post":Color("727473"),"court_line":Color("cecbc2"),
    "wood":Color("7d6249"),"steel":Color("626765"),"pole":Color("828687"),"lamp":Color("d4cab6"),
    "tire":Color("272625"),"wheel":Color("938d83"),"glass":Color("526271"),
    "car_red":Color("985749"),"car_blue":Color("68838b"),"headlight":Color("eee3cb"),
    "taillight":Color("993e32"),"dust":Color("524a3d"),"threshold":Color("7e7770"),"planted_border":Color("777369"),
    "soil_dark":Color("4b4031"),"leaf_ocher":Color("9b6430"),"leaf_brown":Color("6d492e"),
    "leaf_faded":Color("9a804f"),"shrub_deep":Color("5e5d38"),"shrub_light":Color("938442"),
    "shrub_russet":Color("9b6036"),"goal_pipe":Color("9c5541"),"net":Color("a7a08a"),
    "galvanized":Color("72756b")
}

func st(key: String) -> SurfaceTool:
    if not surfaces.has(key): surfaces[key]=b.start_surface()
    return surfaces[key] as SurfaceTool

func tri(k: String,a: Vector3,c: Vector3,d: Vector3)->void:
    var n: Vector3=(c-a).cross(d-a).normalized()
    if n.length_squared()<.001:return
    b.tri(st(k),a,c,d,Vector2.ZERO,Vector2(1,0),Vector2(.5,1),n)

func quad(k: String,a: Vector3,c:Vector3,d:Vector3,e:Vector3)->void:
    tri(k,a,c,d)
    tri(k,a,d,e)

func box(k: String,center: Vector3,size: Vector3,rot: float=0.0)->void:
    var s: Vector3=size*.5
    var transform_r:=Basis(Vector3.UP,rot)
    var vs: Array[Vector3]=[]
    for y in [-1,1]:
        for q in [Vector2(-1,-1),Vector2(1,-1),Vector2(1,1),Vector2(-1,1)]:
            vs.append(center+transform_r*Vector3(q.x*s.x,y*s.y,q.y*s.z))
    for loop in [[0,1,2,3],[7,6,5,4],[4,5,1,0],[5,6,2,1],[6,7,3,2],[7,4,0,3]]:
        quad(k,vs[loop[0]],vs[loop[1]],vs[loop[2]],vs[loop[3]])

func tube(k: String,p0: Vector3,p1: Vector3,r0:float,r1:float,sides:int=7)->void:
    var v: Vector3=(p1-p0).normalized()
    var va: Vector3=v.cross(Vector3.UP if absf(v.dot(Vector3.UP))<.96 else Vector3.RIGHT).normalized()
    var vb: Vector3=v.cross(va)
    for i in range(sides):
        var a: float=TAU*float(i)/sides
        var c: float=TAU*float(i+1)/sides
        var d0: Vector3=va*cos(a)+vb*sin(a)
        var d1: Vector3=va*cos(c)+vb*sin(c)
        quad(k,p0+r0*d0,p0+r0*d1,p1+r1*d1,p1+r1*d0)
        if r1>.005: tri(k,p1,p1+r1*d0,p1+r1*d1)

func at(x: float,z: float,lift:float=0.0)->Vector3:
    return b.on_ground(Vector3(x,0,z),lift)

func bench(x:float,z:float,heading:float)->void:
    var root: Vector3=at(x,z)
    var r:=Basis(Vector3.UP,heading)
    for px in [-.66,.66]:
        box("steel",root+r*Vector3(px,.22,0),Vector3(.09,.44,.49),heading)
        box("steel",root+r*Vector3(px,.59,.22),Vector3(.04,.62,.045),heading)
    for zz in [-.17,-.05,.07,.19]:
        box("wood",root+r*Vector3(0,.46,zz),Vector3(1.70,.052,.10),heading)
    for yy in [.66,.78,.9]:
        box("wood",root+r*Vector3(0,yy,.23),Vector3(1.69,.105,.04),heading)

func lamp(x:float,z:float,flip:float)->void:
    var p: Vector3=at(x,z)
    tube("pole",p,p+Vector3(0,5.6,0),.105,.064,9)
    tube("pole",p+Vector3(0,5.6,0),p+Vector3(flip*.29,6.18,0),.064,.043,8)
    tube("pole",p+Vector3(flip*.29,6.18,0),p+Vector3(flip*.84,6.35,0),.043,.034,8)
    box("steel",p+Vector3(flip*.85,6.36,0),Vector3(.42,.10,.245))
    box("lamp",p+Vector3(flip*.88,6.29,0),Vector3(.29,.035,.16))

func tree(x:float,z:float,height:float,leaves:bool)->void:
    var p: Vector3=at(x,z)
    var top:=p+Vector3(.28,height*.89,-.21)
    tube("bark_light",p,top,.16,.026,8)
    for i in range(10):
        var h: float=height*(.38+.052*i)
        var a:float=i*2.399963+rng.randf_range(-.23,.23)
        var d:=Vector3(cos(a),0,sin(a))
        var start:Vector3=p+Vector3.UP*h+Vector3(.18,0,-.12)
        var tip:Vector3=start+d*height*rng.randf_range(.15,.26)+Vector3.UP*height*rng.randf_range(.08,.14)
        tube("trunk",start,start.lerp(tip,.57),.048,.020,6)
        tube("trunk",start.lerp(tip,.57),tip,.020,.008,5)
        for k in range(3):
            var base:Vector3=start.lerp(tip,.46+k*.15)
            var fork:Vector3=base.lerp(tip,.55)+Vector3(-d.z,.94,d.x)*rng.randf_range(-.62,.75)+Vector3.UP*.50
            tube("trunk",base,fork,.016,.005,5)
            if not leaves:continue
            for leaf in range(32):
                var pos:Vector3=fork+Vector3(rng.randf_range(-1.06,1.06),rng.randf_range(-.66,.69),rng.randf_range(-1.02,1.02))
                var y:float=rng.randf_range(-PI,PI)
                var w:float=rng.randf_range(.075,.20)
                var e:=Vector3(cos(y)*w,.08,sin(y)*w)
                var up:=Vector3(.025,w*.88,.013)
                var key: String=["leaf_gold","leaf_olive","leaf_copper"][rng.randi_range(0,2)]
                quad(key,pos-e-up,pos+e*.72-up*.68,pos+e+up*.62,pos-e*.54+up)

func car(x:float,z:float,heading:float,color:String)->void:
    var p:Vector3=at(x,z)
    var r:=Basis(Vector3.UP,heading)
    box("dust",p+r*Vector3(0,.20,0),Vector3(4.0,.25,1.49),heading)
    box(color,p+r*Vector3(0,.52,0),Vector3(4.22,.55,1.64),heading)
    box(color,p+r*Vector3(-.26,1.03,0),Vector3(2.05,.46,1.43),heading)
    box(color,p+r*Vector3(-.31,1.29,0),Vector3(1.85,.10,1.39),heading)
    for xoff in [-1.22,1.15]:
        for side in [-1,1]:
            tube("tire",p+r*Vector3(xoff,.33,side*.71),p+r*Vector3(xoff,.33,side*.89),.30,.30,14)
            tube("wheel",p+r*Vector3(xoff,.33,side*.892),p+r*Vector3(xoff,.33,side*.906),.17,.17,12)
    for side in [-1,1]:
        for xx in [-.92,-.27,.45]:
            box("glass",p+r*Vector3(xx,1.077,side*.723),Vector3(.53,.268,.025),heading)
        box("headlight",p+r*Vector3(2.12,.62,side*.58),Vector3(.06,.14,.29),heading)
        box("taillight",p+r*Vector3(-2.13,.56,side*.61),Vector3(.04,.14,.315),heading)
    box("glass",p+r*Vector3(.78,1.076,0),Vector3(.061,.32,1.19),heading)
    box("glass",p+r*Vector3(-1.295,1.064,0),Vector3(.054,.31,1.17),heading)
    for xoff in [-2.145,2.15]:
        box("steel",p+r*Vector3(xoff,.40,0),Vector3(.13,.11,1.64),heading)

func court()->void:
    # Planimetric outline from OSM 655077940, kept in map coordinates.
    var raw: Array[Vector2]=[Vector2(2658.16,-326.08),Vector2(2659.19,-322.79),Vector2(2661.04,-309.02),Vector2(2660.22,-305.74),Vector2(2658.16,-302.86),Vector2(2613.62,-295.95),Vector2(2609.09,-296.98),Vector2(2606.61,-300.47),Vector2(2603.73,-314.04),Vector2(2605.59,-319.17),Vector2(2608.88,-321.42),Vector2(2654.46,-327.93)]
    var points: Array=[]
    for p in raw: points.append(Vector3(p.x,0,p.y))
    b.paved_area(world,points,"yard_asphalt")
    for i in range(raw.size()):
        var a:Vector2=raw[i]
        var c:Vector2=raw[(i+1)%raw.size()]
        var len:float=a.distance_to(c)
        var n:int=maxi(1,ceili(len/2.6))
        for j in range(n):
            if i==5 and j<1: continue # open entrance gap
            var start:Vector2=a.lerp(c,float(j)/n)
            var end:Vector2=a.lerp(c,float(j+1)/n)
            var s:Vector3=at(start.x,start.y,.03)
            var e:Vector3=at(end.x,end.y,.03)
            quad("court_trim",s,e,e+Vector3.UP*.91,s+Vector3.UP*.91)
            tube("court_post",s+Vector3.UP*.89,e+Vector3.UP*.89,.024,.024,5)
            tube("court_post",s,s+Vector3.UP*1.14,.033,.031,5)
    var c:=Vector2(2632.1,-311.9)
    for i in range(42):
        var a:float=TAU*float(i)/42.0
        var d:float=TAU*float(i+1)/42.0
        var p0:Vector2=c+Vector2(cos(a),sin(a))*4.3
        var p1:Vector2=c+Vector2(cos(d),sin(d))*4.3
        var p2:Vector2=c+Vector2(cos(d),sin(d))*4.38
        var p3:Vector2=c+Vector2(cos(a),sin(a))*4.38
        quad("court_line",at(p0.x,p0.y,.06),at(p1.x,p1.y,.06),at(p2.x,p2.y,.06),at(p3.x,p3.y,.06))

func strip(key:String,a:Vector2,c:Vector2,width:float,lift:float)->void:
    var direction:Vector2=(c-a).normalized()
    if a.distance_to(c)<.16: return
    var q:Vector2=Vector2(-direction.y,direction.x)*width*.5
    b.drape_quad(st(key),Vector3(a.x+q.x,0,a.y+q.y),Vector3(c.x+q.x,0,c.y+q.y),
        Vector3(c.x-q.x,0,c.y-q.y),Vector3(a.x-q.x,0,a.y-q.y),lift,1.9)

func front_path(foot: Vector3)->void:
    # Matches the existing driveway centreline; stop at the edge instead of painting over it.
    var a:=Vector2(2552.99,-252.68)
    var c:=Vector2(2691.79,-270.48)
    var start:=Vector2(foot.x,foot.z)
    var near:=Geometry2D.get_closest_point_to_segment(start,a,c)
    var delta:Vector2=near-start
    if delta.length()<2.63: return
    var shoulder:Vector2=near-delta.normalized()*2.49
    strip("paver_030",start,shoulder,1.76,.045)

func leaf_scatter(x:float,z:float,radius:float,count:int)->void:
    for i in range(count):
        var phi:float=rng.randf()*TAU
        var distance:float=sqrt(rng.randf())*radius
        var center:Vector3=at(x+cos(phi)*distance,z+sin(phi)*distance,.033)
        var a:float=rng.randf()*TAU
        var size:float=rng.randf_range(.032,.077)
        var edge:=Vector3(cos(a),0,sin(a))*size
        var side:=Vector3(-edge.z,.004,edge.x)*.42
        var key:String=["leaf_ocher","leaf_brown","leaf_faded"][rng.randi_range(0,2)]
        quad(key,center-edge,center+side,center+edge*.80,center-side*.86)

func bed(x:float,z:float,long_radius:float,short_radius:float)->void:
    var ring: Array[Vector2]=[]
    var center:=Vector2(x,z)
    for i in range(20):
        var a:float=TAU*float(i)/20.0
        ring.append(center+Vector2(cos(a)*long_radius,sin(a)*short_radius))
    for j in range(20):
        var p:Vector2=ring[j]
        var q:Vector2=ring[(j+1)%20]
        var p0:Vector2=p.lerp(center,.055)
        var q0:Vector2=q.lerp(center,.055)
        var a0:Vector3=at(p.x,p.y,.040)
        var a1:Vector3=at(q.x,q.y,.040)
        var b0:Vector3=at(p.x,p.y,.145)
        var b1:Vector3=at(q.x,q.y,.145)
        var c0:Vector3=at(p0.x,p0.y,.145)
        var c1:Vector3=at(q0.x,q0.y,.145)
        quad("planted_border",a0,a1,b1,b0)
        quad("planted_border",b0,b1,c1,c0)
        b.drape_triangle(st("soil_dark"),Vector3(x,0,z),Vector3(p0.x,0,p0.y),Vector3(q0.x,0,q0.y),.053,1.9)

func shrub(x:float,z:float,radius:float,height:float)->void:
    var origin:Vector3=at(x,z)
    for j in range(9):
        var phi:float=rng.randf()*TAU
        var dx:float=cos(phi)
        var dz:float=sin(phi)
        var end:Vector3=origin+Vector3(dx*radius*.65,height*rng.randf_range(.50,.90),dz*radius*.65)
        tube("trunk",origin+Vector3.UP*.10,end,.013,.004,5)
        for k in range(33):
            var r:float=sqrt(rng.randf())*radius*.68
            var a:float=TAU*rng.randf()
            var pos:Vector3=end+Vector3(cos(a)*r,rng.randf_range(-.26,.46)*height,sin(a)*r)
            var half:float=rng.randf_range(.055,.126)
            var d:=Vector3(cos(a)*half,.009,sin(a)*half)
            var up:=Vector3(-d.z,.065,d.x)*.65
            var key:String=["shrub_deep","shrub_light","shrub_russet"][rng.randi_range(0,2)]
            quad(key,pos-d,pos+up,pos+d,pos-up*.63)

func goal(x:float,z:float,flip:float)->void:
    var p:Vector3=at(x,z,.035)
    var yaw:float=.121
    var r:=Basis(Vector3.UP,yaw)
    var west:Vector3=p+r*Vector3(0,0,-.93)
    var east:Vector3=p+r*Vector3(0,0,.93)
    var back:Vector3=r*Vector3(flip*.83,0,0)
    for q in [west,east]:
        tube("goal_pipe",q,q+Vector3.UP*1.22,.034,.034,7)
        tube("goal_pipe",q,q+back,.026,.026,7)
        tube("goal_pipe",q+Vector3.UP*1.17,q+back+Vector3.UP*.61,.025,.025,7)
    tube("goal_pipe",west+Vector3.UP*1.22,east+Vector3.UP*1.22,.032,.032,7)
    tube("goal_pipe",west+back,east+back,.025,.025,7)
    for i in range(11):
        var start:Vector3=west.lerp(east,float(i)/10.0)
        tube("net",start+Vector3.UP*1.16,start+back+Vector3.UP*.025,.006,.006,4)
    for i in range(1,6):
        var t:float=float(i)/6.0
        tube("net",west+back*t+Vector3.UP*(1.16*(1.0-t)),east+back*t+Vector3.UP*(1.16*(1.0-t)),.006,.006,4)

func dressing()->void:
    # Scenography only. Preserve all externally mapped footprint and road coordinates.
    var beds: Array[Vector4]=[Vector4(2616.8,-277.8,5.6,2.1),Vector4(2652.1,-281.4,6.6,2.3),
         Vector4(2674.0,-287.8,4.6,1.85),Vector4(2588.0,-279.2,3.8,2.15),Vector4(2639.1,-285.3,4.0,1.75)]
    for q in beds:
        bed(q.x,q.y,q.z,q.w)
        for i in range(5):
            shrub(q.x+(float(i)-2.0)*q.z*.32,q.y+sin(float(i))*q.w*.37,rng.randf_range(.61,.91),rng.randf_range(.73,1.33))
        leaf_scatter(q.x,q.y,q.z*.8,76)
    for q in [Vector3(2610.,-278.4,7.3),Vector3(2659.5,-282.9,8.5),Vector3(2589.0,-278.8,6.8),Vector3(2683.3,-284.0,8.9),Vector3(2640.2,-284.8,6.3)]:
        tree(q.x,q.y,q.z,true)
        leaf_scatter(q.x,q.y,2.65,98)
    strip("paver_030",Vector2(2613.,-267.9),Vector2(2616.7,-274.3),1.69,.048)
    strip("paver_030",Vector2(2616.7,-274.3),Vector2(2622.7,-290.0),1.69,.048)
    strip("paver_030",Vector2(2659.3,-273.3),Vector2(2659.3,-278.0),1.61,.048)
    strip("paver_030",Vector2(2659.3,-278.0),Vector2(2664.7,-294.4),1.61,.048)
    bench(2650.0,-279.6,.12)
    bench(2590.3,-276.9,.12)
    goal(2610.2,-309.5,-1.0)
    goal(2655.5,-314.9,1.0)
    for q in [Vector2(2627.4,-269.50),Vector2(2645.6,-271.9),Vector2(2673.3,-275.45)]:
        var a:Vector3=at(q.x,q.y)
        tube("galvanized",a,a+Vector3.UP*.73,.041,.039,8)

func entrances()->void:
    var models: Array=world.get_parent().find_children("Lenina238ABlender029","Node3D",true,false)
    if models.is_empty():return
    var shell:Node3D=models[0] as Node3D
    var east:=Vector3(2700.79,0,-260.36)
    var west:=Vector3(2571.25,0,-245.02)
    var along:Vector3=(west-east).normalized()
    var outward:=Vector3(along.z,0,along.x)
    var bay_count:int=roundi(east.distance_to(west)/3.13)
    var collision:SurfaceTool=b.start_surface()
    var ramp_count:=0
    var rotation:float=atan2(-along.z,along.x)
    for i in range(3,bay_count,7):
        var c:Vector3=east.lerp(west,(float(i)+.5)/bay_count)
        var off:float=.93
        var grade:float=b.elevation(c+outward*off)
        var top:float=shell.position.y+.43
        var rise:float=top-grade
        if rise<.22:
            front_path(c+outward*off)
            continue
        if rise>3.5: continue
        var count:int=clampi(ceili(rise/.169),2,21)
        var depth:float=float(count)*.33
        var foot:Vector3=c+outward*(off+depth)
        grade=b.elevation(foot)
        rise=top-grade
        if rise<.22 or rise>3.65:continue
        count=clampi(ceili(rise/.177),2,22)
        var riser:float=rise/count
        for j in range(count):
            var p:Vector3=c+outward*(off+depth*(1.0-(float(j)+.5)/count))
            p.y=grade+riser*(float(j)+.5)
            box("threshold",p,Vector3(2.06,riser+.08,depth/count+.026),rotation)
        var start:Vector3=foot
        start.y=grade+.03
        var target:Vector3=c+outward*.34
        target.y=top
        b.quad(collision,start-along*.96,start+along*.96,target+along*.96,target-along*.96,1.92,depth,Vector3.UP)
        for side in [-.93,.93]:
            var a:Vector3=start+along*side
            var d:Vector3=target+along*side
            tube("steel",a,a+Vector3.UP*.94,.028,.028,5)
            tube("steel",d,d+Vector3.UP*.94,.028,.028,5)
            tube("steel",a.lerp(d,.51),a.lerp(d,.51)+Vector3.UP*.94,.028,.028,5)
            tube("steel",a+Vector3.UP*.94,d+Vector3.UP*.94,.033,.033,6)
        front_path(foot)
        ramp_count+=1
    if ramp_count>0:
        var invisible:MeshInstance3D=b.finish(world,collision,b.flat_material("yard_ramp_collision",Color.WHITE,1.0),true)
        invisible.hide()

func build(parent: Node3D,builder)->void:
    b=builder
    rng.seed=238029
    world=Node3D.new()
    world.name="ResidentialCourtyard029"
    parent.add_child(world)
    court()
    entrances()
    dressing()
    # Dressed positions are illustrative; none change mapped carriageways or polygons.
    for q in [[2590.,-278.,8.0,true],[2608.,-333.,8.8,true],[2666.,-320.,9.2,true],[2687.,-287.,7.1,false],[2575.,-260.,9.1,true],[2641.,-283.,7.4,false],[2669.,-275.,7.9,true],[2638.,-335.,9.4,true]]:
        tree(q[0],q[1],q[2],q[3])
    for q in [Vector2(2614,-290),Vector2(2640,-291),Vector2(2662,-298)]:
        bench(q.x,q.y,.13)
    for q in [Vector2(2571,-262),Vector2(2602,-284),Vector2(2676,-304)]:
        lamp(q.x,q.y,1.0)
    car(2603.5,-261.8,.115,"car_red")
    car(2670.5,-269.8,.115,"car_blue")
    for key in surfaces:
        var tint:Color=paint.get(key,Color.GRAY)
        var rough:float=.36 if key=="glass" else (.73 if key.begins_with("car_") else .92)
        var mat: StandardMaterial3D=b.flat_material("yard_"+str(key),tint,rough)
        if key=="paver_030": mat=b.material("pavers")
        if key=="soil_dark": mat=b.landmark_finish_028("yard_soil_030","soil",Color("8a795f"),.51)
        if key in ["pole","wheel","steel"]:mat.metallic=.18
        if key.begins_with("car_"):mat.metallic=.24
        var m:MeshInstance3D=b.finish(world,surfaces[key],mat)
        m.name="Yard_"+str(key)
