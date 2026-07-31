from __future__ import annotations

from dataclasses import dataclass
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import uuid
import ctypes
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import webbrowser

import customtkinter as ctk

from core.config_model import (
    ConfigKeyDefinition,
    ProfileMetadata,
    ServerConfig,
    load_state,
    migrate_payload,
    now_iso,
    save_state,
    scrub_persisted_secrets,
)
from core.command_builder import (
    build_server_command,
    build_update_command,
    resolve_token_for_command,
)
from core.diagnostics import check_port_usage, run_diagnostics
from core.database_manager import (
    apply_guided_edit,
    backup_json_file,
    discover_local_json_records,
    inspect_remote_database_config,
    load_json_record,
)
from core.file_writer import (
    build_start_bat,
    cfg_dir,
    parse_mod_ids,
    preview_diff,
    snapshot_payload,
    start_bat_needs_map_fix,
    write_all,
)
from core.health_monitor import HealthMonitor, HealthSnapshot
from core.mod_catalog import (
    ModCatalogEntry,
    catalog_categories,
    filter_entries,
    import_remote,
    load_local,
    resolve_enabled,
    save_local,
    validate_mod_id,
)
from core.mod_catalog import summarize_mod_issues
from core.process_runner import ProcessRunner
from core.recovery import RecoveryManager
from core.rcon_client import ensure_mcrcon, run_mcrcon
from core.runtime_controller import RuntimeAction, RuntimeController
from core.security import (
    is_probably_truncated_token,
    redact_sensitive,
    resolve_auth_token,
    resolve_auth_token_with_source,
    set_user_env_token,
)
from core.service_nssm import ServiceManager
from core.startup_guard import StartupGuard, stable_payload_signature
from core.state_migrations import scrub_tokens_in_repo_profiles
from core.task_scheduler import TaskScheduler
from core.ui_math import compute_slider_steps, expand_slider_bounds
from ui.layout_helpers import compute_flow_columns, flow_grid_positions
from ui.tab_names import (
    ADVANCED_TAB_NAMES,
    TAB_CONFIG_CATALOG,
    TAB_DATABASE,
    TAB_GAMEPLAY_RULES,
    TAB_LOGS_EXPORT,
    TAB_MODS,
    TAB_OPERATIONS,
    TAB_ORDER,
    TAB_PROFILES_BACKUPS,
    TAB_QUICK_START,
    TAB_RAW_INI_STUDIO,
    TAB_RCON,
    TAB_RUNTIME_CONTROL,
    TAB_SERVER_MANAGEMENT,
)
from ui.tabs import (
    build_database_tab,
    build_config_catalog_tab,
    build_gameplay_rules_tab,
    build_logs_export_tab,
    build_mods_tab,
    build_operations_tab,
    build_profiles_backups_tab,
    build_quick_start_tab,
    build_rcon_tab,
    build_raw_ini_tab,
    build_runtime_control_tab,
    build_server_management_tab,
)


STATE_FILE = Path("pot_server_gui_state.json")
PROFILES_DIR = Path("profiles")
BACKUPS_DIR = Path("backups")
MOD_PROFILES_DIR = Path("mod_profiles")
CATALOG_FILE = Path("data/config_catalog.json")
MOD_CATALOG_FILE = Path("data/mod_catalog.json")
MOD_PACKS_FILE = Path("data/mod_packs.json")
UPDATER_URL = "https://launcher-cdn.alderongames.com/AlderonGamesCmd-Win64.exe"

HYBRID_TEMPLATES = {
    "Realistic PvP Default": {
        "server_map": "Gondwa",
        "max_players": 100,
        "quest_marks_multiplier": 4.0,
        "quest_growth_multiplier": 0.60,
    },
    "Hardcore Realism": {
        "server_map": "Panjura",
        "max_players": 80,
        "quest_marks_multiplier": 2.0,
        "quest_growth_multiplier": 0.45,
        "allow_map": False,
    },
    "Arena Events": {
        "server_map": "Etis",
        "max_players": 60,
        "quest_marks_multiplier": 5.0,
        "in_combat_duration": 120,
    },
}

UI = {
    "bg": "#0b1118",
    "surface": "#111a24",
    "surface_alt": "#162231",
    "text": "#e7eef7",
    "muted": "#9fb2c8",
    "accent": "#23c483",
    "accent_2": "#4aa8ff",
    "warn": "#ffb020",
    "error": "#ff6b6b",
}

UGC_INVALID_RE = re.compile(
    r"Invalid UGCDetails for Mod Id:\s*(UGC_[A-Za-z0-9_-]+)", re.IGNORECASE
)
RCON_PRESET_COMMANDS = [
    "help",
    "listplayers",
    "listadmins",
    "save",
    "announce Server restart in 5 minutes",
    "whitelist add <AlderonId>",
    "whitelist remove <AlderonId>",
    "banplayer <AlderonId> <reason>",
    "unbanplayer <AlderonId>",
    "kickplayer <AlderonId>",
]


@dataclass
class ActionError:
    code: str
    summary: str
    next_action: str
    detail: str = ""


def choose_smart_start_path(
    service_running: bool, updater_exists: bool, server_exists: bool
) -> str:
    if service_running:
        return "service_conflict"
    if not updater_exists or not server_exists:
        return "repair_update"
    return "start"


class PotAdminApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Path of Titans Full-Suite Admin UI")
        self.geometry("1400x900")
        self.minsize(620, 760)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        self.configure(fg_color=UI["bg"])
        self.UI = UI

        PROFILES_DIR.mkdir(exist_ok=True)
        BACKUPS_DIR.mkdir(exist_ok=True)
        MOD_PROFILES_DIR.mkdir(exist_ok=True)

        self.migration_report = scrub_tokens_in_repo_profiles(
            PROFILES_DIR, STATE_FILE, BACKUPS_DIR
        )
        self.cfg = load_state(STATE_FILE)
        self.catalog = self._load_catalog()
        self.mod_catalog_entries = load_local(MOD_CATALOG_FILE)
        self.mod_pack_data = self._load_mod_packs()
        self.mod_catalog_filtered: list[ModCatalogEntry] = []

        self.vars: dict[str, tk.Variable] = {}
        self.catalog_widgets: dict[str, ctk.CTkBaseClass] = {}
        self.selected_mod_vars: dict[str, tk.BooleanVar] = {}
        self.selected_mod_ids: set[str] = set()
        self.mod_profile_var = tk.StringVar(value="default_mods")
        self.profile_var = tk.StringVar(value="default")
        self.backup_var = tk.StringVar(value="")
        self.mode_var = tk.StringVar(value=self.cfg.ui_mode or "Simple")
        self.template_var = tk.StringVar(value="Realistic PvP Default")
        self.log_filter_var = tk.StringVar(value=self.cfg.log_filter or "All")
        self.db_selected_file_var = tk.StringVar(value="(none)")
        self.db_marks_var = tk.StringVar(value="")
        self.db_growth_var = tk.StringVar(value="")
        self.db_local_files: list[Path] = []
        self.rcon_presets = list(RCON_PRESET_COMMANDS)
        self.rcon_preset_var = tk.StringVar(value=self.rcon_presets[0])

        self.status_token_var = tk.StringVar(value="Token: Missing")
        self.status_server_var = tk.StringVar(value="Server: Stopped")
        self.status_service_var = tk.StringVar(value="Service: Unknown")
        self.status_watchdog_var = tk.StringVar(value="Watchdog: Idle")
        self.status_mode_lock_var = tk.StringVar(value="Mode Lock: Clear")
        self.status_recovery_var = tk.StringVar(value="Recovery: Idle")
        self.status_write_var = tk.StringVar(value="Last Write: Never")
        self.runtime_state_var = tk.StringVar(value="State: IDLE")
        self.runtime_pid_var = tk.StringVar(value="PID: -")
        self.runtime_uptime_var = tk.StringVar(value="Uptime: 0s")
        self.runtime_health_var = tk.StringVar(value="CPU: 0% RAM: 0MB")
        self.action_summary_var = tk.StringVar(value="Ready.")
        self.action_why_var = tk.StringVar(value="")
        self.action_detail_var = tk.StringVar(value="")
        self.quick_preflight_var = tk.StringVar(
            value="Checklist: waiting for preflight"
        )
        self.show_action_details_var = tk.BooleanVar(value=False)
        self.unavailable_mod_ids: set[str] = set()
        self.mod_issues_snapshot = "Unavailable Mods: none"
        self.status_token_label = None
        self.status_server_label = None
        self.status_service_label = None
        self.status_watchdog_label = None
        self.status_mode_lock_label = None
        self.status_recovery_label = None
        self.quick_help_collapsed = False
        self.rcon_output_box = None
        self.rcon_preset_menu = None
        self.db_output_box = None
        self.db_file_menu = None

        self.log_history: list[tuple[str, str, str]] = []
        self.runtime = RuntimeController(
            max_retries=int(self.cfg.auto_heal_max_retries or 2)
        )
        self.recovery = RecoveryManager()
        self.startup_guard = StartupGuard()
        self._start_wait_token = 0
        self.scheduler = TaskScheduler()
        self.service = ServiceManager(self.cfg.nssm_path)
        self.runner = ProcessRunner(
            self._on_process_log, self._on_process_status, self._on_process_exit
        )
        self.health_monitor = HealthMonitor(
            self._on_health_snapshot,
            lambda: self.runner.pid,
            lambda: self.runtime.get_status().state,
            lambda: self.runtime.get_status().retry_count,
            lambda: self.runtime.get_status().last_error,
            interval_sec=float(self.cfg.watchdog_interval_sec or 6),
        )
        self.auto_recovery_attempted = False
        self.map_recovery_attempted = False
        self.auth_recovery_triggered = False
        self.lock_recovery_attempted = False
        self._closing = False

        self._bind_core_vars()
        self._build_shell()
        self._init_log_tags()
        self._render_catalog()
        self._push_cfg_to_ui()
        self._refresh_profiles()
        self._refresh_backups()
        self._refresh_mod_profiles()
        self.refresh_mod_catalog_view()
        self._refresh_mod_issue_summary()
        self._set_action_status("Ready.", "Use Smart Start for guided runtime flow.")
        self._refresh_status()
        self._bind_shortcuts()
        self._apply_mode()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.health_monitor.start()
        if self.migration_report.get("changed_files"):
            self.log(
                "warn",
                f"[migration] sanitized token fields in {len(self.migration_report['changed_files'])} file(s)",
            )
            self.log(
                "info",
                f"[migration] backup saved to {self.migration_report.get('backup_dir')}",
            )

    def _load_catalog(self) -> list[ConfigKeyDefinition]:
        if not CATALOG_FILE.exists():
            return []
        raw = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
        return [ConfigKeyDefinition(**item) for item in raw]

    def _load_mod_packs(self) -> dict[str, list[str]]:
        if not MOD_PACKS_FILE.exists():
            return {}
        try:
            payload = json.loads(MOD_PACKS_FILE.read_text(encoding="utf-8"))
            packs = {}
            for item in payload:
                name = str(item.get("name", "")).strip()
                mods = [
                    str(x).strip() for x in (item.get("mods") or []) if str(x).strip()
                ]
                if name:
                    packs[name] = mods
            return packs
        except Exception:
            return {}

    def _bind_flow_grid(
        self,
        parent,
        widgets: list,
        min_item_width: int = 180,
        max_columns: int = 6,
        start_row: int = 0,
    ) -> None:
        last_cols = {"value": -1}

        def render(_event=None):
            width = max(parent.winfo_width(), parent.winfo_reqwidth())
            cols = compute_flow_columns(width, min_item_width, max_columns)
            if cols == last_cols["value"]:
                return
            last_cols["value"] = cols
            for widget in widgets:
                widget.grid_forget()
            for idx, (row, col) in enumerate(flow_grid_positions(len(widgets), cols)):
                widgets[idx].grid(
                    row=start_row + row,
                    column=col,
                    sticky="ew",
                    padx=4,
                    pady=4,
                )
            for col in range(max_columns):
                parent.grid_columnconfigure(col, weight=(1 if col < cols else 0))

        parent.bind("<Configure>", render, add="+")
        self.after(0, render)

    def _bind_action_bar_layout(self, action_bar, detail_toggle) -> None:
        compact = {"value": False}

        def render(_event=None):
            width = max(action_bar.winfo_width(), action_bar.winfo_reqwidth())
            use_compact = width < 720
            if use_compact == compact["value"]:
                return
            compact["value"] = use_compact
            if use_compact:
                detail_toggle.grid(
                    row=1,
                    column=0,
                    sticky="w",
                    padx=(10, 6),
                    pady=(0, 8),
                )
            else:
                detail_toggle.grid(
                    row=0,
                    column=1,
                    sticky="e",
                    padx=(6, 10),
                    pady=8,
                )

        action_bar.bind("<Configure>", render, add="+")
        self.after(0, render)

    def _build_shell(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        top = ctk.CTkFrame(self, fg_color=UI["surface"], corner_radius=12)
        top.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))
        top.grid_columnconfigure(0, weight=1)

        controls_row = ctk.CTkFrame(top, fg_color="transparent")
        controls_row.grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 2))
        controls: list = []

        mode_group = ctk.CTkFrame(controls_row, fg_color="transparent")
        ctk.CTkLabel(mode_group, text="Mode", text_color=UI["muted"]).pack(
            side="left", padx=(2, 6)
        )
        mode = ctk.CTkSegmentedButton(
            mode_group,
            values=["Simple", "Advanced"],
            variable=self.mode_var,
            command=lambda _v: self._apply_mode(),
        )
        mode.pack(side="left")
        controls.append(mode_group)

        template_group = ctk.CTkFrame(controls_row, fg_color="transparent")
        ctk.CTkLabel(template_group, text="Template", text_color=UI["muted"]).pack(
            side="left", padx=(2, 6)
        )
        ctk.CTkOptionMenu(
            template_group,
            variable=self.template_var,
            values=list(HYBRID_TEMPLATES.keys()),
            button_color=UI["accent_2"],
        ).pack(side="left")
        controls.append(template_group)

        apply_btn = ctk.CTkButton(
            controls_row,
            text="Apply Template",
            command=self.apply_template,
            fg_color=UI["accent_2"],
            hover_color="#2f89da",
        )
        controls.append(apply_btn)
        save_btn = ctk.CTkButton(
            controls_row,
            text="Save Settings",
            command=self.save_settings,
            fg_color=UI["accent"],
            hover_color="#2f89da",
        )
        controls.append(save_btn)
        self._bind_flow_grid(controls_row, controls, min_item_width=260, max_columns=3)

        status_row = ctk.CTkFrame(top, fg_color="transparent")
        status_row.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))
        statuses: list = []

        self.status_token_label = ctk.CTkLabel(
            status_row, textvariable=self.status_token_var, text_color=UI["warn"]
        )
        statuses.append(self.status_token_label)
        self.status_server_label = ctk.CTkLabel(
            status_row, textvariable=self.status_server_var, text_color=UI["muted"]
        )
        statuses.append(self.status_server_label)
        self.status_service_label = ctk.CTkLabel(
            status_row, textvariable=self.status_service_var, text_color=UI["muted"]
        )
        statuses.append(self.status_service_label)
        self.status_watchdog_label = ctk.CTkLabel(
            status_row, textvariable=self.status_watchdog_var, text_color=UI["muted"]
        )
        statuses.append(self.status_watchdog_label)
        self.status_mode_lock_label = ctk.CTkLabel(
            status_row,
            textvariable=self.status_mode_lock_var,
            text_color=UI["muted"],
        )
        statuses.append(self.status_mode_lock_label)
        self.status_recovery_label = ctk.CTkLabel(
            status_row, textvariable=self.status_recovery_var, text_color=UI["muted"]
        )
        statuses.append(self.status_recovery_label)
        self.status_write_label = ctk.CTkLabel(
            status_row,
            textvariable=self.status_write_var,
            text_color=UI["muted"],
        )
        statuses.append(self.status_write_label)
        self._bind_flow_grid(status_row, statuses, min_item_width=170, max_columns=5)

        action_bar = ctk.CTkFrame(self, fg_color=UI["surface_alt"], corner_radius=10)
        action_bar.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))
        action_bar.grid_columnconfigure(0, weight=1)
        action_bar.grid_columnconfigure(1, weight=0)
        text_col = ctk.CTkFrame(action_bar, fg_color="transparent")
        text_col.grid(row=0, column=0, sticky="ew", padx=(10, 6), pady=6)
        ctk.CTkLabel(
            text_col, textvariable=self.action_summary_var, text_color=UI["text"]
        ).pack(anchor="w")
        ctk.CTkLabel(
            text_col, textvariable=self.action_why_var, text_color=UI["muted"]
        ).pack(anchor="w")
        self.action_detail_label = ctk.CTkLabel(
            text_col,
            textvariable=self.action_detail_var,
            text_color=UI["muted"],
            justify="left",
            wraplength=1200,
        )
        detail_toggle = ctk.CTkCheckBox(
            action_bar,
            text="Show details",
            variable=self.show_action_details_var,
            command=self.toggle_action_details,
        )
        detail_toggle.grid(row=0, column=1, sticky="e", padx=(6, 10), pady=8)
        self._bind_action_bar_layout(action_bar, detail_toggle)
        self.action_detail_label.pack_forget()

        self.tabs = ctk.CTkTabview(self)
        self.tabs.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        for name in TAB_ORDER:
            self.tabs.add(name)
        build_quick_start_tab(self, self.tabs.tab(TAB_QUICK_START))
        build_runtime_control_tab(self, self.tabs.tab(TAB_RUNTIME_CONTROL))
        build_gameplay_rules_tab(self, self.tabs.tab(TAB_GAMEPLAY_RULES))
        build_mods_tab(self, self.tabs.tab(TAB_MODS))
        build_config_catalog_tab(self, self.tabs.tab(TAB_CONFIG_CATALOG))
        build_raw_ini_tab(self, self.tabs.tab(TAB_RAW_INI_STUDIO))
        build_operations_tab(self, self.tabs.tab(TAB_OPERATIONS))
        build_server_management_tab(self, self.tabs.tab(TAB_SERVER_MANAGEMENT))
        build_rcon_tab(self, self.tabs.tab(TAB_RCON))
        build_database_tab(self, self.tabs.tab(TAB_DATABASE))
        build_logs_export_tab(self, self.tabs.tab(TAB_LOGS_EXPORT))
        build_profiles_backups_tab(self, self.tabs.tab(TAB_PROFILES_BACKUPS))

    def _init_log_tags(self) -> None:
        boxes = [
            getattr(self, "app_log_box", None),
            getattr(self, "proc_log_box", None),
        ]
        colors = {
            "info": UI["text"],
            "success": UI["accent"],
            "warn": UI["warn"],
            "error": UI["error"],
            "cmd": UI["accent_2"],
        }
        for box in boxes:
            if box is None:
                continue
            text_widget = getattr(box, "_textbox", None)
            if text_widget is None:
                continue
            for tag, color in colors.items():
                text_widget.tag_configure(tag, foreground=color)

    def _bind_core_vars(self) -> None:
        for key, value in vars(self.cfg).items():
            if key in {"schema_version"}:
                continue
            if key in self.vars:
                try:
                    self.vars[key].set(value)
                except Exception:
                    self.vars[key].set(str(value))
                continue
            if isinstance(value, bool):
                self.vars[key] = tk.BooleanVar(value=value)
            elif isinstance(value, int):
                self.vars[key] = tk.IntVar(value=value)
            elif isinstance(value, float):
                self.vars[key] = tk.DoubleVar(value=value)
            else:
                self.vars[key] = tk.StringVar(value=str(value))

    def _row_entry(
        self, parent, label: str, key: str, show: str = "", multiline: bool = False
    ) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=4)
        ctk.CTkLabel(row, text=label, width=210, anchor="w").pack(
            side="left", padx=(0, 8)
        )
        var = self.vars.get(key)
        if multiline:
            box = ctk.CTkTextbox(row, height=90)
            box.pack(fill="x", expand=True)
            self.catalog_widgets[key] = box
            return
        entry = ctk.CTkEntry(row, textvariable=var, show=show)
        entry.pack(fill="x", expand=True)
        self.catalog_widgets[key] = entry

    def _row_check(self, parent, label: str, key: str) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=3)
        ctk.CTkCheckBox(
            row, text=label, variable=self.vars[key], onvalue=True, offvalue=False
        ).pack(anchor="w")

    def _row_dropdown(self, parent, label: str, key: str, values: list[str]) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=4)
        ctk.CTkLabel(row, text=label, width=210, anchor="w").pack(
            side="left", padx=(0, 8)
        )
        menu = ctk.CTkOptionMenu(row, variable=self.vars[key], values=values)
        menu.pack(anchor="w")
        self.catalog_widgets[key] = menu

    def _row_slider(
        self, parent, label: str, key: str, minimum: float, maximum: float
    ) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=4)
        ctk.CTkLabel(row, text=label, width=210, anchor="w").pack(
            side="left", padx=(0, 8)
        )
        value_var = self.vars[key]
        current_min = {"value": float(minimum)}
        current_max = {"value": float(maximum)}
        entry_var = tk.StringVar(value="")
        entry = ctk.CTkEntry(row, width=90, textvariable=entry_var)
        entry.pack(side="right", padx=(8, 0))
        steps = compute_slider_steps(current_min["value"], current_max["value"])
        slider = ctk.CTkSlider(
            row,
            from_=current_min["value"],
            to=current_max["value"],
            variable=value_var,
            number_of_steps=steps,
        )
        slider.pack(fill="x", expand=True)

        def _set_slider_bounds(value: float) -> None:
            low, high = expand_slider_bounds(
                current_min["value"],
                current_max["value"],
                value,
            )
            if low == current_min["value"] and high == current_max["value"]:
                return
            current_min["value"] = low
            current_max["value"] = high
            slider.configure(
                from_=low,
                to=high,
                number_of_steps=compute_slider_steps(low, high),
            )

        def _parse_entry_value(raw: str):
            text = raw.strip()
            if not text:
                return None
            try:
                if isinstance(value_var, tk.IntVar):
                    return int(float(text))
                return float(text)
            except Exception:
                return None

        def update_label(*_args):
            val = value_var.get()
            try:
                numeric = float(val)
            except Exception:
                numeric = None
            if numeric is not None:
                _set_slider_bounds(numeric)
            entry_var.set(f"{val:.4g}" if isinstance(val, float) else str(val))

        def commit_entry(*_args):
            parsed = _parse_entry_value(entry_var.get())
            if parsed is None:
                update_label()
                return
            value_var.set(parsed)

        entry.bind("<Return>", commit_entry)
        entry.bind("<FocusOut>", commit_entry)

        value_var.trace_add("write", update_label)
        update_label()
        self.catalog_widgets[key] = slider

    def _render_catalog(self) -> None:
        for w in self.catalog_scroll.winfo_children():
            w.destroy()
        search = (
            self.catalog_search_var.get().strip().lower()
            if hasattr(self, "catalog_search_var")
            else ""
        )
        grouped: dict[str, list[ConfigKeyDefinition]] = {}
        for item in self.catalog:
            if (
                search
                and search not in item.key.lower()
                and search not in item.label.lower()
                and search not in item.description.lower()
            ):
                continue
            grouped.setdefault(item.section, []).append(item)
        for section, items in grouped.items():
            header = ctk.CTkLabel(
                self.catalog_scroll,
                text=section,
                font=ctk.CTkFont(size=16, weight="bold"),
            )
            header.pack(anchor="w", pady=(8, 4))
            for item in items:
                if item.key not in self.vars:
                    continue
                if item.key_type == "bool":
                    self._row_check(
                        self.catalog_scroll, f"{item.label}  ({item.key})", item.key
                    )
                elif item.key_type == "enum":
                    self._row_dropdown(
                        self.catalog_scroll,
                        f"{item.label}  ({item.key})",
                        item.key,
                        item.enum_values,
                    )
                elif (
                    item.key_type in {"int", "float"}
                    and item.min_value is not None
                    and item.max_value is not None
                ):
                    self._row_slider(
                        self.catalog_scroll,
                        f"{item.label}  ({item.key})",
                        item.key,
                        float(item.min_value),
                        float(item.max_value),
                    )
                else:
                    self._row_entry(
                        self.catalog_scroll,
                        f"{item.label}  ({item.key})",
                        item.key,
                        multiline=item.key
                        in {
                            "motd_text",
                            "rules_text",
                            "extra_igamesession_ini",
                            "extra_igamemode_ini",
                        },
                    )
                ctk.CTkLabel(
                    self.catalog_scroll, text=item.description, text_color="gray70"
                ).pack(anchor="w", padx=12, pady=(0, 4))

    def _push_cfg_to_ui(self) -> None:
        for key, var in self.vars.items():
            if not hasattr(self.cfg, key):
                continue
            val = getattr(self.cfg, key)
            try:
                var.set(val)
            except Exception:
                var.set(str(val))
        self.mods_box.delete("1.0", "end")
        self.mods_box.insert("1.0", self.cfg.mods_text or "")
        self.raw_game_box.delete("1.0", "end")
        self.raw_game_box.insert("1.0", self.cfg.raw_game_ini or "")
        self.raw_gus_box.delete("1.0", "end")
        self.raw_gus_box.insert("1.0", self.cfg.raw_gameusersettings_ini or "")
        for key in (
            "motd_text",
            "rules_text",
            "extra_igamesession_ini",
            "extra_igamemode_ini",
        ):
            widget = self.catalog_widgets.get(key)
            if isinstance(widget, ctk.CTkTextbox):
                widget.delete("1.0", "end")
                widget.insert("1.0", getattr(self.cfg, key, "") or "")
        self.sync_text_to_selected_mods()
        self.refresh_mod_catalog_view()

    def _pull_cfg_from_ui(self) -> None:
        for key, var in self.vars.items():
            if not hasattr(self.cfg, key):
                continue
            setattr(self.cfg, key, var.get())
        ids = resolve_enabled(
            sorted(
                set(parse_mod_ids(self.mods_box.get("1.0", "end")))
                | {k for k, v in self.selected_mod_vars.items() if v.get()}
            ),
            self.mod_catalog_entries,
            strict=False,
        )
        self.cfg.mods_text = ("\n".join(ids) + "\n") if ids else ""
        self.cfg.raw_game_ini = self.raw_game_box.get("1.0", "end").strip() + "\n"
        self.cfg.raw_gameusersettings_ini = (
            self.raw_gus_box.get("1.0", "end").strip() + "\n"
        )
        for key in (
            "motd_text",
            "rules_text",
            "extra_igamesession_ini",
            "extra_igamemode_ini",
        ):
            widget = self.catalog_widgets.get(key)
            if isinstance(widget, ctk.CTkTextbox):
                value = widget.get("1.0", "end").strip()
                setattr(self.cfg, key, value)
                if key in self.vars:
                    self.vars[key].set(value)
        self.cfg.ui_mode = self.mode_var.get().strip() or "Simple"
        self.cfg.log_filter = self.log_filter_var.get().strip() or "All"

    def _refresh_status(self) -> None:
        has_token = bool(resolve_auth_token(self.vars["auth_token"].get()))
        self.status_token_var.set("Token: Set" if has_token else "Token: Missing")
        self.status_server_var.set(
            f"Server: {'Running' if self.runner.running else 'Stopped'}"
        )
        status = self.runtime.get_status()
        self.runtime_state_var.set(f"State: {status.state}")
        try:
            svc = self.service.status_details(self.vars["service_name"].get())
            startup = f" ({svc.startup_type})" if svc.startup_type else ""
            self.status_service_var.set(f"Service: {svc.state}{startup}")
        except Exception:
            self.status_service_var.set("Service: Unknown")
        if status.mode_lock_reason:
            self.status_mode_lock_var.set("Mode Lock: Blocked")
        else:
            self.status_mode_lock_var.set("Mode Lock: Clear")
        recovery_state = self.startup_guard.recovery_chip_state()
        self.status_recovery_var.set(f"Recovery: {recovery_state}")
        if self.status_token_label is not None:
            self.status_token_label.configure(
                text_color=UI["accent"] if has_token else UI["warn"]
            )
        if self.status_server_label is not None:
            self.status_server_label.configure(
                text_color=UI["accent"] if self.runner.running else UI["muted"]
            )
        if self.status_service_label is not None:
            txt = self.status_service_var.get().lower()
            if "running" in txt:
                self.status_service_label.configure(text_color=UI["accent"])
            elif "stopped" in txt or "unknown" in txt:
                self.status_service_label.configure(text_color=UI["warn"])
            else:
                self.status_service_label.configure(text_color=UI["muted"])
        if self.status_mode_lock_label is not None:
            self.status_mode_lock_label.configure(
                text_color=UI["error"] if status.mode_lock_reason else UI["accent"]
            )
        if self.status_recovery_label is not None:
            if recovery_state == "Recovering":
                color = UI["warn"]
            elif recovery_state == "Pending Signal":
                color = UI["warn"]
            elif recovery_state == "Crash-Gated Suppressed":
                color = UI["accent_2"]
            else:
                color = UI["muted"]
            self.status_recovery_label.configure(text_color=color)
        try:
            self.health_monitor.set_interval(
                float(self.vars["watchdog_interval_sec"].get())
            )
        except Exception:
            self.health_monitor.set_interval(6.0)

    def toggle_action_details(self) -> None:
        if not hasattr(self, "action_detail_label"):
            return
        if self.show_action_details_var.get() and self.action_detail_var.get().strip():
            self.action_detail_label.pack(anchor="w", pady=(2, 0))
        else:
            self.action_detail_label.pack_forget()

    def _set_action_status(self, summary: str, why: str = "", detail: str = "") -> None:
        self.action_summary_var.set(summary.strip() or "Ready.")
        self.action_why_var.set(why.strip())
        self.action_detail_var.set(detail.strip())
        self.toggle_action_details()

    def present_action_error(self, err: ActionError, source: str = "app") -> None:
        self._set_action_status(err.summary, err.next_action, err.detail)
        self.log(
            "error", f"[{err.code}] {err.summary} -> {err.next_action}", source=source
        )
        if err.detail:
            self.log("warn", f"[{err.code}] detail: {err.detail}", source=source)

    def _apply_mode(self) -> None:
        mode = self.mode_var.get().strip()
        try:
            buttons = self.tabs._segmented_button._buttons_dict  # type: ignore[attr-defined]
            for name, btn in buttons.items():
                if name in ADVANCED_TAB_NAMES:
                    btn.configure(state=("disabled" if mode == "Simple" else "normal"))
        except Exception:
            pass
        if mode == "Simple":
            if self.tabs.get() in ADVANCED_TAB_NAMES:
                self.tabs.set(TAB_QUICK_START)
            self.log("info", "[ui] simple mode active")
        else:
            self.log("success", "[ui] advanced mode active")

    def _refresh_profiles(self) -> None:
        files = [f.stem for f in sorted(PROFILES_DIR.glob("*.json"))]
        values = files or ["default"]
        if self.profile_var.get() not in values:
            self.profile_var.set(values[0])
        if hasattr(self, "profile_menu"):
            self.profile_menu.configure(values=values)
        if hasattr(self, "profile_menu_backups"):
            self.profile_menu_backups.configure(values=values)

    def _refresh_backups(self) -> None:
        files = [x.name for x in sorted(BACKUPS_DIR.glob("backup_*.zip"), reverse=True)]
        if hasattr(self, "backup_menu"):
            self.backup_menu.configure(values=files)
        if files and self.backup_var.get() not in files:
            self.backup_var.set(files[0])

    def _refresh_mod_profiles(self) -> None:
        files = [f.stem for f in sorted(MOD_PROFILES_DIR.glob("*.txt"))]
        if hasattr(self, "mod_profile_menu"):
            self.mod_profile_menu.configure(values=files or ["default_mods"])
        if files:
            self.mod_profile_var.set(files[0])
        else:
            self.mod_profile_var.set("default_mods")

    def _safe_after(self, delay_ms: int, callback) -> None:
        if self._closing:
            return
        try:
            if self.winfo_exists():
                self.after(delay_ms, callback)
        except Exception:
            return

    def _widget_alive(self, widget) -> bool:
        if widget is None:
            return False
        try:
            return bool(widget.winfo_exists())
        except Exception:
            return False

    def _queue_start_when_stopped(
        self, delay_ms: int = 0, max_attempts: int = 20
    ) -> None:
        self._start_wait_token += 1
        token = self._start_wait_token
        self._safe_after(
            delay_ms, lambda: self._start_when_stopped(token, 0, max_attempts)
        )

    def _cancel_pending_start(self, reason: str = "") -> None:
        self._start_wait_token += 1
        if self.runtime.get_status().pending_start_after_update:
            self.runtime.cancel_start_after_update()
            suffix = f" ({reason})" if reason else ""
            self.log("info", f"[runtime] cleared pending post-update start{suffix}")

    def _start_when_stopped(
        self, token: int, attempt: int = 0, max_attempts: int = 20
    ) -> None:
        if self._closing:
            return
        if token != self._start_wait_token:
            return
        if self.runner.running:
            if attempt >= max_attempts:
                self.log(
                    "error",
                    "[runtime] start aborted: previous process did not stop in time",
                )
                self.runtime.transition(
                    "FAILED", "previous process did not stop before restart"
                )
                self._start_wait_token += 1
                return
            self._safe_after(
                300, lambda: self._start_when_stopped(token, attempt + 1, max_attempts)
            )
            return
        self._start_wait_token += 1
        self.start_server()

    def _apply_crash_gated_recovery(self, reason: str) -> None:
        if not self.startup_guard.heal.heal_active:
            self._begin_auto_heal_run()
        self.startup_guard.clear_pending_recovery()
        if reason == "unsafe_shutdown_lock":
            self.log(
                "warn",
                "[auto-recovery] crash-gated unsafe lock recovery triggered after failed startup",
            )
            self.lock_recovery_attempted = True
            self.pre_start_self_heal()
            self._queue_start_when_stopped(500)
            return
        if reason == "invalid_map_url":
            self.log(
                "warn",
                "[auto-recovery] crash-gated map recovery triggered after failed startup",
            )
            self._safe_after(200, self.recover_invalid_map_and_restart)

    def _policy_value(self, key: str, default: str) -> str:
        val = str(self.vars.get(key).get() if key in self.vars else default).strip()
        return val or default

    def _current_write_signature(self) -> str:
        self._pull_cfg_from_ui()
        return stable_payload_signature(snapshot_payload(self.cfg))

    def _begin_auto_heal_run(self) -> None:
        self.startup_guard.begin_heal_run()
        self.log(
            "info", f"[auto-heal] started run #{self.startup_guard.heal.heal_run_id}"
        )

    def _end_auto_heal_run(self, reason: str) -> None:
        if not self.startup_guard.heal.heal_active:
            return
        rid = self.startup_guard.heal.heal_run_id
        self.startup_guard.end_heal_run()
        self.log("info", f"[auto-heal] ended run #{rid}: {reason}")

    def _migrate_legacy_start_bat_if_needed(self) -> bool:
        start_bat = Path(self.cfg.install_dir) / "Start.bat"
        if not start_bat_needs_map_fix(start_bat):
            return False
        try:
            start_bat.write_text(build_start_bat(self.cfg), encoding="utf-8")
            self.log(
                "warn",
                "[self-heal] legacy Start.bat detected (port-first launch); auto-migrated to map-first format",
            )
            return True
        except Exception as exc:
            self.log("warn", f"[self-heal] failed to auto-migrate Start.bat: {exc}")
            return False

    def _write_for_current_flow(self, reason: str = "") -> bool:
        signature = self._current_write_signature()
        policy = self._policy_value("auto_heal_write_policy", "write_once_backup_once")
        if not self.startup_guard.heal.heal_active:
            self.write_files()
            return True

        do_write, wants_backup, why = self.startup_guard.should_write(signature, policy)
        backup_enabled = bool(self.cfg.backup_on_write) and bool(wants_backup)
        if not do_write:
            self.log("info", f"[auto-heal] {why}")
            if bool(self.cfg.backup_on_write) and self.startup_guard.heal.backup_done:
                self.log("info", "[auto-heal] backup already created for this run")
            if self._migrate_legacy_start_bat_if_needed():
                self.log(
                    "info",
                    "[auto-heal] migrated legacy Start.bat while using existing written config",
                )
            return False

        self.write_files(skip_backup=not backup_enabled)
        self.startup_guard.mark_write(
            signature, wrote=True, backup_performed=backup_enabled
        )
        if not backup_enabled and bool(self.cfg.backup_on_write):
            self.log("info", "[auto-heal] backup already created for this run")
        if reason:
            self.log("info", f"[auto-heal] write reason: {reason}")
        return True

    def _on_process_log(self, level: str, message: str) -> None:
        if self._closing:
            return
        match = UGC_INVALID_RE.search(message or "")
        if match:
            mod_id = match.group(1).upper()
            if mod_id not in self.unavailable_mod_ids:
                self.unavailable_mod_ids.add(mod_id)
                self._refresh_mod_issue_summary()
                self._set_action_status(
                    "Some configured mods are unavailable and were disabled by server.",
                    "Open Mods tab and click Remove Unavailable, then Write Files.",
                    ", ".join(sorted(self.unavailable_mod_ids)),
                )
        actions = self.runtime.register_log_line(message)
        for action in actions:
            if (
                action.action == "recover_map"
                and self._policy_value("map_url_policy", "crash_gated") == "immediate"
            ):
                self._safe_after(action.delay_ms, self.recover_invalid_map_and_restart)

        issue = self.recovery.detect_issue(message)
        guard_issue = ""
        is_server_stream = self.runner.kind == "server"
        if is_server_stream:
            guard_issue, ready, new_issue, new_ready = self.startup_guard.observe_line(
                message
            )
            if new_ready:
                self.startup_guard.clear_pending_recovery()
                self.map_recovery_attempted = False
                self.lock_recovery_attempted = False
                self.auto_recovery_attempted = False
                self.auth_recovery_triggered = False
                self.log(
                    "info",
                    "[startup] READY observed; crash-gated warnings are suppressed for this attempt",
                )
                self._set_action_status(
                    "Server reached READY state.",
                    "Startup succeeded and crash-gated warnings were suppressed.",
                )
                self._end_auto_heal_run("startup ready")
            if new_issue and guard_issue == "unsafe_shutdown_lock":
                pol = self._policy_value("unsafe_lock_policy", "crash_gated")
                if pol == "crash_gated":
                    self.log(
                        "warn",
                        "[auto-recovery] unsafe lock signal captured; waiting for failed startup before recovery",
                    )
                elif pol == "warn_only":
                    self.log(
                        "warn",
                        "[auto-recovery] unsafe lock warning observed (warn-only policy)",
                    )
            if new_issue and guard_issue == "invalid_map_url":
                pol = self._policy_value("map_url_policy", "crash_gated")
                if pol == "crash_gated":
                    ready_seen = bool(
                        self.startup_guard.current_attempt
                        and self.startup_guard.current_attempt.ready_seen
                    )
                    if not ready_seen and not self.map_recovery_attempted:
                        self.log(
                            "warn",
                            "[auto-recovery] invalid map signal detected during startup; applying immediate fallback once",
                        )
                        self._safe_after(400, self.recover_invalid_map_and_restart)
                    else:
                        self.log(
                            "warn",
                            "[auto-recovery] invalid map signal captured; waiting for failed startup before recovery",
                        )
                elif pol == "warn_only":
                    self.log(
                        "warn",
                        "[auto-recovery] invalid map warning observed (warn-only policy)",
                    )

        low = message.lower()
        if "authresult != success" in low and not self.auth_recovery_triggered:
            self.auth_recovery_triggered = True
            if self.runner.running:
                self.runtime.mark_intentional_stop(
                    "stopping process after auth failure"
                )
                self.runner.stop(force=True, timeout_s=1.0)
            self.runtime.transition(
                "FAILED", "AuthResult != Success; runtime halted pending token rotation"
            )
            self._end_auto_heal_run("auth failed")
            self._safe_after(
                0,
                lambda: messagebox.showwarning(
                    "Auth Failed",
                    "AuthResult != Success detected. Rotate token and retry.",
                ),
            )
        unsafe_policy = self._policy_value("unsafe_lock_policy", "crash_gated")
        map_policy = self._policy_value("map_url_policy", "crash_gated")
        if (
            issue == "unsafe_shutdown_lock"
            and unsafe_policy == "immediate"
            and not self.lock_recovery_attempted
        ):
            self.lock_recovery_attempted = True
            self.log(
                "warn",
                "[auto-recovery] unsafe shutdown lock conflict detected; running self-heal then restart",
            )
            self._safe_after(500, self.pre_start_self_heal)
            if self.runner.running:
                self.runtime.mark_intentional_stop(
                    "stopping process for unsafe lock recovery"
                )
                self.runner.stop(force=True, timeout_s=1.0)
            self._queue_start_when_stopped(1200)
        if (
            issue == "invalid_map_url"
            and map_policy == "immediate"
            and not self.map_recovery_attempted
        ):
            self._safe_after(600, self.recover_invalid_map_and_restart)
        if issue == "missing_executable" and not self.auto_recovery_attempted:
            self.auto_recovery_attempted = True
            self.log(
                "warn",
                "[auto-recovery] command missing; running updater repair and retrying start",
            )
            if self.runner.running:
                self.runtime.mark_intentional_stop(
                    "stopping process for missing executable recovery"
                )
                self.runner.stop(force=True, timeout_s=1.0)
            if not self.startup_guard.heal.heal_active:
                self._begin_auto_heal_run()
            self.runtime.request_start_after_update()
            self._safe_after(800, self.run_update)
        self._safe_after(0, self._refresh_status)
        self._safe_after(0, lambda: self.log(level, message, source="process"))

    def _on_close(self) -> None:
        self._closing = True
        self._end_auto_heal_run("app close")
        try:
            self.health_monitor.stop()
        except Exception:
            pass
        try:
            if self.runner.running:
                self.runtime.mark_intentional_stop("app close requested")
                self.runner.stop(force=False, timeout_s=2.0)
        except Exception:
            pass
        try:
            self._pull_cfg_from_ui()
            save_state(STATE_FILE, self.cfg)
        except Exception:
            pass
        self.destroy()

    def _on_process_exit(self, kind: str, code: int) -> None:
        actions = self.runtime.on_process_exit(kind, code)
        chosen_action = "none"
        if kind == "server":
            recovery_reason = ""
            if code != 0:
                recovery_reason = self.startup_guard.choose_crash_gated_recovery(
                    self._policy_value("unsafe_lock_policy", "crash_gated"),
                    self._policy_value("map_url_policy", "crash_gated"),
                )
            if recovery_reason:
                chosen_action = f"crash_gated:{recovery_reason}"
                actions = [a for a in actions if a.action != "start"]
                self._safe_after(
                    0, lambda r=recovery_reason: self._apply_crash_gated_recovery(r)
                )
            elif actions:
                chosen_action = ",".join(a.action for a in actions)
            summary = self.startup_guard.summarize_attempt(code, chosen_action)
            self.log("info", summary)
            if code == 0:
                self._end_auto_heal_run("server exited cleanly")
            elif (
                not actions
                and not recovery_reason
                and self.runtime.get_status().state == "FAILED"
            ):
                self._end_auto_heal_run("startup failed")
        elif (
            kind == "update"
            and code != 0
            and self.runtime.get_status().state == "FAILED"
        ):
            self._end_auto_heal_run("update failed after retries")
        self._safe_after(0, lambda: self._handle_runtime_actions(actions))

    def _handle_runtime_actions(self, actions: list[RuntimeAction]) -> None:
        self._refresh_status()
        for action in actions:
            if action.reason:
                self.log("warn", f"[runtime] {action.reason}")
            if action.action == "start":
                self._queue_start_when_stopped(action.delay_ms)
            elif action.action == "update":
                self._safe_after(action.delay_ms, self.run_update)
            elif action.action == "recover_map":
                self._safe_after(action.delay_ms, self.recover_invalid_map_and_restart)

    def _on_health_snapshot(self, snap: HealthSnapshot) -> None:
        self._safe_after(0, lambda: self._apply_health_snapshot(snap))

    def _apply_health_snapshot(self, snap: HealthSnapshot) -> None:
        self.runtime_state_var.set(f"State: {snap.state}")
        self.runtime_pid_var.set(f"PID: {snap.pid if snap.pid else '-'}")
        self.runtime_uptime_var.set(f"Uptime: {snap.uptime_s}s")
        self.runtime_health_var.set(
            f"CPU: {snap.cpu_pct:.1f}% RAM: {snap.ram_mb:.1f}MB Retries: {snap.restart_count}"
        )
        if bool(self.vars.get("watchdog_enabled", tk.BooleanVar(value=True)).get()):
            self.status_watchdog_var.set("Watchdog: Active")
            if self.status_watchdog_label is not None:
                self.status_watchdog_label.configure(text_color=UI["accent"])
        else:
            self.status_watchdog_var.set("Watchdog: Disabled")
            if self.status_watchdog_label is not None:
                self.status_watchdog_label.configure(text_color=UI["muted"])

    def _on_process_status(self, kind: str) -> None:
        self._safe_after(0, self._refresh_status)

    def _bind_shortcuts(self) -> None:
        self.bind("<Control-s>", lambda _e: self.write_files())
        self.bind("<Control-S>", lambda _e: self.save_settings())
        self.bind("<Control-u>", lambda _e: self.run_update())
        self.bind("<Control-r>", lambda _e: self.restart_server())
        self.bind("<Control-Return>", lambda _e: self.start_server())
        self.bind("<Control-l>", lambda _e: self.clear_logs())

    def toggle_runtime_advanced_actions(self) -> None:
        if not hasattr(self, "runtime_advanced_actions"):
            return
        if bool(self.runtime_show_advanced_var.get()):
            self.runtime_advanced_actions.grid()
        else:
            self.runtime_advanced_actions.grid_remove()

    def toggle_mods_advanced_import(self) -> None:
        if not hasattr(self, "mods_import_frame"):
            return
        if bool(self.mods_show_import_var.get()):
            self.mods_import_frame.grid()
        else:
            self.mods_import_frame.grid_remove()

    def toggle_mods_advanced_text(self) -> None:
        if not hasattr(self, "mods_text_frame"):
            return
        if bool(self.mods_show_text_var.get()):
            self.mods_text_frame.grid()
        else:
            self.mods_text_frame.grid_remove()

    def _quick_setup_prepare(self) -> None:
        self.apply_template()
        self._ensure_recommended_structured_mode("quick-setup")
        if not str(self.vars["server_guid"].get()).strip():
            self.generate_guid()
        install = Path(self.vars["install_dir"].get().strip() or r"D:\PoT-Server")
        install.mkdir(parents=True, exist_ok=True)
        self.vars["install_dir"].set(str(install))
        self._pull_cfg_from_ui()
        save_state(STATE_FILE, self.cfg)
        self.install_service_if_needed(source="quick-setup")
        self.log("success", f"[quick-setup] prepared install directory: {install}")
        self._refresh_status()

    def _set_quick_preflight_status(self, ok: bool, detail: str = "") -> None:
        if ok:
            self.quick_preflight_var.set("Checklist: ready")
            if detail:
                self.log("success", f"[quick-check] {detail}")
            return
        self.quick_preflight_var.set("Checklist: blocked")
        if detail:
            self.log("warn", f"[quick-check] {detail}")

    def _quick_setup_preflight(
        self,
        require_token: bool,
        action: str,
        require_idle: bool = True,
    ) -> bool:
        self._pull_cfg_from_ui()
        install_raw = str(self.vars["install_dir"].get()).strip() or r"D:\PoT-Server"
        install = Path(install_raw)
        self.vars["install_dir"].set(str(install))
        guid = str(self.vars["server_guid"].get()).strip()
        if not guid:
            self.generate_guid()
            guid = str(self.vars["server_guid"].get()).strip()
            self._pull_cfg_from_ui()
        if require_idle and self.runner.running:
            self.present_action_error(
                ActionError(
                    code="runtime_busy",
                    summary="Another process is already running.",
                    next_action="Use Stop, then rerun Quick Setup.",
                )
            )
            self._set_quick_preflight_status(False, "process already running")
            return False
        try:
            install.mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            self.present_action_error(
                ActionError(
                    code="install_dir_invalid",
                    summary="Install directory is not writable.",
                    next_action="Pick a writable install folder and retry.",
                    detail=str(exc),
                )
            )
            self._set_quick_preflight_status(False, "install directory not writable")
            return False
        try:
            uuid.UUID(guid)
        except Exception:
            self.present_action_error(
                ActionError(
                    code="guid_invalid",
                    summary="Server GUID is invalid.",
                    next_action="Click Generate GUID, then retry.",
                    detail=guid or "(empty)",
                )
            )
            self._set_quick_preflight_status(False, "server GUID invalid")
            return False
        if require_token:
            token = resolve_token_for_command(self.cfg.auth_token)
            if not token:
                self.present_action_error(
                    ActionError(
                        code="token_missing",
                        summary="Auth token is missing.",
                        next_action="Paste token and click Save Token To Env.",
                    )
                )
                self._set_quick_preflight_status(False, "auth token missing")
                return False
            if is_probably_truncated_token(token):
                self.present_action_error(
                    ActionError(
                        code="token_truncated",
                        summary="Auth token appears truncated.",
                        next_action="Re-save token via Save Token To Env.",
                        detail="Detected AG_AUTH_TOKEN length 1023.",
                    )
                )
                self._set_quick_preflight_status(False, "auth token appears truncated")
                return False
        allowed, reason = self.runtime.validate_mode_lock(
            self.cfg.runtime_mode,
            self._service_is_running(),
            self.runner.running,
            action,
        )
        if not allowed:
            self.present_action_error(
                ActionError(
                    code="mode_lock",
                    summary="Mode lock blocked quick setup.",
                    next_action=reason,
                )
            )
            self._set_quick_preflight_status(False, "mode lock blocked quick setup")
            return False
        self._set_action_status(
            "Quick setup preflight passed.",
            "Install path, GUID, runtime mode, and token checks are valid.",
        )
        self._set_quick_preflight_status(True)
        return True

    def run_setup_preflight(self) -> None:
        self._quick_setup_preflight(
            require_token=True, action="update", require_idle=True
        )

    def _quick_setup_install_flow(self, start_after_update: bool) -> None:
        self._quick_setup_prepare()
        self.write_files()
        if start_after_update:
            self._set_action_status(
                "Quick setup running install + start.",
                "Updater will run, then server will start automatically.",
            )
            self.runtime.request_start_after_update()
        else:
            self._set_action_status(
                "Quick setup running installer/update.",
                "Downloading/validating server files into selected install directory.",
            )
            self.runtime.cancel_start_after_update()
        self.run_update()

    def quick_setup(self) -> None:
        if not self._quick_setup_preflight(
            require_token=True,
            action="update",
            require_idle=True,
        ):
            return
        self._quick_setup_install_flow(start_after_update=False)

    def quick_setup_and_write(self) -> None:
        if not self._quick_setup_preflight(
            require_token=False,
            action="write",
            require_idle=False,
        ):
            return
        self._quick_setup_prepare()
        self.write_files()
        self._set_action_status(
            "Quick setup complete.",
            "Files prepared. Run Smart Start or Quick Setup + Install + Start.",
        )

    def quick_setup_install_and_start(self) -> None:
        if not self._quick_setup_preflight(
            require_token=True,
            action="update",
            require_idle=True,
        ):
            return
        self._quick_setup_install_flow(start_after_update=True)

    def guided_setup_install_and_start(self) -> None:
        if not self._quick_setup_preflight(
            require_token=True,
            action="update",
            require_idle=True,
        ):
            return
        self._quick_setup_install_flow(start_after_update=True)

    def auto_repair_and_start(self) -> None:
        self._pull_cfg_from_ui()
        token = resolve_auth_token(self.cfg.auth_token)
        if not token:
            messagebox.showerror("Token", "Auth token missing.")
            return
        allowed, reason = self.runtime.validate_mode_lock(
            self.cfg.runtime_mode,
            self._service_is_running(),
            self.runner.running,
            "auto_heal_and_start",
        )
        if not allowed:
            self.log("error", f"[mode-lock] {reason}")
            messagebox.showwarning("Mode Lock", reason)
            return
        self.runtime.max_retries = int(self.cfg.auto_heal_max_retries or 2)
        self.runtime.auto_heal_and_start(self.cfg)
        self._begin_auto_heal_run()
        self.auto_recovery_attempted = False
        self.pre_start_self_heal()
        self.log("warn", "[auto-repair] running updater + auto-start flow")
        self.run_update()

    def smart_start(self) -> None:
        self._pull_cfg_from_ui()
        self._ensure_recommended_structured_mode("smart-start")
        self._pull_cfg_from_ui()
        if self.runner.running:
            self.present_action_error(
                ActionError(
                    code="runtime_already_running",
                    summary="Server process is already running.",
                    next_action="Use Stop or Restart before launching again.",
                )
            )
            return
        token = resolve_token_for_command(self.cfg.auth_token)
        if not token:
            self.present_action_error(
                ActionError(
                    code="token_missing",
                    summary="Auth token is missing.",
                    next_action="Paste a hosting token and click Save Token To Env.",
                )
            )
            return
        if is_probably_truncated_token(token):
            self.present_action_error(
                ActionError(
                    code="token_truncated",
                    summary="Auth token appears truncated.",
                    next_action="Re-save token via Save Token To Env (avoid setx truncation).",
                    detail="Detected AG_AUTH_TOKEN length 1023.",
                )
            )
            return
        install = Path(self.cfg.install_dir)
        updater = install / "AlderonGamesCmd-Win64.exe"
        server_exe = (
            install
            / "PathOfTitans"
            / "Binaries"
            / "Win64"
            / "PathOfTitansServer-Win64-Shipping.exe"
        )
        decision = choose_smart_start_path(
            self._service_is_running(), updater.exists(), server_exe.exists()
        )
        if decision == "service_conflict":
            try:
                ok = messagebox.askyesno(
                    "Service Running",
                    "Service is running. Stop service and continue in manual mode?",
                )
            except Exception:
                ok = False
            if not ok:
                self._set_action_status(
                    "Service mode is active.",
                    "Stop service first to use manual Smart Start.",
                )
                return
            self.stop_service()
            self._safe_after(900, self.smart_start)
            return
        if decision == "repair_update":
            self._set_action_status(
                "Smart Start running repair update.",
                "Missing updater/server binary detected; update will run then server will start.",
            )
            self.auto_repair_and_start()
            return
        self._set_action_status(
            "Smart Start launching server.",
            "Prechecks passed. Starting manual runtime.",
        )
        self.start_server()

    def _ensure_recommended_structured_mode(self, source: str) -> None:
        if not bool(self.vars.get("use_raw_ini").get()):
            return
        self.vars["use_raw_ini"].set(False)
        self.log(
            "warn",
            f"[{source}] raw INI override disabled for recommended flow (structured settings now control map/BattlEye/mods)",
        )

    def apply_template(self) -> None:
        template = HYBRID_TEMPLATES.get(self.template_var.get(), {})
        for k, v in template.items():
            if k in self.vars:
                self.vars[k].set(v)
        self.log("success", f"[template] applied {self.template_var.get()}")

    def write_files(self, skip_backup: bool = False) -> None:
        self._pull_cfg_from_ui()
        if bool(self.cfg.backup_on_write) and not skip_backup:
            try:
                self.create_backup()
            except Exception as exc:
                self.log("warn", f"[backup] pre-write backup skipped: {exc}")
        written = write_all(self.cfg)
        self.status_write_var.set(f"Last Write: {datetime.now().strftime('%H:%M:%S')}")
        self.log("success", f"[write] wrote {len(written)} files")
        save_state(STATE_FILE, self.cfg)

    def save_settings(self) -> None:
        self._pull_cfg_from_ui()
        save_state(STATE_FILE, self.cfg)
        self.log("success", "[save] settings saved")
        self._set_action_status(
            "Settings saved.",
            "Your current tab changes are persisted to app state.",
        )

    def run_update(self) -> None:
        self._pull_cfg_from_ui()
        if self.runner.running:
            self.present_action_error(
                ActionError(
                    code="runtime_busy",
                    summary="Update is blocked while another process is running.",
                    next_action="Use Stop, then run Update again.",
                )
            )
            return
        if (
            self.runtime.get_status().pending_start_after_update
            and not self.startup_guard.heal.heal_active
        ):
            self._begin_auto_heal_run()
        token = resolve_token_for_command(self.cfg.auth_token)
        if not token:
            self.present_action_error(
                ActionError(
                    code="token_missing",
                    summary="Auth token is missing.",
                    next_action="Paste token and click Save Token To Env.",
                )
            )
            self._end_auto_heal_run("token missing")
            return
        if is_probably_truncated_token(token):
            self.present_action_error(
                ActionError(
                    code="token_truncated",
                    summary="Auth token appears truncated.",
                    next_action="Re-save token via Save Token To Env.",
                    detail="Detected AG_AUTH_TOKEN length 1023.",
                )
            )
            self._end_auto_heal_run("token truncated")
            return
        allowed, reason = self.runtime.validate_mode_lock(
            self.cfg.runtime_mode,
            self._service_is_running(),
            self.runner.running,
            "update",
        )
        if not allowed:
            self.present_action_error(
                ActionError(
                    code="mode_lock",
                    summary="Mode lock blocked update flow.",
                    next_action=reason,
                )
            )
            return
        self.runtime.update(self.cfg)
        self.pre_start_self_heal()
        if not self.ensure_updater_available():
            self.auto_recovery_attempted = False
            self.runtime.transition("FAILED", "updater unavailable")
            self._end_auto_heal_run("updater unavailable")
            return
        self._write_for_current_flow(reason="update flow")
        cmd = build_update_command(self.cfg, token, use_env_only=True)
        proc_env = {"AG_AUTH_TOKEN": token}
        try:
            self.runner.start(cmd, Path(self.cfg.install_dir), "update", env=proc_env)
        except FileNotFoundError as exc:
            self.log("warn", f"[update] launch failed; attempting auto-repair: {exc}")
            if self.ensure_updater_available():
                retry_cmd = build_update_command(self.cfg, token, use_env_only=True)
                try:
                    self.runner.start(
                        retry_cmd, Path(self.cfg.install_dir), "update", env=proc_env
                    )
                    self.log(
                        "success", "[update] auto-repair recovered missing command path"
                    )
                    self._refresh_status()
                    return
                except Exception as retry_exc:
                    self.present_action_error(
                        ActionError(
                            code="update_retry_failed",
                            summary="Update retry failed.",
                            next_action="Open logs and fix updater path/token, then retry.",
                            detail=str(retry_exc),
                        )
                    )
                    self.runtime.transition(
                        "FAILED", f"update retry launch failed: {retry_exc}"
                    )
                    self._end_auto_heal_run("update retry failed")
                    return
            self.present_action_error(
                ActionError(
                    code="update_launch_failed",
                    summary="Updater launch failed.",
                    next_action="Verify updater exists in install directory, then retry.",
                    detail=str(exc),
                )
            )
            self.runtime.transition("FAILED", f"update launch failed: {exc}")
            self._end_auto_heal_run("update launch failed")
        except Exception as exc:
            self.present_action_error(
                ActionError(
                    code="update_launch_failed",
                    summary="Update flow failed.",
                    next_action="Review updater output and token health, then retry.",
                    detail=str(exc),
                )
            )
            self.runtime.transition("FAILED", f"update launch failed: {exc}")
            self._end_auto_heal_run("update launch failed")
        self._refresh_status()

    def start_server(self) -> None:
        self._pull_cfg_from_ui()
        if self.runner.running:
            self.present_action_error(
                ActionError(
                    code="runtime_busy",
                    summary="Start is blocked while another process is running.",
                    next_action="Use Stop or Restart instead.",
                )
            )
            return
        runtime_state = self.runtime.get_status().state
        if runtime_state in {"IDLE", "FAILED"}:
            self.runtime.reset_retries()
            self.auto_recovery_attempted = False
            self.auth_recovery_triggered = False
            self.map_recovery_attempted = False
            self.lock_recovery_attempted = False
        token = resolve_token_for_command(self.cfg.auth_token)
        if not token:
            self.present_action_error(
                ActionError(
                    code="token_missing",
                    summary="Auth token is missing.",
                    next_action="Paste token and click Save Token To Env.",
                )
            )
            return
        if is_probably_truncated_token(token):
            self.present_action_error(
                ActionError(
                    code="token_truncated",
                    summary="Auth token appears truncated.",
                    next_action="Re-save token via Save Token To Env.",
                    detail="Detected AG_AUTH_TOKEN length 1023.",
                )
            )
            return
        allowed, reason = self.runtime.validate_mode_lock(
            self.cfg.runtime_mode,
            self._service_is_running(),
            self.runner.running,
            "start",
        )
        if not allowed:
            self.present_action_error(
                ActionError(
                    code="mode_lock",
                    summary="Mode lock blocked manual start.",
                    next_action=reason,
                )
            )
            return
        self.runtime.start(self.cfg)
        self.pre_start_self_heal()
        if not str(self.cfg.server_map).strip():
            self.vars["server_map"].set("Gondwa")
            self._pull_cfg_from_ui()
            self.log("warn", "[start] ServerMap was blank; defaulted to Gondwa")
        self._write_for_current_flow(reason="server launch flow")
        self.cfg.last_runtime_mode = "manual"
        exe = (
            Path(self.cfg.install_dir)
            / "PathOfTitans"
            / "Binaries"
            / "Win64"
            / "PathOfTitansServer-Win64-Shipping.exe"
        )
        if not exe.exists():
            if not self.auto_recovery_attempted:
                self.auto_recovery_attempted = True
                if not self.startup_guard.heal.heal_active:
                    self._begin_auto_heal_run()
                self.runtime.request_start_after_update()
                self.log(
                    "warn",
                    f"[start] missing server executable, auto-running update: {exe}",
                )
                self.run_update()
                return
            messagebox.showerror(
                "Server Executable Missing",
                f"Server executable still missing after auto-recovery:\n{exe}\n\nCheck updater output/logs.",
            )
            self.present_action_error(
                ActionError(
                    code="server_executable_missing",
                    summary="Server executable still missing after recovery.",
                    next_action="Run update manually and verify install directory.",
                    detail=str(exe),
                )
            )
            self.auto_recovery_attempted = False
            self.runtime.transition(
                "FAILED", "server executable still missing after recovery"
            )
            self._end_auto_heal_run("server executable missing after recovery")
            return
        cmd = build_server_command(self.cfg, token, include_auth_arg=False)
        proc_env = {"AG_AUTH_TOKEN": token}
        self.startup_guard.begin_attempt()
        self.runtime.transition("STARTING", "launching dedicated server")
        try:
            self.runner.start(cmd, Path(self.cfg.install_dir), "server", env=proc_env)
            self._schedule_startup_timeout_check()
        except FileNotFoundError as exc:
            self.log(
                "warn", f"[start] launch failed; attempting updater recovery: {exc}"
            )
            if not self.auto_recovery_attempted:
                self.auto_recovery_attempted = True
                if not self.startup_guard.heal.heal_active:
                    self._begin_auto_heal_run()
                self.runtime.request_start_after_update()
                self._safe_after(300, self.run_update)
                return
            messagebox.showerror("Start Error", str(exc))
            self.present_action_error(
                ActionError(
                    code="start_launch_failed",
                    summary="Server launch failed.",
                    next_action="Check executable path and permissions, then retry.",
                    detail=str(exc),
                )
            )
            self.runtime.transition("FAILED", f"start launch failed: {exc}")
            self._end_auto_heal_run("start launch failed")
        except Exception as exc:
            self.present_action_error(
                ActionError(
                    code="start_launch_failed",
                    summary="Server launch failed.",
                    next_action="Review logs and retry Smart Start.",
                    detail=str(exc),
                )
            )
            self.runtime.transition("FAILED", f"start launch failed: {exc}")
            self._end_auto_heal_run("start launch failed")
        self._refresh_status()

    def stop_server(self) -> None:
        self._cancel_pending_start("manual stop")
        if not self.runner.running:
            self.runtime.transition(
                "IDLE", "stop requested while process already stopped"
            )
            self.startup_guard.clear_pending_recovery()
            self._end_auto_heal_run("manual stop")
            self._refresh_status()
            return
        self.runtime.stop(self.cfg, force=False)
        self.runner.stop(force=False)
        self.recovery.cleanup_stale_lock_files(self.cfg.install_dir)
        self.startup_guard.clear_pending_recovery()
        self._end_auto_heal_run("manual stop")
        self._refresh_status()

    def restart_server(self) -> None:
        if not self.runner.running:
            self.present_action_error(
                ActionError(
                    code="restart_not_running",
                    summary="Server is not running.",
                    next_action="Use Start to launch the server.",
                )
            )
            return
        if self.runner.kind != "server":
            self.present_action_error(
                ActionError(
                    code="restart_blocked",
                    summary="Restart is unavailable while updater is running.",
                    next_action="Stop updater first, then use Start.",
                )
            )
            return
        self._cancel_pending_start("restart requested")
        self.runtime.restart(self.cfg)
        self.runner.stop(force=False)
        self.recovery.cleanup_stale_lock_files(self.cfg.install_dir)
        self.startup_guard.clear_pending_recovery()
        self._end_auto_heal_run("manual restart")
        self._queue_start_when_stopped(1400)
        self._refresh_status()

    def recover_invalid_map_and_restart(self) -> None:
        if self.map_recovery_attempted:
            self.log(
                "error",
                "[auto-recovery] invalid map recovery already attempted; not retrying again",
            )
            self.runtime.transition("FAILED", "invalid map recovery limit reached")
            self._end_auto_heal_run("invalid map recovery limit reached")
            return
        self.map_recovery_attempted = True
        if not self.startup_guard.heal.heal_active:
            self._begin_auto_heal_run()
        current = str(self.vars["server_map"].get()).strip()
        fallback = self._next_map_fallback(current)
        self.vars["server_map"].set(fallback)
        self._pull_cfg_from_ui()
        self.cfg.server_map = fallback
        self._write_for_current_flow(reason="map recovery")
        self.runtime.transition(
            "SELF_HEAL",
            f"invalid map URL auto-fix applied: {current or '(blank)'} -> {fallback}",
        )
        self.log(
            "warn",
            f"[auto-recovery] invalid map URL detected; fallback map set to {fallback} and restarting",
        )
        if self.runner.running:
            self.runtime.mark_intentional_stop(
                "stopping process for map recovery restart"
            )
            self.runner.stop(force=True, timeout_s=1.0)
        self._queue_start_when_stopped(800)

    def _next_map_fallback(self, current: str) -> str:
        order = ["Gondwa", "Panjura", "Etis"]
        cur = (current or "").strip()
        if cur not in order:
            return "Gondwa"
        idx = order.index(cur)
        return order[(idx + 1) % len(order)]

    def pre_start_self_heal(self) -> None:
        self.runtime.transition("SELF_HEAL", "running self-heal preflight")
        self.recovery.pre_start_self_heal(self.cfg.install_dir, self.log)

    def _service_is_running(self) -> bool:
        try:
            return self.service.status_details(self.cfg.service_name).running
        except Exception:
            return False

    def ensure_updater_available(self) -> bool:
        install = Path(self.cfg.install_dir)
        install.mkdir(parents=True, exist_ok=True)
        updater = install / "AlderonGamesCmd-Win64.exe"
        if updater.exists():
            return True
        try:
            self.log("warn", f"[update] updater missing, auto-downloading: {updater}")
            urllib.request.urlretrieve(UPDATER_URL, updater)
            self.log("success", "[update] updater download complete")
            return True
        except Exception as exc:
            messagebox.showerror(
                "Updater Download Failed",
                f"Could not auto-download updater:\n{exc}\n\nDownload manually to:\n{updater}",
            )
            self.log("error", f"[update] updater download failed: {exc}")
            return False

    def pipeline_update_start(self) -> None:
        self.runtime.request_start_after_update()
        self.run_update()

    def _schedule_startup_timeout_check(self) -> None:
        try:
            timeout_ms = int(float(self.vars["startup_timeout_sec"].get()) * 1000)
        except Exception:
            timeout_ms = 90000
        self.after(timeout_ms, self._startup_timeout_check)

    def _startup_timeout_check(self) -> None:
        status = self.runtime.get_status()
        if (
            status.state in {"STARTING", "PRECHECK", "SELF_HEAL"}
            and self.runner.running
        ):
            self.log(
                "warn",
                f"[watchdog] startup timeout reached in state {status.state}; forcing restart path",
            )
            self.runner.stop(force=True, timeout_s=1.0)

    def run_diagnostics_ui(self) -> None:
        self._pull_cfg_from_ui()
        results = run_diagnostics(self.cfg)
        self.ops_box.delete("1.0", "end")
        failed = 0
        for item in results:
            line = f"{item.name}: {'OK' if item.ok else 'FAIL'} [{item.severity}] ({item.detail})"
            if item.remediation:
                line += f" -> {item.remediation}"
            line += "\n"
            self.ops_box.insert("end", line)
            self.log("success" if item.ok else "error", f"[diag] {line.strip()}")
            if not item.ok:
                failed += 1
        if failed:
            messagebox.showwarning("Diagnostics", f"{failed} checks failed.")
        else:
            messagebox.showinfo("Diagnostics", "All checks passed.")

    def recreate_missing_files(self) -> None:
        self.write_files()
        self.log("success", "[recover] recreated core files")

    def reset_progression_section(self) -> None:
        defaults = ServerConfig()
        for key in [
            "passive_growth_per_min",
            "quest_growth_multiplier",
            "quest_marks_multiplier",
            "min_growth_after_death",
            "growth",
            "lose_quests_on_death",
        ]:
            self.vars[key].set(getattr(defaults, key))
        self.log("warn", "[recover] progression values reset")

    def install_firewall_rules(self) -> None:
        self._pull_cfg_from_ui()
        cmds = [
            [
                "netsh",
                "advfirewall",
                "firewall",
                "add",
                "rule",
                f"name=PoT UDP {self.cfg.port}",
                "dir=in",
                "action=allow",
                "protocol=UDP",
                f"localport={self.cfg.port}",
            ],
            [
                "netsh",
                "advfirewall",
                "firewall",
                "add",
                "rule",
                f"name=PoT TCP {self.cfg.port}",
                "dir=in",
                "action=allow",
                "protocol=TCP",
                f"localport={self.cfg.port}",
            ],
            [
                "netsh",
                "advfirewall",
                "firewall",
                "add",
                "rule",
                f"name=PoT RCON {self.cfg.rcon_port}",
                "dir=in",
                "action=allow",
                "protocol=TCP",
                f"localport={self.cfg.rcon_port}",
            ],
        ]
        for cmd in cmds:
            try:
                out = subprocess.check_output(
                    cmd, text=True, encoding="utf-8", errors="replace"
                )
                self.log("success", f"[firewall] {' '.join(cmd)}")
                if out.strip():
                    self.log("info", out.strip())
            except subprocess.CalledProcessError as exc:
                self.log(
                    "error", f"[firewall] failed {exc.returncode}: {' '.join(cmd)}"
                )

    def check_ports_ui(self) -> None:
        self._pull_cfg_from_ui()
        try:
            hits = check_port_usage(int(self.cfg.port), int(self.cfg.rcon_port))
        except Exception as exc:
            self.log("error", f"[ports] {exc}")
            return
        self.ops_box.delete("1.0", "end")
        if not hits:
            self.ops_box.insert("1.0", "No listeners found on configured ports.\n")
            self.log("warn", "[ports] no listeners found")
            return
        for line in hits[:120]:
            self.ops_box.insert("end", line + "\n")
        self.log("success", f"[ports] {len(hits)} matching rows")

    def ensure_mcrcon_tool(self) -> None:
        self._pull_cfg_from_ui()
        if str(self.cfg.mcrcon_path).strip():
            path = Path(self.cfg.mcrcon_path).expanduser()
            if path.exists():
                self.log("success", f"[rcon] using configured mcrcon: {path}")
                return
        if not bool(self.cfg.mcrcon_auto_manage):
            self.present_action_error(
                ActionError(
                    code="mcrcon_missing",
                    summary="mcrcon path is not set or missing.",
                    next_action="Enable auto-manage or set valid mcrcon path.",
                )
            )
            return
        try:
            path = ensure_mcrcon(self.cfg.install_dir, self.cfg.mcrcon_path)
            self.vars["mcrcon_path"].set(str(path))
            self._pull_cfg_from_ui()
            save_state(STATE_FILE, self.cfg)
            self.log("success", f"[rcon] mcrcon ready: {path}")
        except Exception as exc:
            self.present_action_error(
                ActionError(
                    code="mcrcon_download_failed",
                    summary="Unable to prepare mcrcon tool.",
                    next_action="Check network access or set mcrcon path manually.",
                    detail=str(exc),
                )
            )

    def apply_rcon_preset(self, value: str | None = None) -> None:
        preset = (value or self.rcon_preset_var.get() or "").strip()
        if not preset:
            return
        self.vars["rcon_last_command"].set(preset)

    def _append_rcon_output(self, text: str) -> None:
        if self.rcon_output_box is None:
            return
        self.rcon_output_box.insert("end", text)
        self.rcon_output_box.see("end")

    def test_rcon_connection(self) -> None:
        self.vars["rcon_last_command"].set("help")
        self.send_rcon_command()

    def send_rcon_command(self) -> None:
        self._pull_cfg_from_ui()
        command = str(self.cfg.rcon_last_command or "").strip()
        if not command:
            self.present_action_error(
                ActionError(
                    code="rcon_command_missing",
                    summary="RCON command field is empty.",
                    next_action="Enter command and retry.",
                )
            )
            return
        if not str(self.cfg.rcon_password or "").strip():
            self.present_action_error(
                ActionError(
                    code="rcon_password_missing",
                    summary="RCON password is required.",
                    next_action="Set Source RCON password in Runtime/RCON tab.",
                )
            )
            return
        self.ensure_mcrcon_tool()
        self._pull_cfg_from_ui()
        if not str(self.cfg.mcrcon_path).strip():
            return
        self._append_rcon_output(f"$ mcrcon <redacted> {command}\n")
        try:
            result = run_mcrcon(
                self.cfg.mcrcon_path,
                self.cfg.rcon_host,
                int(self.cfg.rcon_port),
                self.cfg.rcon_password,
                command,
                int(self.cfg.rcon_timeout_sec or 5),
            )
            if result.stdout.strip():
                self._append_rcon_output(result.stdout.strip() + "\n")
            if result.stderr.strip():
                self._append_rcon_output("[stderr] " + result.stderr.strip() + "\n")
            if result.returncode == 0:
                self.log("success", f"[rcon] command ok: {command}")
            else:
                self.log(
                    "error", f"[rcon] command failed ({result.returncode}): {command}"
                )
        except Exception as exc:
            self.log("error", f"[rcon] command failed: {exc}")
            self._append_rcon_output(f"[error] {exc}\n")

    def clear_rcon_output(self) -> None:
        if self.rcon_output_box is not None:
            self.rcon_output_box.delete("1.0", "end")

    def _append_db_output(self, text: str) -> None:
        if self.db_output_box is None:
            return
        self.db_output_box.insert("end", text)
        self.db_output_box.see("end")

    def _refresh_db_file_menu(self) -> None:
        if self.db_file_menu is None:
            return
        values = [str(p) for p in self.db_local_files] or ["(none)"]
        self.db_file_menu.configure(values=values)
        if self.db_selected_file_var.get() not in values:
            self.db_selected_file_var.set(values[0])

    def db_scan_local(self) -> None:
        self._pull_cfg_from_ui()
        self.db_local_files = discover_local_json_records(self.cfg.install_dir)
        self._refresh_db_file_menu()
        self._append_db_output(
            f"[scan] found {len(self.db_local_files)} json file(s)\n"
        )
        self.log("info", f"[db] local scan found {len(self.db_local_files)} file(s)")

    def db_load_record(self) -> None:
        selected = self.db_selected_file_var.get().strip()
        if not selected or selected == "(none)":
            self._append_db_output("[load] no file selected\n")
            return
        try:
            payload = load_json_record(Path(selected))
            preview = json.dumps(payload, indent=2, ensure_ascii=True)
            if len(preview) > 4000:
                preview = preview[:4000] + "\n... (truncated)"
            self._append_db_output(f"[load] {selected}\n{preview}\n")
            self.log("success", "[db] record loaded")
        except Exception as exc:
            self.log("error", f"[db] load failed: {exc}")
            self._append_db_output(f"[error] {exc}\n")

    def db_apply_guided_edit(self) -> None:
        self._pull_cfg_from_ui()
        if str(self.cfg.database).strip().lower() != "local":
            self._append_db_output("[edit] remote mode is read-only in this UI\n")
            return
        selected = self.db_selected_file_var.get().strip()
        if not selected or selected == "(none)":
            self._append_db_output("[edit] no file selected\n")
            return
        marks_raw = self.db_marks_var.get().strip()
        growth_raw = self.db_growth_var.get().strip()
        marks = int(marks_raw) if marks_raw else None
        growth = float(growth_raw) if growth_raw else None
        try:
            result = apply_guided_edit(Path(selected), marks=marks, growth=growth)
            self._append_db_output(f"[edit] updated {selected}\n")
            self._append_db_output(f"[edit] backup: {result['backup_path']}\n")
            self.log("success", "[db] guided edit applied")
        except Exception as exc:
            self.log("error", f"[db] edit failed: {exc}")
            self._append_db_output(f"[error] {exc}\n")

    def db_backup_now(self) -> None:
        selected = self.db_selected_file_var.get().strip()
        if not selected or selected == "(none)":
            self._append_db_output("[backup] no file selected\n")
            return
        try:
            backup = backup_json_file(Path(selected))
            self._append_db_output(f"[backup] {backup}\n")
            self.log("success", f"[db] backup created: {backup.name}")
        except Exception as exc:
            self.log("error", f"[db] backup failed: {exc}")
            self._append_db_output(f"[error] {exc}\n")

    def db_run_remote_diagnostics(self) -> None:
        self._pull_cfg_from_ui()
        for line in inspect_remote_database_config(self.cfg, os.environ):
            self._append_db_output(f"[remote] {line}\n")
        self.log("info", "[db] remote diagnostics complete")

    def create_restart_task(self) -> None:
        self._pull_cfg_from_ui()
        try:
            out = self.scheduler.create_daily_task(
                str(self.cfg.restart_task_name),
                str(Path(self.cfg.install_dir) / "Start.bat"),
                str(self.cfg.restart_time),
            )
            self.log("success", "[task] restart task created/updated")
            if out.strip():
                self.log("info", out.strip())
        except Exception as exc:
            self.log("error", f"[task] {exc}")

    def delete_restart_task(self) -> None:
        self._pull_cfg_from_ui()
        try:
            out = self.scheduler.delete_task(str(self.cfg.restart_task_name))
            self.log("success", "[task] restart task deleted")
            if out.strip():
                self.log("info", out.strip())
        except Exception as exc:
            self.log("error", f"[task] {exc}")

    def create_nightly_backup_task(self) -> None:
        self._pull_cfg_from_ui()
        try:
            out = self.scheduler.create_nightly_backup_task(
                self.cfg.install_dir, "03:00"
            )
            self.log("success", "[task] nightly backup task created")
            if out.strip():
                self.log("info", out.strip())
        except Exception as exc:
            self.log("error", f"[task] nightly backup {exc}")

    def create_weekly_update_task(self) -> None:
        self._pull_cfg_from_ui()
        try:
            out = self.scheduler.create_weekly_update_task(
                self.cfg.install_dir, "SUN", "04:00"
            )
            self.log("success", "[task] weekly update task created")
            if out.strip():
                self.log("info", out.strip())
        except Exception as exc:
            self.log("error", f"[task] weekly update {exc}")

    def _service_install_required_for_current_mode(self) -> bool:
        mode = str(self.cfg.runtime_mode or "Hybrid Safe").strip()
        last_mode = str(self.cfg.last_runtime_mode or "").strip().lower()
        return mode == "Service Only" or last_mode == "service"

    def scan_service_setup(self) -> None:
        self._pull_cfg_from_ui()
        required = self._service_install_required_for_current_mode()
        self.log(
            "info",
            f"[service] scan mode={self.cfg.runtime_mode} last_mode={self.cfg.last_runtime_mode} required={'yes' if required else 'no'}",
        )
        found = self.service.discover_nssm()
        if not found:
            try:
                found = self.service.ensure_nssm(self.cfg.install_dir)
            except Exception as exc:
                self.log("warn", f"[service] nssm bootstrap failed: {exc}")
        if found:
            self.vars["nssm_path"].set(found)
            self.log("success", f"[service] nssm ready: {found}")
        else:
            self.log("warn", "[service] nssm not found")
        try:
            svc = self.service.status_details(self.cfg.service_name)
            self.log(
                "success",
                f"[service] {self.cfg.service_name} state={svc.state} startup={svc.startup_type or '-'}",
            )
        except FileNotFoundError:
            self.log("warn", f"[service] {self.cfg.service_name} is not installed")
        except Exception as exc:
            self.log("warn", f"[service] status scan failed: {exc}")
        if required:
            self._set_action_status(
                "Service mode detected.",
                "Install service if not present, then use Start Service.",
            )
        else:
            self._set_action_status(
                "Service scan complete.",
                "Runtime mode does not currently require service install.",
            )

    def install_service_if_needed(self, source: str = "manual") -> None:
        self._pull_cfg_from_ui()
        if not self._service_install_required_for_current_mode():
            self.log(
                "info", "[service] install-if-needed skipped (mode not service-driven)"
            )
            if source != "quick-setup":
                self._set_action_status(
                    "Service install not required.",
                    "Current runtime mode does not require service install.",
                )
            return
        try:
            svc = self.service.status_details(self.cfg.service_name)
            self.log("info", f"[service] already installed ({svc.state})")
            return
        except Exception:
            pass
        self.log("warn", f"[service] auto-installing service from {source}")
        self.install_service()

    def discover_nssm(self) -> None:
        self._pull_cfg_from_ui()
        found = self.service.discover_nssm()
        if not found:
            try:
                found = self.service.ensure_nssm(self.cfg.install_dir)
            except Exception as exc:
                self.log("warn", f"[service] nssm bootstrap failed: {exc}")
        if found:
            self.vars["nssm_path"].set(found)
            self.log("success", f"[service] nssm discovered: {found}")
        else:
            self.log("warn", "[service] nssm not found")

    def install_service(self) -> None:
        self._pull_cfg_from_ui()
        self.service.nssm_path = str(self.cfg.nssm_path)
        if not self.service.is_elevated():
            self.present_action_error(
                ActionError(
                    code="service_admin_required",
                    summary="Administrator rights required for service install.",
                    next_action="Accept UAC relaunch prompt or run app as Administrator.",
                )
            )
            self._prompt_and_relaunch_admin("install service")
            return
        allowed, reason = self.runtime.validate_mode_lock(
            self.cfg.runtime_mode,
            self._service_is_running(),
            self.runner.running,
            "service_install",
        )
        if not allowed:
            self.present_action_error(
                ActionError(
                    code="mode_lock",
                    summary="Mode lock blocked service install.",
                    next_action=reason,
                )
            )
            return
        try:
            out = self.service.install_service(self.cfg)
            self.log("success", "[service] installed")
            if out.strip():
                self.log("info", out.strip())
        except PermissionError as exc:
            self.present_action_error(
                ActionError(
                    code="service_permission_denied",
                    summary="Service action denied.",
                    next_action="Run app as Administrator and retry.",
                    detail=str(exc),
                )
            )
        except FileNotFoundError:
            found = self.service.discover_nssm()
            if not found:
                try:
                    found = self.service.ensure_nssm(self.cfg.install_dir)
                except Exception as bootstrap_exc:
                    self.log(
                        "warn", f"[service] nssm bootstrap failed: {bootstrap_exc}"
                    )
            if found:
                self.vars["nssm_path"].set(found)
                self._pull_cfg_from_ui()
                self.log(
                    "warn", f"[service] nssm auto-discovered, retrying install: {found}"
                )
                try:
                    out = self.service.install_service(self.cfg)
                    self.log("success", "[service] installed")
                    if out.strip():
                        self.log("info", out.strip())
                except Exception as retry_exc:
                    self.log("error", f"[service] {retry_exc}")
            else:
                self.present_action_error(
                    ActionError(
                        code="nssm_missing",
                        summary="NSSM executable not found.",
                        next_action="Set NSSM path or run Discover NSSM.",
                        detail="Expected nssm.exe or folder containing win64\\nssm.exe",
                    )
                )
        except Exception as exc:
            detail = getattr(exc, "output", "") if hasattr(exc, "output") else ""
            self.log("error", f"[service] {exc}")
            if detail:
                self.log("error", f"[service] detail: {detail}")
        self._refresh_status()

    def start_service(self) -> None:
        self._service_cmd("start_service", "started", action="service_start")

    def stop_service(self) -> None:
        self._service_cmd("stop_service", "stopped")

    def restart_service(self) -> None:
        self._service_cmd("restart_service", "restarted", action="service_restart")

    def status_service(self) -> None:
        self._service_cmd("status_service", "status")

    def remove_service(self) -> None:
        self._service_cmd("remove_service", "removed")

    def _service_cmd(
        self, method: str, label: str, action: str = "service_control"
    ) -> None:
        self._pull_cfg_from_ui()
        self.service.nssm_path = str(self.cfg.nssm_path)
        if method != "status_service" and not self.service.is_elevated():
            self.present_action_error(
                ActionError(
                    code="service_admin_required",
                    summary=f"Administrator rights required to {label.lower()} service.",
                    next_action="Accept UAC relaunch prompt or run app as Administrator.",
                )
            )
            self._prompt_and_relaunch_admin(f"{label} service")
            return
        name = str(self.cfg.service_name)
        allowed, reason = self.runtime.validate_mode_lock(
            self.cfg.runtime_mode,
            self._service_is_running(),
            self.runner.running,
            action,
        )
        if not allowed and method in {
            "start_service",
            "restart_service",
            "install_service",
        }:
            self.present_action_error(
                ActionError(
                    code="mode_lock",
                    summary="Mode lock blocked service action.",
                    next_action=reason,
                )
            )
            return
        try:
            out = getattr(self.service, method)(name)
            if method in {"start_service", "restart_service"}:
                self.cfg.last_runtime_mode = "service"
            self.log("success", f"[service] {label}")
            if out.strip():
                self.log("info", out.strip())
        except PermissionError as exc:
            self.present_action_error(
                ActionError(
                    code="service_permission_denied",
                    summary="Service action denied.",
                    next_action="Run app as Administrator and retry.",
                    detail=str(exc),
                )
            )
        except FileNotFoundError:
            found = self.service.discover_nssm()
            if not found:
                try:
                    found = self.service.ensure_nssm(self.cfg.install_dir)
                except Exception as bootstrap_exc:
                    self.log(
                        "warn", f"[service] nssm bootstrap failed: {bootstrap_exc}"
                    )
            if found:
                self.vars["nssm_path"].set(found)
                self._pull_cfg_from_ui()
                self.log("warn", f"[service] nssm auto-discovered, retrying: {found}")
                try:
                    out = getattr(self.service, method)(name)
                    if method in {"start_service", "restart_service"}:
                        self.cfg.last_runtime_mode = "service"
                    self.log("success", f"[service] {label}")
                    if out.strip():
                        self.log("info", out.strip())
                except Exception as retry_exc:
                    self.log("error", f"[service] {retry_exc}")
            else:
                self.present_action_error(
                    ActionError(
                        code="nssm_missing",
                        summary="NSSM executable not found.",
                        next_action="Set NSSM path or run Discover NSSM.",
                        detail="Expected nssm.exe or folder containing win64\\nssm.exe",
                    )
                )
        except Exception as exc:
            detail = getattr(exc, "output", "") if hasattr(exc, "output") else ""
            self.log("error", f"[service] {exc}")
            if detail:
                self.log("error", f"[service] detail: {detail}")
        self._refresh_status()

    def _prompt_and_relaunch_admin(self, action_label: str) -> bool:
        try:
            ok = messagebox.askyesno(
                "Administrator Required",
                (
                    f"The app needs Administrator privileges to {action_label}.\n\n"
                    "Relaunch as Administrator now?"
                ),
            )
        except Exception:
            ok = False
        if not ok:
            return False
        launched = self._relaunch_as_admin()
        if launched:
            self.log("warn", "[service] relaunching as Administrator...")
            self._on_close()
            return True
        self.log("error", "[service] failed to relaunch as Administrator.")
        return False

    def _relaunch_as_admin(self) -> bool:
        if os.name != "nt":
            return False
        try:
            if getattr(sys, "frozen", False):
                exe = str(Path(sys.executable))
                params = subprocess.list2cmdline(list(sys.argv[1:]))
            else:
                exe = str(Path(sys.executable))
                script = str(Path(sys.argv[0]).resolve())
                params = subprocess.list2cmdline([script, *sys.argv[1:]])
            rc = ctypes.windll.shell32.ShellExecuteW(
                None, "runas", exe, params, str(Path.cwd()), 1
            )
            return int(rc) > 32
        except Exception as exc:
            self.log("error", f"[service] elevation launch failed: {exc}")
            return False

    def _refresh_mod_issue_summary(self) -> None:
        ids = sorted(self.unavailable_mod_ids)
        if ids:
            text = f"Unavailable Mods: {len(ids)} ({', '.join(ids[:6])}{' ...' if len(ids) > 6 else ''})"
            self.mod_issues_snapshot = text
        else:
            self.mod_issues_snapshot = "Unavailable Mods: none"
        if hasattr(self, "mod_issue_summary_var"):
            self.mod_issue_summary_var.set(self.mod_issues_snapshot)

    def validate_and_fix_mods(self) -> None:
        ids = parse_mod_ids(self.mods_box.get("1.0", "end"))
        summary = summarize_mod_issues(
            ids,
            catalog=self.mod_catalog_entries,
            unavailable_ids=list(self.unavailable_mod_ids),
        )
        normalized = resolve_enabled(
            summary.valid_ids, self.mod_catalog_entries, strict=False
        )
        self.mods_box.delete("1.0", "end")
        self.mods_box.insert(
            "1.0", ("\n".join(normalized) + "\n") if normalized else ""
        )
        self.sync_text_to_selected_mods()
        notes = []
        if summary.invalid_format:
            notes.append(f"invalid_format={len(summary.invalid_format)}")
        if summary.duplicate_ids:
            notes.append(f"duplicates={len(summary.duplicate_ids)}")
        if summary.unknown_ids:
            notes.append(f"unknown={len(summary.unknown_ids)}")
        if summary.unavailable_ids:
            notes.append(f"unavailable={len(summary.unavailable_ids)}")
        if notes:
            self.present_action_error(
                ActionError(
                    code="mods_fixed_with_warnings",
                    summary="Mods normalized with warnings.",
                    next_action="Review unavailable/unknown IDs and remove if needed.",
                    detail=", ".join(notes),
                )
            )
        else:
            self._set_action_status(
                "Mods validated and normalized.",
                "No invalid/duplicate/unknown IDs found.",
            )
        self.log(
            "success", f"[mods] validate+fix completed ({len(normalized)} enabled)"
        )

    def remove_unavailable_mods(self) -> None:
        if not self.unavailable_mod_ids:
            self._set_action_status(
                "No unavailable mods to remove.",
                "Server has not flagged invalid UGC IDs this run.",
            )
            return
        ids = [
            x
            for x in parse_mod_ids(self.mods_box.get("1.0", "end"))
            if x not in self.unavailable_mod_ids
        ]
        ids = resolve_enabled(ids, self.mod_catalog_entries, strict=False)
        self.mods_box.delete("1.0", "end")
        self.mods_box.insert("1.0", ("\n".join(ids) + "\n") if ids else "")
        self.sync_text_to_selected_mods()
        removed = len(self.unavailable_mod_ids)
        self.unavailable_mod_ids.clear()
        self._refresh_mod_issue_summary()
        self._set_action_status(
            "Unavailable mods removed from enabled list.",
            "Click Write Files to persist updated mod set.",
            f"removed_count={removed}",
        )
        self.log(
            "success", f"[mods] removed {removed} unavailable IDs from enabled list"
        )

    def save_mod_profile(self) -> None:
        self.sync_selected_mods_to_text()
        name = (self.mod_profile_var.get().strip() or "default_mods").replace(" ", "_")
        (MOD_PROFILES_DIR / f"{name}.txt").write_text(
            self.mods_box.get("1.0", "end").strip() + "\n", encoding="utf-8"
        )
        self._refresh_mod_profiles()
        self.mod_profile_var.set(name)
        self.log("success", f"[mods] saved profile {name}")

    def load_mod_profile(self) -> None:
        name = (self.mod_profile_var.get().strip() or "default_mods").replace(" ", "_")
        path = MOD_PROFILES_DIR / f"{name}.txt"
        if not path.exists():
            self.log("error", f"[mods] profile not found: {name}")
            return
        self.mods_box.delete("1.0", "end")
        self.mods_box.insert("1.0", path.read_text(encoding="utf-8", errors="replace"))
        self.sync_text_to_selected_mods()
        self.log("success", f"[mods] loaded profile {name}")

    def validate_mods(self) -> None:
        ids = parse_mod_ids(self.mods_box.get("1.0", "end"))
        summary = summarize_mod_issues(
            ids,
            catalog=self.mod_catalog_entries,
            unavailable_ids=list(self.unavailable_mod_ids),
        )
        self.log(
            "info",
            f"[mods] valid={len(summary.valid_ids)} invalid={len(summary.invalid_format)} dup={len(summary.duplicate_ids)} unknown={len(summary.unknown_ids)} unavailable={len(summary.unavailable_ids)}",
        )
        if (
            summary.invalid_format
            or summary.duplicate_ids
            or summary.unknown_ids
            or summary.unavailable_ids
        ):
            self.present_action_error(
                ActionError(
                    code="mods_validation_warn",
                    summary="Mod validation found issues.",
                    next_action="Use Validate & Fix, then remove unavailable IDs if listed.",
                    detail=(
                        f"invalid={len(summary.invalid_format)} "
                        f"duplicates={len(summary.duplicate_ids)} "
                        f"unknown={len(summary.unknown_ids)} "
                        f"unavailable={len(summary.unavailable_ids)}"
                    ),
                )
            )
        else:
            self._set_action_status(
                "Mod validation passed.", "No invalid or duplicate mod IDs detected."
            )

    def fix_mod_list(self) -> None:
        self.sync_selected_mods_to_text()
        raw = self.mods_box.get("1.0", "end")
        ids = resolve_enabled(
            parse_mod_ids(raw), self.mod_catalog_entries, strict=False
        )
        normalized = "\n".join(ids) + ("\n" if ids else "")
        self.mods_box.delete("1.0", "end")
        self.mods_box.insert("1.0", normalized)
        self.sync_text_to_selected_mods()
        self.log("success", f"[mods] normalized {len(ids)} unique IDs")

    def check_mod_compatibility(self) -> None:
        self._pull_cfg_from_ui()
        self.sync_selected_mods_to_text()
        ids = parse_mod_ids(self.mods_box.get("1.0", "end"))
        notes = []
        if self.cfg.server_map == "Etis" and len(ids) > 25:
            notes.append("Etis map with high mod count may increase load times.")
        if len(ids) > 40:
            notes.append("Very high mod count can impact stability.")
        if not notes:
            notes.append("No local compatibility warnings found.")
        for n in notes:
            self.log("warn" if "may" in n or "high" in n else "success", f"[mods] {n}")

    def refresh_mod_catalog_view(self) -> None:
        query = (
            getattr(self, "mod_search_var", tk.StringVar(value="")).get()
            if hasattr(self, "mod_search_var")
            else ""
        ).strip()
        category = (
            getattr(self, "mod_category_var", tk.StringVar(value="All")).get()
            if hasattr(self, "mod_category_var")
            else "All"
        ).strip()
        self.mod_catalog_filtered = filter_entries(
            self.mod_catalog_entries, query=query, category=category
        )
        if hasattr(self, "mod_category_menu"):
            self.mod_category_menu.configure(
                values=catalog_categories(self.mod_catalog_entries)
            )
        if hasattr(self, "mod_pack_menu"):
            values = list(self.mod_pack_data.keys()) or ["Common Realistic PvP"]
            self.mod_pack_menu.configure(values=values)
            if values and self.mod_pack_var.get() not in values:
                self.mod_pack_var.set(values[0])
        if not hasattr(self, "mod_catalog_scroll"):
            return
        for w in self.mod_catalog_scroll.winfo_children():
            w.destroy()
        for entry in self.mod_catalog_filtered:
            row = ctk.CTkFrame(self.mod_catalog_scroll, fg_color="transparent")
            row.pack(fill="x", padx=4, pady=2)
            var = self.selected_mod_vars.get(entry.id)
            if var is None:
                var = tk.BooleanVar(value=(entry.id in self.selected_mod_ids))
                self.selected_mod_vars[entry.id] = var
            ctk.CTkCheckBox(
                row,
                text=f"{entry.name} ({entry.id})",
                variable=var,
                command=lambda mod_id=entry.id: self._toggle_mod_selection(mod_id),
            ).pack(side="left", anchor="w")
            ctk.CTkLabel(row, text=entry.category, text_color=UI["muted"]).pack(
                side="right", padx=(8, 0)
            )

    def _toggle_mod_selection(self, mod_id: str) -> None:
        var = self.selected_mod_vars.get(mod_id)
        if var and var.get():
            self.selected_mod_ids.add(mod_id)
        else:
            self.selected_mod_ids.discard(mod_id)

    def sync_selected_mods_to_text(self) -> None:
        self.selected_mod_ids = {
            mod_id for mod_id, var in self.selected_mod_vars.items() if bool(var.get())
        }
        ids = resolve_enabled(
            sorted(self.selected_mod_ids), self.mod_catalog_entries, strict=False
        )
        self.mods_box.delete("1.0", "end")
        self.mods_box.insert("1.0", ("\n".join(ids) + "\n") if ids else "")
        self.selected_mod_ids = set(ids)
        for mod_id, var in self.selected_mod_vars.items():
            var.set(mod_id in self.selected_mod_ids)
        self.log("info", f"[mods] synced {len(ids)} enabled mod IDs")
        self._set_action_status(
            "Browser selection synced to enabled IDs.",
            "Write Files to apply on next start.",
        )

    def sync_text_to_selected_mods(self) -> None:
        ids = set(
            resolve_enabled(
                parse_mod_ids(self.mods_box.get("1.0", "end")),
                self.mod_catalog_entries,
                strict=False,
            )
        )
        self.selected_mod_ids = ids
        for mod_id, var in self.selected_mod_vars.items():
            var.set(mod_id in ids)
        self.log("info", f"[mods] loaded {len(ids)} IDs into browser selection")
        self._set_action_status(
            "Browser selection loaded from Advanced Text Mode.",
            "Catalog selection remains canonical for normal flow.",
        )

    def apply_selected_mod_pack(self) -> None:
        name = self.mod_pack_var.get().strip()
        mods = self.mod_pack_data.get(name, [])
        if not mods:
            self.log("warn", f"[mods] pack not found or empty: {name}")
            return
        self.selected_mod_ids = set(
            resolve_enabled(mods, self.mod_catalog_entries, strict=False)
        )
        for mod_id, var in self.selected_mod_vars.items():
            var.set(mod_id in self.selected_mod_ids)
        self.sync_selected_mods_to_text()
        self.log(
            "success",
            f"[mods] applied pack: {name} ({len(self.selected_mod_ids)} mods)",
        )

    def import_mod_catalog_from_url(self) -> None:
        url = simpledialog.askstring("Import Mod Catalog", "Paste remote JSON URL:")
        if not url:
            return
        try:
            entries = import_remote(url.strip())
        except Exception as exc:
            self.log("error", f"[mods] remote import failed: {exc}")
            return
        merged = {x.id: x for x in self.mod_catalog_entries}
        for item in entries:
            merged[item.id] = item
        self.mod_catalog_entries = sorted(
            merged.values(), key=lambda x: (x.category.lower(), x.name.lower())
        )
        self.vars["mod_catalog_url"].set(url.strip())
        self.refresh_mod_catalog_view()
        self.log("success", f"[mods] imported {len(entries)} entries from remote")

    def save_mod_catalog_local(self) -> None:
        try:
            save_local(MOD_CATALOG_FILE, self.mod_catalog_entries)
            self.log("success", f"[mods] catalog saved: {MOD_CATALOG_FILE}")
        except Exception as exc:
            self.log("error", f"[mods] failed to save catalog: {exc}")

    def reset_catalog_defaults(self) -> None:
        defaults = ServerConfig()
        for item in self.catalog:
            if item.key in self.vars:
                self.vars[item.key].set(getattr(defaults, item.key))
        self.log("success", "[catalog] defaults reset")

    def load_generated_snapshot(self) -> None:
        self._pull_cfg_from_ui()
        snap = snapshot_payload(self.cfg)
        self.raw_game_box.delete("1.0", "end")
        self.raw_game_box.insert("1.0", snap["Game.ini"])
        self.raw_gus_box.delete("1.0", "end")
        self.raw_gus_box.insert("1.0", snap["GameUserSettings.ini"])
        self.vars["use_raw_ini"].set(True)
        self.log("success", "[raw] loaded generated snapshot")

    def preview_config_diff(self) -> None:
        self._pull_cfg_from_ui()
        game_pending = (
            self.cfg.raw_game_ini
            if (self.cfg.use_raw_ini and self.cfg.raw_game_ini.strip())
            else snapshot_payload(self.cfg)["Game.ini"]
        )
        gus_pending = (
            self.cfg.raw_gameusersettings_ini
            if (self.cfg.use_raw_ini and self.cfg.raw_gameusersettings_ini.strip())
            else snapshot_payload(self.cfg)["GameUserSettings.ini"]
        )
        d1 = preview_diff(cfg_dir(self.cfg) / "Game.ini", game_pending)
        d2 = preview_diff(cfg_dir(self.cfg) / "GameUserSettings.ini", gus_pending)
        out = d1 + "\n\n" + d2
        self.ops_box.delete("1.0", "end")
        self.ops_box.insert("1.0", out if out.strip() else "No diff.\n")
        self.tabs.set(TAB_OPERATIONS)
        self.log("info", "[diff] preview generated")

    def save_profile(self) -> None:
        self._pull_cfg_from_ui()
        name = (self.profile_var.get().strip() or "default").replace(" ", "_")
        target = PROFILES_DIR / f"{name}.json"
        payload = vars(self.cfg).copy()
        scrub_persisted_secrets(payload)
        wrapped = {
            "metadata": vars(
                ProfileMetadata(
                    created_at=now_iso(),
                    updated_at=now_iso(),
                    template_origin=self.template_var.get(),
                    ui_mode=self.mode_var.get(),
                    last_runtime_mode=self.cfg.last_runtime_mode,
                )
            ),
            "config": payload,
        }
        target.write_text(json.dumps(wrapped, indent=2), encoding="utf-8")
        self.log("success", f"[profile] saved {name}")
        self._refresh_profiles()

    def load_profile(self) -> None:
        name = (self.profile_var.get().strip() or "default").replace(" ", "_")
        path = PROFILES_DIR / f"{name}.json"
        if not path.exists():
            self.log("error", f"[profile] not found: {name}")
            return
        payload = json.loads(path.read_text(encoding="utf-8"))
        if "config" in payload:
            cfg_data = payload["config"]
        else:
            cfg_data = payload
        cfg_data = migrate_payload(cfg_data)
        self.cfg = ServerConfig(**cfg_data)
        self._bind_core_vars()
        self._push_cfg_to_ui()
        self._render_catalog()
        self._refresh_status()
        self.log("success", f"[profile] loaded {name}")

    def delete_profile(self) -> None:
        name = (self.profile_var.get().strip() or "default").replace(" ", "_")
        path = PROFILES_DIR / f"{name}.json"
        if not path.exists():
            self.log("warn", f"[profile] not found: {name}")
            return
        path.unlink()
        self.log("success", f"[profile] deleted {name}")
        self._refresh_profiles()

    def create_backup(self) -> None:
        self._pull_cfg_from_ui()
        cfg = cfg_dir(self.cfg)
        saved = Path(self.cfg.install_dir) / "PathOfTitans" / "Saved"
        temp = BACKUPS_DIR / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        temp.mkdir(parents=True, exist_ok=True)
        copied = 0
        for src in [
            cfg / "Game.ini",
            cfg / "GameUserSettings.ini",
            saved / "MOTD.txt",
            saved / "Rules.txt",
            Path(self.cfg.install_dir) / "Start.bat",
            Path(self.cfg.install_dir) / "Update.bat",
        ]:
            if src.exists():
                shutil.copy2(src, temp / src.name)
                copied += 1
        if copied == 0:
            shutil.rmtree(temp, ignore_errors=True)
            self.log("warn", "[backup] nothing to back up yet")
            return
        base = BACKUPS_DIR / temp.name
        zip_path = shutil.make_archive(str(base), "zip", str(temp))
        shutil.rmtree(temp, ignore_errors=True)
        self._refresh_backups()
        self.backup_var.set(Path(zip_path).name)
        self.log("success", f"[backup] created {Path(zip_path).name}")
        self.prune_backups()

    def restore_backup(self) -> None:
        name = self.backup_var.get().strip()
        if not name:
            messagebox.showwarning("Restore", "Select a backup first.")
            return
        src = BACKUPS_DIR / name
        if not src.exists():
            messagebox.showerror("Restore", "Backup file not found.")
            return
        temp = BACKUPS_DIR / f"_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.unpack_archive(str(src), str(temp), "zip")
        cfg_dir(self.cfg).mkdir(parents=True, exist_ok=True)
        saved = Path(self.cfg.install_dir) / "PathOfTitans" / "Saved"
        saved.mkdir(parents=True, exist_ok=True)
        Path(self.cfg.install_dir).mkdir(parents=True, exist_ok=True)
        for f in temp.glob("*"):
            low = f.name.lower()
            if low in {"game.ini", "gameusersettings.ini"}:
                shutil.copy2(f, cfg_dir(self.cfg) / f.name)
            elif low in {"motd.txt", "rules.txt"}:
                shutil.copy2(f, saved / f.name)
            elif low in {"start.bat", "update.bat"}:
                shutil.copy2(f, Path(self.cfg.install_dir) / f.name)
        shutil.rmtree(temp, ignore_errors=True)
        self.log("success", f"[backup] restored {name}")

    def prune_backups(self) -> None:
        self._pull_cfg_from_ui()
        files = sorted(
            BACKUPS_DIR.glob("backup_*.zip"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        keep_count = int(self.cfg.backup_retention_count or 12)
        max_age_days = int(self.cfg.backup_retention_days or 30)
        now = datetime.now().timestamp()
        removed = 0
        for idx, path in enumerate(files):
            age_days = (now - path.stat().st_mtime) / 86400.0
            if idx >= keep_count or age_days > max_age_days:
                try:
                    path.unlink()
                    removed += 1
                except Exception:
                    continue
        if removed:
            self.log("warn", f"[backup] pruned {removed} old backup(s)")
        self._refresh_backups()

    def open_backups_folder(self) -> None:
        BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(str(BACKUPS_DIR))

    def save_token_to_env(self) -> None:
        token = self.vars["auth_token"].get().strip()
        if not token:
            messagebox.showwarning("Token", "Token field is empty.")
            return
        try:
            set_user_env_token(token)
        except Exception as exc:
            messagebox.showerror("Token", f"Failed to save AG_AUTH_TOKEN:\n{exc}")
            self.log("error", f"[token] failed to save AG_AUTH_TOKEN: {exc}")
            return
        os.environ["AG_AUTH_TOKEN"] = token
        self.vars["auth_token"].set("")
        self.runtime.unlock_auth()
        if is_probably_truncated_token(token):
            self.log(
                "warn",
                "[token] token length is exactly 1023; verify it was copied completely before launching",
            )
        self.log("success", f"[token] saved to AG_AUTH_TOKEN (len={len(token)})")
        self._refresh_status()

    def test_token_health(self) -> None:
        tok, source = resolve_auth_token_with_source(self.vars["auth_token"].get())
        if tok:
            if is_probably_truncated_token(tok):
                self.log(
                    "error",
                    f"[token] AG_AUTH_TOKEN appears truncated (len=1023, source={source})",
                )
                self.log(
                    "warn",
                    "[token] re-save token via Save Token To Env before update/start",
                )
            elif len(tok) > 1023:
                self.log(
                    "warn",
                    f"[token] token is very long (len={len(tok)}, source={source}), but not a known truncation pattern",
                )
                self.runtime.unlock_auth()
                self.log(
                    "success", f"[token] available, length={len(tok)}, source={source}"
                )
            else:
                self.runtime.unlock_auth()
                self.log(
                    "success", f"[token] available, length={len(tok)}, source={source}"
                )
        else:
            self.log("error", "[token] missing")
        self._refresh_status()

    def open_token_page(self) -> None:
        try:
            webbrowser.open("https://alderongames.com/oauth/hosting-token")
            self.log("info", "[token] opened hosting token page")
        except Exception as exc:
            self.log("error", f"[token] failed to open token page: {exc}")

    def browse_install_dir(self) -> None:
        current = str(self.vars["install_dir"].get()).strip() or r"D:\PoT-Server"
        chosen = filedialog.askdirectory(initialdir=current, mustexist=False)
        if not chosen:
            return
        self.vars["install_dir"].set(chosen)
        self._pull_cfg_from_ui()
        self._refresh_status()
        self.log("success", f"[quick-start] install directory set to {chosen}")

    def open_install_folder(self) -> None:
        p = Path(self.vars["install_dir"].get().strip() or r"D:\PoT-Server")
        p.mkdir(parents=True, exist_ok=True)
        os.startfile(str(p))

    def generate_guid(self) -> None:
        self.vars["server_guid"].set(str(uuid.uuid4()))
        self.log("success", "[guid] generated")

    def render_logs(self) -> None:
        filt = self.log_filter_var.get().strip()
        allowed = {
            "All": {"info", "success", "warn", "error", "cmd"},
            "Commands": {"cmd"},
            "Success": {"success"},
            "Warnings": {"warn"},
            "Errors": {"error"},
        }.get(filt, {"info", "success", "warn", "error", "cmd"})
        self.app_log_box.delete("1.0", "end")
        self.proc_log_box.delete("1.0", "end")
        for lvl, src, msg in self.log_history:
            if lvl not in allowed:
                continue
            target = self.proc_log_box if src == "process" else self.app_log_box
            self._insert_log_line(target, f"[{lvl}] {msg}\n", lvl)

    def clear_logs(self) -> None:
        self.log_history.clear()
        self.app_log_box.delete("1.0", "end")
        self.proc_log_box.delete("1.0", "end")

    def export_logs(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".log",
            initialfile=f"pot_admin_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",
            filetypes=[("Log files", "*.log"), ("Text", "*.txt"), ("All", "*.*")],
        )
        if not path:
            return
        text = (
            "\n".join([f"[{lvl}][{src}] {msg}" for lvl, src, msg in self.log_history])
            + "\n"
        )
        Path(path).write_text(text, encoding="utf-8")
        self.log("success", f"[logs] exported {path}")

    def export_runtime_timeline(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".log",
            initialfile=f"startup_timeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",
            filetypes=[("Log files", "*.log"), ("Text", "*.txt"), ("All", "*.*")],
        )
        if not path:
            return
        Path(path).write_text(self.runtime.render_timeline(), encoding="utf-8")
        self.log("success", f"[runtime] timeline exported {path}")

    def log(self, level: str, message: str, source: str = "app") -> None:
        safe_message = redact_sensitive(message)
        self.log_history.append((level, source, safe_message))
        prefix = {
            "success": "[OK]",
            "warn": "[WARN]",
            "error": "[ERR]",
            "cmd": "[CMD]",
            "info": "[INFO]",
        }.get(level, "[INFO]")
        line = f"{prefix} {safe_message}"
        if self._closing:
            return
        if source == "process":
            target = getattr(self, "proc_log_box", None)
        else:
            target = getattr(self, "app_log_box", None)
        if not self._widget_alive(target):
            return
        self._insert_log_line(target, f"{line}\n", level)
        try:
            target.see("end")
        except Exception:
            pass

    def _insert_log_line(self, box: ctk.CTkTextbox, line: str, level: str) -> None:
        try:
            box.insert("end", line, level)
        except Exception:
            try:
                box.insert("end", line)
            except Exception:
                return

    def toggle_quick_help(self) -> None:
        if self.quick_help_collapsed:
            self.quick_help.pack(fill="both", expand=True, padx=12, pady=(0, 12))
            self.quick_help_collapsed = False
            self.log("info", "[ui] quick help expanded")
        else:
            self.quick_help.pack_forget()
            self.quick_help_collapsed = True
            self.log("info", "[ui] quick help collapsed")
