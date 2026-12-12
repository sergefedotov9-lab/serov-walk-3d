# Serov 0.30: inhabited courtyard pass

0.30 extends the 0.29 address-specific pilot around Lenina 238А. OSM place, road footprints, underlying terrain elevations, house geometry and city streaming remain unchanged. The paths, grounds and landscaping details are an artistic interpretation of the supplied quality reference, not a reconstruction from an address survey.

- Weathering follows windows, gutter downpipes and height: non-uniform runoff streaks, damp splash marks at the base, and less aged localized repairs. The shader uses the previously licensed ambientCG CC0 concrete/plaster images; no unlicensed panoramic pixels or reference-game assets were used.
- Ground-clipped paved spurs link stairs to the mapped driveway without covering it. The grass area gains trimmed beds, shrubs and seasonal dead leaves, plus two additional benches.
- Goals, net geometry and lawn detail are lightweight and batched. The hockey rink footprint does not change. Existing stepped entry collision, all landmark teleports, and light falloff outside the yard are preserved.

Android app ID is separate from preview029. Godot capture cameras reproduce the previous two comparison angles. Signed APK and rendering are CI verified before advertising a playable release. Device FPS and installation require a real Android test.
