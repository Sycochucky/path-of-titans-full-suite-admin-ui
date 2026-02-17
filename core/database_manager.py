from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping


def discover_local_json_records(install_dir: str) -> list[Path]:
    install = Path(install_dir).expanduser()
    roots = [
        install / "PathOfTitans" / "Saved" / "Database",
        install / "PathOfTitans" / "Saved",
    ]
    found: list[Path] = []
    seen: set[str] = set()
    for root in roots:
        if not root.exists():
            continue
        for path in root.rglob("*.json"):
            key = str(path.resolve()).lower()
            if key in seen:
                continue
            seen.add(key)
            found.append(path)
    return sorted(found)


def load_json_record(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def backup_json_file(path: Path, backup_root: Path | None = None) -> Path:
    backup_dir = backup_root or (path.parent / "backups")
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = backup_dir / f"{path.stem}.{stamp}.bak{path.suffix}"
    shutil.copy2(path, target)
    return target


def apply_guided_edit(path: Path, marks: int | None = None, growth: float | None = None) -> dict[str, Any]:
    payload = load_json_record(path)
    if not isinstance(payload, (dict, list)):
        raise ValueError("Expected JSON object/array payload.")

    changes: dict[str, Any] = {}
    if marks is not None:
        if marks < 0:
            raise ValueError("Marks must be >= 0.")
        changed = _set_first_number_field(payload, ["marks", "Mark", "currency", "coins"], float(marks))
        if not changed:
            raise ValueError("No marks-like field found in selected JSON record.")
        changes["marks"] = marks
    if growth is not None:
        if growth < 0.0 or growth > 1.0:
            raise ValueError("Growth must be between 0.0 and 1.0.")
        changed = _set_first_number_field(payload, ["growth", "Growth", "progress"], float(growth))
        if not changed:
            raise ValueError("No growth-like field found in selected JSON record.")
        changes["growth"] = growth
    if not changes:
        raise ValueError("No guided edit values were provided.")

    backup_path = backup_json_file(path)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return {"backup_path": str(backup_path), "changes": changes}


def inspect_remote_database_config(cfg: Any, env: Mapping[str, str] | None = None) -> list[str]:
    environment = dict(env or {})
    host = str(getattr(cfg, "database_cache_host", "") or "").strip()
    password = str(getattr(cfg, "database_cache_password", "") or "").strip()
    port = int(getattr(cfg, "database_cache_port", 6379) or 6379)

    messages: list[str] = []
    if str(getattr(cfg, "database", "Local")).strip().lower() != "remote":
        messages.append("Database mode is Local. Remote diagnostics skipped.")
        return messages

    if not host:
        messages.append("Missing DatabaseCache host in settings.")
    else:
        messages.append(f"DatabaseCache host configured: {host}")
    if not password and not environment.get("DATABASECACHE_PASSWORD", "").strip():
        messages.append("Missing DatabaseCache password in settings/environment.")
    else:
        messages.append("DatabaseCache password appears configured.")
    if port < 1 or port > 65535:
        messages.append(f"DatabaseCache port out of range: {port}")
    else:
        messages.append(f"DatabaseCache port configured: {port}")
    messages.append("Remote database writes are intentionally disabled in this UI.")
    return messages


def _set_first_number_field(payload: Any, candidate_keys: list[str], value: float) -> bool:
    if isinstance(payload, dict):
        for key, current in payload.items():
            if key in candidate_keys and isinstance(current, (int, float)):
                payload[key] = int(value) if isinstance(current, int) else float(value)
                return True
        for current in payload.values():
            if _set_first_number_field(current, candidate_keys, value):
                return True
    elif isinstance(payload, list):
        for current in payload:
            if _set_first_number_field(current, candidate_keys, value):
                return True
    return False
