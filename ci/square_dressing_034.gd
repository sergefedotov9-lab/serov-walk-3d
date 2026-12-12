extends RefCounted

const GRASS = preload("res://assets/shaders/grass_blade_034.gdshader")
var blade_mesh:ArrayMesh

func mesh_for_blades() -> ArrayMesh:
    if blade_mesh!=null:return blade_mesh
    var g:=SurfaceTool.new()
    g.begin(Mesh.PRIMITIVE_TRIANGLES)
    for i in range(5):
        var a:=2.399963*i
        var width:=.043+sin(i*4.1)*.008
        var height:=.135+sin(i*1.41)*.05
        var out:=Vector3(cos(a),0,sin(a))
        var lat:=out.cross(Vector3.UP)
        var s:=out*(.018+.016*i)
        var bend:=out*(.075+.013*i)
        var mid:=s+Vector3.UP*height*.61+bend*.28
        var tip:=s+Vector3.UP*height+bend
        var normal:=Vector3.UP*.58+out*.81
        var pp:Array[Vector3]=[s+lat*width*.50,s-lat*width*.50,mid+lat*width*.32,mid-lat*width*.32,tip]
        var uv:Array[Vector2]=[Vector2(0,0),Vector2(1,0),Vector2(0,.61),Vector2(1,.61),Vector2(.5,1)]
        for idx in [0,2,1,1,2,3,2,4,3]:
            g.set_normal(normal.normalized())
            g.set_uv(uv[idx])
            g.add_vertex(pp[idx])
    var sm:=ShaderMaterial.new()
    sm.shader=GRASS
    g.set_material(sm)
    blade_mesh=g.commit()
    return blade_mesh

func dress(parent:Node3D,b:RefCounted,groups:Dictionary)->void:
    var node:=Node3D.new()
    node.name="GroundDetail034"
    parent.add_child(node)
    var total:int=0
    for key in groups:
        var arr:Array=groups[key]
        if arr.is_empty():continue
        var info:PackedStringArray=str(key).split("_")
        var anchor:=Vector3((int(info[0])+.5)*24.0,0,(int(info[1])+.5)*24.0)
        anchor=b.on_ground(anchor)
        var mm:=MultiMesh.new()
        mm.transform_format=MultiMesh.TRANSFORM_3D
        mm.use_custom_data=true
        mm.mesh=mesh_for_blades()
        mm.instance_count=arr.size()
        var world_min:=Vector3(1e6,1e6,1e6)
        var world_max:=-world_min
        for i in range(arr.size()):
            var row:Array=arr[i]
            var w:Vector3=b.on_ground(Vector3(float(row[0]),0,float(row[1])),.022)-anchor
            var basis:=Basis(Vector3.UP,float(row[4]))*Basis.from_scale(Vector3(1.0,float(row[2]),1.0))
            mm.set_instance_transform(i,Transform3D(basis,w))
            mm.set_instance_custom_data(i,Color(float(row[3]),0,0,1))
            world_min=world_min.min(w)
            world_max=world_max.max(w)
        var batch:=MultiMeshInstance3D.new()
        batch.multimesh=mm
        node.add_child(batch)
        batch.position=anchor
        batch.custom_aabb=AABB(world_min-Vector3(.32,.08,.32),world_max-world_min+Vector3(.64,.42,.64))
        batch.visibility_range_end=49.0
        batch.visibility_range_end_margin=7.0
        batch.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        total+=arr.size()
    node.set_meta("tufts",total)
