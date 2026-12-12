"""Install the Preobrazhenskaya Square preview on top of existing 0.32."""
from pathlib import Path
import shutil,sys,json
p,model,out=map(Path,sys.argv[1:4]); out.mkdir(parents=True,exist_ok=True)
here=Path(__file__).parent
for d,f in [('scripts','preobrazhenskaya_033.gd'),('assets/shaders','square_jets_033.gdshader'),('assets/shaders','square_water_033.gdshader'),('assets/shaders','cathedral_plaster_033.gdshader')]:
    shutil.copyfile(here/f,p/d/f)
shutil.copyfile(model/'preobrazhensky-cathedral.glb',p/'assets/landmarks/preobrazhensky-cathedral.glb')
def edit(path,changes):
    file=p/path;s=file.read_text()
    for a,b in changes:
        assert s.count(a)==1,(path,a,s.count(a))
        s=s.replace(a,b)
    file.write_text(s)
edit('scripts/world_builder.gd',[
('const STREET32 = preload("res://scripts/street_detail_032.gd")','''const STREET32 = preload("res://scripts/street_detail_032.gd")
const SQUARE33 = preload("res://scripts/preobrazhenskaya_033.gd")
const CATHEDRAL33 = "res://assets/landmarks/preobrazhensky-cathedral.glb"

func square_pavers_033()->StandardMaterial3D:
    if not materials.has("square_pavers_033"):
        var stone:StandardMaterial3D=material("pavers").duplicate()
        stone.albedo_color=Color("baa89f")
        stone.normal_scale=.18
        materials["square_pavers_033"]=stone
    return materials["square_pavers_033"]

func cathedral_finish_033(relief:bool)->ShaderMaterial:
    var k:="cathedral_trim_033" if relief else "cathedral_wall_033"
    if not materials.has(k):
        var plaster:=ShaderMaterial.new()
        plaster.shader=preload("res://assets/shaders/cathedral_plaster_033.gdshader")
        plaster.set_shader_parameter("plaster",preload("res://assets/materials/plaster_albedo.png"))
        plaster.set_shader_parameter("tint",Color("ebe7de") if relief else Color("d3cfc5"))
        materials[k]=plaster
    return materials[k]'''),
('    if terrain_active: append_streets_032(root,bounds)','''    if terrain_active:
        append_streets_032(root,bounds)
        if bounds.intersects(Rect2(-90,-100,200,185)):
            SQUARE33.new().make(root,self,bounds)'''),
('    var left: Array[Vector3] = []','''    if terrain_active and road.kind=="footway" and not road.get("crossing_way",false):
        var plaza_safe:=true
        for sp in pts:
            if not Rect2(-84,-98,142,181).has_point(Vector2(sp.x,sp.z)):
                plaza_safe=false
                break
        if plaza_safe:
            mat_key="square_pavers_033"
    var left: Array[Vector3] = []'''),
('    finish(parent,st,yard_surface_029() if close_yard and mat_key=="asphalt" else material(mat_key))',
 '    finish(parent,st,square_pavers_033() if mat_key=="square_pavers_033" else (yard_surface_029() if close_yard and mat_key=="asphalt" else material(mat_key)))'),
('    if key=="water":\n        finish(parent,st,flat_material("water_city",Color("3c626c"),0.35))',
'''    var local_lawn:=key=="grass"
    if local_lawn:
        for q in ring:
            if not Rect2(-88,-91,214,178).has_point(q):
                local_lawn=false
                break
    if local_lawn:
        finish(parent,st,terrain_material())
    elif key=="water":
        finish(parent,st,flat_material("water_city",Color("3c626c"),0.35))'''),
('    var roof_spec: Dictionary = roof_geometry_spec(pts,building,h)','''    var cathedral_scene:PackedScene=null
    if str(building.get("osm_id",""))=="92832637":
        cathedral_scene=load(CATHEDRAL33) as PackedScene
    var cathedral:=cathedral_scene!=null
    var roof_spec: Dictionary = {} if cathedral else roof_geometry_spec(pts,building,h)'''),
('        if rodina_scene == null and dkm_scene == null and yard_scene == null and quality>0','        if not cathedral and rodina_scene == null and dkm_scene == null and yard_scene == null and quality>0'),
('    if rodina_scene != null or dkm_scene != null:\n        var collision_shell','    if cathedral or rodina_scene != null or dkm_scene != null:\n        var collision_shell'),
('        collision_shell.name="RodinaCollision025" if dkm_scene == null else "DKMCollision027"','        collision_shell.name="CathedralCollision033" if cathedral else ("RodinaCollision025" if dkm_scene == null else "DKMCollision027")'),
('    if terrain_active and quality>=1:\n        build_access(parent,building,pts,base_y)','    if not cathedral and terrain_active and quality>=1:\n        build_access(parent,building,pts,base_y)'),
('    if yard_scene!=null: cap.visibility_range_begin=265.0','''    if yard_scene!=null: cap.visibility_range_begin=265.0
    if cathedral:
        var c:Node3D=cathedral_scene.instantiate()
        c.name="PreobrazhenskyCathedral033"
        c.set_meta("osm_id","92832637")
        parent.add_child(c)
        c.position=Vector3(76.998,base_y,37.215)
        c.rotation.y=0.0861
        for mesh_node in c.find_children("*","MeshInstance3D",true,false):
            for surface in range(mesh_node.mesh.get_surface_count()):
                var imported:Material=mesh_node.mesh.surface_get_material(surface)
                if imported!=null and imported.resource_name.begins_with("Cathedral") and imported.resource_name.contains("plaster"):
                    mesh_node.set_surface_override_material(surface,cathedral_finish_033(imported.resource_name.contains("relief")))
        for step in range(6):
            var stair:=CollisionShape3D.new()
            var shape:=BoxShape3D.new()
            var sh:=.94-.148*step
            shape.size=Vector3(.52,sh,4.6-.015*step)
            stair.shape=shape
            stair.position=Vector3(-12.92-.29*step,sh*.5,0)
            var static_stairs:=StaticBody3D.new()
            static_stairs.add_child(stair)
            c.add_child(static_stairs)
        return''')])
edit('scripts/main.gd',[
('var yard_lighting_ready_031: bool=false','var yard_lighting_ready_031: bool=false\nvar square_lighting_033: bool=false'),
('    if want==yard_sun_029 and yard_lighting_ready_031:return','''    var square_now:bool=stream_027!=null and not night and Vector2(player.position.x,player.position.z).distance_to(Vector2(15,9))<149.0
    if want==yard_sun_029 and square_now==square_lighting_033 and yard_lighting_ready_031:return
    square_lighting_033=square_now'''),
('    environment.sky=get_yard_sky_031() if want else base_sky_031','''    environment.sky=get_yard_sky_031() if want or square_now else base_sky_031
    if square_now:
        sun.rotation_degrees=Vector3(-32,107,0)
        sun.light_energy=1.16
        sun.light_color=Color("fff0da")
        environment.ambient_light_color=Color("d9e3ed")
        environment.ambient_light_energy=.55
        environment.fog_density=.00052
        environment.tonemap_exposure=.78'''),
('    var start:=Vector3.ZERO','    var start:=Vector3(-28,0,32)'),
('    player.begin_walk(spawn,grid.area.grow(-8.0))','''    stream_027.prime(Vector3(77,0,37))
    stream_027.prime(Vector3(35,0,-40))
    player.begin_walk(spawn,grid.area.grow(-8.0))
    player.rotation.y=atan2(-(67.0-spawn.x),-(35.0-spawn.z))'''),
('    make_button(grid,"Телепорт: Центр города",func(): teleport_024(Vector3(0.893,0.0,-1.34),Vector3(0.0,0.0,0.0)))','''    make_button(grid,"Телепорт: Преображенская площадь",func(): teleport_024(Vector3(-28,0,32),Vector3(67,0,35)))''')])
manifest={'scope':'Preobrazhenskaya Square; city terrain and street geometry unchanged',
'cathedral':{'osm_way':92832637,'anchor':[76.998,37.215],'facades':'original Blender model based on 2026 photos; estimated elevations and west entrance stairs'},
'fountain':{'anchor':[-11.25,13.04],'basis':'inferred from mapped circular promenade way 188301429; proportions and jets estimated after reference'},
'rotunda':{'anchor':[34.85,-40.12],'basis':'position inferred from mapped round walk way 196706190, not survey verified; appearance approximate'},
'photos_are_references_only':True,
'sources':['https://www.openstreetmap.org/way/92832637','https://commons.wikimedia.org/wiki/File:Transfiguration_Cathedral_in_Serov_(2026-06-01)_-_0.jpg','https://serovglobus.ru/novosti/sdelana-podsvetka-s-20-yu-rezhimami-raboty-na-preobrazhenskoy-ploshchadi-serova-proveli-probnyy-zapu/','https://serovglobus.ru/novosti/spustya-pyat-let-v-serove-zavershilas-rekonstruktsiya-ploshchadi-preobrazhenskoy/']}
for d in (p/'data',out):
    (d/'square-033.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
with (p/'data/ATTRIBUTION.txt').open('a') as f:
    f.write('\nPreobrazhenskaya Square: OpenStreetMap contributors (ODbL), cathedral facade photo reference by Vyacheslav Bukharov, fountain and rotunda references by Serov Globus. Photographs are not game assets. See square-033.json.\n')
print('SQUARE033_INSTALL_OK')
