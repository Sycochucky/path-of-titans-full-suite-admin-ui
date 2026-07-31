from __future__ import annotations

import customtkinter as ctk


def build_quick_start_tab(app, tab) -> None:
    tab.grid_columnconfigure(0, weight=1)
    panel = ctk.CTkFrame(tab, fg_color=app.UI["surface"], corner_radius=14)
    panel.pack(fill="x", padx=14, pady=14)
    ctk.CTkLabel(
        panel, text="Quick Setup", font=ctk.CTkFont(size=20, weight="bold")
    ).pack(anchor="w", padx=12, pady=(10, 4))
    ctk.CTkLabel(
        panel,
        text="One-click bootstrapping for first-time setup and daily operations.",
        text_color=app.UI["muted"],
    ).pack(anchor="w", padx=12, pady=(0, 10))

    checklist = ctk.CTkFrame(panel, fg_color=app.UI["surface_alt"], corner_radius=10)
    checklist.pack(fill="x", padx=12, pady=(0, 10))
    ctk.CTkLabel(
        checklist,
        text="Guided Checklist",
        font=ctk.CTkFont(weight="bold"),
    ).pack(anchor="w", padx=10, pady=(8, 2))
    ctk.CTkLabel(
        checklist,
        textvariable=app.quick_preflight_var,
        text_color=app.UI["accent"],
    ).pack(anchor="w", padx=10, pady=(0, 8))

    setup = ctk.CTkFrame(panel, fg_color="transparent")
    setup.pack(fill="x", padx=12, pady=(0, 12))

    install_row = ctk.CTkFrame(setup, fg_color="transparent")
    install_row.pack(fill="x", pady=(0, 6))
    install_row.grid_columnconfigure(1, weight=1)
    ctk.CTkLabel(install_row, text="Install Directory", width=170, anchor="w").grid(
        row=0, column=0, sticky="w", padx=(0, 8), pady=2
    )
    ctk.CTkEntry(install_row, textvariable=app.vars["install_dir"]).grid(
        row=0, column=1, sticky="ew", padx=(0, 8), pady=2
    )
    install_actions = ctk.CTkFrame(install_row, fg_color="transparent")
    install_actions.grid(row=0, column=2, sticky="e")
    app._bind_flow_grid(
        install_actions,
        [
            ctk.CTkButton(
                install_actions, text="Browse", command=app.browse_install_dir
            ),
            ctk.CTkButton(
                install_actions, text="Open", command=app.open_install_folder
            ),
        ],
        min_item_width=120,
        max_columns=2,
    )

    token_row = ctk.CTkFrame(setup, fg_color="transparent")
    token_row.pack(fill="x", pady=(0, 6))
    token_row.grid_columnconfigure(1, weight=1)
    ctk.CTkLabel(token_row, text="Hosting Token", width=170, anchor="w").grid(
        row=0, column=0, sticky="w", padx=(0, 8), pady=2
    )
    ctk.CTkEntry(token_row, textvariable=app.vars["auth_token"], show="*").grid(
        row=0, column=1, sticky="ew", padx=(0, 8), pady=2
    )
    token_actions = ctk.CTkFrame(token_row, fg_color="transparent")
    token_actions.grid(row=0, column=2, sticky="e")
    app._bind_flow_grid(
        token_actions,
        [
            ctk.CTkButton(
                token_actions,
                text="Save Token To Env",
                command=app.save_token_to_env,
            ),
            ctk.CTkButton(token_actions, text="Test", command=app.test_token_health),
            ctk.CTkButton(token_actions, text="Get Token", command=app.open_token_page),
        ],
        min_item_width=150,
        max_columns=2,
    )

    guid_row = ctk.CTkFrame(setup, fg_color="transparent")
    guid_row.pack(fill="x")
    guid_row.grid_columnconfigure(1, weight=1)
    ctk.CTkLabel(guid_row, text="Server GUID", width=170, anchor="w").grid(
        row=0, column=0, sticky="w", padx=(0, 8), pady=2
    )
    ctk.CTkEntry(guid_row, textvariable=app.vars["server_guid"]).grid(
        row=0, column=1, sticky="ew", padx=(0, 8), pady=2
    )
    guid_actions = ctk.CTkFrame(guid_row, fg_color="transparent")
    guid_actions.grid(row=0, column=2, sticky="e")
    app._bind_flow_grid(
        guid_actions,
        [
            ctk.CTkButton(
                guid_actions, text="Generate GUID", command=app.generate_guid
            ),
            ctk.CTkButton(
                guid_actions,
                text="Run Setup Preflight",
                command=app.run_setup_preflight,
            ),
            ctk.CTkButton(
                guid_actions,
                text="Guided Setup + Install + Start",
                command=app.guided_setup_install_and_start,
                fg_color=app.UI["accent"],
                hover_color="#1ea36f",
            ),
        ],
        min_item_width=230,
        max_columns=1,
    )

    row = ctk.CTkFrame(panel, fg_color="transparent")
    row.pack(fill="x", padx=12, pady=(0, 12))
    app._bind_flow_grid(
        row,
        [
            ctk.CTkButton(
                row,
                text="Quick Setup + Install",
                command=app.quick_setup,
                fg_color=app.UI["accent"],
                hover_color="#1ea36f",
            ),
            ctk.CTkButton(
                row,
                text="Quick Setup + Write Files",
                command=app.quick_setup_and_write,
                fg_color=app.UI["accent_2"],
                hover_color="#2f89da",
            ),
            ctk.CTkButton(
                row,
                text="Quick Setup + Install + Start",
                command=app.quick_setup_install_and_start,
                fg_color=app.UI["accent"],
                hover_color="#1ea36f",
            ),
            ctk.CTkButton(
                row, text="Auto Heal & Start", command=app.auto_repair_and_start
            ),
            ctk.CTkButton(
                row,
                text="Update -> Start Pipeline",
                command=app.pipeline_update_start,
            ),
        ],
        min_item_width=300,
        max_columns=2,
    )

    profiles = ctk.CTkFrame(panel, fg_color="transparent")
    profiles.pack(fill="x", padx=12, pady=(0, 12))
    app.profile_menu = ctk.CTkComboBox(
        profiles, variable=app.profile_var, values=["default"]
    )
    app._bind_flow_grid(
        profiles,
        [
            ctk.CTkLabel(profiles, text="Profile"),
            app.profile_menu,
            ctk.CTkButton(profiles, text="Save Profile", command=app.save_profile),
            ctk.CTkButton(profiles, text="Load Profile", command=app.load_profile),
        ],
        min_item_width=140,
        max_columns=3,
    )

    tools = ctk.CTkFrame(panel, fg_color="transparent")
    tools.pack(fill="x", padx=12, pady=(0, 8))
    app._bind_flow_grid(
        tools,
        [
            ctk.CTkButton(
                tools,
                text="Toggle Quick Help",
                command=app.toggle_quick_help,
                fg_color=app.UI["surface_alt"],
                hover_color="#22364a",
            )
        ],
        min_item_width=220,
        max_columns=1,
    )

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
