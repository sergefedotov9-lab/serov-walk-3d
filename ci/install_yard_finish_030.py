"""Add address-specific weathering and inhabited courtyards without changing the map."""
import shutil,json,sys
from pathlib import Path
p,out=map(Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
here=Path(__file__).parent
shutil.copyfile(here/'facade_weather_030.gdshader',p/'assets/shaders/facade_weather_030.gdshader')
shutil.copyfile(here/'courtyard_030.gd',p/'scripts/courtyard_029.gd')
w=p/'scripts/world_builder.gd'
s=w.read_text()
def repl(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b,1)
a='''                    mesh_node.set_surface_override_material(index,landmark_finish_028("yard_029_"+part,"plaster_aged" if part.ends_with("repairs") else "panel",yard_tint.lightened(.20),.92))'''
repl(a,'''                    mesh_node.set_surface_override_material(index,weather_facade_030(part,yard_tint.lightened(.20)))''')
repl('func material(key: String) -> StandardMaterial3D:', '''func weather_facade_030(part: String,tint: Color) -> ShaderMaterial:
    var key: String="weather_030_"+part
    if materials.has(key): return materials[key]
    var material_030 := ShaderMaterial.new()
    material_030.shader=preload("res://assets/shaders/facade_weather_030.gdshader")
    material_030.set_shader_parameter("clean_surface",load("res://assets/materials/panel_albedo.png"))
    material_030.set_shader_parameter("aging_surface",load("res://assets/materials/plaster_aged_albedo.png"))
    material_030.set_shader_parameter("surface_normal",load("res://assets/materials/panel_normal.png"))
    material_030.set_shader_parameter("wall_tint",tint)
    material_030.set_shader_parameter("age_gain",0.48 if part.ends_with("repairs") else 1.0)
    materials[key]=material_030
    return material_030

func material(key: String) -> StandardMaterial3D:''')
w.write_text(s)
data={'scope':'Lenina 238A only','site_note':'Visual reconstruction inspired by the supplied courtyard reference, not a survey of this address.',
      'map_edits':False,'weather':['Sill runoff and pipe tracks','Low plaster splash stains','Mild finish repairs'],
      'yard':['Steps linked with entry paths','Beds, hedges, fallen leaves and benches','Small goals and worn sports markings'],
      'runtime':'Ground-clipped dressing; batched geometry and filtered maps. Existing city structure, collision and teleports preserved.'}
for d in (p/'data',out):(d/'courtyard-finish-030.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
print('YARD_FINISH_030_INSTALL_OK')
