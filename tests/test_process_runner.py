from pathlib import Path

from core.process_runner import normalize_command_executable


def test_normalize_command_uses_cwd_executable(tmp_path: Path):
    exe = tmp_path / "AlderonGamesCmd-Win64.exe"
    exe.write_text("stub", encoding="utf-8")
    cmd = normalize_command_executable(["AlderonGamesCmd-Win64.exe", "--game", "path-of-titans"], tmp_path)
    assert Path(cmd[0]) == exe


def test_normalize_command_keeps_absolute_path(tmp_path: Path):
    exe = tmp_path / "PathOfTitansServer-Win64-Shipping.exe"
    exe.write_text("stub", encoding="utf-8")
    cmd = normalize_command_executable([str(exe), "-log"], tmp_path)
    assert cmd[0] == str(exe)
