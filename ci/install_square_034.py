"""Upgrade only the 0.33 square. Requires generator controls and no retiled map."""
import shutil,json,sys
from pathlib import Path
p,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
here=Path(__file__).parent
for src in here.glob('*_034.gdshader'):
    if src.name!='lawn_034.gdshader':
        shutil.copyfile(src,p/'assets/shaders'/src.name)
shutil.copyfile(here/'square_dressing_034.gd',p/'scripts/square_dressing_034.gd')
shutil.copyfile(out/'square_detail_034.json',p/'data/square_detail_034.json')
def edit(path,changes):
    file=p/path;s=file.read_text()
    for a,b in changes:
        assert s.count(a)==1,(path,a,s.count(a))
        s=s.replace(a,b)
    file.write_text(s)
edit('scripts/world_builder.gd',[
('''func square_pavers_033()->StandardMaterial3D:
    if not materials.has("square_pavers_033"):
        var stone:StandardMaterial3D=material("pavers").duplicate()
        stone.albedo_color=Color("baa89f")
        stone.normal_scale=.18
        materials["square_pavers_033"]=stone
    return materials["square_pavers_033"]''','''const SQUARE_DRESS_034=preload("res://scripts/square_dressing_034.gd")
const SQUARE_FACADES_034={"92665117":"c1ac89","92665193":"aa987f","92667480":"d2b88e","92667302":"b9a68e","92667461":"b5a286","92667438":"d3b39b","92667508":"bea897","92832615":"b99279","-6554766":"c9bea6","92667435":"b3a68e","92667380":"bdad94"}
var square_details_034:Dictionary={}
var square_index_ready_034:bool=false
var square_dresser_034:RefCounted

func square_pavers_033()->Material:
    if not materials.has("square_pavers_033"):
        var stone:=ShaderMaterial.new()
        stone.shader=preload("res://assets/shaders/pathstone_034.gdshader")
        stone.set_shader_parameter("stone",preload("res://assets/materials/concrete_albedo.png"))
        stone.set_shader_parameter("bump",preload("res://assets/materials/concrete_normal.png"))
        materials["square_pavers_033"]=stone
    return materials["square_pavers_033"]

func wear_square_wall_034(id:String,base:float,source:StandardMaterial3D)->Material:
    var k:="squarefacade034:"+id
    if not materials.has(k):
        var m:=ShaderMaterial.new()
        m.shader=preload("res://assets/shaders/facade_034.gdshader")
        m.set_shader_parameter("wall",source.albedo_texture)
        m.set_shader_parameter("wall_normal",source.normal_texture)
        m.set_shader_parameter("tint",Color.from_string(SQUARE_FACADES_034.get(id,"c0af94"),Color.WHITE))
        m.set_shader_parameter("plinth",base)
        materials[k]=m
    return materials[k]

func append_square034(root:Node3D,bounds:Rect2)->void:
    if not square_index_ready_034:
        square_index_ready_034=true
        var doc:Variant=JSON.parse_string(FileAccess.get_file_as_string("res://data/square_detail_034.json"))
        if doc is Dictionary:square_details_034=doc.get("sectors",{})
    var k:="%d_%d" % [roundi(bounds.position.x/480.0),roundi(bounds.position.y/480.0)]
    var rows:Dictionary=square_details_034.get(k,{})
    if not rows.is_empty():
        if square_dresser_034==null:square_dresser_034=SQUARE_DRESS_034.new()
        square_dresser_034.dress(root,self,rows)'''),
('            SQUARE33.new().make(root,self,bounds)','            SQUARE33.new().make(root,self,bounds)\n            append_square034(root,bounds)'),
('    var pts: Array = building.points','''    var building_id_034:=str(building.get("osm_id",""))
    var near_square_034:bool=SQUARE_FACADES_034.has(building_id_034)
    if near_square_034:
        building=building.duplicate()
        building["square_variant_034"]=true
        if building_id_034=="92665117":building["kind"]="apartments"
    var pts: Array = building.points'''),
('    var hull:MeshInstance3D=finish(shell_parent,walls,wall_mat,true)','''    var finished_walls_034:Material=wall_mat
    if near_square_034:
        finished_walls_034=wear_square_wall_034(building_id_034,base_y,wall_mat)
    var hull:MeshInstance3D=finish(shell_parent,walls,finished_walls_034,true)'''),
('    var principal: bool = length>=max_edge*0.52 and length>=9.0','''    var principal: bool = length>=max_edge*0.52 and length>=9.0
    var refined_034:bool=bool(building.get("square_variant_034",false))
    if refined_034 and principal:
        facade_box("plinth",axis,a+dir*length*.50+Vector3.UP*.39+normal*.072,Vector3(length,.78,.13))
        facade_box("fascia",axis,a+dir*length*.50+Vector3.UP*(eaves-.28)+normal*.12,Vector3(length,.19,.24))
        for t in [.08,.44,.89]:
            facade_box("drain",axis,a+dir*(t*length)+Vector3.UP*eaves*.49+normal*.19,Vector3(.073,eaves*.98,.073))'''),
('            if apartments and principal and quality>=2 and row>0','''            if refined_034 and principal and col%9==4 and row%2==1 and bay>=2.6:
                var ac:Vector3=center+dir*0.91-Vector3.UP*.26+normal*.18
                facade_box("entry_frame",axis,ac,Vector3(.60,.44,.32))
                facade_box("fascia",axis,ac+normal*.18,Vector3(.51,.32,.045))
                for v in [-.09,0.,.09]:
                    facade_box("metal",axis,ac+normal*.21+Vector3.UP*v,Vector3(.48,.015,.017))
            if apartments and principal and quality>=2 and row>0'''),
('''                var dir: Vector3 = (b-a).normalized()
                var n: Vector3 = Vector3(-dir.z,0,dir.x).normalized()''',
'''                if mat_key=="square_pavers_033":
                    var mid:=Vector2((a.x+b.x)*.5,(a.z+b.z)*.5)
                    if mid.distance_to(Vector2(-11.25,13.04))<17.90:continue
                var dir: Vector3 = (b-a).normalized()
                var n: Vector3 = Vector3(-dir.z,0,dir.x).normalized()'''),
('        finish(parent,edging,material("concrete"))',
 '        finish(parent,edging,flat_material("square_curb_034",Color("766b5e"),.91) if mat_key=="square_pavers_033" else material("concrete"))')
])
edit('scripts/preobrazhenskaya_033.gd',[
('const WATER = preload("res://assets/shaders/square_water_033.gdshader")','const WATER = preload("res://assets/shaders/water_surface_034.gdshader")'),
('    var basin:=ring(p,8.12,8.70,.47,.47,mat(STONE))','''    var granite:StandardMaterial3D=b.material("concrete").duplicate()
    granite.albedo_color=Color("8b8177")
    granite.uv1_triplanar=true
    granite.uv1_scale=Vector3.ONE*.71
    granite.normal_scale=.22
    var basin:=ring(p,8.12,8.70,.47,.47,granite)'''),
('    ring(p,8.7,8.72,.47,-1.7,mat(STONE.darkened(.12)))','''    ring(p,8.7,8.72,.47,-1.7,granite)
    for i in range(84):
        var a:=TAU*i/84.0
        var delta:=Vector3(cos(a),0,sin(a))
        piece("box",Color("514943"),p+delta*8.435+Vector3.UP*.472,Vector3(.58,.011,.014),-a)
        if i%7==0:
            piece("box",Color("5f4b39"),p+delta*8.722+Vector3.UP*.187,Vector3(.012,.062,.060),-a)'''),
('    ring(p,8.35,8.40,.48,.48,mat(DECK.lightened(.08)))','    ring(p,8.35,8.40,.477,.477,mat(DECK.darkened(.07)))'),
('    for side in [-0.71,0.71]:','''    for side in [-0.71,0.71]:
        piece("box",Color("82786b"),orient(p,Vector3(side,.044,0),y),Vector3(.27,.088,.53),y)
        for foot in [-.16,.16]:
            piece("cyl",Color("49433d"),orient(p,Vector3(side,.098,foot),y),Vector3(.052,.031,.052),y)''')
])
edit('assets/shaders/square_jets_033.gdshader',[
('    ALPHA=.37+.41*crest;','    ALPHA=.24+.41*crest;')])
edit('assets/shaders/terrain_city_028.gdshader',[
('    ALBEDO = mix(g,s,wear);','''    vec2 sq_delta=abs(world_xz-vec2(16.0,-3.0));
    float square=(1.0-smoothstep(83.0,109.0,sq_delta.x))*(1.0-smoothstep(77.0,103.0,sq_delta.y));
    vec3 base_fields=mix(a,b,.53);
    float field_luma=dot(base_fields,vec3(.299,.587,.114));
    vec3 fields=mix(vec3(field_luma)*vec3(.88,1.02,.72),base_fields,.57)*mix(vec3(.76,.80,.71),vec3(.92,.93,.79),broad);
    float short_grass=(.88+.12*smoothstep(-.4,.15,sin((world_xz.x*.26+world_xz.y*.31))));
    fields=mix(fields*short_grass,smoothstep(.22,.67,fine)*s*.70, .12+fine*.12);
    ALBEDO = mix(mix(g,s,wear),fields,square);''')])
edit('scripts/main.gd',[
('        sun.rotation_degrees=Vector3(-32,107,0)','        sun.rotation_degrees=Vector3(-29,-22,0)'),
('        sun.light_energy=1.16','        sun.light_energy=.85'),
('        environment.ambient_light_energy=.55','        environment.ambient_light_energy=.48'),
('        environment.tonemap_exposure=.78','        environment.tonemap_exposure=.75\n        environment.fog_sky_affect=.047')
])
src=json.loads((out/'square_detail_034.json').read_text())
audit={'scope':'Preobrazhenskaya Square visual pass, Godot Mobile','tufts':src['accepted'],'lawn_polygons':src['lawns'],'calibrated_facade_estimates':11,'terrain_geometry_unchanged':True,'grass_cull_radius_m':49}
for d in [out,p/'data']:
    (d/'square-look-034.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print('SQUARE034_INSTALL_OK',audit)
