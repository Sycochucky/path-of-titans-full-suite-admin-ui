from __future__ import annotations

import customtkinter as ctk


def build_raw_ini_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_columnconfigure(1, weight=1)
    tab.grid_rowconfigure(1, weight=1)
    top = ctk.CTkFrame(tab)
    top.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(14, 8))
    ctk.CTkButton(top, text="Load Generated Snapshot", command=app.load_generated_snapshot).pack(
        side="left", padx=(10, 6), pady=8
    )
    ctk.CTkButton(top, text="Write Raw INI", command=app.write_files).pack(side="left", padx=6)
    ctk.CTkButton(top, text="Preview Diff", command=app.preview_config_diff).pack(side="left", padx=6)

    app.raw_game_box = ctk.CTkTextbox(tab)
    app.raw_gus_box = ctk.CTkTextbox(tab)
    app.raw_game_box.grid(row=1, column=0, sticky="nsew", padx=(14, 6), pady=(0, 14))
    app.raw_gus_box.grid(row=1, column=1, sticky="nsew", padx=(6, 14), pady=(0, 14))
