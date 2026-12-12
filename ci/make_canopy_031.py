"""Static scenery positions estimated from ESA WorldCover tree-cover classes, not individual surveyed trees.
Inputs: georeferenced nearest-neighbor class PNG at the 0.27 city DEM bounds and the frozen typed OSM extract.
"""
import json,math,random,sys
from collections import defaultdict
from pathlib import Path
from PIL import Image
from shapely.geometry import LineString,Polygon,Point
from shapely.strtree import STRtree

cover_src,osm_src,out=map(Path,sys.argv[1:4])
cover=Image.open(cover_src)
px=cover.load()
lat,lon=59.60554,60.57373
site=(2636.74,-246.62)
bounds=(-8640,-7200,9120,5280)
def xy(c):return ((c['lon']-lon)*56463,(lat-c['lat'])*111420)
def klass(x,z):
    return px[int((x-bounds[0])/(bounds[2]-bounds[0])*cover.width),int((z-bounds[1])/(bounds[3]-bounds[1])*cover.height)]
blocks=[]
for f in json.loads(osm_src.read_text())['elements']:
    t=f.get('tags',{}); layer=t.get('serov:layer','')
    if layer not in ('building','barrier','road','footway','sport','water','parking','pavement','rail') or 'geometry' not in f:continue
    nodes=list(map(xy,f['geometry']))
    if any(max(abs(x-site[0]),abs(z-site[1]))>1500 for x,z in nodes) and not any(max(abs(x-site[0]),abs(z-site[1]))<1400 for x,z in nodes):continue
    if len(nodes)<2:continue
    if layer in ('building','sport','water','parking','pavement') and len(nodes)>3 and nodes[0]==nodes[-1]:
        feature=Polygon(nodes)
        if not feature.is_valid:feature=feature.buffer(0)
        if not feature.is_empty:blocks.append(feature.buffer(2.4))
    else:
        margin=5.8 if layer in ('road','rail') else 2.1
        blocks.append(LineString(nodes).buffer(margin))
index=STRtree(blocks)
cells=defaultdict(list)
rng=random.Random(310238)
for zx in range(-1300,1301,29):
    for xx in range(-1300,1301,29):
        x=site[0]+xx+rng.uniform(-7.5,7.5);z=site[1]+zx+rng.uniform(-7.5,7.5)
        dist=math.hypot(x-site[0],z-site[1])
        if not 89<dist<1240 or klass(x,z)!=10:continue
        if klass(x+8,z)!=10 and klass(x,z-8)!=10 and rng.random()<.54: continue
        if len(index.query(Point(x,z),predicate='intersects')):continue
        cell=f'{math.floor(x/480)}_{math.floor(z/480)}'
        cells[cell].append([round(x,2),round(z,2),round(rng.uniform(6.7,12.6),2),rng.randrange(3),round(rng.random()*math.tau,4)])
report={'source':'ESA WorldCover 2021 v200, CC BY 4.0; tree-cover class only. OSM ODbL masks avoid buildings, streets and sports grounds.',
        'source_url':'https://esa-worldcover.org/en/data-access','origin':'yard at Lenina 238A',
        'estimates_only':True,'excluded_inner_radius_m':89,'generated':sum(map(len,cells.values())),'sectors':dict(sorted(cells.items()))}
assert 100<report['generated']<3400,report['generated']
out.write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n')
print('YARD31_CANOPY_OK',report['generated'],len(cells))
