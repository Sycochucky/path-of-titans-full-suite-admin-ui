from core.config_model import ServerConfig
from core.file_writer import build_game_ini


def test_raw_override_precedence_marker():
    cfg = ServerConfig()
    cfg.raw_game_ini = "[/Script/PathOfTitans.IGameSession]\nServerName=RAW\n"
    cfg.use_raw_ini = True
    generated = build_game_ini(cfg)
    assert "ServerName=" in generated
    assert "RAW" in cfg.raw_game_ini

