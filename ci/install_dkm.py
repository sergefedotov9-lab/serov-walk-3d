import json,shutil,sys
from pathlib import Path
game,out=map(Path,sys.argv[1:3])
m=json.loads((out/'dkm-serov.json').read_text())
x,z=m['position_xz']
assert m['osm_id']==92665178 and 298<x<301 and 739<z<742
shutil.copyfile(out/'dkm-serov.glb',game/'assets/landmarks/dkm-serov.glb')
p=game/'scripts/world_builder.gd'
s=p.read_text()
a=s.index('    var rodina_scene: PackedScene')
b=s.index('    var roof_spec:',a)
s=s[:a]+'''    var dkm_scene: PackedScene = null
    if str(building.get("osm_id","")) == "92665178":
        dkm_scene = load("res://assets/landmarks/dkm-serov.glb") as PackedScene
        if dkm_scene != null: h = 10.6
'''+s[a:b]+s[b:]
s=s.replace('    if rodina_scene != null:\n        roof_spec =', '    if rodina_scene != null or dkm_scene != null:\n        roof_spec =',1)
s=s.replace('if rodina_scene == null and quality>0','if rodina_scene == null and dkm_scene == null and quality>0')
s=s.replace('''    if rodina_scene != null:
        var collision_shell := Node3D.new()
        collision_shell.name="RodinaCollision025"''','''    if rodina_scene != null or dkm_scene != null:
        var collision_shell := Node3D.new()
        collision_shell.name="RodinaCollision025" if dkm_scene == null else "DKMCollision027"''')
idx=s.index('    if quality>=1 and roof_spec.is_empty() and building.kind=="apartments"')
s=s[:idx]+f'''    if dkm_scene != null:
        var dkm: Node3D = dkm_scene.instantiate() as Node3D
        dkm.name="DKMBlender027"
        parent.add_child(dkm)
        dkm.position=Vector3({x:.7f},base_y,{z:.7f})
        dkm.set_meta("osm_id","92665178")
        var label := Label3D.new()
        label.text="ДВОРЕЦ КУЛЬТУРЫ\\nМЕТАЛЛУРГОВ"
        label.font_size=160
        label.pixel_size=.012
        label.outline_size=0
        label.modulate=Color("694941")
        label.double_sided=false
        label.position=Vector3(0,12.95,.35)
        label.rotation.y={m["sign_rotation"]:.7f}
        dkm.add_child(label)
        print("DKM_REPLACEMENT_027 ",dkm.position)
'''+s[idx:]
p.write_text(s)
shutil.copyfile(out/'dkm-serov.json',game/'data/dkm-serov.json')
