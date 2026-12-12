extends RefCounted

const LOADER=preload("res://scripts/geo_data_loader.gd")
const TILE=480.0
const MIN_TILE=Vector2i(-18,-15)
const MAX_TILE=Vector2i(18,10)
var root: Node3D
var builder: WorldBuilder
var loaded: Dictionary={}
var root_data: Dictionary={}
var focus=Vector2i(10000,10000)

func tile_at(p: Vector3)->Vector2i:
    return Vector2i(floori(p.x/TILE),floori(p.z/TILE))

func load_tile(tile: Vector2i)->void:
    if loaded.has(tile) or tile.x<MIN_TILE.x or tile.y<MIN_TILE.y or tile.x>MAX_TILE.x or tile.y>MAX_TILE.y: return
    var folder="res://data/city_tiles/%d_%d.json" % [tile.x,tile.y]
    var payload: Dictionary=LOADER.empty_data()
    if FileAccess.file_exists(folder):
        payload=LOADER.parse_overpass_json(FileAccess.get_file_as_string(folder))
    var region=Node3D.new()
    region.name="City_%d_%d" % [tile.x,tile.y]
    root.add_child(region)
    var bounds=Rect2(Vector2(tile)*TILE,Vector2.ONE*TILE)
    builder.build_city_sector(region,payload,bounds)
    loaded[tile]=region
    root_data[tile]=payload

func prime(point: Vector3)->Dictionary:
    var tile:=tile_at(point)
    load_tile(tile)
    return root_data.get(tile,LOADER.empty_data())

func update(point: Vector3)->void:
    var tile:=tile_at(point)
    if tile!=focus:
        focus=tile
        # Retain one extra ring when walking along sector boundaries.
        for saved in loaded.keys():
            if maxi(absi(saved.x-tile.x),absi(saved.y-tile.y))>2:
                var n: Node3D=loaded[saved]
                root.remove_child(n)
                n.queue_free()
                loaded.erase(saved)
                root_data.erase(saved)
    if not loaded.has(tile):
        load_tile(tile)
        return
    # Build at most one neighboring sector per interval.
    for off in [Vector2i(1,0),Vector2i(-1,0),Vector2i(0,1),Vector2i(0,-1),Vector2i(1,1),Vector2i(1,-1),Vector2i(-1,1),Vector2i(-1,-1)]:
        var k: Vector2i=tile+off
        if not loaded.has(k) and k.x>=MIN_TILE.x and k.y>=MIN_TILE.y and k.x<=MAX_TILE.x and k.y<=MAX_TILE.y:
            load_tile(k)
            return
