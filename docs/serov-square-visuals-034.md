# Serov 0.34 — Square visual refinement

A graphics-only pilot on the Preobrazhenskaya Square, on Godot 4.3 (Mobile renderer in the Android build). No migration to Unity and no change to the frozen city geometry, terrain, or coordinates.

* Metre-scaled, staggered paving with antialiased joints, material variation, wear and fine surface grain; matching surface on the walks and fountain forecourt.
* 3,830 wind-responsive grass clusters constrained to mapped lawn polygons, excluded from roads, walks, buildings and landscaped objects. Rendered with one shared mesh and culled in small terrain groups about 49 m from the camera. Individual plant locations are estimates.
* Mottling, wall weathering and extra facade features on selected surrounding buildings. Building outlines are from OpenStreetMap; appliances, balcony variants and surface colours are visual estimates, not a survey of each building.
* Granite coping and seams, animated subtle ripple and foam pattern in the basin and gentler jets. Adjusted sun direction so the western cathedral elevation reads from the pedestrian entrance.
* The 0.33 cathedral exterior, rotunda, square teleport and automatic spawn are retained. The rest of the city is not upgraded to this detail standard.

Verifies landmark placement and walking spawn, instanced grass bounds, facade material count, and captures pedestrian-height views. Software-renderer verification is not a real Android phone benchmark.
