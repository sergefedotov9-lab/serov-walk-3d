"""Collect public KartaView references, not fabricate facade measurements."""
import csv, json, math, time, urllib.request, urllib.parse, urllib.error, sys
from pathlib import Path
out=Path(sys.argv[1] if len(sys.argv)>1 else "kartaview-output")
out.mkdir(parents=True,exist_ok=True)
# Deliberately broad urban envelope, not official municipal boundary.
S,W,N,E=59.53,60.43,59.68,60.70
API="https://api.kartaview.org/2.0/"
errors=[]
def get(url,params=None):
    if params: url+="?"+urllib.parse.urlencode(params)
    for i in range(3):
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"SerovWalk3D-reference-research/1.0","Accept":"application/json"})
            with urllib.request.urlopen(req,timeout=25) as r: return json.load(r)
        except Exception as e:
            if i==2: raise RuntimeError(f"{url}: {e}") from e
            time.sleep(2**i)
def rows(params):
    j=get(API+"photo/",params)
    d=j.get("result",{}).get("data")
    if not isinstance(d,list) or j.get("status",{}).get("httpCode",200)!=200:
        raise ValueError(f"Unrecognized API response: {str(j)[:400]}")
    return d
def tile(lat,lon,z):
    return int(2**z*(lon+180)/360),int(2**z*(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2)
def bounds(x,y,z):
    n=2**z
    lat=lambda v:math.degrees(math.atan(math.sinh(math.pi*(1-2*v/n))))
    return lat(y+1),x*360/n-180,lat(y),(x+1)*360/n-180
def lines(obj):
    if isinstance(obj,list):
        for v in obj: yield from lines(v)
    elif isinstance(obj,dict):
        t=obj.get("type")
        if t=="LineString": yield obj["coordinates"]
        elif t=="MultiLineString": yield from obj["coordinates"]
        elif t=="Feature": yield from lines(obj["geometry"])
        elif t=="FeatureCollection": yield from lines(obj["features"])
        else: raise ValueError(f"Unknown coverage geometry {t}")
def inside(p):
    try:return S<=float(p["lat"])<=N and W<=float(p["lng"])<=E
    except (ValueError,TypeError,KeyError):return False
def ident(p):return str(p.get("id") or p.get("photoId") or "")
def seq(p):return str(p.get("sequenceId") or (p.get("sequence") or {}).get("id") or "")
photos={}; sequences=set(); coverage=[]; visited=0; nonempty=0
z=14; x0,y0=tile(N,W,z);x1,y1=tile(S,E,z)
for x in range(x0,x1+1):
    for y in range(y0,y1+1):
        try:
            raw=get(API+f"sequence/tiles/{x}/{y}/{z}.geojson")
            ls=list(lines(raw)); visited+=1
            if not ls:continue
            nonempty+=1
            coverage.extend({"type":"Feature","properties":{"tile":[x,y,z]},"geometry":{"type":"LineString","coordinates":l}} for l in ls if len(l)>1)
            s,w,n,e=bounds(x,y,z)
            # Sample actual coverage vertices and interpolate at <=100 m, then fetch full sequences.
            points=set()
            for l in ls:
                for a,b in zip(l,l[1:]):
                    dx=(b[0]-a[0])*111320*math.cos(math.radians(59.6));dy=(b[1]-a[1])*111320
                    count=max(1,math.ceil(math.hypot(dx,dy)/100))
                    for i in range(count+1):
                        lon=a[0]+(b[0]-a[0])*i/count;lat=a[1]+(b[1]-a[1])*i/count
                        if S<=lat<=N and W<=lon<=E:points.add((round(lat,3),round(lon,3)))
            for lat,lon in sorted(points):
                try:
                    rr=rows({"lat":lat,"lng":lon,"zoomLevel":16,"radius":150,"join":"sequence","orderBy":"id","orderDirection":"desc"})
                    for p in rr:
                        if seq(p):sequences.add(seq(p))
                        if ident(p) and inside(p):photos[ident(p)]=p
                except Exception as ex:errors.append(str(ex))
                time.sleep(.15)
        except Exception as ex:errors.append(str(ex))
        print("tile",x,y,"sequences",len(sequences),flush=True)
for sid in sorted(sequences):
    seen=set()
    for page in range(1,10001):
        try:rr=rows({"sequenceId":sid,"page":page,"itemsPerPage":150})
        except Exception as ex:errors.append(str(ex));break
        if not rr:break
        keys={ident(p) for p in rr if ident(p)}
        if not keys or keys<=seen:
            errors.append(f"Repeated or missing photo IDs in sequence {sid}, page {page}");break
        seen.update(keys)
        for p in rr:
            if ident(p) and inside(p):photos[ident(p)]=p
        if len(rr)<150:break
        time.sleep(.15)
    else:errors.append(f"Page limit: {sid}")
# Query true street geometry, including side streets within 50m of Lenina.
segments=[]
try:
    query='[out:json][timeout:60];way["highway"]["name"="улица Ленина"](59.53,60.43,59.68,60.70);out geom;'
    osm=get("https://overpass-api.de/api/interpreter",{"data":query})
    for way in osm.get("elements",[]):
        g=way.get("geometry",[])
        segments.extend(zip(g,g[1:]))
    if not segments:raise ValueError("No street geometry")
except Exception as ex:errors.append("OSM route: "+str(ex))
def distance(p):
    if not segments:return None
    lat,lon=float(p["lat"]),float(p["lng"])
    def xy(a):return ((a["lon"]-lon)*111320*math.cos(math.radians(lat)),(a["lat"]-lat)*111320)
    best=float("inf")
    for a,b in segments:
        x,y=xy(a);u,v=xy(b);dx,dy=u-x,v-y;den=dx*dx+dy*dy
        t=max(0,min(1,-(x*dx+y*dy)/den)) if den else 0
        best=min(best,math.hypot(x+t*dx,y+t*dy))
    return round(best,1)
records=[]
for k,p in photos.items():
    if p.get("visibility") not in (None,"public") or p.get("status") not in (None,"active"):continue
    d=distance(p)
    records.append({"id":k,"sequenceId":seq(p),"sequenceIndex":p.get("sequenceIndex"),"lat":float(p["lat"]),"lng":float(p["lng"]),"heading":p.get("heading"),"shotDate":p.get("shotDate"),"projection":p.get("projection"),"fieldOfView":p.get("fieldOfView"),"processedUrl":p.get("fileurlProc"),"thumbnailUrl":p.get("fileurlTh"),"source":f"https://kartaview.org/details/{seq(p)}/{p.get('sequenceIndex',0)}","license":"CC BY-SA 4.0","lenina_distance_m":d,"creator_id":(p.get("sequence") or {}).get("userId")})
records.sort(key=lambda p:(p["lenina_distance_m"] if p["lenina_distance_m"] is not None else 1e9))
priority=[p for p in records if p["lenina_distance_m"] is not None and p["lenina_distance_m"]<=50]
def save(name,obj):(out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2))
save("photos.json",records);save("lenina.json",priority)
save("coverage.geojson",{"type":"FeatureCollection","features":coverage})
save("photo-points.geojson",{"type":"FeatureCollection","features":[{"type":"Feature","geometry":{"type":"Point","coordinates":[p["lng"],p["lat"]]},"properties":p} for p in records]})
report={"bbox":[S,W,N,E],"tiles_expected":(x1-x0+1)*(y1-y0+1),"tiles_checked":visited,"tiles_with_coverage":nonempty,"sequences_discovered":len(sequences),"photos_found":len(records),"lenina_route_segments":len(segments),"lenina_photos":len(priority) if segments else None,"errors":errors,"method":"Coverage sampling and sequence pagination; not guaranteed exhaustive, overlapping tracks may be omitted.","source":"KartaView; CC BY-SA 4.0","osm":"© OpenStreetMap contributors; ODbL"}
save("report.json",report)
print(json.dumps(report,ensure_ascii=False),flush=True)
if not visited:sys.exit(1)
