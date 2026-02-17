from __future__ import annotations

import tkinter as tk

import customtkinter as ctk


def build_mods_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=2)
    tab.grid_columnconfigure(1, weight=3)
    tab.grid_rowconfigure(1, weight=1)

    header = ctk.CTkFrame(tab)
    header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(14, 8))
    ctk.CTkLabel(header, text="Mods (Canonical Pipeline)", font=ctk.CTkFont(size=16, weight="bold")).pack(
        side="left", padx=10, pady=8
    )
    ctk.CTkLabel(
        header,
        text="Select -> Optional Pack -> Validate & Fix -> Write Files",
        text_color=app.UI["muted"],
    ).pack(side="left", padx=(8, 6))
    ctk.CTkButton(header, text="Validate & Fix", command=app.validate_and_fix_mods).pack(side="left", padx=4)
    ctk.CTkButton(header, text="Write Files", command=app.write_files).pack(side="left", padx=4)
    ctk.CTkButton(header, text="Remove Unavailable", command=app.remove_unavailable_mods).pack(side="left", padx=4)

    ctk.CTkLabel(header, text="Mod Profile").pack(side="left", padx=(16, 6))
    app.mod_profile_menu = ctk.CTkComboBox(header, variable=app.mod_profile_var, values=["default_mods"])
    app.mod_profile_menu.pack(side="left", padx=(0, 8))
    ctk.CTkButton(header, text="Save Profile", command=app.save_mod_profile).pack(side="left", padx=4)
    ctk.CTkButton(header, text="Load Profile", command=app.load_mod_profile).pack(side="left", padx=4)
    ctk.CTkButton(header, text="Compatibility Check", command=app.check_mod_compatibility).pack(side="left", padx=4)

    left = ctk.CTkFrame(tab)
    left.grid(row=1, column=0, sticky="nsew", padx=(14, 6), pady=(0, 14))
    left.grid_columnconfigure(0, weight=1)
    left.grid_rowconfigure(2, weight=1)

    app.mod_search_var = tk.StringVar(value="")
    app.mod_category_var = tk.StringVar(value="All")
    app.mod_pack_var = tk.StringVar(value="Common Realistic PvP")
    row1 = ctk.CTkFrame(left, fg_color="transparent")
    row1.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
    ctk.CTkLabel(row1, text="Search").pack(side="left", padx=(0, 6))
    ctk.CTkEntry(row1, textvariable=app.mod_search_var, width=200).pack(side="left", padx=(0, 6))
    app.mod_category_menu = ctk.CTkOptionMenu(row1, variable=app.mod_category_var, values=["All"])
    app.mod_category_menu.pack(side="left", padx=(0, 6))
    ctk.CTkButton(row1, text="Filter", command=app.refresh_mod_catalog_view).pack(side="left", padx=4)

    row2 = ctk.CTkFrame(left, fg_color="transparent")
    row2.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 6))
    app.mod_pack_menu = ctk.CTkOptionMenu(row2, variable=app.mod_pack_var, values=["Common Realistic PvP"])
    app.mod_pack_menu.pack(side="left", padx=(0, 6))
    ctk.CTkButton(row2, text="Apply Pack", command=app.apply_selected_mod_pack).pack(side="left", padx=4)
    ctk.CTkButton(row2, text="Sync Browser -> Enabled", command=app.sync_selected_mods_to_text).pack(side="left", padx=4)

    app.mod_catalog_scroll = ctk.CTkScrollableFrame(left)
    app.mod_catalog_scroll.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 8))

    app.mod_issue_summary_var = tk.StringVar(value="Unavailable Mods: none")
    ctk.CTkLabel(left, textvariable=app.mod_issue_summary_var, text_color=app.UI["warn"]).grid(
        row=3, column=0, sticky="ew", padx=8, pady=(0, 8)
    )

    right = ctk.CTkFrame(tab)
    right.grid(row=1, column=1, sticky="nsew", padx=(6, 14), pady=(0, 14))
    right.grid_columnconfigure(0, weight=1)
    right.grid_rowconfigure(5, weight=1)
    ctk.CTkLabel(right, text="Advanced Source Import", text_color=app.UI["muted"], font=ctk.CTkFont(weight="bold")).grid(
        row=0, column=0, sticky="w", padx=8, pady=(8, 4)
    )
    app.mods_show_import_var = tk.BooleanVar(value=False)
    ctk.CTkCheckBox(
        right,
        text="Show Advanced Source Import",
        variable=app.mods_show_import_var,
        command=app.toggle_mods_advanced_import,
    ).grid(row=1, column=0, sticky="w", padx=8, pady=(0, 6))
    app.mods_import_frame = ctk.CTkFrame(right, fg_color="transparent")
    app.mods_import_frame.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 8))
    ctk.CTkButton(app.mods_import_frame, text="Import Remote Catalog", command=app.import_mod_catalog_from_url).pack(
        side="left", padx=4
    )
    ctk.CTkButton(app.mods_import_frame, text="Save Catalog", command=app.save_mod_catalog_local).pack(side="left", padx=4)
    app.mods_import_frame.grid_remove()

    ctk.CTkLabel(right, text="Advanced Text Mode", text_color=app.UI["muted"], font=ctk.CTkFont(weight="bold")).grid(
        row=3, column=0, sticky="w", padx=8, pady=(2, 4)
    )
    app.mods_show_text_var = tk.BooleanVar(value=False)
    ctk.CTkCheckBox(
        right,
        text="Show Raw Enabled IDs (Advanced)",
        variable=app.mods_show_text_var,
        command=app.toggle_mods_advanced_text,
    ).grid(row=4, column=0, sticky="w", padx=8, pady=(0, 6))

    app.mods_text_frame = ctk.CTkFrame(right, fg_color="transparent")
    app.mods_text_frame.grid(row=5, column=0, sticky="nsew", padx=8, pady=(0, 8))
    app.mods_text_frame.grid_columnconfigure(0, weight=1)
    app.mods_text_frame.grid_rowconfigure(0, weight=1)
    app.mods_box = ctk.CTkTextbox(app.mods_text_frame)
    app.mods_box.grid(row=0, column=0, sticky="nsew")
    footer = ctk.CTkFrame(app.mods_text_frame, fg_color="transparent")
    footer.grid(row=1, column=0, sticky="ew", pady=(6, 0))
    ctk.CTkButton(footer, text="Resync from Text", command=app.sync_text_to_selected_mods).pack(side="left", padx=4)
    ctk.CTkButton(footer, text="Normalize Text IDs", command=app.fix_mod_list).pack(side="left", padx=4)
    app.mods_text_frame.grid_remove()
