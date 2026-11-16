# Elden Ring mesh conventions

What the game's own models and normal maps do, measured on the vanilla files, so a mod can do the same. Each row
gives the convention, how widely it holds, and the CSV file with the result per file. How the checks were run, and
how to run them again, is in [`../REPRODUCE.md`](../REPRODUCE.md).

**Terms.** U and V are the stored UV coordinates: +U runs right across the texture, +V runs down it (row 0 is the
top). T is the stored tangent and W its fourth value (+1 or -1). N is the stored normal. An island is mirrored when its
texture appears flipped left to right on the model.

| Convention | Value | How widely it holds | Data |
| --- | --- | --- | --- |
| Normal-map layout | DirectX: red tilts toward +U, green toward +V (down the image) | 1,347 of 1,387 testable maps (1,437 maps, 50 untestable) | [`layout_maps.csv`](layout_maps.csv) |
| Tangent direction | T points along +V | 1,515 parts; per part the median cosine between T and +V is at least 0.92; length of T 0.986 to 1.014 | [`tangent_frames.csv`](tangent_frames.csv) |
| W | exactly +1 or -1 | every corner of the 1,515 parts | [`tangent_frames.csv`](tangent_frames.csv) |
| W rule | W = -1 on unmirrored islands, +1 on mirrored ones (W(N x T) points along +U) | meshes without "cloth" in the material name: 33,077,270 of 33,165,848 unmirrored corners, 16,017,259 of 16,072,972 mirrored corners | [`tangent_frames.csv`](tangent_frames.csv) |
| W on cloth meshes | W = -1 everywhere, mirrored or not | meshes with "cloth" in the material name: the W rule holds on only 9,123 of 656,676 mirrored corners | [`tangent_frames.csv`](tangent_frames.csv) |
| Handedness | not yet surveyed | | |
| Winding | not yet surveyed | | |
| Backface culling | not yet surveyed | | |
| Other vertex fields | not yet surveyed | | |

**Notes.**

- The tangent results count triangle corners of the most detailed level of detail (LOD0). Mirrored and unmirrored are
  told apart by the sign of the UV area together with the winding, assuming the winding measured on one vanilla model
  (front faces wound clockwise under right-handed maths); the winding row will check that across the game.
- The layout check compares how red changes along V with how green changes along U; a real height field makes them
  equal in the right layout. "Testable" means the map has enough detail for the comparison.
