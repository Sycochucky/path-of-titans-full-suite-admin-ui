from __future__ import annotations

import json
import shutil
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from core.config_model import SCHEMA_VERSION, ServerConfig


def _now_stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def migrate_state(payload: dict[str, Any]) -> dict[str, Any]:
    merged = asdict(ServerConfig())
    merged.update(payload or {})
    merged["schema_version"] = SCHEMA_VERSION
    merged["auth_token"] = ""
    if not merged.get("runtime_mode"):
        merged["runtime_mode"] = "Hybrid Safe"
    if str(merged.get("unsafe_lock_policy", "")).strip() not in {"crash_gated", "immediate", "warn_only"}:
        merged["unsafe_lock_policy"] = "crash_gated"
    if str(merged.get("map_url_policy", "")).strip() not in {"crash_gated", "immediate", "warn_only"}:
        merged["map_url_policy"] = "crash_gated"
    if str(merged.get("auto_heal_write_policy", "")).strip() not in {
        "write_once_backup_once",
        "write_each_backup_once",
        "write_backup_each",
    }:
        merged["auto_heal_write_policy"] = "write_once_backup_once"
    return merged


def migrate_profile(payload: dict[str, Any]) -> dict[str, Any]:
    if "config" in payload and isinstance(payload["config"], dict):
        wrapped = dict(payload)
        wrapped["config"] = migrate_state(wrapped["config"])
        return wrapped
    return migrate_state(payload)


def _scrub_file(path: Path) -> bool:
    if not path.exists():
        return False
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return False
    changed = False
    if isinstance(payload, dict) and "config" in payload and isinstance(payload["config"], dict):
        cfg = payload["config"]
        if cfg.get("auth_token"):
            cfg["auth_token"] = ""
            changed = True
        cfg["schema_version"] = SCHEMA_VERSION
    elif isinstance(payload, dict):
        if payload.get("auth_token"):
            payload["auth_token"] = ""
            changed = True
        payload["schema_version"] = SCHEMA_VERSION
    if changed:
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return changed


def scrub_tokens_in_repo_profiles(
    profiles_dir: Path,
    state_file: Path,
    backup_root: Path | None = None,
) -> dict[str, Any]:
    report: dict[str, Any] = {"changed_files": [], "backup_dir": ""}
    candidates = [state_file] + sorted(profiles_dir.glob("*.json"))
    changed_targets: list[Path] = []
    for target in candidates:
        if not target.exists():
            continue
        try:
            payload = json.loads(target.read_text(encoding="utf-8"))
        except Exception:
            continue
        has_token = False
        if isinstance(payload, dict) and "config" in payload and isinstance(payload["config"], dict):
            has_token = bool(payload["config"].get("auth_token"))
        elif isinstance(payload, dict):
            has_token = bool(payload.get("auth_token"))
        if has_token:
            changed_targets.append(target)
    if not changed_targets:
        return report
    root = backup_root or Path("backups")
    backup_dir = root / f"migration_sanitize_{_now_stamp()}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    report["backup_dir"] = str(backup_dir)
    for target in changed_targets:
        shutil.copy2(target, backup_dir / target.name)
        if _scrub_file(target):
            report["changed_files"].append(str(target))
    return report
