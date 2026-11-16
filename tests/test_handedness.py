"""The handedness survey on hand-built skeletons."""

import os

import pytest

from checks import handedness

# A character standing along +Y, facing -Z, its left side at +X: FLVER's measured convention
FLVER_LIKE = {"Head": (0.0, 1.6, 0.0), "L_Foot": (0.1, 0.1, 0.06), "L_Toe0": (0.1, 0.0, -0.07),
              "L_Hand": (0.7, 1.0, 0.0), "R_Hand": (-0.7, 1.0, 0.0), "L_Thigh": (0.1, 0.9, 0.0),
              "R_Thigh": (-0.1, 0.9, 0.0)}


def mirrored(nodes, axis):
    return {name: tuple(-c if k == axis else c for k, c in enumerate(p)) for name, p in nodes.items()}


def dump(nodes):
    return [{"name": name, "world": list(p)} for name, p in nodes.items()]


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


def test_part_survey_of_a_skeleton():
    result = handedness.part_survey("BD_M_0000", dump(FLVER_LIKE))
    assert (result["name"], result["testable"], result["handedness"]) == ("BD_M_0000", True, "left")


@pytest.mark.parametrize("nodes, missing", [
    ({"Head": (0.0, 1.6, 0.0)}, ["L_Foot", "L_Toe0", "a left/right pair"]),
    ({}, ["Head", "L_Foot", "L_Toe0", "a left/right pair"]),
    ({k: v for k, v in FLVER_LIKE.items() if not k.startswith("R_")}, ["a left/right pair"]),
])
def test_parts_without_the_bones_are_not_testable(nodes, missing):
    assert handedness.part_survey("FG_A_0000", dump(nodes)) == {"name": "FG_A_0000", "testable": False,
                                                                "missing": missing}


def test_summary():
    parts = [handedness.part_survey("BD_M_0000", dump(FLVER_LIKE)),
             handedness.part_survey("HD_M_0000", dump(mirrored(FLVER_LIKE, 0))),
             handedness.part_survey("WP_A_0000", []), handedness.part_survey("wp_a_0001", []),
             handedness.part_survey("FG_A_0000", dump({"Head": (0.0, 1.6, 0.0)}))]
    assert handedness.summary(parts) == {"testable": 2, "handedness": {"left": 1, "right": 1},
                                         "not_testable": {"WP": 2, "FG": 1}}


def test_write_and_load(tmp_path, monkeypatch):
    monkeypatch.setattr(handedness, "RESULTS", str(tmp_path / "handedness_survey.json"))
    handedness.write([handedness.part_survey("wp_b", []), handedness.part_survey("BD_A", dump(FLVER_LIKE))])
    assert [p["name"] for p in handedness.load()] == ["BD_A", "wp_b"]


def test_the_driver_asks_the_dumper_for_nodes(tmp_path, monkeypatch):
    from checks import survey
    (tmp_path / "flverdump.exe").write_bytes(b"")
    (tmp_path / "parts").mkdir()
    (tmp_path / "parts" / "FC_A_0000.flver").write_bytes(b"")
    commands = []

    class Done:
        returncode, stderr = 0, ""

    def run(command, **_):
        commands.append(command)
        with open(command[2], "w", encoding="utf-8") as file:
            file.write("[]")
        return Done()

    monkeypatch.setattr(survey.subprocess, "run", run)
    monkeypatch.setattr(handedness, "RESULTS", str(tmp_path / "handedness_survey.json"))
    assert survey.main(str(tmp_path / "flverdump.exe"), [str(tmp_path / "parts")], handedness) == []
    assert commands[0][3:] == ["nodes"]
    assert handedness.load() == [{"name": "FC_A_0000", "testable": False,
                                  "missing": ["Head", "L_Foot", "L_Toe0", "a left/right pair"]}]
    assert survey.SURVEYS["handedness"] == "checks.handedness"


def test_the_driver_reads_only_the_named_files(tmp_path, monkeypatch):
    from checks import survey
    (tmp_path / "flverdump.exe").write_bytes(b"")
    (tmp_path / "parts" / "sub").mkdir(parents=True)
    (tmp_path / "chr" / "c0000-chrbnd-dcx").mkdir(parents=True)
    for name in ("parts/FC_F_0000.flver", "parts/sub/fc_m_0001.flver", "parts/WP_A_0000.flver",
                 "parts/BD_F_fc_0000.flver", "chr/c0000-chrbnd-dcx/c0000.flver", "chr/c00001.flver",
                 "chr/c0001.flver"):
        (tmp_path / name).write_bytes(b"")
    read = []

    class Done:
        returncode, stderr = 0, ""

    def run(command, **_):
        read.append(os.path.basename(command[1]))
        with open(command[2], "w", encoding="utf-8") as file:
            file.write("[]")
        return Done()

    monkeypatch.setattr(survey.subprocess, "run", run)
    monkeypatch.setattr(handedness, "RESULTS", str(tmp_path / "handedness_survey.json"))
    assert handedness.FILE_PREFIXES == ("fc_", "c0000.")
    folders = [str(tmp_path / "parts"), str(tmp_path / "chr")]
    assert survey.main(str(tmp_path / "flverdump.exe"), folders, handedness) == []
    assert sorted(read) == ["FC_F_0000.flver", "c0000.flver", "fc_m_0001.flver"]
    assert [p["name"] for p in handedness.load()] == ["c0000", "FC_F_0000", "fc_m_0001"]
    assert os.path.exists(tmp_path / "parts" / "handedness_progress.jsonl")
    assert not os.path.exists(tmp_path / "chr" / "handedness_progress.jsonl")


def test_survey_paths_first_folder_wins(tmp_path):
    from checks import survey
    (tmp_path / "parts").mkdir()
    (tmp_path / "chr").mkdir()
    for name in ("parts/FC_F_0000.flver", "parts/WP_A_0000.flver", "chr/c0000.flver", "chr/c0001.flver",
                 "chr/fc_f_0000.flver"):
        (tmp_path / name).write_bytes(b"")
    paths = survey.survey_paths([str(tmp_path / "parts"), str(tmp_path / "chr")], handedness)
    assert [os.path.relpath(p, tmp_path) for p in paths] == [os.path.join("parts", "FC_F_0000.flver"),
                                                             os.path.join("chr", "c0000.flver")]


def test_a_missing_second_folder_stops_before_writing(tmp_path):
    from checks import survey
    (tmp_path / "flverdump.exe").write_bytes(b"")
    (tmp_path / "parts").mkdir()
    with pytest.raises(FileNotFoundError):
        survey.main(str(tmp_path / "flverdump.exe"), [str(tmp_path / "parts"), str(tmp_path / "chr")], handedness)
    assert os.listdir(tmp_path / "parts") == []


def chain(nodes, flags=None):
    """Nodes in a parent chain Root -> each bone, with flags per name (default 8, a switched-on bone)."""
    flags = flags or {}
    dumped = [{"name": "Root", "world": [0.0, 0.0, 0.0], "flags": flags.get("Root", 8), "parent": -1}]
    for name, p in nodes.items():
        dumped.append({"name": name, "world": list(p), "flags": flags.get(name, 8), "parent": 0})
    return dumped


def test_switched_on_bones_are_testable():
    result = handedness.part_survey("FC_M_0000", chain(FLVER_LIKE))
    assert (result["testable"], result["handedness"]) == (True, "left")


def test_a_switched_off_bone_is_not_used():
    result = handedness.part_survey("FC_M_0000", chain(FLVER_LIKE, {"L_Foot": 1}))
    assert result == {"name": "FC_M_0000", "testable": False, "missing": ["L_Foot switched off"]}


def test_a_switched_off_ancestor_switches_the_bones_off():
    result = handedness.part_survey("FC_M_0000", chain(FLVER_LIKE, {"Root": 9}))
    assert result["missing"] == ["Head switched off", "L_Foot switched off", "L_Toe0 switched off",
                                 "a left/right pair"]


def test_switched_off_pairs_do_not_count():
    result = handedness.part_survey("FC_M_0000", chain(FLVER_LIKE, {"L_Hand": 1, "R_Thigh": 1}))
    assert result["missing"] == ["a left/right pair"]


def test_switched_on_ignores_loops():
    looped = [{"name": "A", "flags": 8, "parent": 1}, {"name": "B", "flags": 8, "parent": 0}]
    assert handedness.switched_on(looped) == set()
