"""Conservative address matching on the existing offline OSM map.
Registry values are not surveyed facade measurements. No image pixels copied."""
import json,re,sys
from pathlib import Path
from collections import defaultdict
project=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
source1="https://dompassport.ru/ulica/serov/lenina/"
source2="https://openaddress.ru/houses/street/1b079c57-eb76-4d0d-9c98-320a82e16beb"
# Address, year, levels: values agreeing in both published tables, checked 2026-12-11.
table="""124 1971 5
126 1971 5
130 1967 5
132 1961 5
134 1955 5
134А 1960 4
134Б 1995 5
136А 1958 4
138 1957 4
142 1964 5
144 1964 5
146 1965 5
148 1964 5
149/28 1976 5
150 1966 5
151 1980 9
152 1968 5
154 1968 5
156 1970 5
158 1970 5
159 1959 5
160 1992 9
161 1955 5
162 1994 5
162А 2001 5
164 1995 7
165 1960 5
166 1995 7
168 1995 7
169 1962 5
171 1960 4
172 1996 6
173 1965 4
175 1966 5
177 1967 5
181 1969 5
183 1965 5
187 1969 5
188 2010 5
189 1972 9
191 1973 9
221А 1997 5
221Б 1997 5
234 1986 9
234А 1983 5
236 1979 5
238 1974 5
238А 1978 5
244 1972 5
246А 1973 5
248 1963 5
250 1961 4
252 1960 4"""
data={a:{"year":int(y),"levels":int(n)} for a,y,n in (s.split() for s in table.splitlines())}
conflicts={"136":[4,5],"163":[4,5],"170":[10,9],"221":[5,9]}
reference="https://istoki-tur.ru/osennie-ulicy-serova/"
features={"134":{"arch":True,"note":"Documented arch passage, approximate decorative details; dimensions unknown."},"161":{"arch":True,"note":"Documented arch passage; paired with 134, dimensions unknown."},"138":{"note":"Documented courtyard gate and columns; current state unknown."}}
def addr(s):return re.sub(r"\s+","",str(s)).upper().translate(str.maketrans("AB","АВ"))
def street(s):return re.sub(r"\s+"," ",str(s).lower().replace(".","")).strip() in {"улица ленина","ул ленина","ленина"}
f=project/"data/serov_center_osm.json";osm=json.loads(f.read_text());matches=defaultdict(list)
for e in osm["elements"]:
    t=e.get("tags",{})
    if street(t.get("addr:street","")) and t.get("building")=="apartments" and e.get("type")=="way":
        matches[addr(t.get("addr:housenumber",""))].append(e)
audit=[]
for a,v in data.items():
    es=matches[a]
    row={"address":"улица Ленина, "+a,**v,"sources":[source1,source2],"matches":len(es)}
    if len(es)!=1:
        row["status"]="missing_or_ambiguous"
    else:
        e=es[0];t=e["tags"];row["osm_id"]=e["id"];row["old_levels"]=t.get("building:levels");row["explicit_height"]=t.get("height")
        if t.get("height") or t.get("building:part"):
            row["status"]="retained_explicit_geometry"
        elif not t.get("building:levels"):
            t["building:levels"]=str(v["levels"]);t["serov:height_source"]="Two published address tables; estimated floor height"
            row["status"]="filled_missing_levels"
        elif str(t["building:levels"])==str(v["levels"]):
            row["status"]="agrees"
        else:
            row["status"]="retained_conflict_for_manual_review"
        t["serov:registry_year"]=str(v["year"])
        t["serov:registry_levels"]=str(v["levels"])
    if a in features:row["visual_reference"]={"source":reference,**features[a]}
    audit.append(row)
for a,values in conflicts.items():
    audit.append({"address":"улица Ленина, "+a,"status":"conflicting_sources_no_change","reported_levels":values,"sources":[source1,source2]})
# Ensure source OSM footprints, ids, roads and terrain are not modified.
f.write_text(json.dumps(osm,ensure_ascii=False,separators=(",",":")))
catalog={"sources":[{"url":"https://commons.wikimedia.org/wiki/Category:Buildings_in_Serov","purpose":"Building reference archive; per-file licence required"},{"url":"https://commons.wikimedia.org/wiki/Category:Transfiguration_church_in_Serov","purpose":"Square and church; includes 2026-06-01 views"},{"url":"https://commons.wikimedia.org/wiki/File:Преображенская_площадь.JPG","purpose":"Square reference"},{"url":"https://commons.wikimedia.org/wiki/File:Фонтан_и_храм.jpg","purpose":"Fountain and church reference"},{"url":"https://commons.wikimedia.org/wiki/File:Город_Серов,_Толстого,14.jpg","purpose":"Building near central corridor"},{"url":reference,"purpose":"134 and 161 arches, 138 gate; reference only, no redistribution"},{"url":"https://xn--d1aqfbaa1ao.xn--p1ai/cities/2682/","purpose":"Architectural archive; photo search requires login"}],"note":"References are links only. Images, exact dimensions and current appearance have not been independently measured."}
report={"agreed_registry_addresses":len(data),"conflicting_registry_addresses":len(conflicts),"matched_unique":sum(r.get("matches")==1 for r in audit),"filled_missing":sum(r["status"]=="filled_missing_levels" for r in audit),"rows":audit,"catalog":catalog,"base":"0.14 offline project, separate from 0.20 APK"}
for d in [out,project/"data"]:
    (d/"lenina-reference-audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print("LENINA_REFERENCE_AUDIT",json.dumps({k:v for k,v in report.items() if k not in ("rows","catalog")},ensure_ascii=False),flush=True)
