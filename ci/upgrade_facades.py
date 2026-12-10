"""Apply a repeatable, metre-scale facade upgrade to the tested 0.8 project."""
from pathlib import Path
import sys

p = Path(sys.argv[1])
f = p/"scripts/world_builder.gd"
s = f.read_text()
a = s.index("        if quality>0 and length>3.0")
b = s.index("    if not roof_spec.is_empty():", a)
s = s[:a]+'''        if quality>0 and length>3.0 and eaves>=3.0 and building.kind not in ["garage","shed","roof","industrial"]:
            detailed_facade(a,dir,normal,length,eaves,building)
'''+s[b:]
a = s.index("# Only rectangular footprints")
s = s[:a]+'''# Estimated architectural details, never treated as measured facade data.
func facade_box(key: String, axis: Basis, center: Vector3, size: Vector3) -> void:
    add_detail(key,Transform3D(axis * Basis.from_scale(size),center))

func detailed_facade(a: Vector3, dir: Vector3, normal: Vector3, length: float, eaves: float, building: Dictionary) -> void:
    var axis := Basis(dir,Vector3.UP,normal)
    var floors: int = mini(30,maxi(1,int(round(float(building.get("levels",0)))) if float(building.get("levels",0))>0 else int(eaves/3.05)))
    var floor_h: float = eaves/floors
    var cols: int = mini(100,maxi(1,int(length/3.1)))
    var bay: float = length/cols
    var apartments: bool = building.kind in ["apartments","residential"] and floors>=2
    var phase: int = absi(int(a.x*7.0+a.z*13.0))%7
    if quality>=2:
        facade_box("plinth",axis,a+dir*length*0.5+Vector3.UP*0.29+normal*0.025,Vector3(length,0.58,0.07))
        facade_box("fascia",axis,a+dir*length*0.5+Vector3.UP*(eaves-0.09)+normal*0.06,Vector3(length,0.18,0.16))
        if length>6.0:
            facade_box("drain",axis,a+dir*0.16+Vector3.UP*eaves*0.5+normal*0.12,Vector3(0.09,eaves,0.09))
        if apartments:
            for row in range(1,floors):
                facade_box("joint",axis,a+dir*length*0.5+Vector3.UP*(row*floor_h)+normal*0.012,Vector3(length,0.025,0.035))
    for col in range(cols):
        var x: float = (col+0.5)*bay
        var entry: bool = apartments and length>=12.0 and col%5==2
        for row in range(floors):
            var center: Vector3 = a+dir*x+Vector3.UP*((row+0.55)*floor_h)
            if entry and row==0:
                facade_box("entry_frame",axis,a+dir*x+Vector3.UP*1.12+normal*0.045,Vector3(1.35,2.24,0.09))
                facade_box("entry_door",axis,a+dir*x+Vector3.UP*1.08+normal*0.10,Vector3(1.12,2.10,0.07))
                if quality>=2 and floor_h>=2.55:
                    facade_box("canopy",axis,a+dir*x+Vector3.UP*2.35+normal*0.53,Vector3(1.9,0.13,1.10))
                continue
            var w: float = minf(1.32,bay*0.64)
            var h: float = minf(1.42,floor_h*0.50)
            facade_box("window_reveal",axis,center+normal*0.018,Vector3(w+0.12,h+0.12,0.045))
            var glass: String = "pane_blue" if (col+row+phase)%3==0 else ("pane_dark" if (col+phase)%4==0 else "pane_gray")
            facade_box(glass,axis,center+normal*0.049,Vector3(w,h,0.032))
            if quality>=2:
                for side in [-1.0,1.0]:
                    facade_box("window_trim",axis,center+dir*side*(w*0.5-0.027)+normal*0.081,Vector3(0.055,h,0.055))
                    facade_box("window_trim",axis,center+Vector3.UP*side*(h*0.5-0.027)+normal*0.081,Vector3(w,0.055,0.055))
                facade_box("window_trim",axis,center+normal*0.081,Vector3(0.045,h,0.05))
                facade_box("window_trim",axis,center-Vector3.UP*(h*0.5+0.03)+normal*0.12,Vector3(w+0.16,0.08,0.23))
            if apartments and quality>=2 and row>0 and not entry and (col+phase)%3==0 and bay>=2.4 and floor_h>=2.6:
                var width: float = minf(2.40,bay*0.83)
                var base: Vector3 = a+dir*x+Vector3.UP*(row*floor_h+0.10)
                facade_box("balcony_slab",axis,base+normal*0.52,Vector3(width,0.16,1.04))
                facade_box("balcony_rail",axis,base+Vector3.UP*1.02+normal*1.01,Vector3(width,0.055,0.055))
                var closed: bool = (col+row+phase)%3!=0
                if closed:
                    facade_box("balcony_panel",axis,base+Vector3.UP*0.51+normal*1.01,Vector3(width,0.86,0.06))
                else:
                    for k in range(1,8):
                        facade_box("balcony_rail",axis,base+dir*((float(k)/8.0-0.5)*width)+Vector3.UP*0.55+normal*1.01,Vector3(0.035,0.94,0.035))
                for side in [-1.0,1.0]:
                    facade_box("balcony_rail",axis,base+dir*side*(width*0.5-0.025)+Vector3.UP*0.52+normal*0.52,Vector3(0.045,0.96,1.02))
                if (col+row+phase)%4==0 and row<floors-1:
                    facade_box("pane_gray",axis,base+Vector3.UP*1.62+normal*1.01,Vector3(width-0.08,1.12,0.05))
                    for k in [-0.5,0.0,0.5]:
                        facade_box("window_trim",axis,base+dir*k*(width-0.06)+Vector3.UP*1.62+normal*1.055,Vector3(0.045,1.17,0.045))

'''+s[a:]
a=s.index('            "metal", "wood", "lamp_head":')
s=s[:a]+'''            "plinth", "fascia", "drain", "joint", "entry_frame", "entry_door", "canopy", "window_reveal", "pane_blue", "pane_dark", "pane_gray", "window_trim", "balcony_slab", "balcony_rail", "balcony_panel":
                var unit := BoxMesh.new()
                unit.size=Vector3.ONE
                mesh=unit
                var palette: Dictionary = {
                    "plinth":Color("77746f"), "fascia":Color("8b8274"), "drain":Color("92989a"),
                    "joint":Color("77736d"), "entry_frame":Color("746e64"), "entry_door":Color("494d49"),
                    "canopy":Color("747875"), "window_reveal":Color("524d47"), "pane_blue":Color("647e8a"),
                    "pane_dark":Color("38484b"), "pane_gray":Color("76817f"), "window_trim":Color("d4d0c3"),
                    "balcony_slab":Color("a29a8c"), "balcony_rail":Color("4e5755"), "balcony_panel":Color("8e7661")}
                mat=flat_material(key,palette[key],0.2 if key.begins_with("pane_") else 0.82)
                if key.begins_with("pane_"):
                    mat.metallic=0.25
                    mat.metallic_specular=0.65
'''+s[a:]
# Give untagged facade material slight stable variety; explicit color still wins.
anchor='    var walls: SurfaceTool = start_surface()'
assert s.count(anchor)==1
s=s.replace(anchor,'''    if tint.strip_edges().is_empty():
        var variants: Array[Color] = [Color("e1d3bc"),Color("c9c4b8"),Color("d6c6b7"),Color("bfbcb2"),Color("e1d9cb")]
        var v: int = absi(int(pts[0].x*11.0+pts[0].z*17.0))%variants.size()
        var style_key: String = key+":variant:"+str(v)
        if not materials.has(style_key):
            var variant: StandardMaterial3D = wall_mat.duplicate()
            variant.albedo_color=variants[v]
            materials[style_key]=variant
        wall_mat=materials[style_key]
'''+anchor)
f.write_text(s)
f=p/"export_presets.cfg"
s=f.read_text().replace('version/code=8','version/code=9').replace('version/name="0.8"','version/name="0.9"')
f.write_text(s)
with (p/"README.md").open("a") as doc:
    doc.write("\n## 0.9\nОбъёмные рамы и стёкла, разнообразные балконы, козырьки, цоколи, водостоки и межэтажные швы. Детали процедурные, не сверены с конкретными фасадами. Балконы и подъезды только на отмеченных жилых многоквартирных зданиях. Геометрия и высоты исходной карты сохранены. Детали не имеют отдельной коллизии; проверка Android не выполнена.\n")
print("FACADE_UPGRADE_APPLIED")
