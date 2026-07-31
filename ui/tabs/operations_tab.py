from __future__ import annotations

import customtkinter as ctk


def build_operations_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_rowconfigure(2, weight=1)

    common_row = ctk.CTkFrame(tab)
    common_row.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
    ctk.CTkLabel(
        common_row,
        text="Common",
        text_color=app.UI["accent"],
        font=ctk.CTkFont(weight="bold"),
    ).grid(row=0, column=0, sticky="w", padx=(10, 8), pady=(8, 4))
    common_actions = ctk.CTkFrame(common_row, fg_color="transparent")
    common_actions.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 8))
    app._bind_flow_grid(
        common_actions,
        [
            ctk.CTkButton(
                common_actions,
                text="Run Diagnostics",
                command=app.run_diagnostics_ui,
            ),
            ctk.CTkButton(
                common_actions,
                text="Recreate Missing Files",
                command=app.recreate_missing_files,
            ),
            ctk.CTkButton(
                common_actions,
                text="Install Firewall Rules",
                command=app.install_firewall_rules,
            ),
            ctk.CTkButton(
                common_actions,
                text="Check Ports",
                command=app.check_ports_ui,
            ),
        ],
        min_item_width=220,
        max_columns=2,
    )

    advanced_row = ctk.CTkFrame(tab)
    advanced_row.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
    ctk.CTkLabel(
        advanced_row,
        text="Advanced",
        text_color=app.UI["muted"],
        font=ctk.CTkFont(weight="bold"),
    ).grid(row=0, column=0, sticky="w", padx=(10, 8), pady=(8, 4))
    advanced_actions = ctk.CTkFrame(advanced_row, fg_color="transparent")
    advanced_actions.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 8))
    app._bind_flow_grid(
        advanced_actions,
        [
            ctk.CTkButton(
                advanced_actions,
                text="Reset Progression Section",
                command=app.reset_progression_section,
            ),
            ctk.CTkButton(
                advanced_actions,
                text="Create Daily Restart",
                command=app.create_restart_task,
            ),
            ctk.CTkButton(
                advanced_actions,
                text="Delete Restart Task",
                command=app.delete_restart_task,
            ),
            ctk.CTkButton(
                advanced_actions,
                text="Create Nightly Backup Task",
                command=app.create_nightly_backup_task,
            ),
            ctk.CTkButton(
                advanced_actions,
                text="Create Weekly Update Task",
                command=app.create_weekly_update_task,
            ),
        ],
        min_item_width=230,
        max_columns=2,
    )

    app.ops_box = ctk.CTkTextbox(tab)
    app.ops_box.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))
