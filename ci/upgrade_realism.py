"""Serov 0.12: obtain CC0 PBR assets, improve buildings and ground-level roads."""
import concurrent.futures, io, json, math, sys, urllib.request, zipfile
from pathlib import Path
from PIL import Image
p=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
assets={"asphalt":"Asphalt001","brick":"Bricks001","grass":"Grass001","plaster":"Concrete035","concrete":"Concrete011","roof":"RoofingTiles009"}
def material(item):
    key,aid=item
    url=f"https://ambientcg.com/get?file={aid}_1K-JPG.zip"
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"SerovWalk3D asset build"})
        with urllib.request.urlopen(req,timeout=90) as response:
            data=response.read(40_000_001)
        assert len(data)<40_000_001
        images={}
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for dest,part in (("albedo","_Color."),("normal","_NormalGL."),("roughness","_Roughness.")):
                name=next(n for n in z.namelist() if part.lower() in n.lower() and n.lower().endswith((".jpg",".png",".jpeg")))
                with z.open(name) as f:
                    im=Image.open(io.BytesIO(f.read())).convert("L" if dest=="roughness" else "RGB")
                    im=im.resize((1024,1024),Image.Resampling.LANCZOS)
                    images[dest]=im
        for dest,im in images.items():
            im.save(p/"assets/materials"/f"{key}_{dest}.png")
        return {"material":key,"asset":aid,"status":"downloaded","license":"CC0","url":url}
    except Exception as exc:
        return {"material":key,"asset":aid,"status":"retained_previous","error":str(exc)}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    records=list(pool.map(material,assets.items()))
(out/"pbr-report.json").write_text(json.dumps(records,indent=2))
with (p/"data/ATTRIBUTION.txt").open("a") as f:
    f.write("\nambientCG CC0 materials: "+", ".join(r["asset"] for r in records if r["status"]=="downloaded")+"\nhttps://ambientcg.com/\n")
print("PBR_READY",json.dumps(records),flush=True)

# Preserve known heights and levels. Improve only missing dimensions using footprint size and use.
f=p/"scripts/geo_data_loader.gd"; s=f.read_text()
old='            height = levels * 3.05 if levels > 0 else (6.2 if kind in ["house", "detached", "garage"] else 11.0)'
assert old in s
s=s.replace(old,'''            var area: float = 0.0
            for i in range(points.size()-1):
                var a: Vector3 = points[i]
                var b: Vector3 = points[i+1]
                area += a.x*b.z-b.x*a.z
            area = absf(area)*0.5
            var estimate: float = 11.0
            if kind in ["garage","garages","shed","roof","service"]:
                estimate = 2.8
            elif kind in ["house","detached","cabin"]:
                estimate = 5.2
            elif kind in ["industrial","warehouse"]:
                estimate = 7.0
            elif kind in ["retail"]:
                estimate = 4.5
            elif kind == "yes" and area < 65.0:
                estimate = 3.3
            elif kind == "yes" and area < 180.0:
                estimate = 5.0
            height = levels * 3.05 if levels > 0 else estimate''')
f.write_text(s)
f=p/"scripts/world_builder.gd"; s=f.read_text()
# Keep measured roof geometry; estimate pitched roofs only on suitable private houses.
old='    if shape not in ["gabled","hipped"] or pts.size()!=4 or total<3.0:'
assert old in s
s=s.replace(old,'''    if shape.is_empty() and building.get("kind","") in ["house","detached","cabin"]:
        shape = "gabled"
    if shape not in ["gabled","hipped"] or pts.size()!=4 or total<3.0:''')
s=s.replace('["garage","shed","roof","industrial"]','["garage","garages","shed","roof","industrial","warehouse","service"]')
s=s.replace('    var key: String = "brick" if building.get("material", "") == "brick" else "plaster"','''    var wall_type: String = str(building.get("material",""))
    var key: String = "brick" if wall_type == "brick" else "plaster"
    if wall_type.is_empty() and building.kind in ["house","detached","apartments"] and absi(int(pts[0].x*13.0+pts[0].z*31.0))%4==0:
        key = "brick"''')
# Existing road markings were disabled entirely whenever terrain was enabled.
# Use the same strip vertices as the road mesh, lifting markings by 3 cm.
a=s.index('    if terrain_active or quality == 0 or foot')
b=s.index('\nfunc building_mesh',a)
s=s[:a]+'''    if quality == 0 or foot or road.kind not in ["primary","secondary","tertiary","residential"]:
        return
    var lanes: float = float(road.get("lanes",0))
    if lanes < 2.0:
        return
    var marks: SurfaceTool = start_surface()
    var total: float = 0.0
    var mark_count: int = 0
    for i in range(pts.size()-1):
        var length: float = pts[i].distance_to(pts[i+1])
        if length<0.05: continue
        var local: float = 0.0
        while local<length-0.001:
            var phase: float = fposmod(total+local,9.0)
            var run: float = minf(length-local,(3.0-phase) if phase<3.0 else (9.0-phase))
            if run<0.001: run=minf(length-local,0.001)
            if phase<3.0 and run>0.02:
                var t0: float = local/length
                var t1: float = (local+run)/length
                var l0: Vector3 = left[i].lerp(left[i+1],t0)
                var r0: Vector3 = right[i].lerp(right[i+1],t0)
                var l1: Vector3 = left[i].lerp(left[i+1],t1)
                var r1: Vector3 = right[i].lerp(right[i+1],t1)
                var d: float = minf(0.02,0.06/maxf(1.0,half*2.0))
                var up: Vector3 = Vector3.UP*0.035
                quad(marks,l0.lerp(r0,0.5-d)+up,l0.lerp(r0,0.5+d)+up,l1.lerp(r1,0.5+d)+up,l1.lerp(r1,0.5-d)+up,1.0,1.0,Vector3.UP)
                mark_count+=1
            local+=run
        total+=length
    if mark_count>0:
        finish(parent,marks,flat_material("road_paint",Color("d4d0bf"),0.85))
'''+s[b:]
# Raise road meshes a little where coarse DSM triangles cause z-fighting.
s=s.replace('0.065 if terrain_active else 0.025','0.14 if terrain_active else 0.025')
# Give real texture assets enough resolution without excessive normal exaggeration.
s=s.replace('mat.normal_scale = 0.6','mat.normal_scale = 0.85')
# Add curb edge only to explicitly mapped pedestrian paths, with no fabricated sidewalk alignment.
anchor='    finish(parent,st,material(mat_key))'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
    if quality>=1 and road.kind=="footway" and half>=0.65:
        var edging: SurfaceTool = start_surface()
        for i in range(pts.size()-1):
            for side in [left,right]:
                var a: Vector3 = side[i]
                var b: Vector3 = side[i+1]
                var dir: Vector3 = (b-a).normalized()
                var n: Vector3 = Vector3(-dir.z,0,dir.x).normalized()
                if n.length_squared()<0.1: continue
                var lift: Vector3 = Vector3.UP*0.045
                quad(edging,a-n*0.045+lift,b-n*0.045+lift,b+n*0.045+lift,a+n*0.045+lift,a.distance_to(b),0.09,Vector3.UP)
        finish(parent,edging,material("concrete"))
''')
f.write_text(s)
f=p/"export_presets.cfg";s=f.read_text().replace('version/code=9','version/code=12').replace('version/name="0.9"','version/name="0.12"').replace("permissions/internet=true","permissions/internet=false")
f.write_text(s)
with (p/"README.md").open("a") as f:
    f.write("\n0.12: CC0 material upgrade (see pbr-report), estimated building heights adjusted for small buildings, estimated gabled roofs, terrain-aware markings. Facades and individual details are not measured from panoramas. No Android device benchmark yet.\n")
print("VISUAL_PATCH_OK")
