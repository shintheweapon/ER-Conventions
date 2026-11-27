"""
Build the FLVER dumper in ``flverdump/`` against SoulsFormatsNEXT.

SoulsFormatsNEXT is not included here; its location differs per machine, so it
is read from ``local.txt`` next to this script (git-ignored), one line:

    souls_formats = <path to SoulsFormatsNEXT>/SoulsFormats/SoulsFormats.csproj

Run ``python build_dumper.py``; it runs ``dotnet build`` in Release and prints
where the executable is.
"""

import os
import subprocess
import sys

REPO = os.path.dirname(os.path.abspath(__file__))
LOCAL = os.path.join(REPO, "local.txt")
DUMPER = os.path.join(REPO, "flverdump", "bin", "Release", "net9.0", "flverdump.exe")


def read_local(path=LOCAL):
    """
    The settings in ``local.txt``.

    Parameters
    ----------
    path : str

    Returns
    -------
    dict
        ``name = value`` lines; blank lines and lines starting with ``#`` are
        skipped.

    Raises
    ------
    FileNotFoundError
        When the file does not exist.
    """
    settings = {}
    with open(path, encoding="utf-8-sig") as file:  # -sig: Notepad and PowerShell 5.1 may write a byte-order mark
        for line in file:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                name, value = line.split("=", 1)
                settings[name.strip()] = value.strip()
    return settings


def build_command(souls_formats):
    """
    The ``dotnet build`` command line.

    Parameters
    ----------
    souls_formats : str
        Path to SoulsFormatsNEXT's ``SoulsFormats.csproj``.

    Returns
    -------
    list of str
    """
    return ["dotnet", "build", os.path.join(REPO, "flverdump"), "-c", "Release",
            f"-p:SoulsFormatsProject={souls_formats}"]


def main():
    """
    Build the dumper.

    Returns
    -------
    int
        The exit code of ``dotnet build``, or 1 when ``local.txt`` is missing
        or names no existing project.
    """
    try:
        souls_formats = read_local().get("souls_formats", "")
    except FileNotFoundError:
        print("local.txt not found; see docs/REPRODUCE.md")
        return 1
    if not os.path.isfile(souls_formats):
        print("souls_formats in local.txt does not name an existing SoulsFormats.csproj")
        return 1
    code = subprocess.run(build_command(souls_formats)).returncode
    if code == 0:
        print("built", os.path.relpath(DUMPER, REPO))
    return code


if __name__ == "__main__":
    sys.exit(main())
