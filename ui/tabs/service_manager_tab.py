from __future__ import annotations

import customtkinter as ctk


def build_service_manager_tab(app, tab) -> None:
    scroll = ctk.CTkScrollableFrame(tab)
    scroll.pack(fill="both", expand=True, padx=14, pady=14)
    app._row_entry(scroll, "Service Name", "service_name")
    app._row_entry(scroll, "NSSM Path", "nssm_path")
    app._row_entry(scroll, "Service Log Dir", "service_log_dir")
    app._row_check(scroll, "Service Auto Start", "service_autostart")
    row = ctk.CTkFrame(scroll, fg_color="transparent")
    row.pack(fill="x", pady=10)
    for text, cmd in [
        ("Discover NSSM", app.discover_nssm),
        ("Install Service", app.install_service),
        ("Start Service", app.start_service),
        ("Stop Service", app.stop_service),
        ("Restart Service", app.restart_service),
        ("Service Status", app.status_service),
        ("Remove Service", app.remove_service),
    ]:
        ctk.CTkButton(row, text=text, command=cmd).pack(side="left", padx=4)
