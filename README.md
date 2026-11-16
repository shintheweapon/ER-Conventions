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

| Convention | Value |
| --- | --- |
| Normal-map layout | DirectX: red tilts toward +U, green toward +V (down the image) |
| Tangent direction | T points along +V |
| W | exactly +1 or -1 |
| W rule | W = -1 on unmirrored islands, +1 on mirrored ones (W(N x T) points along +U) |
| W on _cloth meshes | W = -1 everywhere, mirrored or not |
| Handedness | left-handed: up +Y, the character faces -Z, its left side is at +X |
| Front face (winding) | viewed with the triangle's stored normals pointing toward you, the corners run anticlockwise in the game's left-handed space; Blender's front faces also run anticlockwise, but in a right-handed space, so a mesh moved between the two needs one mirror (one axis flipped) |
| Backface culling | on for some meshes and off for others (the CullBackfaces flag); meshes of both kinds use the corner order in the Front face (winding) row |
| UseBoneWeights | on for skinned meshes |
| NormalW (the normal's fourth value) | 0 when UseBoneWeights is on |
| Bitangent field | most often (0, 0, 0, 0) |

Scope, numbers and data per file: [the full table](docs/er_conventions/README.md).

Licence: GPL-3 (see [`LICENSE`](LICENSE)). The FLVER dumper is built against
[SoulsFormatsNEXT](https://github.com/soulsmods/SoulsFormatsNEXT), also GPL-3, which is not included here.
