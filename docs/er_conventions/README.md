English | [简体中文](README.zh-CN.md)

# Elden Ring mesh conventions

What the game's own models and normal maps do, measured on the vanilla files, so a mod can do the same. Each row
gives the convention, an example deviation and how to fix it, how widely it holds, and the CSV file with the result
per file. How the checks were run, and how to run them again, is in [`../REPRODUCE.md`](../REPRODUCE.md).

**Terms.** U and V are the stored UV coordinates: +U runs right across the texture, +V runs down it (row 0 is the
top). T is the stored tangent, B is the bitangent and W is the bitangent sign (+1 or −1). N is the stored normal.
Values are measured, on the vanilla files or, for Blender, in Blender, unless marked (inferred).

| Convention | Value | Example deviation and how to fix | How widely it holds | Data |
| --- | --- | --- | --- | --- |
| Normal-map layout | DirectX: red tilts toward +U, green toward +V (down the image) | **Deviation:** OpenGL layout (green toward −V, up the image). **In game:** raised detail reads as dents along V. **Fix:** invert the green channel. | 1,347 of 1,387 testable maps (1,437 maps, 50 untestable) | [`layout_maps.csv`](layout_maps.csv) |
| Tangent direction | T points along +V | **Deviation:** T along +U, the common convention (MikkTSpace, used by Blender; the FBX SDK). **In game:** the normal map is read rotated by 90° or reflected about U = V, so bumps likely catch the light from the side or read as dents. **Fix:** rebuild T along +V, with W from the W rule. | 1,515 parts; per part the median cosine between T and +V is at least 0.92; length of T 0.986 to 1.014 | [`tangent_frames.csv`](tangent_frames.csv) |
| Bitangent | B = W(N × T) (inferred from the stored N, T and W and from in-game tests, not from decompiled shaders) | N/A: B is not stored; it follows from N, T and W. | the FLVER Bitangent field, which does not hold B (inferred: its common values are not unit vectors); most common value per mesh: (0, 0, 0, 0) in 8,036 meshes, (−1, −1, −1, −1) in 1,386, (1, −1, −1, −1) in 231 | [`winding.csv`](winding.csv) |
| W (the bitangent sign) | exactly +1 or −1 | N/A: W is written as a sign, so it is +1 or −1. | every corner of the 1,515 parts | [`tangent_frames.csv`](tangent_frames.csv) |
| W rule | W = −1 on unmirrored islands, +1 on mirrored ones (W(N × T) points along +U) | **Deviation:** W = +1 on unmirrored islands. **In game:** detail across U likely looks inverted, because the game reads red along W(N × T). **Fix:** negate W, or rebuild it from the W rule. | meshes without "_cloth" in the material file name: 33,087,418 of 33,175,817 unmirrored corners, 16,019,361 of 16,061,647 mirrored corners | [`tangent_frames.csv`](tangent_frames.csv) |
| W on _cloth meshes | W = −1 everywhere, mirrored or not | **Deviation:** W from the W rule (+1 on mirrored islands). **In game:** may not matter as Havok re-computes at real time. **Fix:** W = −1 on every corner, as on vanilla _cloth meshes. | meshes with "_cloth" in the material file name: the W rule holds on only 6,629 of 667,035 mirrored corners | [`tangent_frames.csv`](tangent_frames.csv) |
| Handedness | left-handed: up +Y, the character faces −Z, its left side is at +X | **Deviation:** positions, normals and tangents from a right-handed space (as Blender stores them) written into the FLVER file unchanged. **In game:** the model is a mirror image, with left and right swapped. With humanoid character models, limbs could look strangely bent even when walking. **Fix:** for models with +Y up and facing +Z, mirror Z (negate Z) on every position, normal and tangent, and keep the existing winding order (front face): the mirror alone makes it anticlockwise in the game's space. | 16 of 16 testable models (files used: the face parts FC_* and c0000); every cue agrees: head above foot along +Y, toes toward −Z, 7 of 7 left bones at +X of their right partners; FC_M_0202 not testable (L_Foot and L_Toe0 switched off) | [`handedness.csv`](handedness.csv) |
| Winding order (front face) | viewed with the triangle's stored normals pointing toward you, the winding order (front face) is anticlockwise in the game's left-handed space; Blender's winding order (front face) is also anticlockwise, but in a right-handed space | **Deviation:** a clockwise winding order (front face), which is what Blender's becomes when written into the FLVER file unchanged. **In game:** the faces likely look dark, as if lit from behind; with culling on, they likely vanish when seen from outside. **Fix:** reverse the winding order (front face) of every triangle so it is anticlockwise (FLVER Editor: Reverse Mesh). | LOD0: 17,557,958 of 17,582,821 counted triangles in 1,515 parts; no LOD0 face set is wound mostly the other way. Every level of detail: 63,116,984 of 63,390,593 | [`winding.csv`](winding.csv) |
| Backface culling | on for some meshes and off for others (the CullBackfaces flag); meshes of both kinds use the same winding order (front face) | **Deviation:** culling on for a mesh seen from both sides (a cape, hair cards). **In game:** its back side is likely invisible. **Fix:** turn culling off for that mesh. | culling on in 3,994 meshes (LOD0: 7,133,817 of 7,137,264 triangles wound against the normals), off in 5,659 meshes (10,424,141 of 10,445,557) | [`winding.csv`](winding.csv) |
| UseBoneWeights | on for skinned meshes | **Deviation:** off on a skinned mesh. **In game:** each vertex likely follows a single bone, the one NormalW names, so the mesh moves rigidly or tears. **Fix:** turn it on and keep the bone weights. | on in 8,923 of 9,653 meshes | [`winding.csv`](winding.csv) |
| NormalW (the normal's fourth value) | 0 when UseBoneWeights is on | **Deviation:** a value other than 0 on a mesh with UseBoneWeights on. **In game:** it likely has no effect, because the value names a bone only on meshes without bone weights. **Fix:** set it to 0, as on vanilla meshes. | 0 on every vertex of all 8,923 such meshes; of the 730 meshes without bone weights, 592 hold 0 and 138 hold other values | [`winding.csv`](winding.csv) |

**Notes.**

- **LOD0:** the most detailed level of detail, without the motion-blur copies. Triangles with a repeated corner, no
  area or cancelling normals are not counted.
- **Winding order (front face):** measured with the usual cross product: (p1 − p0) × (p2 − p0) points against the stored
  normal. Viewed with the stored normals pointing toward you and read right-handed, as Blender reads coordinates, the
  winding order (front face) is then clockwise; in the game's left-handed space it is anticlockwise.
- **Tangent results:** LOD0 corners; an island is mirrored or not by the sign of its UV area, read with the winding
  order (front face) of that row.
- **Layout check:** how red changes along V is compared with how green changes along U, which are equal for a real
  height field in the right layout. A map is testable when it has enough detail for this.
