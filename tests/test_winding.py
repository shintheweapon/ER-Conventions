"""The winding survey on made-up meshes: with / against / skipped, face-set kinds, vertex fields, summaries."""

import pytest

from checks import survey, winding
from helpers import EXAMPLE_NORMAL, EXAMPLE_POSITIONS

# (p1 - p0) x (p2 - p0) of the example triangle is (0, -2, 0): along its normal (0, -1, 0)
WITH, AGAINST = [0, 1, 2], [0, 2, 1]


def vertices(nw=0, bt=(0.0, 0.0, 0.0, -1.0)):
    return [{"p": list(p), "n": list(EXAMPLE_NORMAL), "nw": nw, "bt": list(bt)} for p in EXAMPLE_POSITIONS]


def mesh(face_sets, material="Fabric", use_bone_weights=True, **fields):
    return {"material": material, "mtd": "data\\P[X]_" + material + ".matxml", "use_bone_weights": use_bone_weights,
            "vertices": vertices(**fields), "face_sets": face_sets}


def face_set(triangles, flags=0, cull=True):
    return {"flags": flags, "cull": cull, "strip": False, "triangles": triangles}


@pytest.mark.parametrize("triangle, expected", [
    (WITH, 1), (AGAINST, -1), ([0, 0, 2], None),
])
def test_triangle_winding(triangle, expected):
    assert winding.triangle_winding(EXAMPLE_POSITIONS, [EXAMPLE_NORMAL] * 3, triangle) == expected


def test_no_area_and_cancelling_normals_are_skipped():
    flat = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (2.0, 0.0, 0.0)]
    assert winding.triangle_winding(flat, [EXAMPLE_NORMAL] * 3, WITH) is None
    cancelling = [(0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, 0.0)]
    assert winding.triangle_winding(EXAMPLE_POSITIONS, cancelling, WITH) is None


@pytest.mark.parametrize("flags, expected", [
    (0, (0, False)), (0x01000000, (1, False)), (0x02000000, (2, False)),
    (0x80000000, (0, True)), (0x81000000, (1, True)), (0x82000000, (2, True)),
])
def test_face_set_kind(flags, expected):
    assert winding.face_set_kind(flags) == expected


def test_part_survey_counts_each_face_set():
    part = winding.part_survey("BD_M_0000", [
        mesh([face_set(AGAINST + AGAINST + WITH), face_set(AGAINST, flags=0x01000000, cull=False)]),
        {"material": "empty", "vertices": [], "face_sets": []},
    ])
    entry = part["meshes"][0]
    assert entry["mtd"] == "P[X]_Fabric.matxml"
    assert entry["use_bone_weights"] is True
    assert entry["face_sets"] == [
        {"lod": 0, "motion_blur": False, "cull": True, "strip": False, "with": 1, "against": 2, "skipped": 0},
        {"lod": 1, "motion_blur": False, "cull": False, "strip": False, "with": 0, "against": 1, "skipped": 0},
    ]
    assert winding.part_survey("BD_M_0001", [{"material": "x", "vertices": [], "face_sets": []}]) is None


def test_old_dumps_without_face_sets_are_skipped():
    old = {"material": "Fabric", "vertices": vertices(), "triangles": WITH}
    assert winding.part_survey("BD_M_0000", [old]) is None


def test_vertex_fields():
    entry = winding.part_survey("BD_M_0000", [mesh([face_set(WITH)], nw=7, bt=(0.001, 0, 0, -1))])["meshes"][0]
    assert entry["bitangents"] == [[[0.0, 0.0, 0.0, -1.0], 3]]
    assert entry["bitangent_values"] == 1
    assert entry["normal_w"] == [7, 7, 1]


def test_totals_and_exceptions():
    parts = [winding.part_survey("BD_M_0000", [mesh([face_set(AGAINST * 19 + WITH)])]),
             winding.part_survey("WP_A_0000", [mesh([face_set(AGAINST * 9 + WITH, cull=False)], material="Metal")])]
    pooled = winding.totals(parts)
    assert pooled[(0, False, True)] == {"face_sets": 1, "with": 1, "against": 19, "skipped": 0}
    assert pooled[(0, False, False)] == {"face_sets": 1, "with": 1, "against": 9, "skipped": 0}
    # 1 of 20 is not over 5%; 1 of 10 is
    assert winding.exceptions(parts) == [("WP_A_0000", 0, "Metal", 0, False, False, 1, 9)]


def test_write_and_load(tmp_path, monkeypatch):
    monkeypatch.setattr(winding, "RESULTS", str(tmp_path / "winding_survey.json"))
    parts = [winding.part_survey("wp_b", [mesh([face_set(WITH)])]), winding.part_survey("BD_A", [mesh([face_set(WITH)])])]
    winding.write(parts)
    assert [p["name"] for p in winding.load()] == ["BD_A", "wp_b"]


def test_the_driver_starts_the_dumper_by_its_full_path(tmp_path, monkeypatch):
    dumper = tmp_path / "flverdump.exe"
    dumper.write_bytes(b"")
    (tmp_path / "parts").mkdir()
    (tmp_path / "parts" / "BD_M_0000.flver").write_bytes(b"")
    started = []

    class Failed:
        returncode, stderr = 1, "not a FLVER"

    def run(command, **_):
        started.append(command[0])
        return Failed()

    monkeypatch.setattr(survey.subprocess, "run", run)
    monkeypatch.setattr(winding, "RESULTS", str(tmp_path / "winding_survey.json"))
    monkeypatch.chdir(tmp_path)
    failed = survey.main("flverdump.exe", [str(tmp_path / "parts")], winding)
    assert started == [str(dumper)]
    assert failed == ["BD_M_0000: not a FLVER"]


def test_the_driver_knows_the_survey():
    assert survey.SURVEYS["winding"] == "checks.winding"
    assert survey.progress_name(winding) == "winding_progress.jsonl"


def test_committed_survey_has_no_paths():
    for part in winding.load():
        assert "/" not in part["name"] and "\\" not in part["name"] and ":" not in part["name"]
        for entry in part["meshes"]:
            assert not any(c in entry["mtd"] for c in "/\:"), entry["mtd"]
