# ER conventions

How Elden Ring's own models and normal maps are built, measured on the game's files, for modders who make models
that should behave like the vanilla ones.

- **The table of conventions:** [`docs/er_conventions/README.md`](docs/er_conventions/README.md), with the result per
  file in CSV next to it.
- **How to rerun the checks:** [`docs/REPRODUCE.md`](docs/REPRODUCE.md). You need your own copy of the game; no game
  files are included here.

## Conventions

**Terms.** U and V are the stored UV coordinates (+V runs down the texture); T is the stored tangent, W its fourth
value and N the stored normal; an island is mirrored when its texture appears flipped.
Values are measured, on the vanilla files or, for Blender, in Blender, unless marked (inferred).

| Convention | Value | Example deviation and how to fix |
| --- | --- | --- |
| Normal-map layout | DirectX: red tilts toward +U, green toward +V (down the image) | **Deviation:** OpenGL layout (green toward -V, up the image). **In game:** raised detail reads as dents along V. **Fix:** invert the green channel. |
| Tangent direction | T points along +V | **Deviation:** T along +U, the common convention (MikkTSpace, used by Blender; the FBX SDK). **In game:** the normal map is read rotated by 90° or reflected about U = V, so bumps likely catch the light from the side or read as dents. **Fix:** rebuild T along +V, with W from the W rule. |
| Bitangent | B = W(N x T) (inferred from the stored N, T and W and from in-game tests, not from decompiled shaders) | N/A: B is not stored; it follows from N, T and W. |
| W (the bitangent sign) | exactly +1 or -1 | N/A: W is written as a sign, so it is +1 or -1. |
| W rule | W = -1 on unmirrored islands, +1 on mirrored ones (W(N x T) points along +U) | **Deviation:** W = +1 on unmirrored islands. **In game:** detail across U likely looks inverted, because the game reads red along W(N x T). **Fix:** negate W, or rebuild it from the W rule. |
| W on _cloth meshes | W = -1 everywhere, mirrored or not | **Deviation:** W from the W rule (+1 on mirrored islands). **In game:** may not matter as Havok re-computes at real time. **Fix:** W = -1 on every corner, as on vanilla _cloth meshes. |
| Handedness | left-handed: up +Y, the character faces -Z, its left side is at +X | **Deviation:** positions, normals and tangents from a right-handed space (as Blender stores them) written into the FLVER file unchanged. **In game:** the model is a mirror image, with left and right swapped. With humanoid character models, limbs could look strangely bent even when walking. **Fix:** for models with +Y up and facing +Z, mirror Z (negate Z) on every position, normal and tangent, and keep the existing winding order (front face): the mirror alone makes it anticlockwise in the game's space. |
| Winding order (front face) | viewed with the triangle's stored normals pointing toward you, the winding order (front face) is anticlockwise in the game's left-handed space; Blender's winding order (front face) is also anticlockwise, but in a right-handed space | **Deviation:** a clockwise winding order (front face), which is what Blender's becomes when written into the FLVER file unchanged. **In game:** the faces likely look dark, as if lit from behind; with culling on, they likely vanish when seen from outside. **Fix:** reverse the winding order (front face) of every triangle so it is anticlockwise (FLVER Editor: Reverse Mesh). |
| Backface culling | on for some meshes and off for others (the CullBackfaces flag); meshes of both kinds use the same winding order (front face) | **Deviation:** culling on for a mesh seen from both sides (a cape, hair cards). **In game:** its back side is likely invisible. **Fix:** turn culling off for that mesh. |

Scope, numbers, more conventions and data per file: [the full table](docs/er_conventions/README.md).

Licence: GPL-3 (see [`LICENSE`](LICENSE)). The FLVER dumper is built against
[SoulsFormatsNEXT](https://github.com/soulsmods/SoulsFormatsNEXT), also GPL-3, which is not included here.
