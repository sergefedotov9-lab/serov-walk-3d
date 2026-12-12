"""Install the geo-anchored pilot on top of Serov 0.28 without changing the map."""
import hashlib,io,json,re,shutil,sys,tempfile
from pathlib import Path
from urllib.request import Request,urlopen
from zipfile import ZipFile
from PIL import Image

proj,pilot,results=map(Path,sys.argv[1:4])
results.mkdir(parents=True,exist_ok=True)
here=Path(__file__).parent
manifest=json.loads((pilot/'lenina-238a.json').read_text())
assert manifest['id']==92841578 and 2636<manifest['position_xz'][0]<2638 and -248<manifest['position_xz'][1]<-245
assert manifest['material_batches']>=18 and manifest['mesh_faces']<65000
shutil.copyfile(pilot/'lenina-238a.glb',proj/'assets/landmarks/lenina-238a.glb')
shutil.copyfile(here/'courtyard_029.gd',proj/'scripts/courtyard_029.gd')
shutil.copyfile(here/'yard_surface_029.gdshader',proj/'assets/shaders/yard_surface_029.gdshader')
cache=Path(sys.argv[4]) if len(sys.argv)>4 else results/'textures-029'
cache.mkdir(parents=True,exist_ok=True)
archive=cache/'AsphaltDamage001.zip'
if not archive.exists():
    with urlopen(Request('https://ambientcg.com/get?file=AsphaltDamage001_1K-JPG.zip',headers={'User-Agent':'Serov3D asset builder'}),timeout=45) as src:
        with tempfile.NamedTemporaryFile(dir=cache,delete=False) as tmp:
            shutil.copyfileobj(src,tmp)
    Path(tmp.name).replace(archive)
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='140618eaa563803d9d291253dd2a945d03ad01659818a61f2b2785c73e57a765'
with ZipFile(archive) as z:
    for role, suffix in [('albedo','Color'),('normal','NormalGL'),('roughness','Roughness')]:
        im=Image.open(io.BytesIO(z.read(f'AsphaltDamage001_1K-JPG_{suffix}.jpg')))
        assert im.size==(1024,1024),im.size
        im.convert('L' if role=='roughness' else 'RGB').save(proj/f'assets/materials/yard_damage_{role}.png',optimize=True)

p=proj/'scripts/world_builder.gd'
s=p.read_text()
def repl(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new,1)
repl('class_name WorldBuilder','class_name WorldBuilder\n\nconst COURTYARD_029=preload("res://scripts/courtyard_029.gd")')
repl('    build_features(root,data,false)','''    build_features(root,data,false)
    if bounds.has_point(Vector2(2636.74,-246.62)):
        var pilot=COURTYARD_029.new()
        pilot.build(root,self)''')
repl('''        finish(parent,st,material(key))''','''        finish(parent,st,yard_surface_029() if key=="yard_asphalt" else material(key))''')
repl('func road_mesh(parent: Node3D,road: Dictionary) -> void:', '''func yard_surface_029() -> ShaderMaterial:
    if materials.has("yard_surface_029"):return materials["yard_surface_029"]
    var mat:=ShaderMaterial.new()
    mat.shader=preload("res://assets/shaders/yard_surface_029.gdshader")
    mat.set_shader_parameter("clean_color",load("res://assets/materials/asphalt_albedo.png"))
    mat.set_shader_parameter("cracked_color",load("res://assets/materials/yard_damage_albedo.png"))
    mat.set_shader_parameter("cracked_normal",load("res://assets/materials/yard_damage_normal.png"))
    mat.set_shader_parameter("cracked_roughness",load("res://assets/materials/yard_damage_roughness.png"))
    materials["yard_surface_029"]=mat
    return mat

func road_mesh(parent: Node3D,road: Dictionary) -> void:''')
repl('    finish(parent,st,material(mat_key))','''    var close_yard: bool=road.kind=="service" and Vector2(pts[0].x,pts[0].z).distance_to(Vector2(2636.74,-270.0))<119.0
    finish(parent,st,yard_surface_029() if close_yard and mat_key=="asphalt" else material(mat_key))''')
repl('    var dkm_scene: PackedScene = null','''    var yard_scene: PackedScene=null
    if str(building.get("osm_id",""))=="92841578":
        yard_scene=load("res://assets/landmarks/lenina-238a.glb") as PackedScene
        if yard_scene!=null: h=15.3
    var dkm_scene: PackedScene = null''')
repl('    if rodina_scene != null or dkm_scene != null:\n        roof_spec =','    if rodina_scene != null or dkm_scene != null or yard_scene!=null:\n        roof_spec =')
repl('if rodina_scene == null and dkm_scene == null and quality>0','if rodina_scene == null and dkm_scene == null and yard_scene == null and quality>0')
repl('    finish(shell_parent,walls,wall_mat,true)','''    var hull:MeshInstance3D=finish(shell_parent,walls,wall_mat,true)
    if yard_scene!=null: hull.visibility_range_begin=265.0''')
repl('    finish(shell_parent,roof,roof_mat,true)','''    var cap:MeshInstance3D=finish(shell_parent,roof,roof_mat,true)
    if yard_scene!=null: cap.visibility_range_begin=265.0''')
x,z=manifest['position_xz']
repl('    if dkm_scene != null:\n        var dkm: Node3D',f'''    if yard_scene!=null:
        var yard:Node3D=yard_scene.instantiate() as Node3D
        yard.name="Lenina238ABlender029"
        parent.add_child(yard)
        yard.position=Vector3({x:.6f},base_y,{z:.6f})
        yard.set_meta("osm_id","92841578")
        for child in yard.find_children("*","MeshInstance3D",true,false):
            var mesh_node:MeshInstance3D=child as MeshInstance3D
            mesh_node.visibility_range_end=265.0
            if mesh_node.mesh == null:continue
            for index in range(mesh_node.mesh.get_surface_count()):
                var imported:StandardMaterial3D=mesh_node.mesh.surface_get_material(index) as StandardMaterial3D
                if imported==null:continue
                var part: String=imported.resource_name.to_lower()
                var yard_tint:Color=imported.albedo_color
                if part.begins_with("panel ") and not part.ends_with("seams"):
                    mesh_node.set_surface_override_material(index,landmark_finish_028("yard_029_"+part,"plaster_aged" if part.ends_with("repairs") else "panel",yard_tint.lightened(.20),.92))
                elif part.contains("plinth") or part=="threshold":
                    mesh_node.set_surface_override_material(index,landmark_finish_028("yard_029_"+part,"concrete",yard_tint.lightened(.23),.63))
                elif part.contains("balcony") or part.contains("rusted"):
                    mesh_node.set_surface_override_material(index,landmark_finish_028("yard_029_"+part,"roof_metal",yard_tint.lightened(.20),1.03))
                elif part.contains("bitumen"):
                    mesh_node.set_surface_override_material(index,landmark_finish_028("yard_029_"+part,"asphalt",yard_tint.lightened(.33),.52))
        print("LENINA238A_DETAIL_OK ",yard.position)
    if dkm_scene != null:
        var dkm: Node3D''')
repl('    if quality>=1 and roof_spec.is_empty() and building.kind=="apartments"','    if yard_scene==null and quality>=1 and roof_spec.is_empty() and building.kind=="apartments"')
p.write_text(s)

p=proj/'scripts/main.gd';s=p.read_text()
repl('var stream_delay_027: float=0.0','''var stream_delay_027: float=0.0
var yard_sun_029: bool=false

func update_yard_light_029() -> void:
    var center:=Vector2(2636.74,-260.0)
    var dist:float=Vector2(player.position.x,player.position.z).distance_to(center)
    var want:bool=not night and (dist<210.0 if yard_sun_029 else dist<175.0)
    if want==yard_sun_029:return
    yard_sun_029=want
    sun.rotation_degrees=Vector3(-23,-132,0) if want else Vector3(-34,48,0)
    sun.light_color=Color("ffe1b8") if want else Color("fff3e1")
    environment.ambient_light_color=Color("c4d2e7") if want else (Color("8291ad") if night else Color("e5e3df"))
    environment.ambient_light_energy=.41 if want else (.20 if night else .70)
    environment.fog_density=.00085 if want else .00035
    environment.fog_light_color=Color("c8bbb3") if want else (Color("29394c") if night else Color("bdc9d4"))
''')
repl('    stream_027.update(player.position)','    stream_027.update(player.position)\n    update_yard_light_029()')
marker='    make_button(grid,"Телепорт: Кинотеатр «Родина»",'
start=s.index(marker);end=s.index('\n',start)
s=s[:end]+'''
    make_button(grid,"Телепорт: двор на Ленина, 238А",func(): teleport_024(Vector3(2636.5,0.0,-268.0),Vector3(2643.0,0.0,-248.0)))'''+s[end:]
repl('    sun.shadow_enabled = not night and quality > 0','    sun.shadow_enabled = not night and quality > 0\n    update_yard_light_029()')
p.write_text(s)
manifest['court_osm']=655077940
manifest['placement_note']='Court outline from OSM; dressing, facade, heights and colors are an artistic pilot.'
manifest['sun']='Warm low-angle lighting only around the detail pilot during daytime.'
manifest['texture']='https://ambientcg.com/view?id=AsphaltDamage001'
for d in (proj/'data',results):
    (d/'courtyard-029.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
with (proj/'data/ATTRIBUTION.txt').open('a') as f:
    f.write('\nCourtyard prototype: OpenStreetMap contributors (ODbL), ways 92841578 and 655077940. New asphalt: ambientCG AsphaltDamage001, CC0 1.0, https://ambientcg.com/view?id=AsphaltDamage001 . No pixels carried over from source screenshots.\n')
print('YARD_029_INSTALL_OK')
