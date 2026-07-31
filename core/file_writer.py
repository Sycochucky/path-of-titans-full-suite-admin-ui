from __future__ import annotations

from dataclasses import asdict
from difflib import unified_diff
from pathlib import Path

from core.config_model import ServerConfig

SERVER_EXE_NAME = "PathOfTitansServer-Win64-Shipping.exe"


def bool_to_ini(value: bool) -> str:
    return "true" if value else "false"


def cfg_dir(cfg: ServerConfig) -> Path:
    return Path(cfg.install_dir) / "PathOfTitans" / "Saved" / "Config" / "WindowsServer"


def saved_dir(cfg: ServerConfig) -> Path:
    return Path(cfg.install_dir) / "PathOfTitans" / "Saved"


def parse_mod_ids(mods_text: str) -> list[str]:
    out: list[str] = []
    seen = set()
    for raw in mods_text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        candidate = line.split("|", 1)[1].strip() if "|" in line else line
        if candidate.startswith("UGC_") and candidate not in seen:
            seen.add(candidate)
            out.append(candidate)
    return out


def parse_extra_ini_lines(raw_text: str) -> list[str]:
    lines: list[str] = []
    for raw in (raw_text or "").splitlines():
        line = raw.strip()
        if not line or line.startswith(";") or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            continue
        lines.append(line)
    return lines


def build_game_ini(cfg: ServerConfig) -> str:
    session_lines = [
        "[/Script/PathOfTitans.IGameSession]",
        f"ServerName={cfg.server_name}",
        f"MaxPlayers={cfg.max_players}",
        f"ServerPassword={cfg.server_password}",
        f"ServerDiscord={cfg.server_discord}",
        f"bServerAllowChat={bool_to_ini(cfg.server_allow_chat)}",
        f"bServerNameTags={bool_to_ini(cfg.server_name_tags)}",
        f"bServerFish={bool_to_ini(cfg.server_fish)}",
        f"bServerWaterQualitySystem={bool_to_ini(cfg.server_water_quality_system)}",
        f"bServerWaystones={bool_to_ini(cfg.server_waystones)}",
        f"bServerHomeCaves={bool_to_ini(cfg.server_home_caves)}",
        f"bServerWellRestedBuff={bool_to_ini(cfg.server_well_rested_buff)}",
        f"bServerFallDamage={bool_to_ini(cfg.fall_damage)}",
        f"bServerGrowth={bool_to_ini(cfg.growth)}",
        f"GlobalPassiveGrowthPerMinute={cfg.passive_growth_per_min}",
        f"QuestGrowthMultiplier={cfg.quest_growth_multiplier}",
        f"QuestMarksMultiplier={cfg.quest_marks_multiplier}",
        f"MinGrowthAfterDeath={cfg.min_growth_after_death}",
        f"bLoseQuestsOnDeath={bool_to_ini(cfg.lose_quests_on_death)}",
        f"bServerAllowMap={bool_to_ini(cfg.allow_map)}",
        f"bServerAllowMinimap={bool_to_ini(cfg.allow_minimap)}",
        f"bServerAllow3DMapMarkers={bool_to_ini(cfg.allow_3d_map_markers)}",
        f"bServerCombatTimerAppliesToGroup={bool_to_ini(cfg.combat_timer_applies_group)}",
        f'CurveOverrides=(CurveName="Global.InCombatDuration",Values=({cfg.in_combat_duration}))',
        f"bServerGlobalChat={bool_to_ini(cfg.global_chat)}",
        f"bServerAutoRestart={bool_to_ini(cfg.auto_restart)}",
        f"ServerDeadBodyTime={cfg.server_dead_body_time}",
        f"ServerRespawnTime={cfg.server_respawn_time}",
        f"ServerFootprintLifetime={cfg.server_footprint_lifetime}",
    ]
    if cfg.server_map:
        session_lines.append(f"ServerMap={cfg.server_map}")
    session_lines.extend(parse_extra_ini_lines(cfg.extra_igamesession_ini))

    mode_lines = [
        "[/Script/PathOfTitans.IGameMode]",
        f"ServerStartingTime={cfg.start_time}",
        f"bServerDynamicTimeOfDay={bool_to_ini(cfg.dynamic_tod)}",
        f"ServerDayLength={cfg.day_length}",
        f"ServerNightLength={cfg.night_length}",
        f"MaxGroupSize={cfg.max_group_size}",
        f"MaxGroupLeaderCommunicationDistance={cfg.max_group_leader_communication_distance}",
        f"bServerRestrictCarnivoreGrouping={bool_to_ini(cfg.restrict_carn_group)}",
        f"bServerRestrictHerbivoreGrouping={bool_to_ini(cfg.restrict_herb_group)}",
    ]
    mode_lines.extend(parse_extra_ini_lines(cfg.extra_igamemode_ini))

    lines = session_lines + [""] + mode_lines
    lines.extend(
        [
            "",
            "[BattlEye]",
            f"bEnabled={bool_to_ini(cfg.battl_eye)}",
            "",
        ]
    )
    return "\n".join(lines) + "\n"


def build_gameusersettings_ini(cfg: ServerConfig) -> str:
    ids = parse_mod_ids(cfg.mods_text)
    lines = ["[PathOfTitans.Mods]"] + [f'EnabledMods="{i}"' for i in ids] + [""]
    return "\n".join(lines) + "\n"


def build_update_bat(cfg: ServerConfig) -> str:
    return "\n".join(
        [
            "@echo off",
            f"SET BETA_BRANCH={cfg.beta_branch}",
            f"SET INSTALL_DIR={cfg.install_dir}",
            'IF "%AG_AUTH_TOKEN%"=="" (',
            "  echo ERROR: AG_AUTH_TOKEN is not set.",
            "  echo Set it from the app: Quick Start - Save Token To Env",
            "  pause",
            "  exit /b 1",
            ")",
            'IF NOT EXIST "%INSTALL_DIR%\\AlderonGamesCmd-Win64.exe" (',
            "  echo ERROR: Updater executable missing in install directory.",
            "  pause",
            "  exit /b 1",
            ")",
            "",
            '"%INSTALL_DIR%\\AlderonGamesCmd-Win64.exe" --game path-of-titans --server true --beta-branch %BETA_BRANCH% --install-dir %INSTALL_DIR%',
            "pause",
            "",
        ]
    )


def build_start_bat(cfg: ServerConfig) -> str:
    cmd = (
        rf"%INSTALL_DIR%\PathOfTitans\Binaries\Win64\PathOfTitansServer-Win64-Shipping.exe "
        rf"%SERVER_MAP% -Port={cfg.port} -BranchKey=%BETA_BRANCH% -log "
        rf"-ServerGUID=%SERVER_GUID% -Database=%DATABASE% %RCON_ARGS%"
    )
    if cfg.extra_launch_args:
        cmd += f" {cfg.extra_launch_args}"
    return "\n".join(
        [
            "@echo off",
            f"SET BETA_BRANCH={cfg.beta_branch}",
            f"SET INSTALL_DIR={cfg.install_dir}",
            f"SET SERVER_GUID={cfg.server_guid}",
            f"SET SERVER_MAP={(str(cfg.server_map).strip() or 'Gondwa')}",
            f"SET DATABASE={cfg.database}",
            f"SET RCON_PORT={cfg.rcon_port}",
            f"SET RCON_PASSWORD={cfg.rcon_password}",
            "SET RCON_ARGS=",
            'IF NOT "%RCON_PASSWORD%"=="" SET RCON_ARGS=-RconPassword=%RCON_PASSWORD% -RconPort=%RCON_PORT%',
            'IF "%AG_AUTH_TOKEN%"=="" (',
            "  echo ERROR: AG_AUTH_TOKEN is not set.",
            "  echo Set it from the app: Quick Start - Save Token To Env",
            "  pause",
            "  exit /b 1",
            ")",
            "",
            cmd,
            "pause",
            "",
        ]
    )


def start_command_missing_map_url(command_line: str) -> bool:
    low = command_line.lower()
    marker = SERVER_EXE_NAME.lower()
    exe_idx = low.find(marker)
    if exe_idx < 0:
        return False
    port_idx = low.find("-port=", exe_idx + len(marker))
    if port_idx < 0:
        return False
    between = command_line[exe_idx + len(marker) : port_idx].strip()
    return between == ""


def start_bat_has_legacy_port_first_launch(text: str) -> bool:
    return any(start_command_missing_map_url(line) for line in text.splitlines())


def start_bat_needs_map_fix(path: Path) -> bool:
    if not path.exists():
        return False
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return False
    return start_bat_has_legacy_port_first_launch(text)


def write_all(cfg: ServerConfig) -> dict[str, Path]:
    install = Path(cfg.install_dir)
    install.mkdir(parents=True, exist_ok=True)
    cfg_path = cfg_dir(cfg)
    cfg_path.mkdir(parents=True, exist_ok=True)
    save_path = saved_dir(cfg)
    save_path.mkdir(parents=True, exist_ok=True)

    game_text = (
        cfg.raw_game_ini
        if (cfg.use_raw_ini and cfg.raw_game_ini.strip())
        else build_game_ini(cfg)
    )
    gus_text = (
        cfg.raw_gameusersettings_ini
        if (cfg.use_raw_ini and cfg.raw_gameusersettings_ini.strip())
        else build_gameusersettings_ini(cfg)
    )
    (cfg_path / "Game.ini").write_text(game_text.strip() + "\n", encoding="utf-8")
    (cfg_path / "GameUserSettings.ini").write_text(
        gus_text.strip() + "\n", encoding="utf-8"
    )
    (install / "Update.bat").write_text(build_update_bat(cfg), encoding="utf-8")
    (install / "Start.bat").write_text(build_start_bat(cfg), encoding="utf-8")
    (save_path / "MOTD.txt").write_text(
        (cfg.motd_text or "").strip() + "\n", encoding="utf-8"
    )
    (save_path / "Rules.txt").write_text(
        (cfg.rules_text or "").strip() + "\n", encoding="utf-8"
    )
    return {
        "game_ini": cfg_path / "Game.ini",
        "gus_ini": cfg_path / "GameUserSettings.ini",
        "start_bat": install / "Start.bat",
        "update_bat": install / "Update.bat",
        "motd": save_path / "MOTD.txt",
        "rules": save_path / "Rules.txt",
    }


def preview_diff(target: Path, pending: str) -> str:
    existing = (
        target.read_text(encoding="utf-8", errors="replace") if target.exists() else ""
    )
    diff = unified_diff(
        existing.splitlines(),
        pending.splitlines(),
        fromfile=f"{target} (current)",
        tofile=f"{target} (pending)",
        lineterm="",
    )
    return "\n".join(diff)


def snapshot_payload(cfg: ServerConfig) -> dict[str, str]:
    return {
        "Game.ini": build_game_ini(cfg),
        "GameUserSettings.ini": build_gameusersettings_ini(cfg),
        "Start.bat": build_start_bat(cfg),
        "Update.bat": build_update_bat(cfg),
        "MOTD.txt": (cfg.motd_text or "").strip() + "\n",
        "Rules.txt": (cfg.rules_text or "").strip() + "\n",
        "ConfigJSON": str(asdict(cfg)),
    }
