"""The CSV files and the table of conventions: rows from the results, and every number in the table from the CSVs."""

import csv
import os

import pytest

from checks import frame_survey, handedness, to_csv, winding
from test_frames import frame_mesh
from test_handedness import FLVER_LIKE
from test_winding import AGAINST, WITH, face_set, mesh

TABLE = os.path.join(to_csv.CSV_DIR, "README.md")


def read_csv(name):
    with open(os.path.join(to_csv.CSV_DIR, name), encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_layout_rows_sorted_and_untestable_left_blank():
    tiles = {"directx+": 2, "directx-": 0, "swapped+": 1, "swapped-": 0, "skipped": 3}
    maps = [{"name": "WP_A_2_n.dds", "width": 8, "height": 4, "directx": None, "swapped": None,
             "outcome": "untestable", "tiles": tiles},
            {"name": "am_a_1_n.dds", "width": 16, "height": 16, "directx": 0.5, "swapped": 0.1,
             "outcome": "directx+", "tiles": tiles}]
    rows = to_csv.layout_rows(maps)
    assert [row[0] for row in rows] == ["am_a_1_n.dds", "WP_A_2_n.dds"]
    assert rows[0] == ("am_a_1_n.dds", "AM", 16, 16, "directx+", 0.5, 0.1, 2, 0, 1, 0, 3)
    assert rows[1][5:7] == ("", "")


def test_frame_rows_one_per_mesh():
    part = frame_survey.part_survey("BD_M_0000", [frame_mesh("Fabric"), frame_mesh("Fabric_Cloth", flip_w=True)])
    rows = to_csv.frame_rows([part])
    assert [(row[0], row[1], row[2], row[4]) for row in rows] == [("BD_M_0000", 0, "Fabric", "no"),
                                                                  ("BD_M_0000", 1, "Fabric_Cloth", "yes")]
    assert rows[0][6:] == (3, 3, 0, 0, frame_survey.FOLLOWS)
    assert rows[1][6:] == (0, 3, 0, 0, frame_survey.KEEPS)


def test_winding_rows_add_up_face_sets_of_a_kind():
    part = winding.part_survey("BD_M_0000", [
        mesh([face_set(AGAINST * 2), face_set(AGAINST + WITH), face_set(AGAINST, flags=0x81000000, cull=False)])])
    row = dict(zip(to_csv.WINDING_COLUMNS, to_csv.winding_rows([part])[0]))
    assert (row["part"], row["mesh"], row["use_bone_weights"], row["cull"]) == ("BD_M_0000", 0, "yes", "mixed")
    assert (row["lod0_with"], row["lod0_against"], row["lod0_skipped"]) == (1, 3, 0)
    assert (row["mb_lod1_with"], row["mb_lod1_against"]) == (0, 1)
    assert row["lod2_with"] == ""
    assert (row["bitangent_most_common"], row["bitangent_values"]) == ("0 0 0 -1", 1)
    assert (row["normal_w_min"], row["normal_w_max"], row["normal_w_values"]) == (0, 0, 1)


def test_handedness_row():
    meshes = [mesh([face_set(AGAINST * 3 + WITH)])]
    nodes = [{"name": name, "world": list(p)} for name, p in FLVER_LIKE.items()]
    row = dict(zip(to_csv.HANDEDNESS_COLUMNS, to_csv.handedness_rows(handedness.check("FC_F_0000", meshes, nodes))[0]))
    assert (row["handedness"], row["left_pairs_at_plus_x"], row["lod0_with"], row["lod0_against"]) == ("left", 2, 1, 3)
    assert row["left_pairs"] == "Hand=1.4000 Thigh=0.2000"


def test_write_csv_has_a_header_and_rows(tmp_path):
    path = tmp_path / "out.csv"
    to_csv.write_csv(str(path), ("a", "b"), [(1, "x,y"), (2, "")])
    assert path.read_text(encoding="utf-8") == 'a,b\n1,"x,y"\n2,\n'


def test_committed_csvs_match_the_results(tmp_path):
    for written in to_csv.main(str(tmp_path)):
        name = os.path.basename(written)
        with open(written, encoding="utf-8") as fresh, open(os.path.join(to_csv.CSV_DIR, name), encoding="utf-8") as kept:
            assert fresh.read() == kept.read(), f"{name} is out of date: run python -m checks.to_csv"


@pytest.fixture(scope="module")
def table():
    with open(TABLE, encoding="utf-8") as file:
        return file.read()


def test_layout_numbers_in_the_table(table):
    rows = read_csv("layout_maps.csv")
    testable = [row for row in rows if row["outcome"] != "untestable"]
    directx = sum(row["outcome"] == "directx+" for row in testable)
    assert (f"{directx:,} of {len(testable):,} testable maps ({len(rows):,} maps, "
            f"{len(rows) - len(testable):,} untestable)") in table


def test_tangent_numbers_in_the_table(table):
    rows = read_csv("tangent_frames.csv")
    total = lambda column, cloth: sum(int(row[column]) for row in rows if row["cloth_name"] == cloth)
    assert (f"{total('w_rule_held_unmirrored', 'no'):,} of {total('corners_unmirrored', 'no'):,} unmirrored corners, "
            f"{total('w_rule_held_mirrored', 'no'):,} of {total('corners_mirrored', 'no'):,} mirrored corners") in table
    assert f"only {total('w_rule_held_mirrored', 'yes'):,} of {total('corners_mirrored', 'yes'):,} mirrored corners" in table
    assert f"{len({row['part'] for row in rows}):,} parts" in table


def test_frame_survey_part_values_in_the_table(table):
    parts = frame_survey.load()
    low, high = min(p["length"][0] for p in parts), max(p["length"][1] for p in parts)
    v_cos = min(p["v_cos_median"] for p in parts if p["v_cos_median"] is not None)
    assert all(p["w_exact"] for p in parts)
    assert f"length of T {low:.3f} to {high:.3f}" in table
    assert f"at least {int(v_cos * 100) / 100:.2f}" in table


def test_handedness_numbers_in_the_table(table):
    row = read_csv("handedness.csv")[0]
    pairs = len(row["left_pairs"].split())
    assert row["handedness"] == "left"
    assert float(row["head_above_foot_y"]) > 0 and float(row["toe_ahead_of_foot_z"]) < 0
    assert f"{row['left_pairs_at_plus_x']} of {pairs} left bones at +X" in table
    assert f"({row['part']}, which" in table


def test_winding_numbers_in_the_table(table):
    rows = read_csv("winding.csv")
    total = lambda column, keep=lambda r: True: sum(int(r[column]) for r in rows if r[column] != "" and keep(r))
    counted = total("lod0_with") + total("lod0_against")
    assert f"LOD0: {total('lod0_against'):,} of {counted:,} counted triangles in {len({r['part'] for r in rows}):,} parts" in table
    assert not any(r["lod0_with"] != "" and int(r["lod0_with"]) > int(r["lod0_against"]) for r in rows)
    kinds = [c[:-len("_with")] for c in rows[0] if c.endswith("_with")]
    against = sum(total(k + "_against") for k in kinds)
    assert f"Every level of detail: {against:,} of {against + sum(total(k + '_with') for k in kinds):,}" in table
    for cull, word in (("yes", "on"), ("no", "off")):
        keep = lambda r, cull=cull: r["cull"] == cull
        meshes = sum(keep(r) for r in rows)
        against_cull = total("lod0_against", keep)
        assert f"{word} in {meshes:,} meshes" in table
        assert f"{against_cull:,} of {against_cull + total('lod0_with', keep):,}" in table
    assert not any(r["cull"] == "mixed" for r in rows)


def test_vertex_field_numbers_in_the_table(table):
    rows = read_csv("winding.csv")
    skinned = [r for r in rows if r["use_bone_weights"] == "yes"]
    others = [r for r in rows if r["use_bone_weights"] == "no"]
    zero = lambda r: r["normal_w_min"] == "0" and r["normal_w_max"] == "0"
    assert f"on in {len(skinned):,} of {len(rows):,} meshes" in table
    assert all(zero(r) for r in skinned)
    assert (f"all {len(skinned):,} such meshes; of the {len(others):,} meshes without bone weights, "
            f"{sum(zero(r) for r in others):,} hold 0 and {sum(not zero(r) for r in others):,} hold other values") in table
    common = lambda value: sum(r["bitangent_most_common"] == value for r in rows)
    assert (f"(0, 0, 0, 0) in {common('0 0 0 0'):,} meshes, (-1, -1, -1, -1) in {common('-1 -1 -1 -1'):,}, "
            f"(1, -1, -1, -1) in {common('1 -1 -1 -1'):,}") in table
