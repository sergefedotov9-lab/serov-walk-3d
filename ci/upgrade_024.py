"""0.24: safe landmark teleport, fixed high quality, higher-resolution CC0 facade PBR."""
import json,re,sys,math,io,zipfile,urllib.request
from pathlib import Path
from PIL import Image
from shapely.geometry import Point,Polygon,LineString
from shapely.strtree import STRtree
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
raw=json.loads((p/"data/serov_center_osm.json").read_text())
LAT,LON=59.60554,60.57373
def xy(v):return ((float(v["lon"])-LON)*56463,(LAT-float(v["lat"]))*111420)
def points(e):return [xy(v) for v in e.get("geometry",[]) if "lon" in v and "lat" in v]
buildings=[];paths=[]
for e in raw["elements"]:
    t=e.get("tags",{});c=points(e)
    if t.get("building") not in (None,"no") and len(c)>=4 and c[0]==c[-1]:
        g=Polygon(c)
        if g.is_valid:buildings.append((e,g))
    if t.get("highway") in ("footway","pedestrian","path","service","living_street","residential","tertiary","secondary","primary") and len(c)>=2:
        paths.append((e,LineString(c)))
rodina=next((g for e,g in buildings if e["id"]==92833049),None)
assert rodina is not None,"Rodina footprint missing"
targets=[("Центр города",Point(0,0),"Original game origin"),("ДКМ",Point(xy({"lat":59.599005,"lon":60.579})), "https://www.komandirovka.ru/conference-halls/serov/dvorets-kulturyi-metallurgov-serov-cnf-hall/"),("Кинотеатр «Родина»",rodina.centroid,"OSM way 92833049")]
tree=STRtree([g for e,g in buildings])
destinations=[]
for name,center,source in targets:
    candidates=[]
    for e,line in paths:
        d=line.project(center)
        q=line.interpolate(d)
        if q.distance(center)>120:continue
        kind=e["tags"]["highway"]
        # Prefer mapped footpaths. For motor roads, find a point beyond the carriageway.
        if kind in ("footway","pedestrian","path"):
            positions=[q];penalty=0
        else:
            a=line.interpolate(max(0,d-1));b=line.interpolate(min(line.length,d+1));dx,dy=b.x-a.x,b.y-a.y;n=math.hypot(dx,dy)
            if n<.01:continue
            w=5 if kind in ("service","living_street","residential") else 8
            positions=[Point(q.x-sign*dy/n*w,q.y+sign*dx/n*w) for sign in (-1,1)]
            penalty=14
        for pos in positions:
            if len(tree.query(pos.buffer(1.5),predicate="intersects")):continue
            candidates.append((pos.distance(center)+penalty,pos))
    if not candidates:raise RuntimeError("No plausible spawn point for "+name)
    pos=min(candidates,key=lambda x:x[0])[1]
    destinations.append({"name":name,"x":round(pos.x,3),"z":round(pos.y,3),"lat":LAT-pos.y/111420,"lon":LON+pos.x/56463,"target_x":round(center.x,3),"target_z":round(center.y,3),"source":source,"distance_to_landmark_m":round(pos.distance(center),1)})
# Add controls to existing menu; use the existing world builder's safe_spawn.
f=p/"scripts/main.gd";s=f.read_text()
anchor='    var close := make_button(grid,"Гулять",hide_menu)'
assert s.count(anchor)==1,"Unexpected menu layout"
s,n=re.subn(r'(?m)^([ \t]*var quality\s*:\s*int\s*=\s*)\d+',r'\g<1>2',s);assert n==1
# Remove graphics selection UI while retaining existing rendering logic and other controls.
lines=s.splitlines()
removed=[]
for i,line in enumerate(lines):
    if re.search(r'make_button\s*\(',line) and re.search(r'качество|график|quality',line,re.I):
        removed.append(line.strip())
        # Preserve referenced button members but hide them, if they are assigned.
        if re.search(r'\b(?:var\s+\w+\s*(?::=|=)|\w+\s*=)\s*make_button',line):
            m=re.search(r'(\w+)\s*(?::=|=)\s*make_button',line)
            lines[i]=line+"\n"+re.match(r'\s*',line).group()+m.group(1)+".hide()"
        else:lines[i]=""
s="\n".join(lines)+"\n"
# Fix quality against any old saved preferences or cycling handlers.
s=re.sub(r'(?m)^(\s*(?:self\.)?quality\s*=\s*)[^\n#]+',r'\g<1>2',s)
# Keep explicit high-quality builder calls consistent.
buttons=[]
for d in destinations:
    buttons.append('    make_button(grid,'+json.dumps("Телепорт: "+d["name"],ensure_ascii=False)+',func(): teleport_024(Vector3('+str(d["x"])+',0.0,'+str(d["z"])+'),Vector3('+str(d["target_x"])+',0.0,'+str(d["target_z"])+')))')
s=s.replace(anchor,"\n".join(buttons)+"\n"+anchor)
s+='''
func teleport_024(point: Vector3, target: Vector3) -> void:
    if data.is_empty():
        return
    var spawn: Vector3 = builder.safe_spawn(data,point)
    player.position = spawn
    player.velocity = Vector3.ZERO
    var look_dir: Vector3 = target-spawn
    if Vector2(look_dir.x,look_dir.z).length() > 0.5:
        player.rotation.y=atan2(-look_dir.x,-look_dir.z)
    player.head.rotation.x=0.0
    hide_menu()
'''
f.write_text(s)
# Fixed highest existing geometry tier; anisotropy for facade texture sharpness.
f=p/"scripts/world_builder.gd";s=f.read_text()
s=re.sub(r'(?m)^(\s*var quality\s*:\s*int\s*=\s*)\d+',r'\g<1>2',s)
s=re.sub(r'(?m)^(\s*(?:self\.)?quality\s*=\s*)[^\n#]+',r'\g<1>2',s)
s=re.sub(r'(?m)^(\s*mat\.texture_filter\s*=\s*)[^\n]+',r'\g<1>BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC',s)
f.write_text(s)
# Download 2K color, normal and roughness maps atomically per material, retain prior
# photo-scanned assets if a provider is temporarily unavailable.
assets=p/"assets/materials";records=[]
for key,asset in [("brick","Bricks001"),("plaster","Concrete035")]:
    url=f"https://ambientcg.com/get?file={asset}_2K-JPG.zip"
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"SerovWalk3D asset build"})
        with urllib.request.urlopen(req,timeout=45) as response:data=response.read(80_000_001)
        assert len(data)<=80_000_000
        maps={}
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for dest,part in (("albedo","_Color."),("normal","_NormalGL."),("roughness","_Roughness.")):
                name=next(n for n in z.namelist() if part.lower() in n.lower() and n.lower().endswith((".jpg",".png",".jpeg")))
                with z.open(name) as stream:
                    im=Image.open(stream).convert("L" if dest=="roughness" else "RGB")
                    assert im.width>=2048 and im.height>=2048
                    maps[dest]=im.resize((2048,2048),Image.Resampling.LANCZOS)
        for dest,im in maps.items():im.save(assets/f"{key}_{dest}.png")
        records.append({"material":key,"status":"2K downloaded","asset":asset,"license":"CC0","url":url})
    except Exception as e:records.append({"material":key,"status":"previous maps retained","error":str(e)})
    for dest in ("albedo","normal","roughness"):
        file=assets/f"{key}_{dest}.png"
        assert file.is_file(),str(file)
        with Image.open(file) as im:records[-1][dest+"_size"]=list(im.size)
with (p/"data/ATTRIBUTION.txt").open("a") as doc:doc.write("\nFacade PBR upgrades: ambientCG CC0 (Bricks001, Concrete035) https://ambientcg.com/; not photos of actual Serov facades.\n")
report={"teleports":destinations,"quality":2,"removed_or_hidden_graphics_controls":removed,"materials":records}
for d in (p/"data",out):(d/"upgrade-024.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print("UPGRADE_024",json.dumps(report,ensure_ascii=False),flush=True)
