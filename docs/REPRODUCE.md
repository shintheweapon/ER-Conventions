# Reproducing the checks

These steps rebuild every result in [`er_conventions/`](er_conventions/README.md) from your own copy of Elden Ring.
They are written for Windows; the commands run in PowerShell or Command Prompt from the repository's folder.

## What you need

| Item | Used for |
| --- | --- |
| Your own copy of Elden Ring | the files that are checked; none are included here |
| A BND tool such as [WitchyBND](https://github.com/ividyon/WitchyBND) | unpacking the game's part and character archives |
| [.NET 9 SDK](https://dotnet.microsoft.com/download) | building the FLVER dumper |
| [SoulsFormatsNEXT](https://github.com/soulsmods/SoulsFormatsNEXT) source | the library the dumper reads FLVER files with |
| [uv](https://docs.astral.sh/uv/), or Python 3.11 | the Python environment for the checks and tests |

## 1. Unpack the parts and the player model

Unpack the game's `parts\*.partsbnd.dcx` archives into one folder, leaving out the `_l` ones (the low-detail copies),
and then unpack the `.tpf` texture archives inside them. With WitchyBND this is right-click, Send To, "WitchyBND" on
the archives, then on the `.tpf` files. Every check below takes this folder, called `<parts folder>` here.

Copy the game's `chr\c0000.chrbnd.dcx` into a second folder and unpack it there the same way (right-click, Send To,
"WitchyBND"). This folder, called `<chr folder>` here, is used by step 8 only.

## 2. Make the Python environment

With uv:

```
uv venv .venv --python 3.11
uv pip install --python .venv -r requirements.txt
```

Without uv, with Python 3.11:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Every command below uses `.venv\Scripts\python`.

## 3. Run the tests

```
.venv\Scripts\python -m pytest
```

They use made-up data and the committed results, so they need neither the game nor the dumper. One test runs the
built dumper (step 5) on `tests/data/float_roundtrip.flver` to check that floats are written exactly; it is skipped
until the dumper is built.

## 4. The normal-map layout check

```
.venv\Scripts\python -m checks.layout <parts folder>
```

It reads every `*_n.dds` (one per file name) and rewrites `results/integrability_maps.json`; maps it can't read are
listed at the end. NumPy may print warnings about maps without variation; those maps come out "untestable".

## 5. Build the FLVER dumper

Create `local.txt` in the repository's folder (it is git-ignored) with one line naming SoulsFormatsNEXT's project file:

```
souls_formats = <path to SoulsFormatsNEXT>\SoulsFormats\SoulsFormats.csproj
```

Then build:

```
.venv\Scripts\python build_dumper.py
```

It prints where the executable is: `flverdump\bin\Release\net9.0\flverdump.exe`.

## 6. The tangent-frame survey

```
.venv\Scripts\python -m checks.survey frames flverdump\bin\Release\net9.0\flverdump.exe <parts folder>
```

It dumps and checks every `.flver` (one per file name) and rewrites `results/frame_survey.json`. Its progress is kept in
`frame_survey_progress.jsonl` inside the parts folder, so a stopped run resumes where it stopped; delete that file to
start again. Files the dumper can't read are listed at the end.

## 7. The winding survey

```
.venv\Scripts\python -m checks.survey winding flverdump\bin\Release\net9.0\flverdump.exe <parts folder>
```

It counts, for every face set of every mesh, the triangles wound with and against their stored normals, by level of
detail, motion blur and backface culling, and records the Bitangent, NormalW and UseBoneWeights values. It rewrites
`results/winding_survey.json` and keeps its progress in `winding_progress.jsonl` inside the parts folder.

## 8. The handedness survey

```
.venv\Scripts\python -m checks.survey handedness flverdump\bin\Release\net9.0\flverdump.exe <parts folder> <chr folder>
```

It reads these files:

- the face parts in the parts folder, the files whose names start with `fc_`;
- `c0000.flver` in the chr folder.

For each one it reads the switched-on bones' world positions: which way is up, which way the character faces and which
side is its left, and from those whether FLVER space is left- or right-handed. A file without the bones it needs is
listed as not testable, with the bones it lacks or that are switched off. It rewrites `results/handedness_survey.json`
and keeps its progress in `handedness_progress.jsonl` inside the parts folder.

## 9. The CSV files

```
.venv\Scripts\python -m checks.to_csv
```

It rewrites the CSV files in `docs/er_conventions/` from the results. The tests check that the CSV files match the
results, that every number in the table matches the CSV files, and that the tables in the root READMEs (`README.md`
in Chinese, `README.en.md` in English) match the first three columns of the full table in their language, without
the UseBoneWeights and NormalW rows.
