"""build_dumper.py: reading local.txt and the build command."""

import build_dumper


def test_read_local_skips_comments_and_blank_lines(tmp_path):
    path = tmp_path / "local.txt"
    path.write_text("# where SoulsFormatsNEXT is\n\nsouls_formats = <path>/SoulsFormats.csproj \n", encoding="utf-8")
    assert build_dumper.read_local(str(path)) == {"souls_formats": "<path>/SoulsFormats.csproj"}


def test_read_local_accepts_a_byte_order_mark(tmp_path):
    path = tmp_path / "local.txt"
    path.write_text("souls_formats = S.csproj\n", encoding="utf-8-sig")
    assert build_dumper.read_local(str(path)) == {"souls_formats": "S.csproj"}


def test_build_command_names_the_project_and_release():
    command = build_dumper.build_command("S.csproj")
    assert command[:2] == ["dotnet", "build"]
    assert command[2].endswith("flverdump")
    assert command[3:] == ["-c", "Release", "-p:SoulsFormatsProject=S.csproj"]


def test_missing_local_file_is_reported(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(build_dumper, "LOCAL", str(tmp_path / "local.txt"))
    monkeypatch.setattr(build_dumper.read_local, "__defaults__", (str(tmp_path / "local.txt"),))
    assert build_dumper.main() == 1
    assert "local.txt not found" in capsys.readouterr().out
