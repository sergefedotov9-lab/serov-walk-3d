"""Install scoped, streamed OSM point furniture and estimated town details into the city build."""
import json,shutil,sys
from pathlib import Path
p,out=map(Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
here=Path(__file__).parent
rows=json.loads((here/'street_details_032.json').read_text())
assert len(rows['sectors'])>=135 and rows['counts']['stop_mapped']>=105 and rows['counts']['zebra_mapped']>=50
shutil.copyfile(here/'street_details_032.json',p/'data/street_details_032.json')
shutil.copyfile(here/'street_detail_032.gd',p/'scripts/street_detail_032.gd')
w=p/'scripts/world_builder.gd'
s=w.read_text()
a='const COURTYARD_029=preload("res://scripts/courtyard_029.gd")'
assert s.count(a)==1
s=s.replace(a,a+'''
const STREET32 = preload("res://scripts/street_detail_032.gd")
var streets_032: Dictionary = {}
var street_index_ready_032: bool=false

func append_streets_032(root:Node3D,bounds:Rect2)->void:
    if not street_index_ready_032:
        street_index_ready_032=true
        var doc: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://data/street_details_032.json"))
        if doc is Dictionary:
            streets_032=doc.get("sectors",{})
    var tx:int=roundi(bounds.position.x/480.0)
    var tz:int=roundi(bounds.position.y/480.0)
    var rows: Array=streets_032.get("%d_%d" % [tx,tz],[])
    if not rows.is_empty():
        var dress=STREET32.new()
        dress.append(root,self,rows)
''')
a='    build_features(root,data,false)'
assert s.count(a)==1
s=s.replace(a,a+'\n    if terrain_active: append_streets_032(root,bounds)')
a='''    for obj in data.get("street_objects", []):
        street_object(obj)'''
assert s.count(a)==1
s=s.replace(a,'''    if legacy:
        for obj in data.get("street_objects", []):
            street_object(obj)''')
w.write_text(s)
w=p/'scripts/main.gd';s=w.read_text()
needle='    make_button(grid,"Телепорт: двор на Ленина, 238А",func(): teleport_024(Vector3(2636.5,0.0,-268.0),Vector3(2643.0,0.0,-248.0)))'
assert s.count(needle)==1
s=s.replace(needle,needle+'''
    make_button(grid,"Телепорт: остановка «Улица Кутузова»",func(): teleport_024(Vector3(-3470,0,1157),Vector3(-3464,0,1150)))
    make_button(grid,"Телепорт: остановка «Автосервис»",func(): teleport_024(Vector3(-255,0,2157),Vector3(-251,0,2150)))''')
w.write_text(s)
manifest={'scope':'Citywide streamed object supplement, map unchanged',
          'counts':rows['counts'],'sectors':len(rows['sectors']),
          'provenance':'OSM stop, sign, crossing, bench, waste and gate positions. Pole offsets, modeled appearance and inferred lamps, parking marks and park furniture are estimates.',
          'stop_shelters':sum(bool(r[4]&1) for rs in rows['sectors'].values() for r in rs if r[0]=='stop'),
          'source':'https://www.openstreetmap.org/copyright','tested_area_ids':[7038608252,3327982163,3659011106,456863649]}
for d in (p/'data',out):(d/'street-detail-032-audit.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
with (p/'data/ATTRIBUTION.txt').open('a') as f:
    f.write('\nStreet furniture: OpenStreetMap contributors (ODbL): https://www.openstreetmap.org/copyright . Small-object appearance and offsets are estimated. Layout estimates include lamps, some benches and bins, and painted parking lines. Frozen source references retained by OSM object ID.\n')
print('STREET32_INSTALL_OK',manifest)
