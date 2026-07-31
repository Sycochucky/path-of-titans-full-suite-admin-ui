from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 4
PERSISTED_SECRET_KEYS = (
    "auth_token",
    "rcon_password",
    "database_cache_password",
)


@dataclass
class ConfigKeyDefinition:
    key: str
    section: str
    label: str
    key_type: str
    default: Any
    ui_control: str
    description: str
    min_value: float | None = None
    max_value: float | None = None
    enum_values: list[str] = field(default_factory=list)


@dataclass
class ProfileMetadata:
    created_at: str
    updated_at: str
    template_origin: str
    ui_mode: str
    last_runtime_mode: str


@dataclass
class ServerConfig:
    schema_version: int = SCHEMA_VERSION
    install_dir: str = r"D:\PoT-Server"
    beta_branch: str = "production"
    auth_token: str = ""
    server_guid: str = ""
    database: str = "Local"
    port: int = 7777
    extra_launch_args: str = ""
    server_name: str = "My_Realistic_PvP"
    server_password: str = ""
    server_discord: str = ""
    max_players: int = 100
    server_map: str = "Gondwa"
    server_allow_chat: bool = True
    server_name_tags: bool = False
    server_waystones: bool = True
    server_home_caves: bool = True
    server_well_rested_buff: bool = True
    server_fish: bool = True
    server_water_quality_system: bool = True
    battl_eye: bool = True
    fall_damage: bool = True
    growth: bool = True
    passive_growth_per_min: float = 0.0035
    quest_growth_multiplier: float = 0.60
    quest_marks_multiplier: float = 4.0
    min_growth_after_death: float = 0.60
    lose_quests_on_death: bool = True
    allow_map: bool = True
    allow_minimap: bool = False
    allow_3d_map_markers: bool = False
    combat_timer_applies_group: bool = True
    in_combat_duration: int = 90
    global_chat: bool = False
    auto_restart: bool = False
    server_dead_body_time: int = 0
    server_respawn_time: int = 45
    server_footprint_lifetime: int = 60
    start_time: int = 700
    dynamic_tod: bool = True
    day_length: int = 90
    night_length: int = 45
    max_group_size: int = 6
    max_group_leader_communication_distance: int = 50000
    restrict_carn_group: bool = True
    restrict_herb_group: bool = True
    mods_text: str = ""
    motd_text: str = ""
    rules_text: str = ""
    restart_task_name: str = "PathOfTitans-Auto-Restart"
    restart_time: str = "05:00"
    backup_on_write: bool = True
    rcon_host: str = "127.0.0.1"
    rcon_port: int = 27015
    rcon_password: str = ""
    mcrcon_path: str = ""
    mcrcon_auto_manage: bool = True
    rcon_timeout_sec: int = 5
    rcon_last_command: str = ""
    database_cache_host: str = ""
    database_cache_port: int = 6379
    database_cache_password: str = ""
    database_player_id_filter: str = ""
    ui_mode: str = "Simple"
    use_raw_ini: bool = False
    raw_game_ini: str = ""
    raw_gameusersettings_ini: str = ""
    extra_igamesession_ini: str = ""
    extra_igamemode_ini: str = ""
    service_name: str = "PathOfTitansServer"
    nssm_path: str = ""
    service_autostart: bool = True
    service_log_dir: str = ""
    runtime_mode: str = "Hybrid Safe"
    watchdog_enabled: bool = True
    watchdog_interval_sec: int = 6
    auto_heal_max_retries: int = 2
    startup_timeout_sec: int = 90
    unsafe_lock_policy: str = "crash_gated"
    map_url_policy: str = "crash_gated"
    auto_heal_write_policy: str = "write_once_backup_once"
    backup_retention_count: int = 12
    backup_retention_days: int = 30
    last_runtime_mode: str = "manual"
    mod_catalog_url: str = ""
    log_filter: str = "All"


def scrub_persisted_secrets(payload: dict[str, Any]) -> bool:
    changed = False
    for key in PERSISTED_SECRET_KEYS:
        if key not in payload:
            continue
        if str(payload.get(key, "") or ""):
            payload[key] = ""
            changed = True
    return changed


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def migrate_payload(payload: dict[str, Any]) -> dict[str, Any]:
    merged = asdict(ServerConfig())
    merged.update(payload or {})
    # v1/v0 had no schema version and often stored auth_token in plain text.
    merged["schema_version"] = SCHEMA_VERSION
    scrub_persisted_secrets(merged)
    if not merged.get("runtime_mode"):
        merged["runtime_mode"] = "Hybrid Safe"
    if "last_runtime_mode" not in merged:
        merged["last_runtime_mode"] = "manual"
    if str(merged.get("unsafe_lock_policy", "")).strip() not in {
        "crash_gated",
        "immediate",
        "warn_only",
    }:
        merged["unsafe_lock_policy"] = "crash_gated"
    if str(merged.get("map_url_policy", "")).strip() not in {
        "crash_gated",
        "immediate",
        "warn_only",
    }:
        merged["map_url_policy"] = "crash_gated"
    if str(merged.get("auto_heal_write_policy", "")).strip() not in {
        "write_once_backup_once",
        "write_each_backup_once",
        "write_backup_each",
    }:
        merged["auto_heal_write_policy"] = "write_once_backup_once"
    if not isinstance(merged.get("mcrcon_auto_manage"), bool):
        merged["mcrcon_auto_manage"] = True
    try:
        merged["database_cache_port"] = int(
            merged.get("database_cache_port", 6379) or 6379
        )
    except Exception:
        merged["database_cache_port"] = 6379
    try:
        merged["rcon_timeout_sec"] = max(1, int(merged.get("rcon_timeout_sec", 5) or 5))
    except Exception:
        merged["rcon_timeout_sec"] = 5
    return merged


def load_state(path: Path) -> ServerConfig:
    if not path.exists():
        return ServerConfig()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        migrated = migrate_payload(payload)
        return ServerConfig(**migrated)
    except Exception:
        return ServerConfig()


def save_state(path: Path, cfg: ServerConfig) -> None:
    payload = asdict(cfg)
    payload["schema_version"] = SCHEMA_VERSION
    scrub_persisted_secrets(payload)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def validate_catalog_value(defn: ConfigKeyDefinition, value: Any) -> Any:
    if defn.key_type == "bool":
        if isinstance(value, str):
            return value.lower() in {"1", "true", "yes", "on"}
        return bool(value)
    if defn.key_type == "int":
        iv = int(value)
        if defn.min_value is not None and iv < int(defn.min_value):
            raise ValueError(f"{defn.key} below minimum")
        if defn.max_value is not None and iv > int(defn.max_value):
            raise ValueError(f"{defn.key} above maximum")
        return iv
    if defn.key_type == "float":
        fv = float(value)
        if defn.min_value is not None and fv < float(defn.min_value):
            raise ValueError(f"{defn.key} below minimum")
        if defn.max_value is not None and fv > float(defn.max_value):
            raise ValueError(f"{defn.key} above maximum")
        return fv
    if defn.key_type == "enum":
        sv = str(value)
        if defn.enum_values and sv not in defn.enum_values:
            raise ValueError(f"{defn.key} not in enum")
        return sv
    return str(value)
