# Visual target — Serov Walk 3D

User references: realistic Russian residential streets, three-storey plaster houses with pitched corrugated roofs, brick and panel apartment blocks, varied glazed balconies, weathered materials, mature trees, street signs, fences, courtyards, summer daylight and winter night. These are style references, not verified locations in Serov.

## Implementation priorities
1. Preserve OSM footprints and known heights; verify individual facades against licensed street imagery or original photographs. Never invent surveyed accuracy.
2. Modular facade geometry: recessed windows, frames, sills, entrance canopies, balcony slabs and rails, roof drainage, chimneys. Use metre-scale dimensions and deterministic variation.
3. PBR materials: albedo, normal and roughness for brick, plaster, concrete, asphalt, roofing. Use licensed assets with attribution. Avoid uniform flat colors and exaggerated decay.
4. Roads and courtyards: curbs, sidewalks, markings, patched asphalt, fences, benches, lamps, mapped crossings. Distinguish mapped objects from procedural estimates.
5. Vegetation: species-appropriate meshes, alpha-cutout foliage, instancing, LOD and distance culling.
6. Lighting: physically plausible daylight, shadow cascades, sky and reflection probes, restrained fog; winter snow and warm night lighting as later variants.
7. Android: Godot Mobile Vulkan baseline, texture compression, chunk streaming, mesh batching, LOD, adjustable shadow distance. Desktop high-quality renderer optional; do not promise Unreal-quality mobile performance without device benchmarks.

## Acceptance
Render actual engine screenshots at pedestrian eye height, including facade close-up, street and courtyard. Compare geometry, materials and lighting against references. Report frame time and memory on real Android hardware before claiming performance. No generated concept art presented as engine output.
