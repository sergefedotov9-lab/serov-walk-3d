"""Address-specific audit; no panorama-derived claims or measured facade dimensions."""
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
file=p/"data/serov_center_osm.json"
data=json.loads(file.read_text())
# Individually reviewed housing passport entries. Keep original OSM records in the audit.
fixes={92665102:("136А",5,4,1958),92665147:("134А",5,4,1960),92665187:("136",5,4,1953),92667282:("165",4,5,1960),92667410:("163",5,4,1952)}
# Published description identifies these specific buildings as Stalin-era architecture.
# Style geometry below is illustrative; no measurements of windows or cornices.
historic={92665160:"134",92667380:"161",92665187:"136",92667453:"138"}
report=[]
for el in data["elements"]:
    ident=el.get("id")
    if el.get("type")!="way": continue
    t=el.get("tags",{})
    if ident in fixes:
        number,old,new,year=fixes[ident]
        assert t.get("addr:street")=="улица Ленина" and t.get("addr:housenumber")==number and t.get("building")=="apartments"
        assert int(t["building:levels"])==old and not t.get("height")
        report.append({"osm_id":ident,"address":"улица Ленина, "+number,"old_levels":old,"new_levels":new,"year":year,"source":"https://dompassport.ru/dom/serov/lenina-"+number.lower().replace("а","a")+"/","note":"registry conflict resolved for visual model only; metric height remains estimated"})
        t["building:levels"]=str(new)
        t["serov:height_source"]="Housing passport floor count × estimated floor height"
    if ident in historic:
        assert t.get("addr:street")=="улица Ленина" and t.get("addr:housenumber")==historic[ident]
        t["serov:facade_style"]="historic"
        report.append({"osm_id":ident,"address":"улица Ленина, "+historic[ident],"style":"Stalin-era","source":"https://istoki-tur.ru/osennie-ulicy-serova/","note":"published 2019 architectural description; dimensions and current finish not verified"})
assert sum("new_levels" in x for x in report)==5
file.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")))
(out/"address-audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
(p/"data/address-audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
f=p/"scripts/geo_data_loader.gd";s=f.read_text()
anchor='"roof_height": measure(tags.get("roof:height", ""))'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+', "facade_style": str(tags.get("serov:facade_style","")), "address": str(tags.get("addr:street",""))+" "+str(tags.get("addr:housenumber",""))')
# Preserve precise original heights and roof-height additions.
anchor='        if height > 400.0:'
assert s.count(anchor)==1
if 'source = str(tags.get("serov:height_source",source))' not in s:
    s=s.replace(anchor,'        source = str(tags.get("serov:height_source",source))\n'+anchor)
f.write_text(s)
f=p/"scripts/world_builder.gd";s=f.read_text()
anchor='    var phase: int = absi(int(a.x*7.0+a.z*13.0))%7'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
    var historic: bool = building.get("facade_style","") == "historic"
    if historic and quality>=1:
        for i in range(3):
            var depth: float = 0.16+float(i)*0.07
            facade_box("window_trim",axis,a+dir*length*0.5+Vector3.UP*(eaves-0.42+float(i)*0.12)+normal*depth*0.5,Vector3(length,0.12,depth))
        if floors>=3:
            facade_box("fascia",axis,a+dir*length*0.5+Vector3.UP*floor_h+normal*0.07,Vector3(length,0.16,0.18))
''')
s=s.replace('        if apartments:\n            for row in range(1,floors):','        if apartments and not historic:\n            for row in range(1,floors):')
anchor='            var h: float = minf(1.42,floor_h*0.50)'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
            if historic:
                h = minf(1.85,floor_h*0.59)
                facade_box("window_trim",axis,center+Vector3.UP*(h*0.5+0.12)+normal*0.08,Vector3(w+0.26,0.16,0.15))
''')
# Earlier renders showed overemphasized relief on asphalt. Reduce normal intensity.
s=s.replace('mat.normal_scale = 0.85','mat.normal_scale = 0.25 if key in ["asphalt","concrete","plaster"] else 0.50')
f.write_text(s)
with (p/"README.md").open("a") as doc:
    doc.write("\n0.13: five address-specific floor count corrections and four estimated historic facade profiles on Lenin Street. See data/address-audit.json. Panoramas were not accessible; no facade photo textures copied. Cornices and window dimensions are approximations. The original OSM geometry remains unchanged.\n")
print("ADDRESS_AUDIT_OK",json.dumps(report,ensure_ascii=False),flush=True)
