from __future__ import annotations

import customtkinter as ctk


def build_runtime_control_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_rowconfigure(2, weight=1)

    actions = ctk.CTkFrame(tab)
    actions.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
    app.runtime_show_advanced_var = ctk.BooleanVar(value=False)
    ctk.CTkLabel(
        actions,
        text="Recommended",
        text_color=app.UI["accent"],
        font=ctk.CTkFont(weight="bold"),
    ).grid(row=0, column=0, sticky="w", padx=(10, 8), pady=(8, 4))
    action_buttons = ctk.CTkFrame(actions, fg_color="transparent")
    action_buttons.grid(row=1, column=0, sticky="ew", padx=6)
    app._bind_flow_grid(
        action_buttons,
        [
            ctk.CTkButton(action_buttons, text="Smart Start", command=app.smart_start),
            ctk.CTkButton(action_buttons, text="Run Update", command=app.run_update),
            ctk.CTkButton(action_buttons, text="Start", command=app.start_server),
            ctk.CTkButton(action_buttons, text="Stop", command=app.stop_server),
            ctk.CTkButton(action_buttons, text="Restart", command=app.restart_server),
            ctk.CTkCheckBox(
                action_buttons,
                text="Show Advanced Actions",
                variable=app.runtime_show_advanced_var,
                command=app.toggle_runtime_advanced_actions,
            ),
        ],
        min_item_width=170,
        max_columns=4,
    )

    chips = ctk.CTkFrame(actions, fg_color="transparent")
    chips.grid(row=2, column=0, sticky="ew", padx=6, pady=(4, 8))
    app._bind_flow_grid(
        chips,
        [
            ctk.CTkLabel(
                chips,
                textvariable=app.runtime_state_var,
                text_color=app.UI["accent_2"],
            ),
            ctk.CTkLabel(
                chips, textvariable=app.runtime_pid_var, text_color=app.UI["muted"]
            ),
            ctk.CTkLabel(
                chips,
                textvariable=app.runtime_uptime_var,
                text_color=app.UI["muted"],
            ),
            ctk.CTkLabel(
                chips,
                textvariable=app.runtime_health_var,
                text_color=app.UI["muted"],
            ),
            ctk.CTkLabel(
                chips,
                textvariable=app.status_recovery_var,
                text_color=app.UI["warn"],
            ),
        ],
        min_item_width=170,
        max_columns=4,
    )

    app.runtime_advanced_actions = ctk.CTkFrame(tab)
    app.runtime_advanced_actions.grid(
        row=1, column=0, sticky="ew", padx=14, pady=(0, 8)
    )
    ctk.CTkLabel(
        app.runtime_advanced_actions,
        text="Advanced Actions",
        text_color=app.UI["muted"],
        font=ctk.CTkFont(weight="bold"),
    ).grid(row=0, column=0, sticky="w", padx=(10, 8), pady=(8, 4))
    advanced_buttons = ctk.CTkFrame(
        app.runtime_advanced_actions, fg_color="transparent"
    )
    advanced_buttons.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 8))
    app._bind_flow_grid(
        advanced_buttons,
        [
            ctk.CTkButton(
                advanced_buttons,
                text="Update + Restart",
                command=app.pipeline_update_start,
            ),
            ctk.CTkButton(
                advanced_buttons,
                text="Auto Heal & Start",
                command=app.auto_repair_and_start,
            ),
        ],
        min_item_width=190,
        max_columns=2,
    )
    app.runtime_advanced_actions.grid_remove()

    scroll = ctk.CTkScrollableFrame(tab)
    scroll.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))

    app._row_entry(scroll, "Install Directory", "install_dir")
    app._row_entry(scroll, "Server Name", "server_name")
    app._row_entry(scroll, "Server Password", "server_password")
    app._row_entry(scroll, "Discord Code", "server_discord")
    app._row_dropdown(
        scroll,
        "Runtime Mode",
        "runtime_mode",
        ["Hybrid Safe", "Manual Only", "Service Only"],
    )
    app._row_dropdown(
        scroll, "Branch", "beta_branch", ["production", "demo-public-test"]
    )
    app._row_dropdown(scroll, "Database", "database", ["Local", "Remote"])
    app._row_dropdown(
        scroll,
        "Map",
        "server_map",
        ["", "Gondwa", "Panjura", "Etis", "Riparia"],
    )
    app._row_slider(scroll, "Port", "port", 1000, 65535)
    app._row_slider(scroll, "RCON Port", "rcon_port", 1000, 65535)
    app._row_entry(scroll, "Server GUID", "server_guid")
    app._row_entry(scroll, "Auth Token (session only)", "auth_token", show="*")
    app._row_entry(scroll, "Extra Launch Args", "extra_launch_args")
    app._row_check(scroll, "Watchdog Enabled", "watchdog_enabled")
    app._row_slider(
        scroll, "Watchdog Interval Seconds", "watchdog_interval_sec", 1, 300
    )
    app._row_slider(scroll, "Auto-Heal Retry Limit", "auto_heal_max_retries", 0, 5)
    app._row_slider(scroll, "Startup Timeout Seconds", "startup_timeout_sec", 10, 3600)
    app._row_dropdown(
        scroll,
        "Unsafe Lock Policy",
        "unsafe_lock_policy",
        ["crash_gated", "immediate", "warn_only"],
    )
    app._row_dropdown(
        scroll,
        "Map URL Policy",
        "map_url_policy",
        ["crash_gated", "immediate", "warn_only"],
    )
    app._row_dropdown(
        scroll,
        "Auto-Heal Write Policy",
        "auto_heal_write_policy",
        ["write_once_backup_once", "write_each_backup_once", "write_backup_each"],
    )

    buttons = ctk.CTkFrame(scroll, fg_color="transparent")
    buttons.pack(fill="x", pady=10)
    app._bind_flow_grid(
        buttons,
        [
            ctk.CTkButton(buttons, text="Generate GUID", command=app.generate_guid),
            ctk.CTkButton(
                buttons, text="Save Token To Env", command=app.save_token_to_env
            ),
            ctk.CTkButton(
                buttons, text="Test Token Health", command=app.test_token_health
            ),
            ctk.CTkButton(
                buttons,
                text="Clear Token Field",
                command=lambda: app.vars["auth_token"].set(""),
            ),
            ctk.CTkButton(buttons, text="Open Token Page", command=app.open_token_page),
            ctk.CTkButton(
                buttons,
                text="Open Install Folder",
                command=app.open_install_folder,
            ),
        ],
        min_item_width=200,
        max_columns=3,
    )
