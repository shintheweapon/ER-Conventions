# Changelog

## Unreleased

- The READMEs and tables write the minus sign as − and the cross product as × (N × T).
- The root README is in Simplified Chinese (`README.md`), with the English in `README.en.md`; the table of
  conventions has a Chinese version (`docs/er_conventions/README.zh-CN.md`). Each file links to the other language.
- A test checks that the built dumper writes floats exactly: Python reads back the stored value of a one-triangle
  test file (`tests/data/float_roundtrip.flver`, made for the tests, not from the game).
- The dumper writes each float's exact value, so the surveys read what the files store. The shortest float decimal it
  wrote before reads back as a slightly different double, which moved a few near-degenerate triangles; the frame and
  winding numbers are recounted.
- The root README shows the conventions: the Convention and Value columns of the full table, with the terms they use.
- Cloth meshes are the meshes with "_cloth" in the material file name (was "cloth" in the material name; where the
  two disagree, the material file predicts how W is stored); the row "W on cloth meshes" is now "W on _cloth meshes",
  and the `cloth_name` column of `tangent_frames.csv` is now `cloth_material_file`.
- The table notes are shorter.
- The Winding order (front face) row, renamed from Winding, gives the winding order (front face) in the game's
  left-handed space and how it compares with Blender; the Backface culling row says what is on and off.
- The W row's name says what W is: the bitangent sign.
- Both tables gain the column Example deviation and how to fix; the root README's table leaves out UseBoneWeights and
  NormalW, and the Bitangent row follows Tangent direction.
- The Bitangent row, renamed from Bitangent field, gives the inferred equation B = W(N x T); its scope gives the
  values of the stored Bitangent field.
- The Terms lines say which Values are measured and mark the inferred one.

- The table gains handedness, winding, backface culling, UseBoneWeights, NormalW and the Bitangent field, from the
  winding survey of every part and the handedness survey of the face parts and the player model; results per mesh in
  `winding.csv` and per model in `handedness.csv`.

- The winding survey (`checks/winding.py`): per face set, triangles wound with and against their stored normals, by
  level of detail, motion blur and backface culling, with the Bitangent, NormalW and UseBoneWeights values per mesh.
- The handedness survey (`checks/handedness.py`): up, facing and left from the switched-on bones of every face part
  (`FC_*`) and the player model (`c0000`); models without those bones are listed as not testable. The survey driver
  takes one or more folders, asks the dumper for nodes when a survey sets `DUMP_MODE`, and reads only the files a
  survey names in `FILE_PREFIXES`.
- The dumper also writes UseBoneWeights, NormalW, Bitangent and every face set (flags, culling, triangles), and, with
  `nodes`, each node's world position, flags and parent; in names, double quotes become ' and backslashes and
  control characters are escaped.
- The survey driver starts the dumper by its full path, so a relative path works on Windows whichever slashes it
  uses.

- The table of conventions (`docs/er_conventions/README.md`) with the normal-map layout and the tangent frame, and the
  results per normal map and per mesh as CSV (`layout_maps.csv`, `tangent_frames.csv`).
- The layout check, the tangent-frame check and survey, the survey driver (which takes the survey to run) and the
  FLVER dumper, with their tests and results.
- `build_dumper.py` builds the dumper against the SoulsFormatsNEXT project named in a local, git-ignored file.
- `docs/REPRODUCE.md`: every step to rebuild the results.
