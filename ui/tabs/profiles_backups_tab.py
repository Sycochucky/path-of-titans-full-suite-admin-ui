from __future__ import annotations

import customtkinter as ctk


def build_profiles_backups_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    tab.grid_columnconfigure(1, weight=1)
    tab.grid_rowconfigure(1, weight=1)

    left = ctk.CTkFrame(tab)
    left.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(14, 6), pady=14)
    ctk.CTkLabel(left, text="Profiles", font=ctk.CTkFont(size=16, weight="bold")).pack(
        anchor="w", padx=10, pady=(10, 4)
    )
    row = ctk.CTkFrame(left, fg_color="transparent")
    row.pack(fill="x", padx=10, pady=(0, 10))
    app.profile_menu_backups = ctk.CTkComboBox(row, variable=app.profile_var, values=["default"])
    app.profile_menu_backups.pack(side="left", padx=(0, 8))
    ctk.CTkButton(row, text="Save", command=app.save_profile).pack(side="left", padx=4)
    ctk.CTkButton(row, text="Load", command=app.load_profile).pack(side="left", padx=4)
    ctk.CTkButton(row, text="Delete", command=app.delete_profile).pack(side="left", padx=4)

    ctk.CTkLabel(
        left,
        text="Retention",
        text_color=app.UI["muted"],
    ).pack(anchor="w", padx=10, pady=(8, 2))
    app._row_slider(left, "Retention Count", "backup_retention_count", 1, 60)
    app._row_slider(left, "Retention Days", "backup_retention_days", 1, 120)
    ctk.CTkButton(left, text="Apply Retention Cleanup", command=app.prune_backups).pack(
        anchor="w", padx=10, pady=(8, 12)
    )

    right_top = ctk.CTkFrame(tab)
    right_top.grid(row=0, column=1, sticky="nsew", padx=(6, 14), pady=(14, 8))
    ctk.CTkLabel(right_top, text="Backups", font=ctk.CTkFont(size=16, weight="bold")).pack(
        anchor="w", padx=10, pady=(10, 4)
    )
    controls = ctk.CTkFrame(right_top, fg_color="transparent")
    controls.pack(fill="x", padx=10, pady=(0, 8))
    app.backup_menu = ctk.CTkComboBox(controls, variable=app.backup_var, values=[])
    app.backup_menu.pack(side="left", padx=(0, 8))
    ctk.CTkButton(controls, text="Create Backup", command=app.create_backup).pack(side="left", padx=4)
    ctk.CTkButton(controls, text="Restore", command=app.restore_backup).pack(side="left", padx=4)
    ctk.CTkButton(controls, text="Open Backups Folder", command=app.open_backups_folder).pack(side="left", padx=4)

    right_bottom = ctk.CTkTextbox(tab)
    right_bottom.grid(row=1, column=1, sticky="nsew", padx=(6, 14), pady=(0, 14))
    right_bottom.insert(
        "1.0",
        "Profile + Backup workflow\n"
        "- Save profile after major changes\n"
        "- Create backup before experiments\n"
        "- Use retention cleanup to keep disk tidy\n",
    )
    right_bottom.configure(state="disabled")
