# Changelog

## Unreleased

- The table gains handedness, winding, backface culling, UseBoneWeights, NormalW and the Bitangent field, from the
  winding survey of every part and the handedness check of FC_F_0000; results per mesh in `winding.csv`, the
  handedness result in `handedness.csv`.

- The winding survey (`checks/winding.py`): per face set, triangles wound with and against their stored normals, by
  level of detail, motion blur and backface culling, with the Bitangent, NormalW and UseBoneWeights values per mesh.
- The handedness check (`checks/handedness.py`): up, facing and left from the bones of one character part, and that
  part's winding.
- The dumper also writes UseBoneWeights, NormalW, Bitangent and every face set (flags, culling, triangles), and, with
  `nodes`, each node's world position.
- The survey driver and the handedness check start the dumper by its full path, so a relative path works on
  Windows whichever slashes it uses.

- The table of conventions (`docs/er_conventions/README.md`) with the normal-map layout and the tangent frame, and the
  results per normal map and per mesh as CSV (`layout_maps.csv`, `tangent_frames.csv`).
- The layout check, the tangent-frame check and survey, the survey driver (which takes the survey to run) and the
  FLVER dumper, with their tests and results.
- `build_dumper.py` builds the dumper against the SoulsFormatsNEXT project named in a local, git-ignored file.
- `docs/REPRODUCE.md`: every step to rebuild the results.
