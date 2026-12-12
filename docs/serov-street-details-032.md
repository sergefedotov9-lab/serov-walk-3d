# Serov 0.32: small objects across the city

The supplement streams with the existing 480 m city sectors. Keep the 0.31 courtyard geometry, OSM city roads and footprints, elevation grid, grade and player tuning untouched. The layer covers 200 sectors that contain selected street or park features; this does not mean every one of the 803 mapped sectors contains improved objects.

OSM-backed footprint and feature set: 112 bus-stop markers (58 with tagged shelters; benches and bins at a stop are included only where tagged), 60 explicitly marked crossings, 39 approximate light installations based on mapped signals and signal-controlled crossings, 29 gates, four bench points and five waste points. Source IDs remain in the index. Visual models and roadside offsets are not a survey; unmarked crossings are not turned into painted zebras.

The additional 2,687 lamp positions, 48 park benches, 24 park bins and 397 parking separator marks are designed estimates. Lamps are restricted to mapped named streets near buildings. Parking paint is kept inside actual parking polygons and away from mapped traffic lanes. Benches and bins are offset beside mapped park paths. Open/lift gate pose is scenic; signals do not implement traffic control. All street props and road paint are batched by sector, with no simulation or collision introduced by this layer.

Two menu teleports let players visit the mapped stops «Улица Кутузова» and «Автосервис». Automated screenshots use actual Godot at those stops and by a mapped signal. Android phone FPS and installation are not claimed. Source map data © OpenStreetMap contributors (ODbL): https://www.openstreetmap.org/copyright .
