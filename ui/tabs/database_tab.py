from __future__ import annotations

import customtkinter as ctk


def build_database_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_rowconfigure(2, weight=1)

    actions = ctk.CTkFrame(tab)
    actions.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
    ctk.CTkLabel(actions, text="Database", text_color=app.UI["accent"], font=ctk.CTkFont(weight="bold")).pack(
        side="left", padx=(10, 8), pady=8
    )
    for text, cmd in [
        ("Scan Local", app.db_scan_local),
        ("Load Record", app.db_load_record),
        ("Apply Guided Edit", app.db_apply_guided_edit),
        ("Backup Selected", app.db_backup_now),
        ("Remote Diagnostics", app.db_run_remote_diagnostics),
    ]:
        ctk.CTkButton(actions, text=text, command=cmd).pack(side="left", padx=4, pady=8)

    form = ctk.CTkScrollableFrame(tab)
    form.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 8))

    app._row_dropdown(form, "Database Mode", "database", ["Local", "Remote"])
    app._row_entry(form, "DatabaseCache Host", "database_cache_host")
    app._row_slider(form, "DatabaseCache Port", "database_cache_port", 1, 65535)
    app._row_entry(form, "DatabaseCache Password", "database_cache_password", show="*")
    app._row_entry(form, "Player ID Filter", "database_player_id_filter")

    pick_row = ctk.CTkFrame(form, fg_color="transparent")
    pick_row.pack(fill="x", pady=6)
    ctk.CTkLabel(pick_row, text="Local DB JSON File", width=210, anchor="w").pack(side="left", padx=(0, 8))
    app.db_file_menu = ctk.CTkOptionMenu(pick_row, variable=app.db_selected_file_var, values=["(none)"])
    app.db_file_menu.pack(fill="x", expand=True)

    edit_row = ctk.CTkFrame(form, fg_color="transparent")
    edit_row.pack(fill="x", pady=6)
    ctk.CTkLabel(edit_row, text="Marks (optional)", width=210, anchor="w").pack(side="left", padx=(0, 8))
    ctk.CTkEntry(edit_row, textvariable=app.db_marks_var).pack(fill="x", expand=True)

    growth_row = ctk.CTkFrame(form, fg_color="transparent")
    growth_row.pack(fill="x", pady=6)
    ctk.CTkLabel(growth_row, text="Growth 0.0 - 1.0 (optional)", width=210, anchor="w").pack(side="left", padx=(0, 8))
    ctk.CTkEntry(growth_row, textvariable=app.db_growth_var).pack(fill="x", expand=True)

    app.db_output_box = ctk.CTkTextbox(tab)
    app.db_output_box.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))
