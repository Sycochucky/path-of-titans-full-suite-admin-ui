from __future__ import annotations

import tkinter as tk

import customtkinter as ctk


def build_config_catalog_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_rowconfigure(1, weight=1)
    top = ctk.CTkFrame(tab)
    top.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
    app.catalog_search_var = tk.StringVar(value="")
    ctk.CTkLabel(top, text="Search").pack(side="left", padx=(10, 6))
    ctk.CTkEntry(top, textvariable=app.catalog_search_var, width=260).pack(side="left", padx=(0, 8))
    ctk.CTkButton(top, text="Apply Filter", command=app._render_catalog).pack(side="left", padx=4)
    ctk.CTkButton(top, text="Reset Section Defaults", command=app.reset_catalog_defaults).pack(side="left", padx=4)
    ctk.CTkButton(top, text="Preview Config Diff", command=app.preview_config_diff).pack(side="left", padx=4)
    ctk.CTkButton(top, text="Export Timeline", command=app.export_runtime_timeline).pack(side="left", padx=4)

    app.catalog_scroll = ctk.CTkScrollableFrame(tab)
    app.catalog_scroll.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
