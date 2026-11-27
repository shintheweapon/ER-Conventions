"""The built dumper writes floats so that Python reads back exactly the stored value (rules: numbers between programs)."""

import json
import os
import struct
import subprocess

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMPER = os.path.join(REPO, "flverdump", "bin", "Release", "net9.0", "flverdump.exe")
FIXTURE = os.path.join(REPO, "tests", "data", "float_roundtrip.flver")


def float32(value):
    """The exact value of the 32-bit float nearest to ``value``, as a Python float."""
    return struct.unpack("<f", struct.pack("<f", value))[0]


@pytest.mark.skipif(not os.path.isfile(DUMPER), reason="the dumper isn't built (build_dumper.py)")
def test_floats_read_back_exactly(tmp_path):
    out = tmp_path / "dump.json"
    subprocess.run([DUMPER, FIXTURE, str(out)], check=True, capture_output=True)
    vertex = json.loads(out.read_text(encoding="utf-8"))[0]["vertices"][0]
    # 0.1f is 0.10000000149011612; written as "0.1" it would read back as the double 0.1, a different value.
    assert vertex["p"][0] == float32(0.1) != 0.1
    # 0.7314453125 is exact in float32; written as "0.7314453" it would read back as 0.73144529999999996...
    assert vertex["uv"][0][0] == 0.7314453125
    assert float("0.7314453") != 0.7314453125
