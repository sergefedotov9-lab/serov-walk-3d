extends RefCounted

var count: int=0

func quad(st:SurfaceTool,a:Vector3,c:Vector3,d:Vector3,e:Vector3,uv0:Vector2,uv1:Vector2)->void:
    var n:Vector3=(d-a).cross(c-a).normalized()
    for i in [0,1,2,0,2,3]:
        st.set_normal(n)
        st.set_uv([uv0,Vector2(uv1.x,uv0.y),uv1,Vector2(uv0.x,uv1.y)][i])
        st.add_vertex([a,c,d,e][i])

func card_mesh()->ArrayMesh:
    var st:=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    for i in range(4):
        var a:float=TAU*float(i)/8.0
        var across:=Vector3(cos(a),0,sin(a))
        var shift:=Vector3(sin(a)*.045,0,cos(a)*.033)
        quad(st,shift-across*.35+Vector3.UP*.94,shift+across*.35+Vector3.UP*.94,
             shift+across*.35+Vector3.UP*.25,shift-across*.35+Vector3.UP*.25,Vector2.ZERO,Vector2.ONE)
        if i%2==0:
            var offset:=across*.12
            quad(st,offset-across*.28+Vector3.UP*.80,offset+across*.28+Vector3.UP*.80,
                 offset+across*.28+Vector3.UP*.20,offset-across*.28+Vector3.UP*.20,Vector2.ZERO,Vector2.ONE)
            quad(st,-across*.015+Vector3.UP*.61,across*.015+Vector3.UP*.61,
                 across*.023+Vector3.UP*.01,-across*.023+Vector3.UP*.01,Vector2(0,1.3),Vector2(1,1.5))
    return st.commit()

func create(terrain:TerrainGrid)->Node3D:
    var node:=Node3D.new()
    node.name="CourtyardBackdrop031"
    var config:Variant=JSON.parse_string(FileAccess.get_file_as_string("res://data/yard_canopy_031.json"))
    if not config is Dictionary or terrain==null:return node
    var colors: Array[Color]=[Color("b19c63"),Color("89906b"),Color("a58052")]
    var material_031:=ShaderMaterial.new()
    material_031.shader=preload("res://assets/shaders/yard_canopy_031.gdshader")
    material_031.set_shader_parameter("silhouette",load("res://assets/materials/leaf_cluster.png"))
    var mesh: ArrayMesh=card_mesh()
    for tile in config.get("sectors",{}):
        var rows: Array=config.sectors[tile]
        if rows.is_empty():continue
        var batch:=MultiMesh.new()
        batch.transform_format=MultiMesh.TRANSFORM_3D
        batch.use_colors=true
        batch.mesh=mesh
        batch.instance_count=rows.size()
        for i in range(rows.size()):
            var row: Array=rows[i]
            var x:float=float(row[0]); var z:float=float(row[1]); var h:float=float(row[2])
            var shape:Basis=Basis(Vector3.UP,float(row[4])).scaled(Vector3(h,h,h))
            batch.set_instance_transform(i,Transform3D(shape,Vector3(x,terrain.elevation(x,z),z)))
            batch.set_instance_color(i,colors[int(row[3])])
        var instance:=MultiMeshInstance3D.new()
        instance.name="Backdrop_"+str(tile)
        instance.multimesh=batch
        instance.material_override=material_031
        instance.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        instance.visibility_range_end=1320.0
        node.add_child(instance)
        count+=rows.size()
    node.set_meta("canopy_count",count)
    return node
