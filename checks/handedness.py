"""
The handedness survey: for every face part (``FC_*``), which way the
character stands, faces and has its left side, and so whether FLVER space is
left- or right-handed.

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

Only switched-on bones count: a bone whose flags have the Disabled bit (1), or
that has such an ancestor, keeps its own offset but no pose. A model is
testable when it has Head, L_Foot, L_Toe0 and at least one pair, all switched
on; other models are listed as not testable with the bones they lack or that
are switched off. Only the face parts are read (``FILE_PREFIXES``): they carry
the whole skeleton with the needed bones switched on, while most other part
files keep the bones they don't use switched off and unparented.

Run it through ``python -m checks.survey handedness <dumper> <parts folder>``,
which dumps the nodes (``DUMP_MODE``) of each file whose name starts with one of
``FILE_PREFIXES``; it writes
``results/handedness_survey.json``, names and numbers only, no paths.
"""

import json
import os
from collections import Counter

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
RESULTS = os.path.join(RESULTS_DIR, "handedness_survey.json")
DUMP_MODE = "nodes"
FILE_PREFIXES = ("fc_",)
REQUIRED = ("Head", "L_Foot", "L_Toe0")
PAIRS = ("Clavicle", "UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Foot")
DISABLED = 1


def switched_on(nodes):
    """
    The names of the nodes that are switched on, with every ancestor switched on too.

    Parameters
    ----------
    nodes : list of dict
        The dumped nodes: ``name``, and ``flags`` and ``parent`` (index, -1
        for none). A node without ``flags`` counts as switched on.

    Returns
    -------
    set of str
    """
    def on(index, seen=()):
        if index < 0 or index >= len(nodes):
            return True
        node = nodes[index]
        if node.get("flags", 0) & DISABLED or index in seen:
            return False
        return on(node.get("parent", -1), seen + (index,))

    return {node["name"] for index, node in enumerate(nodes) if on(index)}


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


def part_survey(name, nodes):
    """
    The handedness of one model.

    Parameters
    ----------
    name : str
        The model's file name without its extension.
    nodes : list of dict
        The dumped nodes: ``name``, ``world`` (x, y, z), ``flags`` and
        ``parent``.

    Returns
    -------
    dict
        ``name`` and ``testable``; when testable, the fields of ``axes``
        (from switched-on bones only); otherwise ``missing``: each bone of
        ``REQUIRED`` it lacks, or ``"<bone> switched off"``, and
        ``"a left/right pair"`` when no pair of ``PAIRS`` is present and
        switched on.
    """
    present = {node["name"] for node in nodes}
    on = switched_on(nodes)
    missing = [bone if bone not in present else f"{bone} switched off" for bone in REQUIRED if bone not in on]
    if not any("L_" + p in on and "R_" + p in on for p in PAIRS):
        missing.append("a left/right pair")
    if missing:
        return {"name": name, "testable": False, "missing": missing}
    result = {"name": name, "testable": True}
    result.update(axes({node["name"]: node["world"] for node in nodes if node["name"] in on}))
    return result


def summary(parts):
    """
    The survey in numbers.

    Parameters
    ----------
    parts : list of dict
        From ``part_survey``.

    Returns
    -------
    dict
        ``testable``, ``handedness`` (count per result over the testable
        parts), ``not_testable`` (count per file-name prefix).
    """
    testable = [p for p in parts if p["testable"]]
    return {"testable": len(testable), "handedness": dict(Counter(p["handedness"] for p in testable)),
            "not_testable": dict(Counter(p["name"][:2].upper() for p in parts if not p["testable"]))}


def write(parts):
    """
    Write the survey, parts sorted by name, to ``results/handedness_survey.json``.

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
