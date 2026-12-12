"""Install source-pinned CC0 PBR maps and bind them to matching Godot surfaces."""
import hashlib, io, json, shutil, sys, tempfile
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile
from PIL import Image

project, output = map(Path, sys.argv[1:3])
cache = Path(sys.argv[3]) if len(sys.argv)>3 else output/'material-downloads'
cache.mkdir(parents=True,exist_ok=True)
output.mkdir(parents=True,exist_ok=True)
sources = {
    'asphalt': ('Asphalt010','716f9433ddef61ea025d3859a3b06de2cbff54a293b091bf3d736b3787071e7b'),
    'rodina_cladding': ('Bricks103','9bb9734a632d3f72959eb1bc9c0c3d2bbdcdecdbdf8bd0d3d0c14e58eba6d8d0'),
    'concrete': ('Concrete035','7ea46d2c65f82796150a4890b82da1410d196e72c2c2be8b7de6e6490d9752da'),
    'pavers': ('PavingStones036','91223aa46aa4275bb30df310fba788d8bfb740f2b1e9796ac0eb9a14f367e9ce'),
}
dest = project/'assets/materials'
results = {}
for key,(asset,sha) in sources.items():
    prefix=f'{asset}_1K-JPG'
    archive=cache/f'{asset}.zip'
    if not archive.exists():
        url=f'https://ambientcg.com/get?file={prefix}.zip'
        with urlopen(Request(url,headers={'User-Agent':'Serov3D asset builder'}),timeout=45) as src:
            with tempfile.NamedTemporaryFile(dir=cache,delete=False) as tmp:
                shutil.copyfileobj(src,tmp)
        Path(tmp.name).replace(archive)
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==sha, f'Unexpected archive: {asset}'
    maps={}
    with ZipFile(archive) as z:
        for role,suffix in [('albedo','Color'),('normal','NormalGL'),('roughness','Roughness')]:
            im=Image.open(io.BytesIO(z.read(f'{prefix}_{suffix}.jpg')))
            assert max(im.size)==1024 and all(n in (512,1024) for n in im.size), (asset,role,im.size)
            if role=='roughness':
                im=im.convert('L')
            else:
                im=im.convert('RGB')
            name=f'{key}_{role}.png'
            im.save(dest/name,optimize=True)
            maps[role]=name
    results[key]={'source':f'https://ambientcg.com/view?id={asset}','license':'CC0 1.0','size':list(im.size),'maps':maps}

f=project/'scripts/world_builder.gd'
s=f.read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new,1)
replace('mat.normal_scale = 0.16 if key in ["asphalt","concrete","plaster"] else 0.38',
        'mat.normal_scale = 0.22 if key in ["asphalt","concrete","plaster","rodina_cladding"] else (0.32 if key == "pavers" else 0.38)')
replace('    elif surface in ["concrete","paving_stones","sett","paving_stones:30"]:\n        mat_key="concrete"',
        '    elif surface in ["paving_stones","sett","paving_stones:30"]:\n        mat_key="pavers"\n    elif surface in ["concrete","concrete:plates","concrete:lanes"]:\n        mat_key="concrete"')
replace('drape_quad(st,a,b,c,d,0.035,3.0)','drape_quad(st,a,b,c,d,0.035,2.0 if mat_key == "pavers" else 3.0)')
replace('''                if imported_mat != null and imported_mat.resource_name.to_lower().contains("roof"):
                    mesh_node.set_surface_override_material(index,roof_mat)
                else:
                    mesh_node.set_surface_override_material(index,wall_mat)''','''                if imported_mat == null: continue
                var part: String = imported_mat.resource_name.to_lower()
                if part.contains("roof"):
                    mesh_node.set_surface_override_material(index,roof_mat)
                elif part.contains("rodina cladding"):
                    mesh_node.set_surface_override_material(index,material("rodina_cladding"))
                # Front accents keep their individual Blender materials.
        var sign := Label3D.new()
        sign.name="RodinaSign026"
        sign.text="РОДИНА"
        sign.font_size=104
        sign.pixel_size=0.0105
        sign.modulate=Color("f7edce")
        sign.outline_size=0
        sign.double_sided=false
        model.add_child(sign)
        sign.position=Vector3(1.75,4.62,22.20)
        sign.rotation.y=0.0582''')
replace('        if quality>0 and length>3.0 and eaves>=3.0 and building.kind not in',
        '        if rodina_scene == null and quality>0 and length>3.0 and eaves>=3.0 and building.kind not in')
f.write_text(s)
ref='https://serovglobus.ru/novosti/zapusk-sharov-i-salyut-iz-konfetti-v-serove-zavershilsya-remont-fasada-kinoteatra-rodina/'
results['reference']={'url': ref, 'date':'2024-07', 'use':'visual comparison only; no photo pixels distributed; color proportions estimated'}
for d in (project/'data',output):
    (d/'materials-026.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
with (project/'data/ATTRIBUTION.txt').open('a') as f:
    f.write('\nMaterials 0.26: ambientCG CC0 1.0 https://docs.ambientcg.com/license/\n')
    for key,(asset,_) in sources.items(): f.write(f'{key}: https://ambientcg.com/view?id={asset}\n')
    f.write(f'Rodina visual reference only, photo not included: {ref}\n')
print('MATERIALS_026_OK',', '.join(sources))
