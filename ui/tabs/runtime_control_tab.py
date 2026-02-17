from __future__ import annotations

import customtkinter as ctk


def build_runtime_control_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_rowconfigure(2, weight=1)

    actions = ctk.CTkFrame(tab)
    actions.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
    ctk.CTkLabel(actions, text="Recommended", text_color=app.UI["accent"], font=ctk.CTkFont(weight="bold")).pack(
        side="left", padx=(10, 6), pady=8
    )
    for text, cmd in [
        ("Smart Start", app.smart_start),
        ("Run Update", app.run_update),
        ("Start", app.start_server),
        ("Stop", app.stop_server),
        ("Restart", app.restart_server),
    ]:
        ctk.CTkButton(actions, text=text, command=cmd).pack(side="left", padx=4, pady=8)

    app.runtime_show_advanced_var = ctk.BooleanVar(value=False)
    ctk.CTkCheckBox(
        actions,
        text="Show Advanced Actions",
        variable=app.runtime_show_advanced_var,
        command=app.toggle_runtime_advanced_actions,
    ).pack(side="left", padx=(10, 4), pady=8)

    app.runtime_advanced_actions = ctk.CTkFrame(tab)
    app.runtime_advanced_actions.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
    ctk.CTkLabel(
        app.runtime_advanced_actions,
        text="Advanced Actions",
        text_color=app.UI["muted"],
        font=ctk.CTkFont(weight="bold"),
    ).pack(side="left", padx=(10, 8), pady=8)
    ctk.CTkButton(app.runtime_advanced_actions, text="Update + Restart", command=app.pipeline_update_start).pack(
        side="left", padx=4, pady=8
    )
    ctk.CTkButton(app.runtime_advanced_actions, text="Auto Heal & Start", command=app.auto_repair_and_start).pack(
        side="left", padx=4, pady=8
    )
    app.runtime_advanced_actions.grid_remove()

    chips = ctk.CTkFrame(actions, fg_color="transparent")
    chips.pack(side="right", padx=8)
    ctk.CTkLabel(chips, textvariable=app.runtime_state_var, text_color=app.UI["accent_2"]).pack(side="left", padx=6)
    ctk.CTkLabel(chips, textvariable=app.runtime_pid_var, text_color=app.UI["muted"]).pack(side="left", padx=6)
    ctk.CTkLabel(chips, textvariable=app.runtime_uptime_var, text_color=app.UI["muted"]).pack(side="left", padx=6)
    ctk.CTkLabel(chips, textvariable=app.runtime_health_var, text_color=app.UI["muted"]).pack(side="left", padx=6)
    ctk.CTkLabel(chips, textvariable=app.status_recovery_var, text_color=app.UI["warn"]).pack(side="left", padx=6)

    scroll = ctk.CTkScrollableFrame(tab)
    scroll.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))

    app._row_entry(scroll, "Install Directory", "install_dir")
    app._row_entry(scroll, "Server Name", "server_name")
    app._row_entry(scroll, "Server Password", "server_password")
    app._row_entry(scroll, "Discord Code", "server_discord")
    app._row_dropdown(scroll, "Runtime Mode", "runtime_mode", ["Hybrid Safe", "Manual Only", "Service Only"])
    app._row_dropdown(scroll, "Branch", "beta_branch", ["production", "demo-public-test"])
    app._row_dropdown(scroll, "Database", "database", ["Local", "Remote"])
    app._row_dropdown(scroll, "Map", "server_map", ["", "Gondwa", "Panjura", "Etis"])
    app._row_slider(scroll, "Port", "port", 1000, 65535)
    app._row_slider(scroll, "RCON Port", "rcon_port", 1000, 65535)
    app._row_entry(scroll, "Server GUID", "server_guid")
    app._row_entry(scroll, "Auth Token (session only)", "auth_token", show="*")
    app._row_entry(scroll, "Extra Launch Args", "extra_launch_args")
    app._row_check(scroll, "Watchdog Enabled", "watchdog_enabled")
    app._row_slider(scroll, "Watchdog Interval Seconds", "watchdog_interval_sec", 2, 30)
    app._row_slider(scroll, "Auto-Heal Retry Limit", "auto_heal_max_retries", 0, 5)
    app._row_slider(scroll, "Startup Timeout Seconds", "startup_timeout_sec", 30, 240)
    app._row_dropdown(scroll, "Unsafe Lock Policy", "unsafe_lock_policy", ["crash_gated", "immediate", "warn_only"])
    app._row_dropdown(scroll, "Map URL Policy", "map_url_policy", ["crash_gated", "immediate", "warn_only"])
    app._row_dropdown(
        scroll,
        "Auto-Heal Write Policy",
        "auto_heal_write_policy",
        ["write_once_backup_once", "write_each_backup_once", "write_backup_each"],
    )

    buttons = ctk.CTkFrame(scroll, fg_color="transparent")
    buttons.pack(fill="x", pady=10)
    ctk.CTkButton(buttons, text="Generate GUID", command=app.generate_guid).pack(side="left", padx=(0, 8))
    ctk.CTkButton(buttons, text="Save Token To Env", command=app.save_token_to_env).pack(side="left", padx=(0, 8))
    ctk.CTkButton(buttons, text="Test Token Health", command=app.test_token_health).pack(side="left", padx=(0, 8))
    ctk.CTkButton(buttons, text="Clear Token Field", command=lambda: app.vars["auth_token"].set("")).pack(
        side="left", padx=(0, 8)
    )
    ctk.CTkButton(buttons, text="Open Token Page", command=app.open_token_page).pack(side="left", padx=(0, 8))
    ctk.CTkButton(buttons, text="Open Install Folder", command=app.open_install_folder).pack(side="left")
