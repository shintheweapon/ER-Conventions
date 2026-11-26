"""The CSV files and the table of conventions: rows from the results, and every number in the table from the CSVs."""

import csv
import os
import re
import unicodedata

import pytest

from checks import frame_survey, handedness, to_csv, winding
from test_frames import frame_mesh
from test_handedness import FLVER_LIKE
from test_winding import AGAINST, WITH, face_set, mesh

TABLE = os.path.join(to_csv.CSV_DIR, "README.md")
ROOT_README = os.path.join(to_csv.REPO, "README.en.md")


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


def test_handedness_rows_one_per_part():
    nodes = [{"name": name, "world": list(p)} for name, p in FLVER_LIKE.items()]
    parts = [handedness.part_survey("WP_A_0000", []), handedness.part_survey("FC_F_0000", nodes)]
    rows = [dict(zip(to_csv.HANDEDNESS_COLUMNS, row)) for row in to_csv.handedness_rows(parts)]
    assert [row["part"] for row in rows] == ["FC_F_0000", "WP_A_0000"]
    assert (rows[0]["testable"], rows[0]["handedness"], rows[0]["left_pairs_at_plus_x"]) == ("yes", "left", 2)
    assert rows[0]["left_pairs"] == "Hand=1.4000 Thigh=0.2000"
    assert (rows[1]["testable"], rows[1]["missing_bones"]) == ("no", "Head; L_Foot; L_Toe0; a left/right pair")
    assert rows[1]["handedness"] == ""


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


def table_rows(text):
    """The cells of each table row in a Markdown text, without the separator rows."""
    return [[cell.strip() for cell in line.strip().strip("|").split(" | ")] for line in text.splitlines()
            if line.startswith("| ") and not line.startswith("| ---")]


CONCISE_LEFT_OUT = ("UseBoneWeights", "NormalW (the normal's fourth value)")
CONCISE_LEFT_OUT_ZH = ("UseBoneWeights", "NormalW（法线的第四个值）")
TABLE_ZH = os.path.join(to_csv.CSV_DIR, "README.zh-CN.md")
ROOT_README_ZH = os.path.join(to_csv.REPO, "README.md")


def read_text(path):
    with open(path, encoding="utf-8") as file:
        return file.read()


def assert_concise(root_text, full_text, left_out):
    """The root README's table is the full table's first three columns, less the rows named in left_out."""
    root, full = table_rows(root_text), table_rows(full_text)
    assert {row[0] for row in full} >= set(left_out)
    assert root == [row[:3] for row in full if row[0] not in left_out]
    assert len(root) > 1


def test_root_readme_table_is_the_concise_table(table):
    assert_concise(read_text(ROOT_README), table, CONCISE_LEFT_OUT)


def test_root_readme_zh_table_is_the_concise_zh_table():
    assert_concise(read_text(ROOT_README_ZH), read_text(TABLE_ZH), CONCISE_LEFT_OUT_ZH)


# A number as written: optional sign (the tables write minus as −), digits with thousands commas (a comma only
# before three digits, so the comma after "1,386," in a list is not part of the number), optional decimals.
NUMBER = re.compile(r"[+\-−]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|[+\-−]?\d+(?:\.\d+)?")
LINK_TARGET = re.compile(r"\]\(([^)]+)\)")


@pytest.mark.parametrize("english, chinese", [(ROOT_README, ROOT_README_ZH), (TABLE, TABLE_ZH)])
def test_zh_tables_match_the_english(english, chinese):
    en, zh = table_rows(read_text(english)), table_rows(read_text(chinese))
    assert len(zh) == len(en)
    for en_row, zh_row in zip(en, zh):
        assert len(zh_row) == len(en_row), (en_row[0], zh_row[0])
        for en_cell, zh_cell in zip(en_row, zh_row):
            assert NUMBER.findall(zh_cell) == NUMBER.findall(en_cell), (en_cell, zh_cell)
            assert LINK_TARGET.findall(zh_cell) == LINK_TARGET.findall(en_cell), (en_cell, zh_cell)


LANGUAGE_LINES = {
    ROOT_README: "English | [简体中文](README.md)",
    TABLE: "English | [简体中文](README.zh-CN.md)",
    ROOT_README_ZH: "[English](README.en.md) | 简体中文",
    TABLE_ZH: "[English](README.md) | 简体中文",
}


@pytest.mark.parametrize("path", list(LANGUAGE_LINES))
def test_readme_language_links(path):
    first = read_text(path).splitlines()[0]
    assert first == LANGUAGE_LINES[path]
    for target in LINK_TARGET.findall(first):
        assert os.path.isfile(os.path.join(os.path.dirname(path), target)), target


FULL_WIDTH_PUNCTUATION = "：。，；）"


def unclosed_bold(text):
    """Bold spans that end in full-width punctuation right before a character that is neither a space nor
    punctuation. CommonMark doesn't close such bold, so both pairs of asterisks show; the punctuation belongs after
    the closing ** (**问题**：, not **问题：**). Punctuation after the ** closes it (**环绕顺序（正面）**：).
    The asterisks of each line are paired in order, opening then closing, as the bold spans are written."""
    found = []
    for line in text.splitlines():
        marks = [m.start() for m in re.finditer(r"\*\*", line)]
        for start, end in zip(marks[0::2], marks[1::2]):
            after = line[end + 2:end + 3]
            if (line[end - 1] in FULL_WIDTH_PUNCTUATION and after and not after.isspace()
                    and not unicodedata.category(after).startswith("P")):
                found.append(line[start:end + 2])
    return found


def test_unclosed_bold_finds_the_closing_case_only():
    assert unclosed_bold("**问题：**OpenGL") == ["**问题：**"]
    assert unclosed_bold("**问题**：OpenGL。**游戏内**：凹陷。") == []
    assert unclosed_bold("**Terms.** U and V") == []
    assert unclosed_bold("**环绕顺序（正面）**：用常规叉积") == []


@pytest.mark.parametrize("path", [ROOT_README_ZH, TABLE_ZH])
def test_zh_bold_labels_render(path):
    found = unclosed_bold(read_text(path))
    assert not found, f"{len(found)} bold label(s) that don't render, first {found[0] if found else ''}"


def test_tangent_numbers_in_the_table(table):
    rows = read_csv("tangent_frames.csv")
    total = lambda column, cloth: sum(int(row[column]) for row in rows if row["cloth_material_file"] == cloth)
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
    rows = read_csv("handedness.csv")
    testable = [row for row in rows if row["testable"] == "yes"]
    left = [row for row in testable if row["handedness"] == "left"
            and float(row["head_above_foot_y"]) > 0 and float(row["toe_ahead_of_foot_z"]) < 0
            and int(row["left_pairs_at_plus_x"]) == len(row["left_pairs"].split())]
    pairs = {len(row["left_pairs"].split()) for row in testable}
    untestable = [row for row in rows if row["testable"] == "no"]
    assert all(row["part"].upper().startswith("FC_") or row["part"] == "c0000" for row in rows)
    assert "c0000" in {row["part"] for row in testable}
    assert len(pairs) == 1 and len(untestable) == 1
    assert f"{len(left)} of {len(testable)} testable models (files used: the face parts FC_* and c0000)" in table
    assert f"{testable[0]['left_pairs_at_plus_x']} of {pairs.pop()} left bones at +X" in table
    missing = untestable[0]["missing_bones"].replace(" switched off", "").split("; ")
    assert f"{untestable[0]['part']} not testable ({' and '.join(missing)} switched off)" in table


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
    assert (f"(0, 0, 0, 0) in {common('0 0 0 0'):,} meshes, (−1, −1, −1, −1) in {common('-1 -1 -1 -1'):,}, "
            f"(1, −1, −1, −1) in {common('1 -1 -1 -1'):,}") in table
