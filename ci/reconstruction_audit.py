"""Read-only cross-check of offline city footprints and street photo catalogs."""
import csv,gzip,io,json,math,sys,urllib.request,urllib.parse,html
from pathlib import Path
from shapely.geometry import Polygon,LineString,shape,mapping,box
from shapely.ops import transform
from shapely.strtree import STRtree
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
raw=json.loads((p/"data/serov_center_osm.json").read_text())
S,W,N,E=59.598,60.558,59.613,60.589
LAT,LON=59.60554,60.57373
report={}; errors={}
def save(name,o):(out/name).write_text(json.dumps(o,ensure_ascii=False,indent=2))
def get(url,params=None):
    if params:url+="?"+urllib.parse.urlencode(params)
    return urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"SerovWalk3D/0.22 public geographic research","Accept":"application/json, */*"}),timeout=45)
def obj(url,params=None):
    with get(url,params) as r:return json.load(r)
def metric(g):return transform(lambda x,y:((x-LON)*56463,(y-LAT)*111420),g)
def coords(e):return [(v["lon"],v["lat"]) for v in e.get("geometry",[]) if "lon" in v and "lat" in v]
def islen(t):return t.get("addr:street","").strip().lower() in ("улица ленина","ленина","ул. ленина")
osm=[]; roads=[]
for e in raw["elements"]:
    t=e.get("tags",{});c=coords(e)
    if t.get("building") not in (None,"no") and len(c)>=4 and c[0]==c[-1]:
        g=Polygon(c)
        if g.is_valid and g.area>0:osm.append((e,g,metric(g)))
    if t.get("highway") and t.get("name")=="улица Ленина" and len(c)>=2:roads.append(metric(LineString(c)))
def priority(g):return min((g.distance(r) for r in roads),default=1e9)<=50
report["osm_footprints"]=len(osm);report["lenina_road_segments"]=len(roads)
# Federated panorama STAC. Keep per-picture licence and asset metadata.
pan=[];next_url="https://api.panoramax.xyz/api/search";params={"bbox":f"{W},{S},{E},{N}","limit":100}
try:
    visited=set()
    while next_url:
        j=obj(next_url,params);params=None
        if not isinstance(j.get("features"),list):raise ValueError("not a STAC FeatureCollection")
        for f in j["features"]:
            if f.get("id") not in visited:pan.append(f);visited.add(f.get("id"))
        n=next((x.get("href") for x in j.get("links",[]) if x.get("rel")=="next" and x.get("method","GET")=="GET"),None)
        if n==next_url:raise ValueError("Repeated next link")
        next_url=urllib.parse.urljoin(next_url,n) if n else None
    report["panoramax_status"]="ok"
except Exception as e:errors["panoramax"]=str(e);report["panoramax_status"]="incomplete"
report["panoramax_photos"]=len(pan);save("panoramax.geojson",{"type":"FeatureCollection","features":pan})
# Wikimedia categories: references only, with author, licence, and original file page.
commons={}
try:
    api="https://commons.wikimedia.org/w/api.php"
    categories=["Category:Buildings in Serov","Category:Transfiguration church in Serov","Category:Serov"]
    seen=set()
    while categories and len(seen)<150:
        cat=categories.pop(0)
        if cat in seen:continue
        seen.add(cat);params={"action":"query","generator":"categorymembers","gcmtitle":cat,"gcmtype":"file|subcat","gcmlimit":100,"prop":"imageinfo|coordinates","iiprop":"url|extmetadata","iiurlwidth":640,"format":"json","formatversion":2}
        while True:
            j=obj(api,params)
            if "error" in j:raise ValueError(str(j["error"]))
            for page in j.get("query",{}).get("pages",[]):
                title=page["title"]
                if page["ns"]==14 and "serov" in title.lower():categories.append(title)
                elif page["ns"]==6 and page.get("imageinfo"):
                    a=page["imageinfo"][0];m=a.get("extmetadata",{})
                    commons[title]={"title":title,"page":a.get("descriptionurl"),"image":a.get("thumburl"),"license":m.get("LicenseShortName",{}).get("value"),"license_url":m.get("LicenseUrl",{}).get("value"),"artist":m.get("Artist",{}).get("value"),"date":m.get("DateTimeOriginal",{}).get("value"),"coordinates":page.get("coordinates",[]),"category":cat}
            if "continue" not in j:break
            params.update(j["continue"])
    report["commons_status"]="ok" if not categories else "category_limit"
except Exception as e:errors["commons"]=str(e);report["commons_status"]="incomplete"
report["commons_images"]=len(commons);save("commons.json",list(commons.values()))
# Satellite-derived Microsoft building outlines, independently matched against existing OSM.
def quad(lat,lon):
    x=int((lon+180)/360*512);y=int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*512)
    return "".join(str(((x>>i)&1)+2*((y>>i)&1)) for i in range(8,-1,-1))
keys={quad(y,x) for y in (S,N) for x in (W,E)};region=box(W,S,E,N)
ms=[];seen=set();index="https://bfppub.blob.core.windows.net/%24web/2026-11-12/dataset-links.csv"
try:
    with get(index) as r:
        urls=[row["Url"] for row in csv.DictReader(io.TextIOWrapper(r,encoding="utf-8-sig")) if "russia" in row.get("Location","").lower() and row.get("QuadKey","").zfill(9) in keys]
    if not urls:raise ValueError("No matching Russia tiles")
    for url in sorted(set(urls)):
        with get(url) as r,gzip.GzipFile(fileobj=r) as z:
            for line in z:
                f=json.loads(line);g=shape(f["geometry"])
                if g.geom_type!="Polygon" or not g.is_valid or not region.intersects(g) or g.wkb in seen:continue
                seen.add(g.wkb);m=metric(g)
                if m.area>=12:ms.append((g,m,f.get("properties") or {}))
    report["satellite_status"]="ok"
except Exception as e:errors["satellite"]=str(e);report["satellite_status"]="incomplete"
report["satellite_footprints"]=len(ms);rows=[];overlay=[]
if ms:
    tree=STRtree([m for g,m,pr in ms]);used=set()
    for e,g,m in osm:
        t=e.get("tags",{});best=None
        for i in tree.query(m,predicate="intersects"):
            i=int(i);n=ms[i][1];iou=m.intersection(n).area/m.union(n).area
            if best is None or iou>best[0]:best=(iou,i)
        score=best[0] if best else 0
        if best and score>=.15:used.add(best[1])
        row={"osm_id":e["id"],"address":str(t.get("addr:street",""))+" "+str(t.get("addr:housenumber","")),"iou":round(score,3),"priority_lenina":islen(t) or priority(m),"status":"strong_match" if score>=.65 else ("review_difference" if score>=.15 else "no_match")}
        if best:
            n=ms[best[1]][1];row["centroid_shift_m"]=round(m.centroid.distance(n.centroid),2);row["satellite_area_m2"]=round(n.area,1);row["satellite_height_estimate"]=ms[best[1]][2].get("height")
        rows.append(row);overlay.append({"type":"Feature","geometry":mapping(g),"properties":row})
    for i,(g,m,pr) in enumerate(ms):
        overlay.append({"type":"Feature","geometry":mapping(g),"properties":{"source":"Microsoft Global ML Building Footprints","status":"overlaps_osm" if i in used else "unmatched_review","priority_lenina":priority(m)}})
report["strong_matches"]=sum(r["status"]=="strong_match" for r in rows);report["review_differences"]=sum(r["status"]=="review_difference" for r in rows);report["no_match"]=sum(r["status"]=="no_match" for r in rows);report["lenina_audited"]=sum(r["priority_lenina"] for r in rows)
report["errors"]=errors;report["note"]="Satellite-derived polygons are estimated, not direct examination of satellite imagery. No original OSM geometry changed."
save("footprint-audit.json",rows);save("comparison.geojson",{"type":"FeatureCollection","features":overlay});save("report.json",report)
# Known features from a 2019 publication; use as design requirements, not measured dimensions.
details=[{"address":"улица Ленина, 134","detail":"arched passage and historic cornice","status":"documented, dimensions and present condition unverified"},{"address":"улица Ленина, 161","detail":"arched passage and historic facade","status":"documented, dimensions and present condition unverified"},{"address":"улица Ленина, 138","detail":"courtyard gate with tall columns","status":"documented, location and dimensions unverified"},{"address":"Преображенская площадь","detail":"church and seasonal fountain","status":"photographic sources available; exact geometry to review"}]
save("detail-queue.json",{"source":"https://istoki-tur.ru/osennie-ulicy-serova/","source_date":"2019-11-13","items":details})
print("RECONSTRUCTION_AUDIT",json.dumps(report,ensure_ascii=False),flush=True)
