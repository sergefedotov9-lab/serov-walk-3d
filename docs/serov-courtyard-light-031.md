# Serov 0.31: evening courtyard atmosphere

The daytime walk near the pilot at Lenina 238А now uses a localized warm sun, natural photographic sky with clouds, mild fog and a foliage backdrop. Normal city sky and tone return upon leaving the pilot. Night time still uses the original night sky. No city map tile, building footprint, or terrain elevation was changed.

The sky is CC0 [Kloppenheim 06 (Pure Sky)](https://polyhaven.com/a/kloppenheim_06_puresky) by Greg Zaal and Jarod Guest, Poly Haven. It is art direction, not a photograph of the sky at that place.

Distant foliage cards are GPU batched, with shadow casting disabled. Positions are estimated from ESA WorldCover 2021 v200 tree-cover pixels, avoiding streets and buildings using the frozen OSM layer, and avoid the 89 m area of hand-placed courtyard scenery. Data lineage: ESA WorldCover consortium CC BY 4.0, https://esa-worldcover.org/en/data-access ; OpenStreetMap contributors ODbL. Not a survey of individual trees. Aerial coverage and cloud horizon are contextual detail, not new geographic claims.

The two in-game camera views repeat 0.30. CI checks the sky, foliage and atmosphere on entry, and checks restoration of the ordinary sky when teleporting back to the city center. Device FPS and installation require a real Android test.
