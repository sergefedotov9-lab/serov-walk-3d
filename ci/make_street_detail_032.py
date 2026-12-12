"""Generate reproducible street furniture from Serov's frozen official OSM extracts.
Point and line IDs are retained for mapped objects. Pole offsets and inferred lamps are separately labelled.
"""
import json,math,sys
from collections import defaultdict,Counter
from pathlib import Path
from shapely.geometry import LineString,Polygon,Point
from shapely.strtree import STRtree

cache,typed,out=map(Path,sys.argv[1:4])
raw={}
for f in sorted(cache.glob('osm-*.json')):
    for e in json.loads(f.read_text())['elements']:
        key=e['type'],e['id']
        if key not in raw or e.get('version',0)>raw[key].get('version',0):raw[key]=e
W=[e for (kind,_),e in sorted(raw.items()) if kind=='way']
N=[e for (kind,_),e in sorted(raw.items()) if kind=='node']
def xy(c):return ((c['lon']-60.57373)*56463,(59.60554-c['lat'])*111420)
verts={e['id']:xy(e) for e in N}
def waypoints(e):return [verts[i] for i in e['nodes'] if i in verts]
def line(e):
    p=waypoints(e)
    return LineString(p) if len(p)>=2 else None
def units(v):
    d=math.hypot(*v)
    return (v[0]/d,v[1]/d) if d>1e-8 else (1,0)
def off(p,v,k):return(p[0]+v[0]*k,p[1]+v[1]*k)
def pair(p):return (p.x,p.y)

major={'trunk','primary','secondary','tertiary'}
motor=major|{'trunk_link','primary_link','secondary_link','tertiary_link','residential','service','unclassified','living_street'}
road=[];roads_node=defaultdict(list);foot=[]
for e in W:
    t=e.get('tags',{});h=t.get('highway','')
    if h not in motor|{'footway','pedestrian','path'} or t.get('area','no')=='yes':continue
    if t.get('bridge','no')!='no' or t.get('tunnel','no')!='no' or t.get('access')=='no':continue
    g=line(e)
    if g is None or g.length<.6:continue
    if h not in motor:
        if h in ('path','footway'):foot.append((g,e))
        continue
    try:lanes=int(t.get('lanes',0))
    except ValueError:lanes=0
    try:width=float(str(t.get('width','0')).rstrip(' m').replace(',','.'))
    except ValueError:width=0
    width=width if 2<=width<=40 else lanes*3.25 if 1<=lanes<=8 else (7 if h in major else 5)
    i=len(road)
    road.append((g,t,width,e['id']))
    for nid in e['nodes']:roads_node[nid].append(i)
rt=STRtree([r[0] for r in road]); polygons=[]; occupied=[]; parks=[]; parking=[]
for e in json.loads(typed.read_text())['elements']:
    t=e.get('tags',{});layer=t.get('serov:layer','')
    if layer not in ('building','water','park','parking','sport'):continue
    p=list(map(xy,e.get('geometry',[])))
    if len(p)<4 or p[0]!=p[-1]:continue
    g=Polygon(p)
    if not g.is_valid:g=g.buffer(0)
    if g.is_empty:continue
    if layer in ('building','water','sport'):polygons.append(g.buffer(.48))
    if layer=='building':occupied.append(g)
    if layer=='park' and g.area>380:parks.append(g)
    if layer=='parking' and g.area>240 and t.get('parking','surface') in ('surface','street_side') and not t.get('access')=='private':parking.append((g,e['id']))
ob=STRtree(polygons); buildings_near=STRtree(occupied)
motor_buffer=STRtree([r[0].buffer(r[2]*.5-.14) for r in road])
def blocked(p):return bool(len(ob.query(Point(p),predicate='intersects')))
def within_road(p):return bool(len(motor_buffer.query(Point(p),predicate='intersects')))
def at_road(p,nid=None,maxd=13):
    q=Point(p)
    choices=roads_node.get(nid,[]) if nid else []
    if not choices:
        ii=rt.query_nearest(q,max_distance=maxd)
        choices=ii.tolist()
    if not choices:return
    i=min(choices,key=lambda a:(road[a][0].distance(q),0 if road[a][1]['highway'] in major else 1))
    g,t,width,_=road[i]
    offset=g.project(q);spot=pair(g.interpolate(offset))
    u=pair(g.interpolate(max(0,offset-2.2)));v=pair(g.interpolate(min(g.length,offset+2.2)))
    angle=units((v[0]-u[0],v[1]-u[1]))
    return spot,angle,width,i
def roadside(p,d,w,prefer=None):
    side=(-d[1],d[0])
    order=(1,-1) if prefer is None or (prefer[0]-p[0])*side[0]+(prefer[1]-p[1])*side[1]>=0 else (-1,1)
    for k in order:
        for ext in (1.0,1.9,2.85):
            q=off(p,side,k*(w*.5+ext))
            if not blocked(q) and not within_road(q):return q
    return None

cells=defaultdict(list);counts=Counter();all_rows=defaultdict(list)
def add(kind,p,d=(1,0),v=0,id=0,provenance='mapped'):
    x,z=p
    if not(-8100<x<8400 and -6420<z<4630):return False
    if math.hypot(x-2636.74,z+260.0)<89 and kind in ('lamp','park_bench','park_bin'):return False
    key=f'{math.floor(x/480)}_{math.floor(z/480)}'
    row=[kind,round(x,2),round(z,2),round(math.atan2(d[1],d[0]),5),v,id]
    cells[key].append(row);all_rows[kind].append(row);counts[kind+'_'+provenance]+=1
    return True
def close(kind,p,distance):
    return any(math.dist(p,(r[1],r[2]))<distance for r in all_rows[kind])

# Bus-stop marker uses mapped platform locations. No invented shelter at unknown stops.
for e in sorted(N,key=lambda e:(0 if e.get('tags',{}).get('highway')=='bus_stop' else 1,e['id'])):
    t=e.get('tags',{})
    if t.get('highway')!='bus_stop':continue
    p=xy(e)
    context=at_road(p,maxd=20)
    if not context:continue
    road_p,d,width,_=context
    q=roadside(road_p,d,width,p) if within_road(p) or blocked(p) or math.dist(p,road_p)<width*.5+.92 else p
    if q is None or close('stop',q,4.7):continue
    v=(1 if t.get('shelter')=='yes' else 0)|(2 if t.get('bench')=='yes' else 0)|(4 if t.get('bin')=='yes' else 0)
    add('stop',q,d,v,e['id'])

# Draw zebras only where marked is encoded. Unmarked crossings are not turned into paint.
for e in W+N:
    t=e.get('tags',{})
    node=e['type']=='node'
    if not (node and t.get('highway')=='crossing' or not node and t.get('footway')=='crossing'):continue
    mark=t.get('crossing:markings')
    if mark=='no' or t.get('crossing')=='unmarked':continue
    if not(mark in ('yes','zebra','ladder','ladder:skewed','zebra:double') or t.get('crossing')=='marked'):continue
    if not node and len(waypoints(e))<2:continue
    if node:p=xy(e)
    else:
        g=line(e);p=pair(g.interpolate(g.length*.5))
    val=at_road(p,e['id'] if node else None,maxd=7.5)
    if not val:continue
    center,d,width,_=val
    if not close('zebra',center,3.8):
        add('zebra',center,d,round(min(width,16),2),e['id'])

for e in N:
    t=e.get('tags',{})
    sig=t.get('highway')=='traffic_signals' or t.get('highway')=='crossing' and t.get('crossing')=='traffic_signals'
    if sig:
        p=xy(e)
        val=at_road(p,e['id'],maxd=8)
        if val:
            center,d,width,_=val
            q=roadside(center,d,width)
            if q is not None and not close('signal',q,7.0):
                add('signal',q,d,1 if t.get('highway')=='crossing' else 0,e['id'])
    if t.get('barrier') in ('gate','lift_gate') and t.get('access') not in ('private','no'):
        source=xy(e)
        val=at_road(source,e['id'],maxd=6)
        if val:
            pos,d,width,_=val
            if math.dist(pos,source)<2.0 and not blocked(source) and not close('gate',source,4.0):
                add('gate',source,d,1 if t.get('barrier')=='lift_gate' else 0,e['id'])
    if t.get('amenity') in ('bench','waste_disposal','waste_basket') or t.get('highway')=='street_lamp':
        p=xy(e)
        if blocked(p) or within_road(p):continue
        mapping={'bench':'bench','waste_basket':'bin','waste_disposal':'bin'}
        kind=mapping.get(t.get('amenity'),'real_lamp')
        if not close(kind,p,2.3):add(kind,p,(1,0),0,e['id'])

# Estimated lamps only along named main streets; avoid reconstructed scene and mapped obstacles.
for g,t,width,rid in road:
    if t['highway'] not in major|{'residential'} or not t.get('name') or g.length<49:continue
    for meter in range(23,int(g.length)-8,56 if t['highway'] in major else 95):
        center=pair(g.interpolate(meter))
        start=pair(g.interpolate(meter-1.6));end=pair(g.interpolate(meter+1.6))
        d=units((end[0]-start[0],end[1]-start[1]))
        side=(-d[1],d[0])
        if not len(buildings_near.query_nearest(Point(center),max_distance=40)):continue
        q=roadside(center,d,width,off(center,side,9 if rid%2 else -9))
        if q is not None and not close('lamp',q,38) and not close('real_lamp',q,22):
            if (q[0]-center[0])*side[0]+(q[1]-center[1])*side[1]<0:
                d=(-d[0],-d[1])
            add('lamp',q,d,0,rid,'estimated')

# A restrained furniture pass for mapped parks and paths. These are scenic estimates.
if parks:
    pt=STRtree(parks)
    for g,e in foot:
        if g.length<38:continue
        for meter in range(24,int(g.length)-12,56):
            p=pair(g.interpolate(meter))
            if not len(pt.query(Point(p),predicate='intersects')):continue
            u=pair(g.interpolate(meter-1));v=pair(g.interpolate(meter+1))
            d=units((v[0]-u[0],v[1]-u[1]));side=(-d[1],d[0])
            q=off(p,side,1.8)
            if blocked(q) or within_road(q) or close('park_bench',q,36) or close('bench',q,20):continue
            if add('park_bench',q,d,0,e['id'],'estimated') and len(all_rows['park_bench'])%2==0:
                q=off(q,d,2)
                if not blocked(q) and not within_road(q):add('park_bin',q,d,0,e['id'],'estimated')

# Mark optional bays only along suitable straight edges of large mapped parking areas.
for park,pid in parking:
    if park.geom_type!='Polygon':continue
    edges=list(park.exterior.coords)
    candidates=sorted(zip(edges,edges[1:]),key=lambda v:-math.dist(*v))
    for a,z in candidates[:3]:
        length=math.dist(a,z)
        if length<16:continue
        d=units((z[0]-a[0],z[1]-a[1]));left=(-d[1],d[0])
        mid=off(a,d,length*.5)
        if not park.covers(Point(off(mid,left,2.3))):left=(-left[0],-left[1])
        chosen=[]
        for i in range(1,min(11,int((length-8)/2.6))):
            start=off(off(a,d,3.5+i*2.6),left,.75)
            end=off(start,left,4.3)
            test=LineString([start,end])
            if not park.covers(test.buffer(.34)) or len(motor_buffer.query(test,predicate='intersects')) or len(ob.query(test,predicate='intersects')):continue
            chosen.append((start,end))
        if len(chosen)<4:continue
        for start,end in chosen:
            q=((start[0]+end[0])/2,(start[1]+end[1])/2)
            add('bay',q,left,4.3,pid,'estimated')
        break

out.mkdir(parents=True,exist_ok=True)
data={'source':'Frozen OpenStreetMap (ODbL), supplemented by explicitly estimated furniture. Marker and bay IDs are provenance, not application telemetry.',
      'counts':dict(sorted(counts.items())),'sectors':dict(sorted(cells.items()))}
(out/'street_details_032.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
targets=[(0,0),(792,-24),(2636,-250)]
for r in all_rows['stop']:
 p=(r[1],r[2])
 results=[(k,sorted((math.dist(p,(r[1],r[2])),r) for r in all_rows[k])[:1]) for k in ('zebra','signal','lamp','park_bench')]
 if not results[0][1] or results[0][1][0][0]>33:continue
 if math.dist(p,targets[2])<180:continue
 score=sum(min(250,v[0][0]) for _,v in results if v)
 print('QA',round(score),p,r[-1],r[4],[(k,round(v[0][0]),v[0][1][-1]) for k,v in results if v])
print('STREET32_OK',dict(sorted(counts.items())),len(cells),'sectors')
