import json
from pathlib import Path

from core.state_migrations import scrub_tokens_in_repo_profiles


def test_scrub_tokens_in_profiles_and_state(tmp_path: Path):
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    backups = tmp_path / "backups"
    state_file = tmp_path / "pot_server_gui_state.json"
    state_file.write_text(
        json.dumps(
            {
                "auth_token": "abc",
                "rcon_password": "secret-rcon",
                "database_cache_password": "secret-cache",
                "server_name": "x",
            }
        ),
        encoding="utf-8",
    )
    (profiles / "default.json").write_text(
        json.dumps(
            {
                "metadata": {},
                "config": {
                    "auth_token": "xyz",
                    "rcon_password": "secret-rcon",
                    "database_cache_password": "secret-cache",
                    "port": 7777,
                },
            }
        ),
        encoding="utf-8",
    )

    report = scrub_tokens_in_repo_profiles(profiles, state_file, backups)
    assert len(report["changed_files"]) == 2
    assert report["backup_dir"]
    state_payload = json.loads(state_file.read_text(encoding="utf-8"))
    profile_payload = json.loads(
        (profiles / "default.json").read_text(encoding="utf-8")
    )
    assert state_payload["auth_token"] == ""
    assert state_payload["rcon_password"] == ""
    assert state_payload["database_cache_password"] == ""
    assert profile_payload["config"]["auth_token"] == ""
    assert profile_payload["config"]["rcon_password"] == ""
    assert profile_payload["config"]["database_cache_password"] == ""
