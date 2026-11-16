"""
The committed results as CSV files for a spreadsheet: one row per normal map
for the layout check, one row per mesh for the tangent-frame survey (and, once
it has run, the winding survey).

Run ``python -m checks.to_csv`` to rewrite the CSV files in
``docs/er_conventions/`` from the JSON files in ``results/``.
"""

import csv
import os

from checks import frame_survey, layout

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_DIR = os.path.join(REPO, "docs", "er_conventions")

LAYOUT_COLUMNS = ("file", "prefix", "width", "height", "outcome", "directx_correlation", "swapped_correlation",
                  "tiles_directx_plus", "tiles_directx_minus", "tiles_swapped_plus", "tiles_swapped_minus",
                  "tiles_skipped")
FRAME_COLUMNS = ("part", "mesh", "material", "material_file", "cloth_name", "corners",
                 "w_rule_held_mirrored", "corners_mirrored", "w_rule_held_unmirrored", "corners_unmirrored",
                 "behaviour_on_mirrored")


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
        Values in the order of ``FRAME_COLUMNS``; the behaviour is empty for a
        mesh without mirrored corners.
    """
    rows = []
    for part in sorted(parts, key=lambda p: p["name"].lower()):
        for mesh in part["meshes"]:
            held_mirrored, mirrored = mesh["held"]["+"]
            held_unmirrored, unmirrored = mesh["held"]["-"]
            rows.append((part["name"], mesh["index"], mesh["material"], mesh.get("mtd", ""),
                         "yes" if frame_survey.is_cloth(mesh["material"]) else "no", mesh["corners"],
                         held_mirrored, mirrored, held_unmirrored, unmirrored,
                         frame_survey.mesh_behaviour(mesh) or ""))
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
                                ("tangent_frames.csv", FRAME_COLUMNS, frame_rows(frame_survey.load()))):
        path = os.path.join(folder, name)
        write_csv(path, columns, rows)
        written.append(path)
    return written


if __name__ == "__main__":
    for written_path in main():
        print("written", os.path.relpath(written_path, REPO))
