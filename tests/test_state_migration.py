from core.config_model import migrate_payload


def test_migration_clears_token():
    payload = {"auth_token": "abc", "server_name": "x"}
    out = migrate_payload(payload)
    assert out["auth_token"] == ""
    assert out["server_name"] == "x"
    assert out["schema_version"] >= 1
    assert out["unsafe_lock_policy"] == "crash_gated"
    assert out["map_url_policy"] == "crash_gated"
    assert out["auto_heal_write_policy"] == "write_once_backup_once"
    assert out["mcrcon_auto_manage"] is True
    assert out["database_cache_port"] == 6379
    assert out["rcon_timeout_sec"] == 5
