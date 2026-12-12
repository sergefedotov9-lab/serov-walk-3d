"""Reproducible, source-pinned CC0 photographs-to-PBR update for Serov 0.28."""
import hashlib, io, json, re, shutil, sys, tempfile
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile
from PIL import Image

if sys.argv[1]=="--configure-imports":
    dest=Path(sys.argv[2])/"assets/materials"
    for path in dest.glob("*.png"):
        role=path.stem.rsplit("_",1)[-1]
        if role not in ("albedo","normal","roughness","metalness"):continue
        sidecar=path.with_name(path.name+".import")
        assert sidecar.is_file(),sidecar
        s=sidecar.read_text()
        settings={"mipmaps/generate":"true","compress/mode":"2",
                  "compress/normal_map":"1" if role=="normal" else "2","detect_3d/compress_to":"0"}
        for k,v in settings.items():
            s=re.sub(r"^"+re.escape(k)+r"=.*$",k+"="+v,s,flags=re.M)
        sidecar.write_text(s)
    sys.exit(0)

project,output=map(Path,sys.argv[1:3])
cache=Path(sys.argv[3]) if len(sys.argv)>3 else output/'material-downloads-028'
cache.mkdir(parents=True,exist_ok=True)
output.mkdir(parents=True,exist_ok=True)
assets={
 'brick_red':('Bricks075A','ebbffc63ae79060d68378cddafd7d6b659bc3e062120785d5927773c51a33214',2.0),
 'panel':('Concrete046','72bf4321acbb39ddbc3b786f5996813b2a3cede12efefb47955e97ea9668985b',3.0),
 'grass':('Grass004','4b63495f459db8481f4d5144e4e9069345c81cf898cc71f2216f5dd3bb344469',3.5),
 'soil':('Ground048','3decfdd20e6c8f8c1ff02840cbd336922fca678e23987111af4bebb0a7a89c96',3.0),
 'roof_metal':('Metal032','9e4f363905a647958c273154fa125d2a6440892d0e583f9b3af24bb08b5afc3c',2.5),
 'plaster':('Plaster001','944b4831016e42ace4a89422e4e7190912ca2f7fed6f561354c48ec7bb54d3a4',2.8),
 'plaster_aged':('Plaster007','75c7d96a8e60c4c5073767508e34e88c73677a3641e40bb8aaa0f1d6674391c0',3.8),
}
dest=project/'assets/materials'
reports={}
for key,(asset,sha,repeat) in assets.items():
    prefix=f'{asset}_1K-JPG'
    archive=cache/f'{asset}.zip'
    if not archive.exists():
        url=f'https://ambientcg.com/get?file={prefix}.zip'
        with urlopen(Request(url,headers={'User-Agent':'Serov3D asset builder'}),timeout=45) as src:
            with tempfile.NamedTemporaryFile(dir=cache,delete=False) as tmp:
                shutil.copyfileobj(src,tmp)
        Path(tmp.name).replace(archive)
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==sha, f'Archive modified: {asset}'
    maps=[('albedo','Color'),('normal','NormalGL'),('roughness','Roughness')]
    if key=='roof_metal': maps.append(('metalness','Metalness'))
    with ZipFile(archive) as z:
        sizes=set()
        for role,suffix in maps:
            im=Image.open(io.BytesIO(z.read(f'{prefix}_{suffix}.jpg')))
            assert max(im.size)==1024 and all(0<n<=1024 for n in im.size), (key,role,im.size)
            sizes.add(im.size)
            im.convert('L' if role in ('roughness','metalness') else 'RGB').save(dest/f'{key}_{role}.png',optimize=True)
        assert len(sizes)==1
    reports[key]={'asset':f'https://ambientcg.com/view?id={asset}','license':'CC0 1.0','size':list(sizes.pop()),'approximate_repeat_m':repeat}

# 3D surfaces need mipmaps; keep lossless source imports for the color masks and
# alpha cards. Godot can export platform-compressed PBR maps for Android.
here=Path(__file__).parent
shutil.copyfile(here/'terrain_city_028.gdshader',project/'assets/shaders/terrain_city_028.gdshader')
shutil.copyfile(here/'serov_landcover_028.png',dest/'serov_landcover_028.png')

f=project/'scripts/world_builder.gd'
s=f.read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new,1)
replace('    mat.roughness = 1.0\n    mat.texture_filter =', '''    mat.roughness = 1.0
    if key == "roof_metal":
        mat.metallic = 0.48
        mat.metallic_texture=preload("res://assets/materials/roof_metal_metalness.png")
    mat.texture_filter =''')
replace('    if terrain.cols>300:\n        return material("grass")', '''    if terrain.cols>300:
        if materials.has("terrain_city_028"): return materials["terrain_city_028"]
        var urban := ShaderMaterial.new()
        urban.shader=preload("res://assets/shaders/terrain_city_028.gdshader")
        urban.set_shader_parameter("grass_color",preload("res://assets/materials/grass_albedo.png"))
        urban.set_shader_parameter("soil_color",preload("res://assets/materials/soil_albedo.png"))
        urban.set_shader_parameter("grass_bump",preload("res://assets/materials/grass_normal.png"))
        urban.set_shader_parameter("soil_bump",preload("res://assets/materials/soil_normal.png"))
        urban.set_shader_parameter("landcover",preload("res://assets/materials/serov_landcover_028.png"))
        materials["terrain_city_028"]=urban
        return urban''')
a=s.index('    var wall_type: String =')
b=s.index('    var wall_mat:',a)
s=s[:a]+'''    var wall_type: String = str(building.get("material","")).to_lower()
    var tone_id: int = absi(int(pts[0].x*13.0+pts[0].z*31.0))%11
    var style: String = str(building.get("facade_style",""))
    var key: String = "plaster"
    if wall_type in ["brick","bricks"]:
        key="brick_red" if tone_id<6 else "brick"
    elif wall_type in ["concrete","precast_concrete","concrete_panels","panel"]:
        key="panel"
    elif wall_type in ["plaster","stucco","render"]:
        key="plaster_aged" if tone_id==0 else "plaster"
    elif wall_type.is_empty() and style.is_empty():
        if building.kind=="apartments" and int(building.get("levels",0))>=4 and tone_id<6:
            key="panel"
        elif building.kind in ["house","detached","apartments"] and tone_id in [6,7]:
            key="brick_red" if tone_id==6 else "brick"
        elif tone_id==10:
            key="plaster_aged"
    var uv_tile: float = float({"brick_red":2.0,"brick":2.8,"panel":3.0,"plaster_aged":3.8}.get(key,2.8))
'''+s[b:]
replace('copy.albedo_color = Color.from_string(tint,Color.WHITE).lightened(0.25)','copy.albedo_color = Color.from_string(tint,Color.WHITE).lightened(0.47)')
replace('variant.albedo_color=variants[v]', 'variant.albedo_color=Color.WHITE if key in ["brick","brick_red"] else variants[v].lightened(.28)')
replace('length/3.5,eaves/3.5,normal)', 'length/uv_tile,eaves/uv_tile,normal)')
replace('''        dkm.set_meta("osm_id","92665178")
        var label''','''        dkm.set_meta("osm_id","92665178")
        for child in dkm.find_children("*","MeshInstance3D",true,false):
            var mesh_node: MeshInstance3D=child as MeshInstance3D
            if mesh_node.mesh == null: continue
            for index in range(mesh_node.mesh.get_surface_count()):
                var imported: Material=mesh_node.mesh.surface_get_material(index)
                if imported==null: continue
                var part: String=imported.resource_name.to_lower()
                if part.contains("plaster"):
                    mesh_node.set_surface_override_material(index,landmark_finish_028("dkm_wall_028","plaster",Color("d4bd96"),0.37))
                elif part.contains("limestone"):
                    mesh_node.set_surface_override_material(index,landmark_finish_028("dkm_trim_028","plaster",Color("e7e0d0"),0.55))
                elif part.contains("plinth"):
                    mesh_node.set_surface_override_material(index,landmark_finish_028("dkm_plinth_028","panel",Color("775751"),0.63))
                elif part.contains("metal roof"):
                    mesh_node.set_surface_override_material(index,landmark_finish_028("dkm_roof_028","roof_metal",Color("a68477"),0.41))
                elif part.contains("window glass"):
                    var glass: StandardMaterial3D=flat_material("dkm_glass_028",Color("506676"),0.31)
                    glass.metallic_specular=.53
                    mesh_node.set_surface_override_material(index,glass)
        var label''')
replace('func flat_material(key: String, tint: Color, roughness: float) -> StandardMaterial3D:', '''func landmark_finish_028(cache_key: String,key: String,tint: Color,scale: float) -> StandardMaterial3D:
    if materials.has(cache_key): return materials[cache_key]
    var mat: StandardMaterial3D=material(key).duplicate()
    mat.albedo_color=tint
    mat.uv1_triplanar=true
    mat.uv1_scale=Vector3.ONE*scale
    mat.normal_scale=0.25
    materials[cache_key]=mat
    return mat

func flat_material(key: String, tint: Color, roughness: float) -> StandardMaterial3D:''')
replace('''                # Front accents keep their individual Blender materials.''','''                elif part.contains("charcoal"):
                    mesh_node.set_surface_override_material(index,landmark_finish_028("rodina_plinth_028","panel",Color("665753"),0.52))
                elif part.contains("red front") or part.contains("red trim"):
                    mesh_node.set_surface_override_material(index,landmark_finish_028("rodina_panel_028","roof_metal",Color("a8414d"),0.48))
                elif part.contains("gray canopy"):
                    mesh_node.set_surface_override_material(index,landmark_finish_028("rodina_canopy_028","plaster",Color("ced1d2"),0.68))''')
f.write_text(s)
report={'materials':reports,'city_ground':'WorldCover 2021 v200 landscape categories, 10m, CC BY 4.0; grass/soil blending only, not a city imagery overlay','normal_convention':'OpenGL','scope':'material and shader change; OSM coordinates, footprint mesh and elevation samples are unchanged'}
for d in (project/'data',output):
    (d/'textures-028.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
with (project/'data/ATTRIBUTION.txt').open('a') as f:
    f.write('\nMaterials 0.28: ambientCG CC0 1.0 https://docs.ambientcg.com/license/\n')
    for key,v in reports.items():f.write(f'{key}: {v["asset"]}\n')
    f.write('Landscape mask: derived from ESA WorldCover 2021 v200 (ESA WorldCover consortium), CC BY 4.0, https://esa-worldcover.org/en/data-access ; cropped, downsampled and reclassified.\n')
print('TEXTURES_028_OK',len(reports),'licensed photo-derived PBR sets')
