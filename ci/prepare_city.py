"""Download an expanded open OSM map and prepare the Godot offline project."""
import argparse, json, math, shutil, time, urllib.parse, urllib.request, zipfile
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from shapely.prepared import prep

LAT, LON = 59.60554, 60.57373
MLAT, MLON = 111420., 56463.
BBOX = {"center": (59.598,60.558,59.613,60.589), "city": (59.570,60.500,59.640,60.646)}
SERVERS = ["https://maps.mail.ru/osm/tools/overpass/api/interpreter","https://overpass-api.de/api/interpreter","https://overpass.kumi.systems/api/interpreter"]
DEM_TILE = "Copernicus_DSM_COG_10_N59_00_E060_00_DEM"
DEM_URL = f"https://copernicus-dem-30m.s3.amazonaws.com/{DEM_TILE}/{DEM_TILE}.tif"
DEM_CREDIT = "Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved."
OSM_CREDIT = "© OpenStreetMap contributors, ODbL: https://www.openstreetmap.org/copyright"

def download_osm(bounds):
    bbox = ",".join(map(str,bounds))
    filters = ["way[building]","way[highway]","node[natural=tree]","way[natural=water]","node[highway=street_lamp]","node[amenity~\"^(bench|waste_basket)$\"]","way[leisure=park]","way[barrier~\"^(fence|wall|hedge)$\"]","way[landuse~\"^(forest|grass|meadow)$\"]","way[natural=wood]"]
    query = "[out:json][timeout:90];("+"".join(f"{f}({bbox});" for f in filters)+");out geom;"
    for url in SERVERS:
        try:
            req = urllib.request.Request(url,data=urllib.parse.urlencode({"data":query}).encode(),headers={"User-Agent":"SerovWalk3D map export","Content-Type":"application/x-www-form-urlencoded"})
            with urllib.request.urlopen(req,timeout=125) as response:
                raw=json.loads(response.read(80_000_001))
            elems=raw["elements"]
            if raw.get("remark") or not any(e.get("tags",{}).get("building") for e in elems) or not any(e.get("tags",{}).get("highway") for e in elems):
                raise ValueError("Incomplete OSM response")
            print("DOWNLOADED",len(elems),url,flush=True)
            return raw,url
        except Exception as e:
            print("Endpoint failed:",url,repr(e),flush=True)
            time.sleep(2)
    raise RuntimeError("All OSM endpoints failed; no replacement invented.")

def xy(p):
    return ((float(p["lon"])-LON)*MLON,(LAT-float(p["lat"]))*MLAT)

def ll(x,z):
    return LAT-z/MLAT, LON+x/MLON

def coords(e):
    if e.get("type")=="node" and "lat" in e and "lon" in e:
        return [xy(e)]
    return [xy(p) for p in e.get("geometry",[]) if isinstance(p,dict) and "lon" in p and "lat" in p]

def trim(raw,bounds):
    s,w,n,e=bounds
    xmin,zmin=xy({"lat":n,"lon":w})
    xmax,zmax=xy({"lat":s,"lon":e})
    kept=[]
    dropped=0
    for el in raw["elements"]:
        pts=coords(el)
        # Long ways can extend well outside the Overpass request. Keep complete geometry
        # only within a documented 1 km margin; do not silently truncate buildings.
        if not pts or any(not (xmin-1000<=x<=xmax+1000 and zmin-1000<=z<=zmax+1000) for x,z in pts):
            dropped+=1
            continue
        kept.append(el)
    return {**raw,"elements":kept},dropped

def add_estimated_trees(raw):
    """Populate only mapped wood/forest areas. These are NOT surveyed tree positions."""
    woods, obstacles, exact = [], [], []
    for el in raw["elements"]:
        t=el.get("tags",{}); p=coords(el)
        try:
            if t.get("natural")=="tree" and len(p)==1:
                exact.append(Point(p[0]).buffer(5))
            elif t.get("building") and len(p)>=4 and p[0]==p[-1]:
                poly=Polygon(p)
                if poly.is_valid: obstacles.append(poly.buffer(4))
            elif t.get("highway") and len(p)>=2:
                obstacles.append(LineString(p).buffer(8))
            elif (t.get("natural")=="wood" or t.get("landuse")=="forest") and len(p)>=4 and p[0]==p[-1]:
                poly=Polygon(p)
                if poly.is_valid and poly.area>100: woods.append(poly)
            elif (t.get("natural")=="water" or "water" in t) and len(p)>=4 and p[0]==p[-1]:
                poly=Polygon(p)
                if poly.is_valid: obstacles.append(poly.buffer(3))
        except (ValueError,TypeError):
            continue
    if not woods: return []
    forest=unary_union(woods)
    blocked=prep(unary_union(obstacles+exact))
    cover=prep(forest)
    rng=np.random.default_rng(59)
    x0,z0,x1,z1=forest.bounds
    result=[]
    spacing=14.0
    for z in np.arange(math.floor(z0/spacing)*spacing,z1,spacing):
        for x in np.arange(math.floor(x0/spacing)*spacing,x1,spacing):
            p=Point(x+float(rng.uniform(-4,4)),z+float(rng.uniform(-4,4)))
            if cover.contains(p) and not blocked.intersects(p):
                lat,lon=ll(p.x,p.y)
                result.append({"lat":lat,"lon":lon,"height":round(float(rng.uniform(8,15)),1),"leaf_type":"needleleaved" if rng.random()<0.45 else "broadleaved"})
                if len(result)>=9000: return result
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--region",choices=BBOX,required=True)
    parser.add_argument("--project",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--center-map",type=Path,required=True)
    a=parser.parse_args(); p=a.project; out=a.output
    out.mkdir(parents=True,exist_ok=True)
    if a.region=="center":
        raw=json.loads(a.center_map.read_text()); source="Previously verified central OSM artifact"
    else:
        raw,source=download_osm(BBOX[a.region])
    raw,dropped=trim(raw,BBOX[a.region])
    elems=raw["elements"]
    buildings=sum(e.get("tags",{}).get("building") not in (None,"no") for e in elems)
    roads=sum("highway" in e.get("tags",{}) and e["type"]=="way" for e in elems)
    assert buildings>=500 and roads>=100
    if a.region=="city": assert buildings>922 and roads>753, "Expanded map must exceed verified center"
    trees=add_estimated_trees(raw)
    (p/"data/serov_center_osm.json").write_text(json.dumps(raw,ensure_ascii=False,separators=(",",":")))
    (p/"data/estimated_forest_trees.json").write_text(json.dumps(trees,separators=(",",":")))
    # Elevation extent includes complete retained geometry and a 100 m margin.
    points=[pt for e in elems for pt in coords(e)]+[(0,0)]
    xs,zs=zip(*points)
    south,west=ll(min(xs)-100,max(zs)+100)
    north,east=ll(max(xs)+100,min(zs)-100)
    assert 59<south<north<60 and 60<west<east<61
    import sys
    sys.path.insert(0,str(p/"tools"))
    from convert_dem import convert
    dem_file=out/"dem.tif"
    req=urllib.request.Request(DEM_URL,headers={"User-Agent":"SerovWalk3D elevation export"})
    with urllib.request.urlopen(req,timeout=100) as response, dem_file.open("wb") as file:
        shutil.copyfileobj(response,file)
    dem=convert(dem_file,p/"data/serov_dem.json",(south,west,north,east),30,DEM_CREDIT)
    dem_file.unlink()
    report={"region":a.region,"requested_bbox":BBOX[a.region],"osm_source":source,"osm_elements":len(elems),"raw_building_ways":buildings,"raw_highway_ways":roads,"discarded_out_of_extent_or_invalid":dropped,"mapped_tree_nodes":sum(e.get("tags",{}).get("natural")=="tree" and e["type"]=="node" for e in elems),"estimated_forest_trees":len(trees),"dem_source":DEM_URL,"dem_grid":[dem["cols"],dem["rows"]],"dem_spacing_m":30,"dem_min_m":min(dem["elevations"]),"dem_max_m":max(dem["elevations"])}
    (out/"data-report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
    (p/"data/ATTRIBUTION.txt").write_text(OSM_CREDIT+"\n"+DEM_CREDIT+"\n"+DEM_URL+"\nForest tree positions are estimated, not surveyed.\n")
    print("DATA_READY",json.dumps(report,ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
