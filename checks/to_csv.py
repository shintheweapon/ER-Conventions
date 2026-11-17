"""
The committed results as CSV files for a spreadsheet: one row per normal map
for the layout check, one row per mesh for the tangent-frame and winding
surveys, and one row per part for the handedness survey.

Run ``python -m checks.to_csv`` to rewrite the CSV files in
``docs/er_conventions/`` from the JSON files in ``results/``.
"""

import csv
import os

from checks import frame_survey, handedness, layout, winding

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_DIR = os.path.join(REPO, "docs", "er_conventions")

LAYOUT_COLUMNS = ("file", "prefix", "width", "height", "outcome", "directx_correlation", "swapped_correlation",
                  "tiles_directx_plus", "tiles_directx_minus", "tiles_swapped_plus", "tiles_swapped_minus",
                  "tiles_skipped")
FRAME_COLUMNS = ("part", "mesh", "material", "material_file", "cloth_material_file", "corners",
                 "w_rule_held_mirrored", "corners_mirrored", "w_rule_held_unmirrored", "corners_unmirrored",
                 "behaviour_on_mirrored")
KINDS = [(lod, blur) for blur in (False, True) for lod in (0, 1, 2)]
WINDING_COLUMNS = (("part", "mesh", "material", "material_file", "use_bone_weights", "cull")
                   + tuple(f"{'mb_' if blur else ''}lod{lod}_{count}" for lod, blur in KINDS
                           for count in ("with", "against", "skipped"))
                   + ("bitangent_most_common", "bitangent_values", "normal_w_min", "normal_w_max", "normal_w_values"))
HANDEDNESS_COLUMNS = ("part", "testable", "missing_bones", "head_above_foot_y", "toe_ahead_of_foot_z",
                      "left_pairs_at_plus_x", "left_pairs", "handedness")


def layout_rows(maps):
    """
    One row per normal map.

    Parameters
    ----------
    maps : list of dict
        The ``maps`` of ``results/integrability_maps.json``.

    Returns
    -------
    list of tuple
        Values in the order of ``LAYOUT_COLUMNS``; correlations are empty for
        untestable maps.
    """
    rows = []
    for entry in sorted(maps, key=lambda e: e["name"].lower()):
        tiles = entry["tiles"]
        rows.append((entry["name"], layout.prefix(entry["name"]), entry["width"], entry["height"], entry["outcome"],
                     "" if entry["directx"] is None else entry["directx"],
                     "" if entry["swapped"] is None else entry["swapped"],
                     tiles["directx+"], tiles["directx-"], tiles["swapped+"], tiles["swapped-"], tiles["skipped"]))
    return rows


def frame_rows(parts):
    """
    One row per surveyed mesh.

    The tangent-frame survey splits corners by the sign of d; with the game's
    winding, d > 0 marks mirrored islands and d < 0 unmirrored ones, so the
    columns say "mirrored" and "unmirrored".

    Parameters
    ----------
    parts : list of dict
        The parts of ``results/frame_survey.json``.

    Returns
    -------
    list of tuple
        Values in the order of ``FRAME_COLUMNS``; ``cloth_material_file`` is
        "yes" when the material file name contains "_cloth"
        (``frame_survey.is_cloth``);
        the behaviour is empty for a mesh without mirrored corners.
    """
    rows = []
    for part in sorted(parts, key=lambda p: p["name"].lower()):
        for mesh in part["meshes"]:
            held_mirrored, mirrored = mesh["held"]["+"]
            held_unmirrored, unmirrored = mesh["held"]["-"]
            rows.append((part["name"], mesh["index"], mesh["material"], mesh.get("mtd", ""),
                         "yes" if frame_survey.is_cloth(mesh.get("mtd", "")) else "no", mesh["corners"],
                         held_mirrored, mirrored, held_unmirrored, unmirrored,
                         frame_survey.mesh_behaviour(mesh) or ""))
    return rows


def winding_rows(parts):
    """
    One row per surveyed mesh.

    Parameters
    ----------
    parts : list of dict
        The parts of ``results/winding_survey.json``.

    Returns
    -------
    list of tuple
        Values in the order of ``WINDING_COLUMNS``. Face sets of the same
        kind (level of detail and motion blur) are added together; a kind the
        mesh lacks is left empty. ``cull`` is "yes" or "no" when all the
        mesh's face sets agree, "mixed" otherwise. The most common Bitangent
        value is written as ``x y z w``.
    """
    rows = []
    for part in sorted(parts, key=lambda p: p["name"].lower()):
        for mesh in part["meshes"]:
            culls = {fs["cull"] for fs in mesh["face_sets"]}
            cull = "mixed" if len(culls) > 1 else ("yes" if culls == {True} else "no")
            counts = []
            for lod, blur in KINDS:
                sets = [fs for fs in mesh["face_sets"] if fs["lod"] == lod and fs["motion_blur"] == blur]
                counts += [sum(fs[key] for fs in sets) if sets else "" for key in ("with", "against", "skipped")]
            common = mesh["bitangents"][0][0] if mesh["bitangents"] else None
            normal_w = mesh["normal_w"] or ["", "", ""]
            rows.append((part["name"], mesh["index"], mesh["material"], mesh["mtd"],
                         "yes" if mesh["use_bone_weights"] else "no", cull, *counts,
                         "" if common is None else " ".join(f"{x:g}" for x in common), mesh["bitangent_values"],
                         *normal_w))
    return rows


def handedness_rows(parts):
    """
    One row per part.

    Parameters
    ----------
    parts : list of dict
        The parts of ``results/handedness_survey.json``.

    Returns
    -------
    list of tuple
        Values in the order of ``HANDEDNESS_COLUMNS``. ``left_pairs`` lists
        each bone pair with its L x minus R x; a part that is not testable
        names its missing bones (separated by "; ") and leaves the
        measurements empty.
    """
    rows = []
    for part in sorted(parts, key=lambda p: p["name"].lower()):
        if not part["testable"]:
            rows.append((part["name"], "no", "; ".join(part["missing"]), "", "", "", "", ""))
            continue
        pairs = part["left_pairs"]
        rows.append((part["name"], "yes", "", round(part["up_y"], 4), round(part["forward_z"], 4),
                     sum(d > 0 for d in pairs.values()), " ".join(f"{name}={d:.4f}" for name, d in pairs.items()),
                     part["handedness"] or ""))
    return rows


def write_csv(path, columns, rows):
    """
    Write one CSV file: a header row, then the rows; UTF-8, comma-separated.

    Parameters
    ----------
    path : str
    columns : sequence of str
    rows : sequence of tuple
    """
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def main(folder=CSV_DIR):
    """
    Rewrite the CSV files from the committed results.

    Parameters
    ----------
    folder : str
        Where to write them.

    Returns
    -------
    list of str
        The files written.
    """
    written = []
    for name, columns, rows in (("layout_maps.csv", LAYOUT_COLUMNS, layout_rows(layout.load()["maps"])),
                                ("tangent_frames.csv", FRAME_COLUMNS, frame_rows(frame_survey.load())),
                                ("winding.csv", WINDING_COLUMNS, winding_rows(winding.load())),
                                ("handedness.csv", HANDEDNESS_COLUMNS, handedness_rows(handedness.load()))):
        path = os.path.join(folder, name)
        write_csv(path, columns, rows)
        written.append(path)
    return written


if __name__ == "__main__":
    for written_path in main():
        print("written", os.path.relpath(written_path, REPO))
