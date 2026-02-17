from __future__ import annotations

import customtkinter as ctk


def build_quick_start_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    panel = ctk.CTkFrame(tab, fg_color=app.UI["surface"], corner_radius=14)
    panel.pack(fill="x", padx=14, pady=14)
    ctk.CTkLabel(panel, text="Quick Setup", font=ctk.CTkFont(size=20, weight="bold")).pack(
        anchor="w", padx=12, pady=(10, 4)
    )
    ctk.CTkLabel(
        panel,
        text="One-click bootstrapping for first-time setup and daily operations.",
        text_color=app.UI["muted"],
    ).pack(anchor="w", padx=12, pady=(0, 10))

    row = ctk.CTkFrame(panel, fg_color="transparent")
    row.pack(fill="x", padx=12, pady=(0, 12))
    ctk.CTkButton(
        row, text="Quick Setup + Install", command=app.quick_setup, fg_color=app.UI["accent"], hover_color="#1ea36f"
    ).pack(side="left", padx=(0, 8))
    ctk.CTkButton(
        row,
        text="Quick Setup + Write Files",
        command=app.quick_setup_and_write,
        fg_color=app.UI["accent_2"],
        hover_color="#2f89da",
    ).pack(side="left", padx=(0, 8))
    ctk.CTkButton(
        row,
        text="Quick Setup + Install + Start",
        command=app.quick_setup_install_and_start,
        fg_color=app.UI["accent"],
        hover_color="#1ea36f",
    ).pack(side="left", padx=(0, 8))
    ctk.CTkButton(row, text="Auto Heal & Start", command=app.auto_repair_and_start).pack(
        side="left", padx=(0, 8)
    )
    ctk.CTkButton(row, text="Update -> Start Pipeline", command=app.pipeline_update_start).pack(side="left")

    profiles = ctk.CTkFrame(panel, fg_color="transparent")
    profiles.pack(fill="x", padx=12, pady=(0, 12))
    ctk.CTkLabel(profiles, text="Profile").pack(side="left", padx=(0, 6))
    app.profile_menu = ctk.CTkComboBox(profiles, variable=app.profile_var, values=["default"])
    app.profile_menu.pack(side="left", padx=(0, 8))
    ctk.CTkButton(profiles, text="Save Profile", command=app.save_profile).pack(side="left", padx=4)
    ctk.CTkButton(profiles, text="Load Profile", command=app.load_profile).pack(side="left", padx=4)

    tools = ctk.CTkFrame(panel, fg_color="transparent")
    tools.pack(fill="x", padx=12, pady=(0, 8))
    ctk.CTkButton(
        tools,
        text="Toggle Quick Help",
        command=app.toggle_quick_help,
        fg_color=app.UI["surface_alt"],
        hover_color="#22364a",
    ).pack(side="left")

    status = ctk.CTkTextbox(panel, height=220, fg_color=app.UI["surface_alt"])
    status.pack(fill="both", expand=True, padx=12, pady=(0, 12))
    status.insert(
        "1.0",
        "Use this tab for the shortest path to a running server.\n"
        "1) Set token/env\n2) Pick install directory\n3) Quick Setup + Install + Start\n"
        "Fallback: Quick Setup + Write Files -> Smart Start\n",
    )
    status.configure(state="disabled")
    app.quick_help = status
