"""
The winding survey: for every face set of every mesh, how many triangles are
wound with their stored normals and how many against, split by level of detail,
motion blur and backface culling; and the vertex fields an importer has to
write (Bitangent, NormalW, UseBoneWeights).

A triangle ``(p0, p1, p2)`` is wound **with** its normals when
``(p1 - p0) x (p2 - p0)``, computed by the usual (right-handed) formula, points
the same way as the sum of its three stored normals, and **against** them when
it points the other way. Triangles with a repeated corner, no area, or normals
that cancel out are skipped.

A part is given as the meshes the dumper writes (see ``flverdump/Program.cs``):
per mesh ``material``, ``mtd``, ``use_bone_weights``, ``vertices`` (``p``,
``n``, ``nw``, ``bt``) and ``face_sets`` (``flags``, ``cull``, ``strip``,
``triangles``). Run it through ``python -m checks.survey winding ...``; it
writes ``results/winding_survey.json``, names and numbers only, no paths.
"""

import json
import os
from collections import Counter

from checks.frame_survey import file_name
from checks.geometry import cross, dot

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
RESULTS = os.path.join(RESULTS_DIR, "winding_survey.json")

LOD1 = 0x01000000
LOD2 = 0x02000000
MOTION_BLUR = 0x80000000
EXCEPTION_SHARE = 0.05
BITANGENT_VALUES = 5


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def triangle_winding(positions, normals, triangle):
    """
    How one triangle is wound relative to its stored normals.

    Parameters
    ----------
    positions, normals : sequence of sequence of float
        One 3D position and normal per vertex.
    triangle : sequence of int
        Three vertex indices.

    Returns
    -------
    int or None
        +1 when ``(p1 - p0) x (p2 - p0)`` points with the sum of the three
        normals, -1 when against, None for a skipped triangle (repeated
        corner, no area, or a normal sum of no length).
    """
    a, b, c = triangle
    if a == b or b == c or a == c:
        return None
    face = cross(_sub(positions[b], positions[a]), _sub(positions[c], positions[a]))
    total = tuple(normals[a][k] + normals[b][k] + normals[c][k] for k in range(3))
    if dot(face, face) < 1e-24 or dot(total, total) < 1e-12:
        return None
    side = dot(face, total)
    return None if side == 0 else (1 if side > 0 else -1)


def face_set_kind(flags):
    """
    The level of detail and motion-blur flag of a face set.

    Parameters
    ----------
    flags : int
        The face set's flags as stored.

    Returns
    -------
    tuple
        ``(lod, motion_blur)``: 0, 1 or 2, and a bool.
    """
    lod = 2 if flags & LOD2 else 1 if flags & LOD1 else 0
    return lod, bool(flags & MOTION_BLUR)


def face_set_winding(positions, normals, face_set):
    """
    The winding counts of one face set.

    Returns
    -------
    dict
        ``lod``, ``motion_blur``, ``cull``, ``strip``, and ``with``,
        ``against`` and ``skipped`` triangle counts.
    """
    flat = face_set["triangles"]
    counts = Counter(triangle_winding(positions, normals, flat[i:i + 3]) for i in range(0, len(flat) - 2, 3))
    lod, motion_blur = face_set_kind(face_set["flags"])
    return {"lod": lod, "motion_blur": motion_blur, "cull": bool(face_set["cull"]), "strip": bool(face_set["strip"]),
            "with": counts[1], "against": counts[-1], "skipped": counts[None]}


def vertex_fields(vertices):
    """
    What one mesh stores in its Bitangent and NormalW fields.

    Returns
    -------
    dict
        ``bitangents``: the most common Bitangent values (rounded to 2
        places) with their counts, at most ``BITANGENT_VALUES``, and
        ``bitangent_values`` (how many distinct values in all);
        ``normal_w``: ``[min, max, distinct values]``.
    """
    bitangents = Counter(tuple(round(x, 2) + 0.0 for x in v["bt"]) for v in vertices if v.get("bt"))
    normal_w = [v["nw"] for v in vertices if "nw" in v]
    return {"bitangents": [[list(value), count] for value, count in bitangents.most_common(BITANGENT_VALUES)],
            "bitangent_values": len(bitangents),
            "normal_w": [min(normal_w), max(normal_w), len(set(normal_w))] if normal_w else None}


def part_survey(name, meshes):
    """
    The survey of one part.

    Parameters
    ----------
    name : str
        The part's file name without its extension.
    meshes : list of dict
        The part's dumped meshes (see the module docstring).

    Returns
    -------
    dict or None
        ``name`` and ``meshes``: per mesh with vertices and face sets, its
        ``index``, ``material``, ``mtd`` (file name only),
        ``use_bone_weights``, ``face_sets`` (see ``face_set_winding``) and the
        fields of ``vertex_fields``. None when no mesh has both.
    """
    surveyed = []
    for index, mesh in enumerate(meshes):
        vertices = mesh.get("vertices") or []
        if not vertices or not mesh.get("face_sets"):
            continue
        positions, normals = [v["p"] for v in vertices], [v["n"] for v in vertices]
        entry = {"index": index, "material": mesh["material"], "mtd": file_name(mesh.get("mtd", "")),
                 "use_bone_weights": bool(mesh.get("use_bone_weights")),
                 "face_sets": [face_set_winding(positions, normals, fs) for fs in mesh["face_sets"]]}
        entry.update(vertex_fields(vertices))
        surveyed.append(entry)
    return {"name": name, "meshes": surveyed} if surveyed else None


def totals(parts):
    """
    Triangles wound with and against the normals, pooled by kind of face set.

    Parameters
    ----------
    parts : list of dict
        From ``part_survey``.

    Returns
    -------
    dict
        Keyed by ``(lod, motion_blur, cull)``: ``{"face_sets", "with", "against", "skipped"}``.
    """
    pooled = {}
    for part in parts:
        for mesh in part["meshes"]:
            for fs in mesh["face_sets"]:
                group = pooled.setdefault((fs["lod"], fs["motion_blur"], fs["cull"]),
                                          {"face_sets": 0, "with": 0, "against": 0, "skipped": 0})
                group["face_sets"] += 1
                for key in ("with", "against", "skipped"):
                    group[key] += fs[key]
    return pooled


def exceptions(parts, share=EXCEPTION_SHARE):
    """
    Face sets whose less common winding is over ``share`` of their counted triangles.

    Returns
    -------
    list of tuple
        ``(part, mesh index, material, lod, motion_blur, cull, with, against)``, largest first.
    """
    found = []
    for part in parts:
        for mesh in part["meshes"]:
            for fs in mesh["face_sets"]:
                counted = fs["with"] + fs["against"]
                if counted and min(fs["with"], fs["against"]) > share * counted:
                    found.append((part["name"], mesh["index"], mesh["material"], fs["lod"], fs["motion_blur"],
                                  fs["cull"], fs["with"], fs["against"]))
    return sorted(found, key=lambda row: -(row[6] + row[7]))


def write(parts):
    """
    Write the survey, parts sorted by name, to ``results/winding_survey.json``.

    Parameters
    ----------
    parts : list of dict
        From ``part_survey``.
    """
    with open(RESULTS, "w", encoding="utf-8", newline="\n") as file:
        json.dump({"parts": sorted(parts, key=lambda part: part["name"].lower())}, file, indent=1)
        file.write("\n")


def load():
    """
    The committed survey.

    Returns
    -------
    list of dict
        The parts.
    """
    with open(RESULTS, encoding="utf-8") as file:
        return json.load(file)["parts"]
