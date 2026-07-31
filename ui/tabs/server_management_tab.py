from __future__ import annotations

import customtkinter as ctk


def build_server_management_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_rowconfigure(2, weight=1)

    runtime_row = ctk.CTkFrame(tab)
    runtime_row.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
    ctk.CTkLabel(
        runtime_row,
        text="Runtime",
        text_color=app.UI["accent"],
        font=ctk.CTkFont(weight="bold"),
    ).grid(row=0, column=0, sticky="w", padx=(10, 8), pady=(8, 4))
    runtime_actions = ctk.CTkFrame(runtime_row, fg_color="transparent")
    runtime_actions.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 8))
    app._bind_flow_grid(
        runtime_actions,
        [
            ctk.CTkButton(runtime_actions, text="Start", command=app.start_server),
            ctk.CTkButton(runtime_actions, text="Stop", command=app.stop_server),
            ctk.CTkButton(runtime_actions, text="Restart", command=app.restart_server),
            ctk.CTkButton(runtime_actions, text="Run Update", command=app.run_update),
            ctk.CTkButton(runtime_actions, text="Smart Start", command=app.smart_start),
        ],
        min_item_width=170,
        max_columns=3,
    )

    service_row = ctk.CTkFrame(tab)
    service_row.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
    ctk.CTkLabel(
        service_row,
        text="Service",
        text_color=app.UI["muted"],
        font=ctk.CTkFont(weight="bold"),
    ).grid(row=0, column=0, sticky="w", padx=(10, 8), pady=(8, 4))
    service_actions = ctk.CTkFrame(service_row, fg_color="transparent")
    service_actions.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 8))
    app._bind_flow_grid(
        service_actions,
        [
            ctk.CTkButton(
                service_actions,
                text="Scan Service Setup",
                command=app.scan_service_setup,
            ),
            ctk.CTkButton(
                service_actions,
                text="Discover NSSM",
                command=app.discover_nssm,
            ),
            ctk.CTkButton(
                service_actions,
                text="Install Service",
                command=app.install_service,
            ),
            ctk.CTkButton(
                service_actions,
                text="Install If Needed",
                command=app.install_service_if_needed,
            ),
            ctk.CTkButton(
                service_actions,
                text="Start Service",
                command=app.start_service,
            ),
            ctk.CTkButton(
                service_actions,
                text="Stop Service",
                command=app.stop_service,
            ),
            ctk.CTkButton(
                service_actions,
                text="Restart Service",
                command=app.restart_service,
            ),
            ctk.CTkButton(
                service_actions,
                text="Service Status",
                command=app.status_service,
            ),
            ctk.CTkButton(
                service_actions,
                text="Remove Service",
                command=app.remove_service,
            ),
        ],
        min_item_width=200,
        max_columns=3,
    )

    scroll = ctk.CTkScrollableFrame(tab)
    scroll.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))
    app._row_entry(scroll, "Service Name", "service_name")
    app._row_entry(scroll, "NSSM Path", "nssm_path")
    app._row_entry(scroll, "Service Log Dir", "service_log_dir")
    app._row_check(scroll, "Service Auto Start", "service_autostart")
