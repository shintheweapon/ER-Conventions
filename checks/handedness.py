"""
The handedness check on one character part: which way the character stands,
faces and has its left side, and so whether FLVER space is left- or
right-handed; plus how its LOD0 triangles are wound.

From the bones' world positions:

- **up:** ``Head`` against ``L_Foot`` along Y;
- **forward:** ``L_Toe0`` against ``L_Foot`` along Z (toes point forward);
- **left:** each pair in ``PAIRS``, the ``L_`` bone against the ``R_`` bone
  along X.

Seen from in front of the character, the viewer's right is the character's
left, up is up, and into the screen is the character's backward direction. If
those point along +X, +Y and +Z (or any set of signs whose product is +1),
x right, y up and z into the screen hold, which is a left-handed system; a
product of -1 is right-handed.

Run ``python -m checks.handedness <flverdump executable> <part .flver>``; it
writes ``results/handedness.json``. The FC_F_0000 face part carries a full
body skeleton and is the part used.
"""

import json
import os
import subprocess
import sys
import tempfile

from checks import winding

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
RESULTS = os.path.join(RESULTS_DIR, "handedness.json")
PAIRS = ("Clavicle", "UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Foot")


def sign(value):
    """+1, -1 or 0."""
    return (value > 0) - (value < 0)


def axes(nodes):
    """
    The character's up, forward and left directions from its bones.

    Parameters
    ----------
    nodes : dict
        Bone name to world position ``(x, y, z)``.

    Returns
    -------
    dict
        ``up_y`` (Head y minus L_Foot y), ``forward_z`` (L_Toe0 z minus
        L_Foot z), ``left_pairs`` (per pair in ``PAIRS`` present on both
        sides, L x minus R x), ``signs`` (of up along Y, left along X, and
        backward along Z) and ``handedness`` ("left" or "right", or None when
        a direction is missing or zero).

    Raises
    ------
    KeyError
        When Head, L_Foot or L_Toe0 is missing.
    """
    up = nodes["Head"][1] - nodes["L_Foot"][1]
    forward = nodes["L_Toe0"][2] - nodes["L_Foot"][2]
    pairs = {name: nodes["L_" + name][0] - nodes["R_" + name][0]
             for name in PAIRS if "L_" + name in nodes and "R_" + name in nodes}
    left = sign(sum(sign(d) for d in pairs.values()))
    signs = {"left_along_x": left, "up_along_y": sign(up), "backward_along_z": -sign(forward)}
    product = signs["left_along_x"] * signs["up_along_y"] * signs["backward_along_z"]
    return {"up_y": up, "forward_z": forward, "left_pairs": pairs, "signs": signs,
            "handedness": None if product == 0 else ("left" if product > 0 else "right")}


def lod0_winding(meshes):
    """
    Triangles of the LOD0 face sets (no motion blur) wound with and against their normals, over all meshes.

    Returns
    -------
    dict
        ``with``, ``against``, ``skipped``.
    """
    counts = {"with": 0, "against": 0, "skipped": 0}
    part = winding.part_survey("part", meshes)
    for mesh in part["meshes"] if part else []:
        for fs in mesh["face_sets"]:
            if fs["lod"] == 0 and not fs["motion_blur"]:
                for key in counts:
                    counts[key] += fs[key]
    return counts


def check(name, meshes, nodes):
    """
    The handedness result of one part.

    Parameters
    ----------
    name : str
    meshes : list of dict
        The dumped meshes.
    nodes : list of dict
        The dumped nodes: ``name`` and ``world`` (x, y, z).

    Returns
    -------
    dict
        ``part``, the fields of ``axes`` and ``winding`` (see ``lod0_winding``).
    """
    result = {"part": name}
    result.update(axes({node["name"]: node["world"] for node in nodes}))
    result["winding"] = lod0_winding(meshes)
    return result


def main(dumper, flver):
    """
    Dump one part's meshes and nodes, check it and write ``results/handedness.json``.

    Returns
    -------
    dict
        The result written.
    """
    dumper = os.path.abspath(dumper)  # Windows does not start a relative path written with forward slashes
    name = os.path.splitext(os.path.basename(flver))[0]
    with tempfile.TemporaryDirectory() as folder:
        meshes_path, nodes_path = os.path.join(folder, "meshes.json"), os.path.join(folder, "nodes.json")
        subprocess.run([dumper, flver, meshes_path], check=True, capture_output=True)
        subprocess.run([dumper, flver, nodes_path, "nodes"], check=True, capture_output=True)
        with open(meshes_path, encoding="utf-8") as file:
            meshes = json.load(file)
        with open(nodes_path, encoding="utf-8") as file:
            nodes = json.load(file)
    result = check(name, meshes, nodes)
    with open(RESULTS, "w", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=1)
        file.write("\n")
    return result


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2]), indent=1))
