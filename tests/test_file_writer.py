from core.config_model import ServerConfig
from core.file_writer import build_start_bat, start_bat_has_legacy_port_first_launch, start_command_missing_map_url


def test_build_start_bat_launches_with_server_map_before_port():
    text = build_start_bat(ServerConfig(server_map="Panjura"))
    launch_lines = [line for line in text.splitlines() if "PathOfTitansServer-Win64-Shipping.exe" in line]
    assert launch_lines, "expected server launch line in Start.bat"
    assert "%SERVER_MAP% -Port=" in launch_lines[0]


def test_start_command_missing_map_url_detects_legacy_port_first_line():
    line = (
        r"%INSTALL_DIR%\PathOfTitans\Binaries\Win64\PathOfTitansServer-Win64-Shipping.exe "
        r"-Port=7777 -BranchKey=%BETA_BRANCH% -log -ServerGUID=%SERVER_GUID% -Database=%DATABASE%"
    )
    assert start_command_missing_map_url(line) is True


def test_start_command_missing_map_url_ignores_map_first_line():
    line = (
        r"%INSTALL_DIR%\PathOfTitans\Binaries\Win64\PathOfTitansServer-Win64-Shipping.exe "
        r"%SERVER_MAP% -Port=7777 -BranchKey=%BETA_BRANCH% -log -ServerGUID=%SERVER_GUID% -Database=%DATABASE%"
    )
    assert start_command_missing_map_url(line) is False


def test_start_bat_has_legacy_port_first_launch_uses_line_scanner():
    legacy = (
        "@echo off\n"
        r"%INSTALL_DIR%\PathOfTitans\Binaries\Win64\PathOfTitansServer-Win64-Shipping.exe "
        r"-Port=7777 -BranchKey=%BETA_BRANCH%\n"
    )
    assert start_bat_has_legacy_port_first_launch(legacy) is True


def test_build_start_bat_includes_rcon_args_when_password_set():
    text = build_start_bat(ServerConfig(rcon_password="abc123", rcon_port=29015))
    assert "SET RCON_PASSWORD=abc123" in text
    assert "SET RCON_PORT=29015" in text
    assert "RCON_ARGS=-RconPassword=%RCON_PASSWORD% -RconPort=%RCON_PORT%" in text
