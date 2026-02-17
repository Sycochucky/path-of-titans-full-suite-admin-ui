from __future__ import annotations

import customtkinter as ctk


def build_operations_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_rowconfigure(2, weight=1)

    common_row = ctk.CTkFrame(tab)
    common_row.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
    ctk.CTkLabel(common_row, text="Common", text_color=app.UI["accent"], font=ctk.CTkFont(weight="bold")).pack(
        side="left", padx=(10, 8), pady=8
    )
    for text, cmd in [
        ("Run Diagnostics", app.run_diagnostics_ui),
        ("Recreate Missing Files", app.recreate_missing_files),
        ("Install Firewall Rules", app.install_firewall_rules),
        ("Check Ports", app.check_ports_ui),
    ]:
        ctk.CTkButton(common_row, text=text, command=cmd).pack(side="left", padx=4, pady=8)

    advanced_row = ctk.CTkFrame(tab)
    advanced_row.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
    ctk.CTkLabel(advanced_row, text="Advanced", text_color=app.UI["muted"], font=ctk.CTkFont(weight="bold")).pack(
        side="left", padx=(10, 8), pady=8
    )
    for text, cmd in [
        ("Reset Progression Section", app.reset_progression_section),
        ("Create Daily Restart", app.create_restart_task),
        ("Delete Restart Task", app.delete_restart_task),
        ("Create Nightly Backup Task", app.create_nightly_backup_task),
        ("Create Weekly Update Task", app.create_weekly_update_task),
    ]:
        ctk.CTkButton(advanced_row, text=text, command=cmd).pack(side="left", padx=4, pady=8)
    app.ops_box = ctk.CTkTextbox(tab)
    app.ops_box.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))
