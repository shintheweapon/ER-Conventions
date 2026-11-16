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
| Handedness | left-handed: up +Y, the character faces -Z, its left side is at +X | 16 of 16 testable models (files used: the face parts FC_* and c0000); every cue agrees: head above foot along +Y, toes toward -Z, 7 of 7 left bones at +X of their right partners; FC_M_0202 not testable (L_Foot and L_Toe0 switched off) | [`handedness.csv`](handedness.csv) |
| Winding | front faces wound so that (p1 - p0) x (p2 - p0), by the usual formula, points against the stored normal | LOD0: 17,557,964 of 17,582,822 counted triangles in 1,515 parts; no LOD0 face set is wound mostly the other way. Every level of detail: 63,117,008 of 63,390,599 | [`winding.csv`](winding.csv) |
| Backface culling | both are used; the winding is the same either way | culling on in 3,994 meshes (LOD0: 7,133,822 of 7,137,264 triangles wound against the normals), off in 5,659 meshes (10,424,142 of 10,445,558) | [`winding.csv`](winding.csv) |
| UseBoneWeights | on for skinned meshes | on in 8,923 of 9,653 meshes | [`winding.csv`](winding.csv) |
| NormalW (the normal's fourth value) | 0 when UseBoneWeights is on | 0 on every vertex of all 8,923 such meshes; of the 730 meshes without bone weights, 592 hold 0 and 138 hold other values | [`winding.csv`](winding.csv) |
| Bitangent field | most often (0, 0, 0, 0) | most common value per mesh: (0, 0, 0, 0) in 8,036 meshes, (-1, -1, -1, -1) in 1,386, (1, -1, -1, -1) in 231 | [`winding.csv`](winding.csv) |

**Notes.**

- "LOD0" is the most detailed level of detail, without the motion-blur copies. Triangles with a repeated corner, no
  area or cancelling normals are not counted.
- The winding means: in the game's left-handed space, the stored normal points to the side from which the triangle's
  corners run anticlockwise; under the usual right-handed formula the cross product comes out pointing the other way.
  Blender, and other right-handed tools, store the opposite relation, so a mesh brought from them needs one mirror (or
  a reversal of its winding) on the way in.
- The tangent results count triangle corners of LOD0. Mirrored and unmirrored are told apart by the sign of the UV area
  together with the winding in the row above.
- The layout check compares how red changes along V with how green changes along U; a real height field makes them
  equal in the right layout. "Testable" means the map has enough detail for the comparison.
