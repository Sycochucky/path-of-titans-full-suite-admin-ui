from __future__ import annotations

import customtkinter as ctk


def build_gameplay_rules_tab(app, tab) -> None:
    scroll = ctk.CTkScrollableFrame(tab)
    scroll.pack(fill="both", expand=True, padx=14, pady=14)
    for label, key in [
        ("Fall Damage", "fall_damage"),
        ("Growth Enabled", "growth"),
        ("Allow Map", "allow_map"),
        ("Allow Minimap", "allow_minimap"),
        ("Allow 3D Markers", "allow_3d_map_markers"),
        ("Global Chat", "global_chat"),
        ("Dynamic Time Of Day", "dynamic_tod"),
        ("Restrict Carnivore Grouping", "restrict_carn_group"),
        ("Restrict Herbivore Grouping", "restrict_herb_group"),
        ("BattlEye Enabled", "battl_eye"),
        ("Raw INI Override", "use_raw_ini"),
    ]:
        app._row_check(scroll, label, key)
    for key, lo, hi in [
        ("passive_growth_per_min", 0.0, 0.02),
        ("quest_growth_multiplier", 0.1, 3.0),
        ("quest_marks_multiplier", 0.5, 10.0),
        ("min_growth_after_death", 0.0, 1.0),
        ("in_combat_duration", 15, 300),
        ("start_time", 0, 2400),
        ("day_length", 15, 180),
        ("night_length", 10, 120),
        ("max_group_size", 1, 20),
        ("max_players", 20, 200),
    ]:
        app._row_slider(scroll, key.replace("_", " ").title(), key, lo, hi)
    app._row_entry(scroll, "MOTD", "motd_text", multiline=True)
    app._row_entry(scroll, "Rules", "rules_text", multiline=True)
