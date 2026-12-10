"""Serov 0.14: building-aware surface correction and architectural detail.
All invented detail is illustrative; no claim of surveyed facades."""
import json,sys,math,shutil
from pathlib import Path
import numpy as np
from scipy.ndimage import grey_opening,gaussian_filter,distance_transform_edt
from PIL import Image,ImageFilter,ImageEnhance
from shapely.geometry import Polygon
from shapely import contains_xy

p=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
def patch(s,old,new):
    assert s.count(old)==1,repr(old)
    return s.replace(old,new,1)

# DSM measures roofs and trees as well as ground. Lower only positive local
# anomalies at/near mapped buildings; retain the raw elevation file.
dem=p/"data/serov_dem.json"
raw=json.loads(dem.read_text())
shutil.copyfile(dem,p/"data/serov_dem_original.json")
a=np.array(raw["elevations"],dtype=float).reshape(raw["rows"],raw["cols"])
xx,zz=np.meshgrid(raw["x_min"]+np.arange(raw["cols"])*raw["step_x"],raw["z_min"]+np.arange(raw["rows"])*raw["step_z"])
mask=np.zeros(a.shape,dtype=bool)
osm=json.loads((p/"data/serov_center_osm.json").read_text())
for e in osm["elements"]:
    if e.get("tags",{}).get("building") in (None,"no"): continue
    pts=[((q["lon"]-60.57373)*56463,(59.60554-q["lat"])*111420) for q in e.get("geometry",[]) if "lon" in q and "lat" in q]
    if len(pts)<4 or pts[0]!=pts[-1]: continue
    poly=Polygon(pts)
    if not poly.is_valid: continue
    mask|=contains_xy(poly.buffer(18),xx,zz)
opening=grey_opening(a,size=(3,3),mode="nearest")
positive=np.clip(a-opening,0,8)
weight=np.exp(-0.5*(distance_transform_edt(~mask)/0.9)**2) if mask.any() else np.zeros(a.shape)
delta=gaussian_filter(positive*weight,0.65,mode="nearest")
corrected=a-np.minimum(delta,8.0)
raw["elevations"]=np.round(corrected,3).ravel().tolist()
raw["source"]+="; building-aware local positive anomaly reduction (estimated ground, not a survey)"
dem.write_text(json.dumps(raw,separators=(",",":")))
report={"terrain_cells":int(a.size),"building_mask_cells":int(mask.sum()),"corrected_cells":int((delta>0.1).sum()),"max_lowering_m":round(float(delta.max()),3),"mean_lowering_m":round(float(delta.mean()),3)}
# Reduce high-frequency contrast and cool color cast. Keep photo-scanned texture detail.
asset=p/"assets/materials"
for key,saturation,contrast,brightness in [("plaster",0.48,0.62,1.22),("asphalt",0.3,0.64,0.56),("concrete",0.30,0.78,1.02),("grass",0.8,0.9,1.04)]:
    path=asset/f"{key}_albedo.png"
    im=Image.open(path).convert("RGB")
    im=ImageEnhance.Color(im).enhance(saturation)
    im=ImageEnhance.Contrast(im).enhance(contrast)
    im=ImageEnhance.Brightness(im).enhance(brightness)
    im.save(path)

f=p/"scripts/world_builder.gd";s=f.read_text()
# Real-world material scale; reduced normal intensity for pavement.
s=patch(s,'mat.normal_scale = 0.25 if key in ["asphalt","concrete","plaster"] else 0.50','mat.normal_scale = 0.16 if key in ["asphalt","concrete","plaster"] else 0.38')
s=patch(s,'        quad(walls,a,b,b+Vector3.UP*eaves,a+Vector3.UP*eaves,length/2.0,eaves/2.0,normal)','        quad(walls,a,b,b+Vector3.UP*eaves,a+Vector3.UP*eaves,length/3.5,eaves/3.5,normal)')
# Only long facades should receive doors/balconies; short end walls are kept simple.
s=patch(s,'    var historic: bool = building.get("facade_style","") == "historic"','''    var historic: bool = building.get("facade_style","") == "historic"
    var max_edge: float = 0.0
    var footprint: Array = building.points
    for i in range(footprint.size()):
        max_edge=maxf(max_edge,footprint[i].distance_to(footprint[(i+1)%footprint.size()]))
    var principal: bool = length>=max_edge*0.52 and length>=9.0
    var panel_house: bool = apartments and not historic and str(building.get("material",""))!="brick"
    if panel_house and quality>=2:
        for i in range(1,cols):
            facade_box("panel_joint",axis,a+dir*(float(i)*bay)+Vector3.UP*eaves*0.5+normal*0.025,Vector3(0.018,eaves,0.018))
''')
s=patch(s,'var entry: bool = apartments and length>=12.0 and col%5==2','var entry: bool = apartments and principal and length>=12.0 and col%5==2')
s=patch(s,'if apartments and quality>=2 and row>0 and not entry','if apartments and principal and quality>=2 and row>0 and not entry')
s=patch(s,'facade_box("balcony_panel",axis,base+Vector3.UP*0.51+normal*1.01,Vector3(width,0.86,0.06))','''var cladding: String = ["balcony_panel","balcony_green","balcony_gray","balcony_rust"][(col+phase+row)%4]
                    facade_box(cladding,axis,base+Vector3.UP*0.51+normal*1.01,Vector3(width,0.86,0.06))''')
# Flat roof material and approximate parapets, roof vents on mapped apartments.
s=patch(s,'    finish(parent,roof,roof_material(building),true)','''    var roof_mat: StandardMaterial3D=roof_material(building)
    if roof_spec.is_empty() and str(building.get("roof_color","")).is_empty():
        roof_mat=material("asphalt")
    finish(parent,roof,roof_mat,true)
    if quality>=1 and roof_spec.is_empty() and building.kind=="apartments" and h>=7.0:
        roof_details(pts,h,ccw)

func roof_details(pts: Array,h: float,ccw: bool) -> void:
    var ring: PackedVector2Array=ring2(pts)
    for i in range(pts.size()):
        var a: Vector3=pts[i]
        var b: Vector3=pts[(i+1)%pts.size()]
        var length: float=a.distance_to(b)
        if length<0.20: continue
        var dir: Vector3=(b-a).normalized()
        var normal: Vector3=Vector3(dir.z,0,-dir.x) if ccw else Vector3(-dir.z,0,dir.x)
        var axis:=Basis(dir,Vector3.UP,normal)
        facade_box("roof_edge",axis,(a+b)*0.5+Vector3.UP*(h+0.12)-normal*0.11,Vector3(length,0.24,0.20))
        if length<12.0: continue
        for k in range(1,mini(5,maxi(2,int(length/12.0)))):
            var q: Vector3=a.lerp(b,float(k)/float(mini(5,maxi(2,int(length/12.0)))))-normal*2.0
            var inside: bool=true
            for x in [-0.5,0.5]:
                for z in [-0.5,0.5]:
                    if not Geometry2D.is_point_in_polygon(Vector2(q.x+x,q.z+z),ring): inside=false
            if inside:
                box_detail("roof_vent",q+Vector3.UP*(h+0.35),Vector3(0.72,0.70,0.80))
                box_detail("roof_cap",q+Vector3.UP*(h+0.72),Vector3(0.88,0.08,0.94))
''')
# Add real material variations through existing instance batching, not nodes per window.
s=patch(s,'            "metal", "wood", "lamp_head":','''            "roof_edge", "roof_vent", "roof_cap", "panel_joint", "balcony_green", "balcony_gray", "balcony_rust":
                var unit := BoxMesh.new()
                unit.size=Vector3.ONE
                mesh=unit
                var colors: Dictionary={"roof_edge":Color("85817a"),"roof_vent":Color("b1a38e"),"roof_cap":Color("65665f"),"panel_joint":Color("99958d"),"balcony_green":Color("61766a"),"balcony_gray":Color("b1b2aa"),"balcony_rust":Color("a16d53")}
                mat=flat_material(key,colors[key],0.88)
            "metal", "wood", "lamp_head":''')
# Natural paved areas tagged on the original map. Use the existing terrain grid
# for heights instead of placing large flat meshes over it.
s=patch(s,'        if terrain_active: continue # No inaccurate flat water surfaces on a sloped DEM.','''        if terrain_active:
            if area.kind=="paved": paved_area(root,area.points)
            continue # Water requires separate surveyed shoreline/elevation.
''')
s=patch(s,'func elevation(p: Vector3) -> float:','''func paved_area(parent: Node3D,pts: Array) -> void:
    var ring: PackedVector2Array=ring2(pts)
    var indices: PackedInt32Array=Geometry2D.triangulate_polygon(ring)
    if indices.is_empty(): return
    var st: SurfaceTool=start_surface()
    for i in range(0,indices.size(),3):
        var a: Vector3=pts[indices[i]]
        var b: Vector3=pts[indices[i+1]]
        var c: Vector3=pts[indices[i+2]]
        var n: int=mini(90,maxi(1,int(ceil(maxf(a.distance_to(b),maxf(b.distance_to(c),c.distance_to(a)))/4.0))))
        for j in range(n):
            for k in range(n-j):
                var u: float=float(j)/n
                var v: float=float(k)/n
                var d: float=1.0/n
                var q0: Vector3=on_ground(a+(b-a)*u+(c-a)*v,0.09)
                var q1: Vector3=on_ground(a+(b-a)*(u+d)+(c-a)*v,0.09)
                var q2: Vector3=on_ground(a+(b-a)*u+(c-a)*(v+d),0.09)
                terrain_triangle(st,q0,q1,q2)
                if j+k<n-1:
                    var q3: Vector3=on_ground(a+(b-a)*(u+d)+(c-a)*(v+d),0.09)
                    terrain_triangle(st,q1,q3,q2)
    finish(parent,st,material("asphalt"))

func elevation(p: Vector3) -> float:''')
f.write_text(s)
f=p/"scripts/geo_data_loader.gd";s=f.read_text()
s=patch(s,'        if not area_kind.is_empty():','''        elif tags.get("amenity","")=="parking" and tags.get("parking","surface")=="surface":
            area_kind="paved"
        elif tags.get("highway","")=="pedestrian" and tags.get("area","")=="yes":
            area_kind="paved"
        if not area_kind.is_empty():''')
f.write_text(s)
f=p/"scripts/main.gd";s=f.read_text()
s=patch(s,'    environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY','''    environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    environment.ambient_light_color = Color("e5e3df")
    environment.ambient_light_sky_contribution = 0.15''')
s=patch(s,'    environment.ambient_light_energy = 0.48','    environment.ambient_light_energy = 0.70')
s=patch(s,'    sun.rotation_degrees = Vector3(-38,-48,0)','    sun.rotation_degrees = Vector3(-34,48,0)')
s=patch(s,'    environment.ambient_light_energy = 0.25 if night else 0.48','''    environment.ambient_light_energy = 0.20 if night else 0.70
    environment.ambient_light_color = Color("8291ad") if night else Color("e5e3df")''')
f.write_text(s)
f=p/"export_presets.cfg";s=f.read_text().replace('version/code=12','version/code=14').replace('version/name="0.12"','version/name="0.14"');f.write_text(s)
with (p/"README.md").open("a") as doc:
    doc.write("\n0.14: building-aware DSM correction (raw retained); toned photo-scanned materials; estimated roof parapets, vents, panel seams, balcony cladding; mapped paved areas. No claim of measured roofs, facade layouts, or ground elevation. This version does not contain Google panorama textures. Android performance remains untested.\n")
(out/"terrain-correction.json").write_text(json.dumps(report,indent=2))
print("REALISM_014_READY",json.dumps(report))
