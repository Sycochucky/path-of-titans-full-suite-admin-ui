from __future__ import annotations

import customtkinter as ctk


def build_server_management_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_rowconfigure(2, weight=1)

    runtime_row = ctk.CTkFrame(tab)
    runtime_row.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
    ctk.CTkLabel(runtime_row, text="Runtime", text_color=app.UI["accent"], font=ctk.CTkFont(weight="bold")).pack(
        side="left", padx=(10, 8), pady=8
    )
    for text, cmd in [
        ("Start", app.start_server),
        ("Stop", app.stop_server),
        ("Restart", app.restart_server),
        ("Run Update", app.run_update),
        ("Smart Start", app.smart_start),
    ]:
        ctk.CTkButton(runtime_row, text=text, command=cmd).pack(side="left", padx=4, pady=8)

    service_row = ctk.CTkFrame(tab)
    service_row.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
    ctk.CTkLabel(service_row, text="Service", text_color=app.UI["muted"], font=ctk.CTkFont(weight="bold")).pack(
        side="left", padx=(10, 8), pady=8
    )
    for text, cmd in [
        ("Scan Service Setup", app.scan_service_setup),
        ("Discover NSSM", app.discover_nssm),
        ("Install Service", app.install_service),
        ("Install If Needed", app.install_service_if_needed),
        ("Start Service", app.start_service),
        ("Stop Service", app.stop_service),
        ("Restart Service", app.restart_service),
        ("Service Status", app.status_service),
        ("Remove Service", app.remove_service),
    ]:
        ctk.CTkButton(service_row, text=text, command=cmd).pack(side="left", padx=4, pady=8)

    scroll = ctk.CTkScrollableFrame(tab)
    scroll.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))
    app._row_entry(scroll, "Service Name", "service_name")
    app._row_entry(scroll, "NSSM Path", "nssm_path")
    app._row_entry(scroll, "Service Log Dir", "service_log_dir")
    app._row_check(scroll, "Service Auto Start", "service_autostart")
