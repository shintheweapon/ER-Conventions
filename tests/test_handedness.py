"""The handedness check on a hand-built skeleton."""

import pytest

from checks import handedness
from test_winding import AGAINST, WITH, face_set, mesh

# A character standing along +Y, facing -Z, its left side at +X: FLVER's measured convention
FLVER_LIKE = {"Head": (0.0, 1.6, 0.0), "L_Foot": (0.1, 0.1, 0.06), "L_Toe0": (0.1, 0.0, -0.07),
              "L_Hand": (0.7, 1.0, 0.0), "R_Hand": (-0.7, 1.0, 0.0), "L_Thigh": (0.1, 0.9, 0.0),
              "R_Thigh": (-0.1, 0.9, 0.0)}


def mirrored(nodes, axis):
    return {name: tuple(-c if k == axis else c for k, c in enumerate(p)) for name, p in nodes.items()}


def test_flver_like_skeleton_is_left_handed():
    result = handedness.axes(FLVER_LIKE)
    assert result["signs"] == {"left_along_x": 1, "up_along_y": 1, "backward_along_z": 1}
    assert result["handedness"] == "left"
    assert set(result["left_pairs"]) == {"Hand", "Thigh"}


@pytest.mark.parametrize("axis", [0, 1, 2])
def test_one_mirror_makes_it_right_handed(axis):
    assert handedness.axes(mirrored(FLVER_LIKE, axis))["handedness"] == "right"


def test_two_mirrors_keep_it_left_handed():
    assert handedness.axes(mirrored(mirrored(FLVER_LIKE, 0), 2))["handedness"] == "left"


def test_missing_bone_raises():
    with pytest.raises(KeyError):
        handedness.axes({"Head": (0.0, 1.0, 0.0)})


def test_check_adds_the_lod0_winding():
    meshes = [mesh([face_set(AGAINST * 3 + WITH), face_set(WITH * 5, flags=0x01000000)])]
    nodes = [{"name": name, "world": list(p)} for name, p in FLVER_LIKE.items()]
    result = handedness.check("FC_F_0000", meshes, nodes)
    assert result["part"] == "FC_F_0000"
    assert result["handedness"] == "left"
    assert result["winding"] == {"with": 1, "against": 3, "skipped": 0}
