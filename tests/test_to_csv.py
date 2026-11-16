"""The CSV files and the table of conventions: rows from the results, and every number in the table from the CSVs."""

import csv
import os

import pytest

from checks import frame_survey, to_csv
from test_frames import frame_mesh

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
