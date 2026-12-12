"""Generate 10-m panorama review stations along the existing OSM Lenina street.
Links only; no restricted image extraction. Station status begins unreviewed."""
import json,math,sys,csv,urllib.parse
from pathlib import Path
src,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
data=json.loads(src.read_text());lat0,lon0=59.60554,60.57373
def xy(v):return ((v["lon"]-lon0)*56463,(lat0-v["lat"])*111420)
def ll(x,z):return lat0-z/111420,lon0+x/56463
def key(p):return round(p[0],3),round(p[1],3)
ways=[(e["id"],[xy(v) for v in e["geometry"]]) for e in data["elements"] if e.get("type")=="way" and e.get("tags",{}).get("highway") and e.get("tags",{}).get("name","").strip().casefold()=="улица ленина" and len(e.get("geometry",[]))>=2]
assert ways,"No mapped Lenina street"
chains=[]
while ways:
    wid,c=ways.pop(0);ids=[wid]
    while True:
        for i,(ident,q) in enumerate(ways):
            if key(c[-1])==key(q[0]):c+=q[1:]
            elif key(c[-1])==key(q[-1]):c+=q[-2::-1]
            elif key(c[0])==key(q[-1]):c=q[:-1]+c
            elif key(c[0])==key(q[0]):c=q[:0:-1]+c
            else:continue
            ids.append(ident);ways.pop(i);break
        else:break
    if c[0][1]>c[-1][1]:c.reverse()
    chains.append((ids,c))
chains.sort(key=lambda c:(c[1][0][1],c[1][0][0]))
stations=[];total=0
for chain,(ids,c) in enumerate(chains,1):
    seg=[(a,b,math.dist(a,b)) for a,b in zip(c,c[1:]) if math.dist(a,b)>.001]
    if not seg:continue
    length=sum(t[2] for t in seg);total+=length
    ds=list(range(0,math.floor(length)+1,10))
    if length-ds[-1]>.5:ds.append(length)
    i=0;offset=0
    for d in ds:
        while i<len(seg)-1 and offset+seg[i][2]<d:offset+=seg[i][2];i+=1
        a,b,l=seg[i];f=min(1,max(0,(d-offset)/l));x=a[0]+(b[0]-a[0])*f;z=a[1]+(b[1]-a[1])*f
        lat,lon=ll(x,z);heading=math.degrees(math.atan2(b[0]-a[0],-(b[1]-a[1])))%360
        p=f"{lat:.7f},{lon:.7f}";q=f"{lon:.7f},{lat:.7f}"
        stations.append({"id":f"L{chain:02}-{len(stations)+1:04}","chain":chain,"osm_ways":ids,"distance_m":round(d,2),"lat":round(lat,7),"lon":round(lon,7),"heading":round(heading,1),"game_x":round(x,3),"game_z":round(z,3),"status":"unreviewed","google":"https://www.google.com/maps/@?"+urllib.parse.urlencode({"api":1,"map_action":"pano","viewpoint":p,"heading":str(round(heading,1))}),"yandex":"https://yandex.ru/maps/11172/serov/?"+urllib.parse.urlencode({"ll":q,"z":"18","l":"map,stv"}),"google_satellite":"https://www.google.com/maps/@"+p+",19z/data=!3m1!1e3","yandex_satellite":"https://yandex.ru/maps/11172/serov/?"+urllib.parse.urlencode({"ll":q,"z":"18","l":"sat"}),"osm":f"https://www.openstreetmap.org/#map=19/{lat:.7f}/{lon:.7f}","shot_date":"","observations":"","source_url":""})
report={"street":"улица Ленина","source":"OpenStreetMap contributors; ODbL","chains":len(chains),"total_m":round(total,1),"step_m":10,"coverage":"Mapped stretches within source map only. Stations are not verified panoramas.","stations":stations}
(out/"lenina-stations.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
with (out/"lenina-stations.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(stations[0]));w.writeheader();w.writerows(stations)
print("STATIONS_OK",len(stations),"length_m",round(total,1),"chains",len(chains))
