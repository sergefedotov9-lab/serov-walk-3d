# Serov 0.28: PBR texture preview

Map geometry, height samples, city sector boundaries and model shapes are unchanged. Existing OSM tags take precedence for recognized brick, plaster and concrete. Untagged buildings use visual material estimates, not identification from site photos.

- Source-pinned ambientCG CC0 map sets: clean and weathered plaster, concrete panels, red brick, grass, ground and coated metal. Existing photo-based asphalt, pavers and cinema cladding are retained.
- Color, roughness and normal maps are separate; roof metal also has a metalness channel. Imported PBR textures use mipmaps and platform-specific VRAM compression. Close facade materials use metre-scale UVs and DKM/landmark overlays use triplanar projection without changing mesh positions.
- Grass and soil blend in world coordinates with two nonmatching texture repeats and broad color variations. WorldCover classes influence broad coverage; this is not copied satellite imagery, a reconstructed flowerbed, or exact land survey.
- DKM keeps the original modeling approximation; facade, plinth and roof have calibrated textured surfaces. Rodina's red panel, canopy and foundation use separate material properties. Detailed facade geometry and street widths are not part of this change.

Landcover: ESA WorldCover consortium, WorldCover 2021 v200, CC BY 4.0: https://esa-worldcover.org/en/data-access ; cropped, downsampled and reclassified. Asset sources listed in `textures-028.json`; source photo pixels from Yandex were not embedded.
