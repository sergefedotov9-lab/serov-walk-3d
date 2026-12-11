"""Visual-reference pass for Lenina. Use independent OSM geometry; no screenshot pixels or traced coordinates.
Tree placements are procedural estimates constrained by mapped roads and buildings."""
import json,math,re,sys
from pathlib import Path
from shapely.geometry import Point,Polygon,LineString
from shapely.ops import unary_union
from shapely.strtree import STRtree
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
f=p/"data/serov_center_osm.json";raw=json.loads(f.read_text());elements=raw["elements"]
LAT,LON=59.60554,60.57373
def xy(v):return ((float(v["lon"])-LON)*56463,(LAT-float(v["lat"]))*111420)
def points(e):
    return [xy(e)] if e.get("type")=="node" and "lat" in e and "lon" in e else [xy(v) for v in e.get("geometry",[]) if "lon" in v and "lat" in v]
def norm(s):return re.sub(r"[^а-яa-z0-9]+"," ",str(s).lower().replace("ё","е")).strip()
def label(t):return norm(" ".join(str(t.get(k,"")) for k in ("name","official_name","short_name","brand","operator")))
buildings=[];roads=[];trees=[];anchors=[];blockers=[]
for e in elements:
    t=e.get("tags",{});c=points(e);g=None
    if len(c)>=4 and c[0]==c[-1]:
        g=Polygon(c)
        if not g.is_valid or g.is_empty:g=None
    elif len(c)==1:g=Point(c[0])
    elif len(c)>=2:g=LineString(c)
    if g is None:continue
    if t.get("building") not in (None,"no") and g.geom_type=="Polygon":
        buildings.append((e,g));blockers.append(g.buffer(4))
    if t.get("highway") and len(c)>=2:
        line=LineString(c)
        highway=t["highway"]
        # Exclude pavement and road corridors; width deliberately conservative.
        width=2 if highway in ("footway","path","steps","cycleway","pedestrian") else (4 if highway in ("service","living_street","track") else 8)
        try:width=max(width,float(t.get("width",0))/2+2)
        except (ValueError,TypeError):pass
        blockers.append(line.buffer(width));roads.append((e,line,width))
    if t.get("natural")=="tree" and g.geom_type=="Point":trees.append(g)
    if g.geom_type=="Polygon" and (t.get("natural")=="water" or t.get("leisure") in ("pitch","playground","sports_centre") or t.get("amenity")=="parking" or t.get("landuse") in ("construction","industrial")):blockers.append(g.buffer(2))
    if label(t):anchors.append((e,g,label(t)))
bindex=STRtree([g for e,g in buildings]);blocked=STRtree(blockers);existing_tree_index=STRtree(trees)
def named(test):
    return [(e,g) for e,g,l in anchors if test(l,e.get("tags",{}))]
def locate(candidates):
    ids=set()
    for e,g in candidates:
        if e.get("tags",{}).get("building") not in (None,"no") and g.geom_type=="Polygon":
            ids.add(e["id"]);continue
        point=g if g.geom_type=="Point" else g.representative_point()
        for idx in bindex.query(point,predicate="intersects"):ids.add(buildings[int(idx)][0]["id"])
    return [(e,g) for e,g in buildings if e["id"] in ids]
rodina=named(lambda l,t:"родина" in l.split() and (t.get("amenity")=="cinema" or t.get("building") in ("cinema","yes","commercial","public")))
school=named(lambda l,t:(t.get("amenity")=="school" or t.get("building")=="school") and "27" in l.split())
mall=named(lambda l,t:"небо" in l.split() and (t.get("shop")=="mall" or t.get("building") in ("retail","commercial","yes")))
museum=named(lambda l,t:"музей" in l.split() and ("серовский" in l.split() or t.get("tourism")=="museum"))
report={"source":"Nine user-supplied satellite screenshots, visual appearance only; coordinate geometry from offline OSM","changes":[],"landmarks":[],"tree_count":0,"notes":["No screenshot imagery copied. No building outlines, road geometry or surveyed heights changed.","Estimated tree spacing is not an exact inventory."]}
for name,candidates,color in [("Родина",rodina,"#ad563a"),("ТЦ Небо",mall,"#737476"),("Школа №27",school,None),("Исторический музей",museum,None)]:
    matched=locate(candidates)
    entry={"name":name,"osm_candidates":[e["id"] for e,g in candidates],"building_matches":[e["id"] for e,g in matched]}
    if color and len(matched)==1:
        e,g=matched[0];t=e["tags"]
        if not (t.get("roof:colour") or t.get("roof:color")):
            t["roof:colour"]=color;t["serov:roof_source"]="user visual reference; approximate color"
            report["changes"].append({"osm_id":e["id"],"name":name,"roof_color":color})
            entry["status"]="approximate color applied"
        else:entry["status"]="existing roof color retained"
    elif color:entry["status"]="ambiguous or missing; no edit"
    report["landmarks"].append(entry)
# Tree avenue visible near school #27; only synthesize if independent school anchor is unambiguous.
school_points=locate(school)
new=[]
if len(school_points)==1:
    sg=school_points[0][1]
    lenina=[(e,g,w) for e,g,w in roads if norm(e.get("tags",{}).get("name","")) in ("улица ленина","ленина","ул ленина") and g.distance(sg)<65]
    # Generate only on the school side of the street, near its footprint.
    for e,line,w in lenina:
        for i in range(1,int(line.length/10)):
            d=i*10.0
            center=line.interpolate(d);a=line.interpolate(max(0,d-1));b=line.interpolate(min(line.length,d+1))
            dx,dy=b.x-a.x,b.y-a.y;n=math.hypot(dx,dy)
            if n<.01:continue
            for sign in (-1,1):
                q=Point(center.x-sign*dy/n*(w+3.5),center.y+sign*dx/n*(w+3.5))
                if q.distance(sg)>=center.distance(sg) or q.distance(sg)>45:continue
                if len(blocked.query(q,predicate="intersects")) or len(existing_tree_index.query(q.buffer(6),predicate="intersects")) or any(q.distance(k)<8 for k in new):continue
                new.append(q)
                break
        if len(new)>=30:break
ids={e.get("id") for e in elements};next_id=-2200000
for q in new[:30]:
    while next_id in ids:next_id-=1
    elements.append({"type":"node","id":next_id,"lat":LAT-q.y/111420,"lon":LON+q.x/56463,"tags":{"natural":"tree","leaf_type":"broadleaved","height":"9","serov:source":"estimated avenue planting from user visual reference"}});next_id-=1
report["tree_count"]=min(len(new),30)
report["detail_queue"]=["Museum quarter: courtyard paths and pale roofs","Karl Marx intersection: access roads and green strips","Rodina: forecourt and red-orange roof","School 27: sports yard and tree rows","Krasnoarmeyskaya: landscaped paths","Malysheva: wooded private plots","Kindergarten 19: yard and parking","Nebo: parking and commercial roofs","Przhevalskogo: roundabout and grass island"]
f.write_text(json.dumps(raw,ensure_ascii=False,separators=(",",":")))
for d in (out,p/"data"):
    (d/"visual-reference-022.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print("VISUAL_REFERENCE_022",json.dumps(report,ensure_ascii=False),flush=True)
