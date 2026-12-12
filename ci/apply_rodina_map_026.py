"""Apply the frozen Rodina OSM pilot after v0.25 map upgrades. Offline, stdlib-only."""
import argparse
import json
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--data", type=Path, default=Path(__file__).with_name("rodina_map_026.json"))
    args = parser.parse_args()
    base = args.project / "data"
    map_file = base / "serov_center_osm.json"
    data = json.loads(map_file.read_text())
    update = json.loads(args.data.read_text())
    known = {(e["type"], e["id"]): e for e in data["elements"]}
    assert ("way", 92833049) in known
    for new in update["ways"]:
        identity = (new["type"], new["id"])
        if identity in known:
            previous = known[identity]
            if new["geometry"] != previous["geometry"]:
                raise ValueError(f"Geometry conflict for {identity}; revalidate the pilot against this project version")
        else:
            data["elements"].append(new)
    map_file.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"))+"\n")
    attribution = base / "ATTRIBUTION.txt"
    entry = (
        "\nRodina pilot: streets, buildings, parking, footways, fence and cinema forecourt "
        "from OpenStreetMap (including relation 7519950), fixed local extract: "
        + update["source_url"]
        + "\n"
        + update["license"]
        + "\nRoad widths and terrain are not surveys; the mapped pedestrian forecourt excludes the cinema footprint.\n"
    )
    if entry.strip() not in attribution.read_text():
        with attribution.open("a") as out:
            out.write(entry)
    # A mapped pedestrian crossing is at street grade, not a raised sidewalk
    # edge running across lanes. Keep the underlying asphalt and footway data.
    loader = args.project / "scripts" / "geo_data_loader.gd"
    src = loader.read_text()
    old = '"width_source": width_source, "kind": road_kind,'
    repl = old + ' "crossing_way": tags.get("footway", "") == "crossing",'
    if repl not in src:
        if src.count(old) != 1:
            raise ValueError("Unrecognized GDScript road import")
        loader.write_text(src.replace(old, repl))
    builder = args.project / "scripts" / "world_builder.gd"
    src = builder.read_text()
    old = 'if quality>=1 and road.kind=="footway" and half>=0.65:'
    repl = 'if quality>=1 and road.kind=="footway" and half>=0.65 and not road.get("crossing_way",false):'
    if repl not in src:
        if src.count(old) != 1:
            raise ValueError("Unrecognized GDScript road edging")
        builder.write_text(src.replace(old, repl))
    print("Rodina pilot:", {tag: len(ids) for tag, ids in update["added_osm_ids"].items()}, update["rodina_plaza"])

if __name__ == "__main__":
    main()
