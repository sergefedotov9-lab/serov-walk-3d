from pathlib import Path
import sys
root=Path(sys.argv[1])
w=(root/'scripts/world_builder.gd');s=w.read_text()
a=s.index('    var bounds: Rect2 = data_bounds(data)')
b=s.index('    for area in data.get("areas", []):',a)
s=s[:b]+'''    build_features(root,data,true)
    return bounds

func build_city_sector(root: Node3D,data: Dictionary,bounds: Rect2) -> void:
    quality=2
    terrain_active=terrain.covers(bounds)
    facade_batches.clear(); detail_batches.clear(); tree_batches.clear(); chunk_origins.clear()
    ground(root,bounds)
    build_features(root,data,false)

func build_features(root: Node3D,data: Dictionary,legacy: bool) -> void:
'''+s[b:]
start=s.index('func build_features')
end=s.index('func elevation',start)
bs=s[start:end]
bs=bs.replace('''            if area.kind=="paved": paved_area(root,area.points)
            continue # Water requires separate surveyed shoreline/elevation.''','''            if area.kind=="paved":
                var mat_key: String = area.get("surface_key","asphalt")
                paved_area(root,area.points,mat_key)
            elif not legacy and area.kind=="water":
                paved_area(root,area.points,"water")
            elif not legacy and area.kind=="green":
                paved_area(root,area.points,"grass")
            continue''')
bs=bs.replace('if quality>=1 and terrain_active:', 'if legacy and quality>=1 and terrain_active:')
bs=bs.replace('    return bounds\n','')
bs=bs.replace('func paved_area(parent: Node3D,pts: Array) -> void:', 'func paved_area(parent: Node3D,pts: Array,key: String="asphalt") -> void:')
bs=bs.replace('        drape_triangle(st,a,b,c,0.025,4.0)\n    finish(parent,st,material("asphalt"))','''        drape_triangle(st,a,b,c,0.015 if key=="grass" else 0.026,4.0)
    if key=="water":
        finish(parent,st,flat_material("water_city",Color("3c626c"),0.35))
    else:
        finish(parent,st,material(key))''')
s=s[:start]+bs+s[end:]
old='''        for j0 in range(0,terrain.rows-1,32):
            for i0 in range(0,terrain.cols-1,32):'''
new='''        # City sectors share exact cell borders with neighbors; legacy builds retain full DEM.
        var i_start: int=0
        var j_start: int=0
        var i_end: int=terrain.cols-1
        var j_end: int=terrain.rows-1
        if terrain.cols>300:
            i_start=clampi(roundi((bounds.position.x-terrain.area.position.x)/terrain.step_x),0,i_end)
            j_start=clampi(roundi((bounds.position.y-terrain.area.position.y)/terrain.step_z),0,j_end)
            i_end=clampi(roundi((bounds.end.x-terrain.area.position.x)/terrain.step_x),i_start,i_end)
            j_end=clampi(roundi((bounds.end.y-terrain.area.position.y)/terrain.step_z),j_start,j_end)
        for j0 in range(j_start,j_end,32):
            for i0 in range(i_start,i_end,32):'''
assert old in s;s=s.replace(old,new).replace('mini(j0+32,terrain.rows-1)','mini(j0+32,j_end)').replace('mini(i0+32,terrain.cols-1)','mini(i0+32,i_end)')
s=s.replace('''    if materials.has("terrain_blend"):
        return materials["terrain_blend"]''','''    if materials.has("terrain_blend"):
        return materials["terrain_blend"]
    if terrain.cols>300:
        return material("grass")''')
w.write_text(s)
p=(root/'scripts/geo_data_loader.gd')
s=p.read_text()
s=s.replace('''        if tags.get("natural", "") == "water" or tags.has("water"):''','''        if tags.get("natural", "") == "water" or tags.has("water") or tags.get("serov:layer","")=="water":''')
s=s.replace('''        elif tags.get("landuse", "") in ["forest", "grass", "meadow"]''','''        elif tags.get("serov:layer","") in ["park","land"] or tags.get("landuse", "") in ["forest", "grass", "meadow"]''')
s=s.replace('''            data.areas.append({"points": clean_ring(points), "kind": area_kind})''','''            var pavement: bool = tags.get("surface","") in ["paving_stones","sett","paving_stones:30"] or str(tags.get("serov:source_id","")) == "relation/7519950"
            data.areas.append({"points": clean_ring(points), "kind": area_kind,"surface_key":"pavers" if pavement else ("concrete" if tags.get("surface","")=="concrete" else "asphalt")})''')
p.write_text(s)
p=(root/'scripts/main.gd');s=p.read_text()
idx=s.index('func _ready()')
s=s[:idx]+'''const CITY_STREAM=preload("res://scripts/city_stream.gd")
var stream_027: RefCounted
var stream_delay_027: float=0.0

func _process(delta: float) -> void:
    if stream_027==null: return
    stream_delay_027+=delta
    if stream_delay_027<0.24: return
    stream_delay_027=0.0
    stream_027.update(player.position)

func enter_city_027(fallback: Dictionary) -> bool:
    if not FileAccess.file_exists("res://data/city_tiles/manifest.json"):return false
    var grid:=TerrainGrid.new()
    if not grid.read(FileAccess.get_file_as_string("res://data/serov_city_dem.json")):return false
    data=fallback
    data_source="Серов · карта города (тест)"
    builder.terrain=grid
    builder.terrain_active=true
    stream_027=CITY_STREAM.new()
    stream_027.root=world
    stream_027.builder=builder
    var start:=Vector3.ZERO
    var nearby: Dictionary=stream_027.prime(start)
    var spawn: Vector3=builder.safe_spawn(nearby,start)
    stream_027.prime(spawn)
    player.begin_walk(spawn,grid.area.grow(-8.0))
    source_label.text=data_source
    status.text="Тестовая карта города: здания и улицы загружаются вокруг игрока."
    return true

'''+s[idx:]
s=s.replace('    apply_map(bundled,"Серов · Северный Урал")','    if not enter_city_027(bundled): apply_map(bundled,"Серов · Северный Урал")')
idx=s.index('func apply_map')
marker='    data = m\n'
i=s.index(marker,idx)
s=s[:i]+'''    if stream_027!=null:
        stream_027=null
        var central:=TerrainGrid.new()
        if central.read(FileAccess.get_file_as_string("res://data/serov_dem.json")):
            builder.terrain=central
            builder.materials.erase("terrain_blend")
'''+s[i:]
s=s.replace('    var spawn: Vector3 = builder.safe_spawn(data,point)','''    var nearby: Dictionary = stream_027.prime(point) if stream_027!=null else data
    var spawn: Vector3 = builder.safe_spawn(nearby,point)
    if stream_027!=null: stream_027.prime(spawn)''')
p.write_text(s)
