# Reproducing the checks

These steps rebuild every result in [`er_conventions/`](er_conventions/README.md) from your own copy of Elden Ring.
They are written for Windows; the commands run in PowerShell or Command Prompt from the repository's folder.

## What you need

| Item | Used for |
| --- | --- |
| Your own copy of Elden Ring | the files that are checked; none are included here |
| A BND tool such as [WitchyBND](https://github.com/ividyon/WitchyBND) | unpacking the game's part archives |
| [.NET 9 SDK](https://dotnet.microsoft.com/download) | building the FLVER dumper |
| [SoulsFormatsNEXT](https://github.com/soulsmods/SoulsFormatsNEXT) source | the library the dumper reads FLVER files with |
| [uv](https://docs.astral.sh/uv/), or Python 3.11 | the Python environment for the checks and tests |

## 1. Unpack the parts

Unpack the game's `parts\*.partsbnd.dcx` archives into one folder, leaving out the `_l` ones (the low-detail copies),
and then unpack the `.tpf` texture archives inside them. With WitchyBND this is right-click, Send To, "WitchyBND" on
the archives, then on the `.tpf` files. Every check below takes this folder, called `<parts folder>` here.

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

They use made-up data and the committed results, so they need neither the game nor the dumper.

## 4. The normal-map layout check

```
.venv\Scripts\python -m checks.layout <parts folder>
```

It reads every `*_n.dds` (one per file name) and rewrites `results/integrability_maps.json`; maps it can't read are
listed at the end. It took about 5 minutes for 1,437 maps on the machine the results came from. NumPy may print
warnings about maps without variation; those maps come out "untestable".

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
start again. Files the dumper can't read are listed at the end. It took about 15 minutes for 1,536 FLVER files on
the machine the results came from.

## 7. The winding survey

```
.venv\Scripts\python -m checks.survey winding flverdump\bin\Release\net9.0\flverdump.exe <parts folder>
```

It counts, for every face set of every mesh, the triangles wound with and against their stored normals, by level of
detail, motion blur and backface culling, and records the Bitangent, NormalW and UseBoneWeights values. It rewrites
`results/winding_survey.json` and keeps its progress in `winding_progress.jsonl` inside the parts folder. It took about
10 minutes for 1,536 FLVER files on the machine the results came from.

## 8. The handedness survey

```
.venv\Scripts\python -m checks.survey handedness flverdump\bin\Release\net9.0\flverdump.exe <parts folder>
```

It reads only the face parts, the files whose names start with `fc_` (16 of them): they carry the whole skeleton with
the bones it needs switched on, while most other part files keep the bones they don't use switched off. For each one it
reads the switched-on bones' world positions: which way is up, which way the character faces and which side is its
left, and from those whether FLVER space is left- or right-handed. A face part without the bones it needs is listed as
not testable, with the bones it lacks or that are switched off. It rewrites `results/handedness_survey.json` and keeps
its progress in `handedness_progress.jsonl` inside the parts folder. It took a few seconds on the machine the results
came from.

## 9. The CSV files

```
.venv\Scripts\python -m checks.to_csv
```

It rewrites the CSV files in `docs/er_conventions/` from the results. The tests check that the CSV files match the
results and that every number in the table matches the CSV files.
