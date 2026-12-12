"""Install the local evening scene and ESA WorldCover-based distant foliage."""
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
from urllib.request import Request,urlopen

p,out=map(Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
here=Path(__file__).parent
for n in ('yard_sky_031.gdshader','yard_canopy_031.gdshader'):
    shutil.copyfile(here/n,p/'assets/shaders'/n)
shutil.copyfile(here/'yard_backdrop_031.gd',p/'scripts/yard_backdrop_031.gd')
shutil.copyfile(here/'yard_canopy_031.json',p/'data/yard_canopy_031.json')
sky_url='https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/kloppenheim_06_puresky_2k.hdr'
sky=Path(sys.argv[3]) if len(sys.argv)>3 else out/'yard-sky-031.hdr'
if not sky.exists():
    with urlopen(Request(sky_url,headers={'User-Agent':'Serov3D asset builder'}),timeout=45) as src:
        with tempfile.NamedTemporaryFile(dir=out,delete=False) as tmp:
            shutil.copyfileobj(src,tmp)
    Path(tmp.name).replace(sky)
assert hashlib.sha256(sky.read_bytes()).hexdigest()=='99451201586489ef3288c97bfac2a2ac232a5491c51a1faf0ec8ea39f3ccd533'
sky_dest=p/'assets/materials/yard-sky-031.hdr'
shutil.copyfile(sky,sky_dest)
f=p/'scripts/main.gd'
s=f.read_text()
a=s.index('func update_yard_light_029')
b=s.index('func _process',a)
s=s[:a]+'''const BACKDROP_031=preload("res://scripts/yard_backdrop_031.gd")
var base_sky_031: Sky
var yard_sky_031: Sky
var yard_backdrop_031: Node3D
var yard_lighting_ready_031: bool=false

func get_yard_sky_031() -> Sky:
    if yard_sky_031 != null:return yard_sky_031
    var pano:Texture2D=load("res://assets/materials/yard-sky-031.hdr") as Texture2D
    if pano==null:return base_sky_031
    var material_031:=ShaderMaterial.new()
    material_031.shader=preload("res://assets/shaders/yard_sky_031.gdshader")
    material_031.set_shader_parameter("panorama_031",pano)
    material_031.set_shader_parameter("azimuth_shift",0.255)
    yard_sky_031=Sky.new()
    yard_sky_031.radiance_size=Sky.RADIANCE_SIZE_128
    yard_sky_031.process_mode=Sky.PROCESS_MODE_QUALITY
    yard_sky_031.sky_material=material_031
    return yard_sky_031

func update_yard_light_029() -> void:
    var center:=Vector2(2636.74,-260.0)
    var dist:float=Vector2(player.position.x,player.position.z).distance_to(center)
    if stream_027!=null and dist<285.0 and yard_backdrop_031==null:
        var foliage=BACKDROP_031.new()
        yard_backdrop_031=foliage.create(builder.terrain)
        add_child(yard_backdrop_031)
        print("YARD031_CANOPY_READY ",yard_backdrop_031.get_meta("canopy_count",0))
    if yard_backdrop_031!=null:
        yard_backdrop_031.visible=stream_027!=null and dist<315.0
    var want:bool=stream_027!=null and not night and (dist<229.0 if yard_sun_029 else dist<192.0)
    if want==yard_sun_029 and yard_lighting_ready_031:return
    yard_sun_029=want
    yard_lighting_ready_031=true
    sun.rotation_degrees=Vector3(-19,-114,0) if want else Vector3(-34,48,0)
    sun.light_color=Color("ffcca1") if want else Color("fff3e1")
    sun.light_energy=1.16 if want else (.08 if night else 1.0)
    environment.ambient_light_color=Color("c9cadb") if want else (Color("8291ad") if night else Color("e5e3df"))
    environment.ambient_light_energy=.46 if want else (.20 if night else .70)
    environment.fog_density=.0013 if want else .00035
    environment.fog_height=-56.0 if want else 0.0
    environment.fog_height_density=.016 if want else 0.0
    environment.fog_sky_affect=.07 if want else 0.0
    environment.fog_light_color=Color("beb1a0") if want else (Color("29394c") if night else Color("bdc9d4"))
    environment.tonemap_exposure=.92 if want else .85
    environment.sky=get_yard_sky_031() if want else base_sky_031

'''+s[b:]
marker='    environment.sky = sky'
assert s.count(marker)==1;s=s.replace(marker,marker+'\n    base_sky_031=sky')
marker='        stream_027=null'
assert s.count(marker)==1;s=s.replace(marker,marker+'\n        update_yard_light_029()')
f.write_text(s)
meta={'sky':'Kloppenheim 06 (Pure Sky) by Greg Zaal and Jarod Guest, Poly Haven CC0',
      'sky_ref':'https://polyhaven.com/a/kloppenheim_06_puresky',
      'canopy':'ESA WorldCover estimated individual positions, not surveyed trees. Kept off OSM roads, buildings and other excluded surfaces.',
      'scope':'Optional local evening atmosphere near 238A; surrounding city data and other lighting remain unchanged.',
      'tree_count':json.loads((here/'yard_canopy_031.json').read_text())['generated']}
for d in (p/'data',out):(d/'courtyard-light-031.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
with (p/'data/ATTRIBUTION.txt').open('a') as f:
    f.write('\nEvening sky: Kloppenheim 06 (Pure Sky), Greg Zaal and Jarod Guest, Poly Haven, CC0, https://polyhaven.com/a/kloppenheim_06_puresky . Used as sky art, not claimed as a photo of Serov. Distant canopy distribution uses ESA WorldCover 2021 v200, CC BY 4.0, and OSM ODbL masks.\n')
print('YARD_LIGHT_031_INSTALL_OK',meta['tree_count'])
