extends RefCounted

var props:=SurfaceTool.new()
var paint:=SurfaceTool.new()
var city
const STEEL=Color("656965")
const CONCRETE=Color("8b8474")
const WOOD=Color("78604c")
const DARK=Color("262a29")
const BUS_BLUE=Color("49687b")
const SIGN_BLUE=Color("315e88")
const CLEAR=Color("657e81")
const PALE=Color("dedbd0")
const ZINC=Color("9b9b87")
const STOP_RED=Color("a35b50")

func init(builder)->void:
    city=builder
    props.begin(Mesh.PRIMITIVE_TRIANGLES)
    paint.begin(Mesh.PRIMITIVE_TRIANGLES)

func at(x:float,z:float,h:float=0.0)->Vector3:
    return city.on_ground(Vector3(x,0,z),h)

func mesh_face(tint:Color,a:Vector3,b:Vector3,c:Vector3)->void:
    var n:Vector3=(c-a).cross(b-a).normalized()
    if n.length_squared()<.001:return
    var uvs: Array[Vector2]=[Vector2.ZERO,Vector2(1,0),Vector2(.6,1)]
    var points: Array[Vector3]=[a,b,c]
    for i in range(3):
        props.set_color(tint)
        props.set_normal(n)
        props.set_uv(uvs[i])
        props.add_vertex(points[i])

func face(tint:Color,a:Vector3,b:Vector3,c:Vector3,d:Vector3)->void:
    mesh_face(tint,a,b,c)
    mesh_face(tint,a,c,d)

func box(tint:Color,center:Vector3,size:Vector3,r:Basis=Basis.IDENTITY)->void:
    var s:Vector3=size*.5
    var v: Array[Vector3]=[]
    for y in [-1,1]:
        for q in [Vector2(-1,-1),Vector2(1,-1),Vector2(1,1),Vector2(-1,1)]:
            v.append(center+r*Vector3(q.x*s.x,y*s.y,q.y*s.z))
    for k in [[0,1,2,3],[7,6,5,4],[4,5,1,0],[5,6,2,1],[6,7,3,2],[7,4,0,3]]:
        face(tint,v[k[0]],v[k[1]],v[k[2]],v[k[3]])

func tube(tint:Color,a:Vector3,b:Vector3,low:float,high:float,sides:int=7)->void:
    var up:Vector3=(b-a).normalized()
    if up.length_squared()<.001:return
    var axis:Vector3=up.cross(Vector3.UP if absf(up.y)<.96 else Vector3.RIGHT).normalized()
    var other:Vector3=up.cross(axis).normalized()
    for i in range(sides):
        var alpha:float=TAU*float(i)/sides
        var beta:float=TAU*float(i+1)/sides
        var v:Vector3=axis*cos(alpha)+other*sin(alpha)
        var w:Vector3=axis*cos(beta)+other*sin(beta)
        face(tint,a+v*low,a+w*low,b+w*high,b+v*high)
        mesh_face(tint,b,b+w*high,b+v*high)

func bench(p:Vector3,r:Basis,width:float=1.61)->void:
    for side in [-.36,.36]:
        box(STEEL,p+r*Vector3(side*width,.23,.06),Vector3(.06,.46,.39),r)
        box(STEEL,p+r*Vector3(side*width,.57,.20),Vector3(.052,.51,.049),r)
    for z in [-.124,0,.124]:
        box(WOOD,p+r*Vector3(0,.465,z),Vector3(width,.042,.105),r)
    for y in [.67,.787,.905]:
        box(WOOD,p+r*Vector3(0,y,.205),Vector3(width,.092,.055),r)

func bin(p:Vector3)->void:
    tube(DARK,p+Vector3.UP*.11,p+Vector3.UP*.65,.167,.195,9)
    tube(STEEL,p+Vector3.UP*.652,p+Vector3.UP*.698,.211,.211,9)
    tube(CONCRETE,p+Vector3.UP*.005,p+Vector3.UP*.12,.125,.139,8)

func stop(p:Vector3,r:Basis,flags:int)->void:
    var post:Vector3=p+r*Vector3(-1.22,0,-.75) if flags&1 else p
    post=city.on_ground(post)
    tube(ZINC,post,post+Vector3.UP*2.39,.039,.037,8)
    box(SIGN_BLUE,post+r*Vector3(0,2.25,-.016),Vector3(.39,.29,.047),r)
    box(PALE,post+r*Vector3(0,2.27,-.043),Vector3(.243,.096,.012),r)
    box(DARK,post+r*Vector3(-.052,2.212,-.045),Vector3(.034,.031,.011),r)
    box(DARK,post+r*Vector3(.052,2.212,-.045),Vector3(.034,.031,.011),r)
    box(PALE,post+r*Vector3(0,1.88,-.054),Vector3(.27,.29,.022),r)
    for h in [1.81,1.85,1.89,1.93]:
        box(STEEL,post+r*Vector3(.008,h,-.069),Vector3(.189,.009,.005),r)
    if flags&1:
        for xx in [-1.14,1.14]:
            for zz in [-.5,.57]:
                var q:Vector3=city.on_ground(p+r*Vector3(xx,0,zz))
                tube(STEEL,q,p+r*Vector3(xx,2.48,zz),.048,.043,7)
        box(BUS_BLUE,p+r*Vector3(0,2.51,.017),Vector3(2.84,.12,1.52),r)
        box(CLEAR,p+r*Vector3(0,1.40,.56),Vector3(2.24,1.68,.041),r)
        box(STEEL,p+r*Vector3(0,.53,.58),Vector3(2.28,.27,.078),r)
        box(ZINC,p+r*Vector3(0,2.25,.573),Vector3(2.32,.081,.072),r)
        box(ZINC,p+r*Vector3(0,1.21,.573),Vector3(2.32,.042,.071),r)
        box(CLEAR,p+r*Vector3(-1.13,1.43,.164),Vector3(.046,1.55,.765),r)
    if flags&2:
        var q:Vector3=city.on_ground(p+r*Vector3(0,0,.23 if flags&1 else .61))
        bench(q,r,1.83 if flags&1 else 1.53)
    if flags&4:
        bin(city.on_ground(p+r*Vector3(1.38,0,.19)))

func lamp(p:Vector3,r:Basis,road_direction:Vector3)->void:
    var h:float=6.9
    var side:Vector3=road_direction.normalized() if road_direction.length_squared()>.1 else r*Vector3.FORWARD
    var bend:Vector3=p+Vector3.UP*(h-.52)
    var end:Vector3=p+Vector3.UP*h+side*.93
    tube(CONCRETE,p,p+Vector3.UP*.19,.093,.092,8)
    tube(STEEL,p+Vector3.UP*.16,bend,.074,.046,7)
    tube(ZINC,bend,bend.lerp(end,.48)+Vector3.UP*.16,.046,.039,6)
    tube(ZINC,bend.lerp(end,.48)+Vector3.UP*.16,end,.039,.029,6)
    var cap_at:Vector3=end+side*.13
    var orient:=Basis(Vector3.UP,atan2(-side.z,side.x))
    box(STEEL,cap_at,Vector3(.44,.102,.215),orient)
    box(PALE,cap_at-Vector3.UP*.06,Vector3(.325,.028,.157),orient)

func light_signal(p:Vector3,r:Basis,pedestrian:bool)->void:
    var h:float=2.27 if pedestrian else 3.02
    tube(ZINC,p,p+Vector3.UP*(h+.16),.059,.052,8)
    box(DARK,p+r*Vector3(0,h,-.085),Vector3(.20,.41 if pedestrian else .55,.15),r)
    var eyes: Array[Color]=[Color("a94b39"),Color("7e6537"),Color("466d52")]
    for i in range(2 if pedestrian else 3):
        var c:Vector3=p+r*Vector3(0,h+.164-float(i)*.163,-.166)
        var hood:Vector3=r*Vector3(0,0,-.07)
        tube(DARK,c,c+hood,.059,.054,10)
        tube(eyes[(2*i) if pedestrian else i],c+hood,c+hood*1.08,.042,.042,10)

func gate(p:Vector3,r:Basis,lift:bool)->void:
    for side in [-1.0,1.0]:
        var at_post:Vector3=city.on_ground(p+r*Vector3(0,0,side*1.63))
        tube(STEEL,at_post,at_post+Vector3.UP*1.55,.06,.055,7)
    if lift:
        var end:Vector3=p+r*Vector3(0,1.1,-1.59)
        box(STOP_RED,end,Vector3(.19,.28,.18),r)
        for i in range(7):
            var a:Vector3=end+r*Vector3(0,float(i)*.36,float(i)*.19)
            var b:Vector3=end+r*Vector3(0,float(i+1)*.36,float(i+1)*.19)
            tube(PALE if i%2 else STOP_RED,a,b,.032,.032,5)
    else:
        for side in [-1.0,1.0]:
            var a:Vector3=p+r*Vector3(0,0,side*1.63)
            var b:Vector3=p+r*Vector3(side*1.29,0,side*1.14)
            for h in [.33,1.31]:
                tube(STEEL,a+Vector3.UP*h,b+Vector3.UP*h,.025,.025,5)
            for i in range(7):
                var c:Vector3=a.lerp(b,float(i)/6.0)
                tube(STEEL,c+Vector3.UP*.32,c+Vector3.UP*1.32,.014,.014,5)

func stripe(p:Vector3,along:Vector3,across:Vector3,length:float,width:float)->void:
    var a:Vector3=along*length*.5
    var b:Vector3=across*width*.5
    city.drape_quad(paint,p-a-b,p+a-b,p+a+b,p-a+b,.057,3.0)

func zebra(p:Vector3,road_axis:Vector3,width:float)->void:
    var lane:=Vector3(-road_axis.z,0,road_axis.x)
    var limit:float=maxf(1.55,width*.5-.42)
    var n:int=mini(24,maxi(3,floori(2.0*limit/.58)))
    for i in range(n):
        var m:float=lerpf(-limit+.20,limit-.20,float(i)/float(n-1))
        var shift:float=.026*sin(float(i)*7.318+p.x)
        stripe(p+lane*m+road_axis*shift,road_axis,lane,3.24-.035*float(i%3),.31+.03*float(i%2))

func append(parent:Node3D,builder,rows:Array)->void:
    if rows.is_empty():return
    init(builder)
    var pcount:=0
    var stripes:=0
    var audit:Dictionary={}
    for row in rows:
        var kind:String=row[0]
        audit[kind]=int(audit.get(kind,0))+1
        var p:Vector3=at(float(row[1]),float(row[2]))
        var d:float=float(row[3])
        var r:=Basis(Vector3.UP,-d)
        var forward:=Vector3(cos(d),0,sin(d))
        var side:=Vector3(-sin(d),0,cos(d))
        match kind:
            "stop":stop(p,r,int(row[4]))
            "signal":light_signal(p,r,int(row[4])==1)
            "lamp","real_lamp":lamp(p,r,Vector3(float(row[4]),0,float(row[6])) if row.size()>6 else -side)
            "bench","park_bench":bench(p,r)
            "bin","park_bin":bin(p)
            "gate":gate(p,r,int(row[4])==1)
            "zebra":
                zebra(p,forward,float(row[4]))
                stripes+=1
                continue
            "bay":
                stripe(p,forward,side,float(row[4]),.086)
                stripes+=1
                continue
            _:continue
        pcount+=1
    var group:=Node3D.new()
    group.name="CityMicroDetails032"
    group.set_meta("counts",audit)
    parent.add_child(group)
    if pcount>0:
        var m:StandardMaterial3D=city.flat_material("micro_032_colors",Color.WHITE,.91)
        m.vertex_color_use_as_albedo=true
        var item:MeshInstance3D=city.finish(group,props,m)
        item.name="StreetFurniture"
    if stripes>0:
        var m:StandardMaterial3D=city.flat_material("micro_032_marks",Color("d4d0be"),.90)
        var item:MeshInstance3D=city.finish(group,paint,m)
        item.name="PaintedStreetDetails"
        item.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
