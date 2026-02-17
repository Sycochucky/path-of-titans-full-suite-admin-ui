import json
from pathlib import Path

import pytest

from core.database_manager import (
    apply_guided_edit,
    backup_json_file,
    discover_local_json_records,
    inspect_remote_database_config,
)
from core.config_model import ServerConfig


def test_discover_local_json_records_finds_saved_database_files(tmp_path):
    db_dir = tmp_path / "PathOfTitans" / "Saved" / "Database"
    db_dir.mkdir(parents=True, exist_ok=True)
    target = db_dir / "player.json"
    target.write_text("{}", encoding="utf-8")
    found = discover_local_json_records(str(tmp_path))
    assert target in found


def test_apply_guided_edit_updates_marks_and_growth_and_creates_backup(tmp_path):
    target = tmp_path / "char.json"
    target.write_text(json.dumps({"character": {"marks": 10, "growth": 0.2}}), encoding="utf-8")
    result = apply_guided_edit(target, marks=123, growth=0.6)
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["character"]["marks"] == 123
    assert payload["character"]["growth"] == pytest.approx(0.6)
    assert Path(result["backup_path"]).exists()


def test_backup_json_file_creates_backup_artifact(tmp_path):
    target = tmp_path / "x.json"
    target.write_text("{}", encoding="utf-8")
    backup = backup_json_file(target)
    assert backup.exists()


def test_inspect_remote_database_config_reports_missing_required_values():
    cfg = ServerConfig(database="Remote", database_cache_host="", database_cache_password="")
    lines = inspect_remote_database_config(cfg, {})
    assert any("Missing DatabaseCache host" in line for line in lines)
    assert any("Missing DatabaseCache password" in line for line in lines)
