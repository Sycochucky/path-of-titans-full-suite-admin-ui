from __future__ import annotations

import customtkinter as ctk


def build_logs_export_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_columnconfigure(1, weight=1)
    tab.grid_rowconfigure(1, weight=1)
    top = ctk.CTkFrame(tab)
    top.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(14, 8))
    ctk.CTkLabel(top, text="Filter").pack(side="left", padx=(10, 6))
    ctk.CTkOptionMenu(
        top,
        variable=app.log_filter_var,
        values=["All", "Commands", "Success", "Warnings", "Errors"],
    ).pack(side="left", padx=(0, 6))
    ctk.CTkButton(top, text="Apply", command=app.render_logs).pack(side="left", padx=4)
    ctk.CTkButton(top, text="Export Logs", command=app.export_logs).pack(side="left", padx=4)
    ctk.CTkButton(top, text="Clear Logs", command=app.clear_logs).pack(side="left", padx=4)
    ctk.CTkButton(top, text="Export Startup Timeline", command=app.export_runtime_timeline).pack(side="left", padx=4)

    app.app_log_box = ctk.CTkTextbox(tab, fg_color=app.UI["surface_alt"])
    app.proc_log_box = ctk.CTkTextbox(tab, fg_color=app.UI["surface_alt"])
    app.app_log_box.grid(row=1, column=0, sticky="nsew", padx=(14, 6), pady=(0, 14))
    app.proc_log_box.grid(row=1, column=1, sticky="nsew", padx=(6, 14), pady=(0, 14))
    app.app_log_box.insert("1.0", "App Logs\n========\n")
    app.proc_log_box.insert("1.0", "Process Logs\n============\n")
