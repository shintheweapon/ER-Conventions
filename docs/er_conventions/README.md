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
| W rule | W = -1 on unmirrored islands, +1 on mirrored ones (W(N x T) points along +U) | meshes without "_cloth" in the material name: 33,086,368 of 33,174,962 unmirrored corners, 16,018,698 of 16,074,415 mirrored corners | [`tangent_frames.csv`](tangent_frames.csv) |
| W on _cloth meshes | W = -1 everywhere, mirrored or not | meshes with "_cloth" in the material name: the W rule holds on only 7,684 of 655,233 mirrored corners | [`tangent_frames.csv`](tangent_frames.csv) |
| Handedness | left-handed: up +Y, the character faces -Z, its left side is at +X | 16 of 16 testable models (files used: the face parts FC_* and c0000); every cue agrees: head above foot along +Y, toes toward -Z, 7 of 7 left bones at +X of their right partners; FC_M_0202 not testable (L_Foot and L_Toe0 switched off) | [`handedness.csv`](handedness.csv) |
| Front face (winding) | viewed with the triangle's stored normals pointing toward you, the corners run anticlockwise in the game's left-handed space; Blender's front faces also run anticlockwise, but in a right-handed space, so a mesh moved between the two needs one mirror (one axis flipped) | LOD0: 17,557,964 of 17,582,822 counted triangles in 1,515 parts; no LOD0 face set is wound mostly the other way. Every level of detail: 63,117,008 of 63,390,599 | [`winding.csv`](winding.csv) |
| Backface culling | on for some meshes and off for others (the CullBackfaces flag); meshes of both kinds use the corner order in the Front face (winding) row | culling on in 3,994 meshes (LOD0: 7,133,822 of 7,137,264 triangles wound against the normals), off in 5,659 meshes (10,424,142 of 10,445,558) | [`winding.csv`](winding.csv) |
| UseBoneWeights | on for skinned meshes | on in 8,923 of 9,653 meshes | [`winding.csv`](winding.csv) |
| NormalW (the normal's fourth value) | 0 when UseBoneWeights is on | 0 on every vertex of all 8,923 such meshes; of the 730 meshes without bone weights, 592 hold 0 and 138 hold other values | [`winding.csv`](winding.csv) |
| Bitangent field | most often (0, 0, 0, 0) | most common value per mesh: (0, 0, 0, 0) in 8,036 meshes, (-1, -1, -1, -1) in 1,386, (1, -1, -1, -1) in 231 | [`winding.csv`](winding.csv) |

**Notes.**

- **LOD0:** the most detailed level of detail, without the motion-blur copies. Triangles with a repeated corner, no
  area or cancelling normals are not counted.
- **Front face (winding):** measured with the usual cross product: (p1 - p0) x (p2 - p0) points against the stored
  normal. Viewed with the stored normals pointing toward you and read right-handed, as Blender reads coordinates, the
  corners then run clockwise; in the game's left-handed space they run anticlockwise.
- **Tangent results:** LOD0 corners; an island is mirrored or not by the sign of its UV area, read with the corner
  order in the Front face (winding) row.
- **Layout check:** how red changes along V is compared with how green changes along U, which are equal for a real
  height field in the right layout. A map is testable when it has enough detail for this.
