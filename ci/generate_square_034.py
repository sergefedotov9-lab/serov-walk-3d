"""Generate deterministic close-detail plants over mapped lawns, never vehicle/walkway geometry."""
import sys,json,random,math
from pathlib import Path
from shapely.geometry import LineString,Polygon,Point,box
from shapely.ops import unary_union
from shapely.prepared import prep

root=Path(sys.argv[1]);out=Path(sys.argv[2])
clip=box(-79,-85,123,80)
ways=list(json.loads((root/'data/serov_center_osm.json').read_text())['elements'])
def xy(p):return ((p['lon']-60.57373)*56463,(59.60554-p['lat'])*111420)
green=[];access=[];bldg=[]
for e in ways:
    t=e.get('tags',{});g=e.get('geometry',[])
    if len(g)<2:continue
    pts=[xy(p) for p in g]
    line=LineString(pts)
    if not line.envelope.intersects(clip.buffer(20)):continue
    if t.get('landuse')=='grass' and len(pts)>=4 and pts[0]==pts[-1]:
        green.append(Polygon(pts).buffer(0))
    if t.get('highway'):
        h=t['highway']
        width=1.19 if h in ('path','footway','steps','pedestrian') else (3.17 if h=='service' else 4.65 if h in ('residential','tertiary') else 7.30)
        access.append(line.buffer(width,quad_segs=3))
    if t.get('building') and len(pts)>=4 and pts[0]==pts[-1]:
        bldg.append(Polygon(pts).buffer(1.0))
focal=[(-35,34),(-25,29),(37,58),(14,-29),(-25,-40),(38,23),(66,65)]
no=[(-11.25,13.04,18.3),(34.85,-40.12,4.7),(-49,56.15,7.0),(-26.6,-10,2.4),(15.8,2.4,3.8),(26,24,5.0),(28.7,54.3,4.7)]
barred=unary_union(access+bldg+[Point(x,z).buffer(r) for x,z,r in no])
lawn=unary_union(green).intersection(clip).difference(barred)
assert lawn.area>2500 and lawn.is_valid
inside=prep(lawn)
rng=random.Random(344217)
buckets={};n=0
for it in range(120000):
    if n>=3830:break
    x=rng.uniform(-78,122);z=rng.uniform(-84,79)
    if not inside.contains(Point(x,z)):continue
    d=min(math.hypot(x-a,z-b) for a,b in focal)
    profile=(math.sin(x*.333+z*.271)+math.cos(x*.493-z*.304))*.18+.62
    accepted=max(.10, 1-d/61.0)*profile
    if rng.random()>=accepted:continue
    variant=rng.random()
    tall= rng.uniform(.72,1.30)*(1.12 if d<14 else .89)
    sector=f'{math.floor(x/480)}_{math.floor(z/480)}'
    cell=f'{math.floor(x/24)}_{math.floor(z/24)}'
    buckets.setdefault(sector,{}).setdefault(cell,[]).append([round(x,3),round(z,3),round(tall,3),round(variant,3),round(rng.random()*6.2832,3)])
    n+=1
# Revalidate the serialized points, not merely the unrounded candidates.
for groups in buckets.values():
    for points in groups.values():
        points[:]=[p for p in points if inside.contains(Point(*p[:2]))]
n=sum(len(pts) for g in buckets.values() for pts in g.values())
assert n>=3400
result={'terrain':'frozen 0.33','seed':344217,'mapped_source':'OpenStreetMap grass polygons and walk network','lawns':len(green),'accepted':n,'covered_m2':round(lawn.area,1),'sectors':buckets}
out.write_text(json.dumps(result,separators=(',',':'))+'\n')
print(f'SQUARE034_DRESSING_OK points={n} lawns={len(green)}')
