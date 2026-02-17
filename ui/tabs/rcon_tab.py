from __future__ import annotations

import customtkinter as ctk


def build_rcon_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_rowconfigure(2, weight=1)

    row = ctk.CTkFrame(tab)
    row.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
    ctk.CTkLabel(row, text="Source RCON", text_color=app.UI["accent"], font=ctk.CTkFont(weight="bold")).pack(
        side="left", padx=(10, 8), pady=8
    )
    for text, cmd in [
        ("Ensure mcrcon", app.ensure_mcrcon_tool),
        ("Test RCON", app.test_rcon_connection),
        ("Send Command", app.send_rcon_command),
        ("Clear Output", app.clear_rcon_output),
    ]:
        ctk.CTkButton(row, text=text, command=cmd).pack(side="left", padx=4, pady=8)

    form = ctk.CTkScrollableFrame(tab)
    form.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 8))
    app._row_entry(form, "RCON Host", "rcon_host")
    app._row_slider(form, "RCON Port", "rcon_port", 1000, 65535)
    app._row_entry(form, "RCON Password", "rcon_password", show="*")
    app._row_check(form, "Auto-manage mcrcon binary", "mcrcon_auto_manage")
    app._row_entry(form, "mcrcon Path", "mcrcon_path")
    app._row_slider(form, "RCON Timeout Seconds", "rcon_timeout_sec", 1, 30)

    cmd_row = ctk.CTkFrame(form, fg_color="transparent")
    cmd_row.pack(fill="x", pady=8)
    ctk.CTkLabel(cmd_row, text="Command", width=210, anchor="w").pack(side="left", padx=(0, 8))
    ctk.CTkEntry(cmd_row, textvariable=app.vars["rcon_last_command"]).pack(fill="x", expand=True)

    preset_row = ctk.CTkFrame(form, fg_color="transparent")
    preset_row.pack(fill="x", pady=6)
    ctk.CTkLabel(preset_row, text="Preset Command", width=210, anchor="w").pack(side="left", padx=(0, 8))
    app.rcon_preset_menu = ctk.CTkOptionMenu(
        preset_row,
        variable=app.rcon_preset_var,
        values=app.rcon_presets,
        command=lambda value: app.apply_rcon_preset(value),
    )
    app.rcon_preset_menu.pack(fill="x", expand=True)

    app.rcon_output_box = ctk.CTkTextbox(tab)
    app.rcon_output_box.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))
