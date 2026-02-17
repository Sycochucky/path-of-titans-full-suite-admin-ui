from core.command_builder import build_server_command, build_update_command, resolve_token_for_command
from core.config_model import ServerConfig


def test_update_command_env_only_omits_auth_flag():
    cfg = ServerConfig()
    cmd = build_update_command(cfg, "token-value", use_env_only=True)
    assert "--auth-token" not in cmd


def test_server_command_can_omit_auth_flag():
    cfg = ServerConfig()
    cmd = build_server_command(cfg, "token-value", include_auth_arg=False)
    assert all(not part.lower().startswith("-authtoken=") for part in cmd)
    assert cmd[1] == (cfg.server_map or "Gondwa")


def test_server_command_defaults_map_when_blank():
    cfg = ServerConfig(server_map="")
    cmd = build_server_command(cfg, "token-value", include_auth_arg=False)
    assert cmd[1] == "Gondwa"


def test_update_command_uses_install_dir_for_executable():
    cfg = ServerConfig(install_dir=r"D:\PoT-Server")
    cmd = build_update_command(cfg, "token-value", use_env_only=True)
    norm = cmd[0].replace("/", "\\").lower()
    assert norm.endswith(r"\pot-server\alderongamescmd-win64.exe")


def test_server_command_adds_rcon_flags_when_password_set():
    cfg = ServerConfig(rcon_password="secret", rcon_port=28015)
    cmd = build_server_command(cfg, "token-value", include_auth_arg=False)
    assert "-RconPassword=secret" in cmd
    assert "-RconPort=28015" in cmd


def test_resolve_token_for_command_delegates_to_security_resolver(monkeypatch):
    monkeypatch.setattr("core.command_builder.resolve_auth_token", lambda _ui: "from-resolver")
    assert resolve_token_for_command("") == "from-resolver"
