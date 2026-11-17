"""
The survey driver: every FLVER under one or more folders of unpacked game
files is dumped as JSON with the dumper in ``flverdump/`` and checked by one survey module, and
that module writes its results.

A survey module provides ``part_survey(name, dump)`` (the result for one part,
or None; the dump is the meshes, or the nodes when the module sets
``DUMP_MODE = "nodes"``) and ``write(parts)``. A module that sets
``FILE_PREFIXES`` (a tuple of strings) gets only the FLVERs whose file name
starts with one of them, case ignored. ``frame_survey`` is one; others are
listed in ``SURVEYS``.

Run ``python -m checks.survey <survey> <flverdump executable> <folder> [<folder> ...]``,
for example ``python -m checks.survey frames ...``. Progress is kept in
``<module>_progress.jsonl`` inside the first folder, so a stopped run resumes and
two surveys never share a progress file; each dump is deleted once surveyed.
"""

import importlib
import json
import os
import subprocess
import sys

SURVEYS = {"frames": "checks.frame_survey", "winding": "checks.winding", "handedness": "checks.handedness"}
DUMP = "survey_dump.json"


def flver_paths(folder):
    """
    Every ``.flver`` under a folder, one per file name.

    Parameters
    ----------
    folder : str

    Returns
    -------
    list of str
        Paths in sorted order (case ignored); of files with the same name, the
        first in that order.
    """
    found = []
    for root, _, names in os.walk(folder):
        found += [os.path.join(root, name) for name in names if name.lower().endswith(".flver")]
    seen, unique = set(), []
    for path in sorted(found, key=str.lower):
        name = os.path.basename(path).lower()
        if name not in seen:
            seen.add(name)
            unique.append(path)
    return unique


def survey_paths(folders, survey):
    """
    The FLVERs a survey reads.

    Parameters
    ----------
    folders : list of str
        The folders, in order.
    survey : module
        A survey module; its ``FILE_PREFIXES``, when set, limits the files.

    Returns
    -------
    list of str
        ``flver_paths`` of each folder in turn, one per file name (case
        ignored) across the folders, the first folder winning; when the
        survey sets ``FILE_PREFIXES``, only the files whose name starts with
        one of them, case ignored.
    """
    seen, paths = set(), []
    for folder in folders:
        for path in flver_paths(folder):
            name = os.path.basename(path).lower()
            if name not in seen:
                seen.add(name)
                paths.append(path)
    prefixes = tuple(prefix.lower() for prefix in getattr(survey, "FILE_PREFIXES", ()) or ())
    if prefixes:
        paths = [path for path in paths if os.path.basename(path).lower().startswith(prefixes)]
    return paths


def progress_name(survey):
    """
    The progress file of a survey module.

    Parameters
    ----------
    survey : module

    Returns
    -------
    str
        ``<last part of the module name>_progress.jsonl``.
    """
    return survey.__name__.rsplit(".", 1)[-1] + "_progress.jsonl"


def main(dumper, folders, survey):
    """
    Survey the FLVERs under one or more folders and write the survey's results.

    Parameters
    ----------
    dumper : str
        The built ``flverdump`` executable.
    folders : list of str
        Folders of unpacked game files; the progress file is kept in the
        first. Which files are read is given by ``survey_paths``.
    survey : module
        A survey module (see the module docstring).

    Returns
    -------
    list of str
        The FLVERs that could not be dumped, with the dumper's message.

    Raises
    ------
    FileNotFoundError
        When the dumper or a folder does not exist (checked before anything is written).
    """
    dumper = os.path.abspath(dumper)  # Windows does not start a relative path written with forward slashes
    if not os.path.isfile(dumper):
        raise FileNotFoundError(f"no dumper at {dumper}; build it with build_dumper.py")
    for folder in folders:
        if not os.path.isdir(folder):
            raise FileNotFoundError(f"no folder at {folder}")
    progress_path, dump_path = os.path.join(folders[0], progress_name(survey)), os.path.join(folders[0], DUMP)
    done = set()
    if os.path.exists(progress_path):
        with open(progress_path, encoding="utf-8") as file:
            done = {json.loads(line)["file"] for line in file}
    paths = survey_paths(folders, survey)
    mode = [survey.DUMP_MODE] if getattr(survey, "DUMP_MODE", None) else []
    with open(progress_path, "a", encoding="utf-8") as progress:
        for index, path in enumerate(paths, 1):
            name = os.path.splitext(os.path.basename(path))[0]
            if name in done:
                continue
            run = subprocess.run([dumper, path, dump_path] + mode, capture_output=True, text=True)
            if run.returncode != 0:
                lines = run.stderr.strip().splitlines()
                entry = {"file": name, "survey": None, "error": lines[-1] if lines else str(run.returncode)}
            else:
                with open(dump_path, encoding="utf-8") as file:
                    entry = {"file": name, "survey": survey.part_survey(name, json.load(file))}
                os.remove(dump_path)
            progress.write(json.dumps(entry) + "\n")
            progress.flush()
            if index % 100 == 0:
                print(f"{index} of {len(paths)}", flush=True)
    parts, failed = [], []
    with open(progress_path, encoding="utf-8") as file:
        for line in file:
            entry = json.loads(line)
            if entry.get("error"):
                failed.append(f"{entry['file']}: {entry['error']}")
            elif entry["survey"]:
                parts.append(entry["survey"])
    survey.write(parts)
    return failed


if __name__ == "__main__":
    module = importlib.import_module(SURVEYS[sys.argv[1]])
    for message in main(sys.argv[2], sys.argv[3:], module):
        print("not read:", message)
