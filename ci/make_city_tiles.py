"""Partition verified OSM coordinates for Godot; building footprints remain intact."""
import collections,json,math,sys
from pathlib import Path
from shapely.geometry import LineString,Polygon,box
from shapely.errors import GEOSException
from shapely.ops import triangulate
src,dst=map(Path,sys.argv[1:3])
curated={}
if len(sys.argv)>3:
    legacy=json.loads(Path(sys.argv[3]).read_text())
    for item in legacy['elements']:
        tag=item.get('tags',{})
        chosen={k:v for k,v in tag.items() if k.startswith('serov:') and k.split(':')[1] in ('height_source','facade_style','roof_source')}
        if chosen:
            for k in ('roof:colour','building:levels','building:colour'):
                if k in tag:chosen[k]=tag[k]
            curated[item['id']]=chosen
dst.mkdir(parents=True,exist_ok=True)
s=480; lat,lon=59.60554,60.57373
xscale,zscale=56463,111420
cells=collections.defaultdict(list);counts=collections.Counter()
min_tile=(-18,-15);max_tile=(18,10)
def xy(c):return ((c['lon']-lon)*xscale,(lat-c['lat'])*zscale)
def geo(g):return [{'lon':round(lon+x/xscale,9),'lat':round(lat-z/zscale,9)} for x,z in g]
def tile(x,z):return (math.floor(x/s),math.floor(z/s))
def add(k,e):
    if all(min_tile[i]<=k[i]<=max_tile[i] for i in range(2)):cells[k].append(e)
def parts(g,kind):
    if g.is_empty:return
    if g.geom_type==kind: yield g
    elif hasattr(g,'geoms'):
        for sub in g.geoms:yield from parts(sub,kind)
for e in json.loads(src.read_text())['elements']:
    t=e.get('tags',{});layer=t.get('serov:layer','')
    if layer=='building' and e['id'] in curated:
        for k,v in curated[e['id']].items():
            if k.startswith('serov:') or k not in t:t[k]=v
    if e['type']=='node':
        if t.get('natural')=='tree' or t.get('highway')=='street_lamp' or t.get('amenity') in ('bench','waste_basket'):
            add(tile(*xy(e)),e);counts['point']+=1
        continue
    pts=[xy(v) for v in e['geometry']]
    if layer in ('building','barrier') or t.get('bridge','no')!='no' or t.get('tunnel','no')!='no':
        add(tile(sum(p[0] for p in pts)/len(pts),sum(p[1] for p in pts)/len(pts)),e)
        counts[layer]+=1;continue
    if layer not in ('water','land','park','road','footway','parking','pavement','sport','rail'):continue
    area=layer in ('water','land','park','parking','pavement','sport')
    try:
        g=Polygon(pts) if area else LineString(pts)
        if not g.is_valid: g=g.buffer(0) if area else g
        if g.is_empty:continue
        xa,za,xb,zb=g.bounds
        for i in range(max(min_tile[0],math.floor(xa/s)),min(max_tile[0],math.floor(xb/s))+1):
            for j in range(max(min_tile[1],math.floor(za/s)),min(max_tile[1],math.floor(zb/s))+1):
                k=(i,j)
                clipped=g.intersection(box(i*s,j*s,(i+1)*s,(j+1)*s))
                for piece in parts(clipped,'Polygon' if area else 'LineString'):
                    variants=[piece] if not area or not piece.interiors else [p for p in triangulate(piece) if piece.covers(p)]
                    for v in variants:
                        if area and v.area<.4 or not area and v.length<.05:continue
                        if area:
                            tags=dict(t);tags['area']='yes'
                        else:tags=t
                        add(k,{'id':e['id'],'type':'way','geometry':geo(v.exterior.coords if area else v.coords),'tags':tags})
                        counts[layer]+=1
    except (ValueError,GEOSException):
        counts['invalid_skipped']+=1
for (x,z),records in sorted(cells.items()):
    (dst/f'{x}_{z}.json').write_text(json.dumps({'elements':records},ensure_ascii=False,separators=(',',':'))+'\n')
(dst/'manifest.json').write_text(json.dumps({'tile_m':s,'tiles':len(cells),'min_tile':min_tile,'max_tile':max_tile,'parts_by_layer':counts},ensure_ascii=False,indent=2)+'\n')
print(f'SEROV_TILES_OK {len(cells)} sectors {dict(counts)}')
