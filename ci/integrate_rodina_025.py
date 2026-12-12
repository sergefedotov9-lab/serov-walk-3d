"""Install the previously verified Blender pilot at its matching OSM building.
Preserve existing foundation, access, procedural details and collision geometry.
The proxy has an approximate flat roof and height; not a measured facade."""
import json,shutil,sys,struct
from pathlib import Path
p,artifact,out=map(Path,sys.argv[1:4])
meta=json.loads((artifact/"rodina-proxy.json").read_text())
assert meta["osm_id"]==92833049
x,z=map(float,meta["godot_position_xz"])
assert abs(x-792.4243)<.1 and abs(z+35.5806)<.1
h=float(meta["height_m"]);assert h>0
glb=artifact/"rodina-proxy.glb"
blob=glb.read_bytes()
assert blob[:4]==b"glTF" and struct.unpack_from("<I",blob,4)[0]==2 and struct.unpack_from("<I",blob,8)[0]==len(blob)
asset=p/"assets/landmarks";asset.mkdir(parents=True,exist_ok=True)
shutil.copyfile(glb,asset/glb.name)
f=p/"scripts/world_builder.gd";s=f.read_text()
a=s.index("func building_mesh(");b=s.index("func build_access(",a)
part=s[a:b]
def patch(old,new):
    global part
    assert part.count(old)==1,old
    part=part.replace(old,new,1)
patch('    var roof_spec: Dictionary = roof_geometry_spec(pts,building,h)','''    var rodina_scene: PackedScene = null
    if str(building.get("osm_id","")) == "92833049":
        rodina_scene = load("res://assets/landmarks/rodina-proxy.glb") as PackedScene
    var roof_spec: Dictionary = roof_geometry_spec(pts,building,h)
    if rodina_scene != null:
        roof_spec = {} # Pilot has flat roof; geometry is approximate.''')
patch('    finish(parent,walls,wall_mat,true)','''    var shell_parent: Node3D = parent
    if rodina_scene != null:
        var collision_shell := Node3D.new()
        collision_shell.name="RodinaCollision025"
        parent.add_child(collision_shell)
        collision_shell.hide()
        shell_parent=collision_shell
    finish(shell_parent,walls,wall_mat,true)''')
patch('    finish(parent,roof,roof_mat,true)',f'''    finish(shell_parent,roof,roof_mat,true)
    if rodina_scene != null:
        var model: Node3D = rodina_scene.instantiate() as Node3D
        assert(model != null)
        model.name="RodinaBlender025"
        parent.add_child(model)
        model.position=Vector3({x:.6f},base_y,{z:.6f})
        model.scale=Vector3(1.0,h/{h:.6f},1.0)
        model.set_meta("osm_id","92833049")
        for child in model.find_children("*","MeshInstance3D",true,false):
            var mesh_node: MeshInstance3D = child as MeshInstance3D
            if mesh_node.mesh == null: continue
            for index in range(mesh_node.mesh.get_surface_count()):
                var imported_mat: Material = mesh_node.mesh.surface_get_material(index)
                if imported_mat != null and imported_mat.resource_name.to_lower().contains("roof"):
                    mesh_node.set_surface_override_material(index,roof_mat)
                else:
                    mesh_node.set_surface_override_material(index,wall_mat)
        print("RODINA_REPLACEMENT_025 ",model.position)''')
s=s[:a]+part+s[b:];f.write_text(s)
meta.update(integration="Address-specific visual shell replacement; hidden original shell supplies collision; existing foundation, access and estimated facade details retained. Flat roof and exact appearance unverified.",asset="assets/landmarks/rodina-proxy.glb",blender_run=48937322002)
for d in (p/"data",out):
    (d/"rodina-integration-025.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2))
with (p/"data/ATTRIBUTION.txt").open("a") as doc:
    doc.write("\nRodina Blender pilot: OpenStreetMap contributors (ODbL), estimated visual model, not measured panorama geometry.\n")
print("RODINA_PATCH_025",json.dumps(meta,ensure_ascii=False))
