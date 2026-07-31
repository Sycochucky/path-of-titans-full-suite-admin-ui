from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from core.config_model import (
    PERSISTED_SECRET_KEYS,
    SCHEMA_VERSION,
    migrate_payload,
    scrub_persisted_secrets,
)


def _now_stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def migrate_state(payload: dict[str, Any]) -> dict[str, Any]:
    return migrate_payload(payload)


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
    if (
        isinstance(payload, dict)
        and "config" in payload
        and isinstance(payload["config"], dict)
    ):
        cfg = payload["config"]
        changed = scrub_persisted_secrets(cfg) or changed
        cfg["schema_version"] = SCHEMA_VERSION
    elif isinstance(payload, dict):
        changed = scrub_persisted_secrets(payload) or changed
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
        has_secret = False
        if (
            isinstance(payload, dict)
            and "config" in payload
            and isinstance(payload["config"], dict)
        ):
            has_secret = any(
                bool(str(payload["config"].get(key, "") or ""))
                for key in PERSISTED_SECRET_KEYS
            )
        elif isinstance(payload, dict):
            has_secret = any(
                bool(str(payload.get(key, "") or "")) for key in PERSISTED_SECRET_KEYS
            )
        if has_secret:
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
