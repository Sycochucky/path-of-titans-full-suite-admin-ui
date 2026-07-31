import json

from core.config_model import ServerConfig, migrate_payload, save_state


def test_migration_clears_token():
    payload = {
        "auth_token": "abc",
        "rcon_password": "secret-rcon",
        "database_cache_password": "secret-cache",
        "server_name": "x",
    }
    out = migrate_payload(payload)
    assert out["auth_token"] == ""
    assert out["rcon_password"] == ""
    assert out["database_cache_password"] == ""
    assert out["server_name"] == "x"
    assert out["schema_version"] >= 1
    assert out["unsafe_lock_policy"] == "crash_gated"
    assert out["map_url_policy"] == "crash_gated"
    assert out["auto_heal_write_policy"] == "write_once_backup_once"
    assert out["mcrcon_auto_manage"] is True
    assert out["database_cache_port"] == 6379
    assert out["rcon_timeout_sec"] == 5


def test_save_state_scrubs_persisted_secrets(tmp_path):
    path = tmp_path / "state.json"
    cfg = ServerConfig(
        auth_token="token",
        rcon_password="secret-rcon",
        database_cache_password="secret-cache",
    )
    save_state(path, cfg)
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["auth_token"] == ""
    assert payload["rcon_password"] == ""
    assert payload["database_cache_password"] == ""
