from __future__ import annotations

import customtkinter as ctk


def build_gameplay_rules_tab(app, tab) -> None:
    scroll = ctk.CTkScrollableFrame(tab)
    scroll.pack(fill="both", expand=True, padx=14, pady=14)
    for label, key in [
        ("Allow Chat", "server_allow_chat"),
        ("Name Tags", "server_name_tags"),
        ("Waystones Enabled", "server_waystones"),
        ("Home Caves Enabled", "server_home_caves"),
        ("Well Rested Buff", "server_well_rested_buff"),
        ("Fish Enabled", "server_fish"),
        ("Water Quality System", "server_water_quality_system"),
        ("Fall Damage", "fall_damage"),
        ("Growth Enabled", "growth"),
        ("Allow Map", "allow_map"),
        ("Allow Minimap", "allow_minimap"),
        ("Allow 3D Markers", "allow_3d_map_markers"),
        ("Global Chat", "global_chat"),
        ("Auto Restart", "auto_restart"),
        ("Dynamic Time Of Day", "dynamic_tod"),
        ("Restrict Carnivore Grouping", "restrict_carn_group"),
        ("Restrict Herbivore Grouping", "restrict_herb_group"),
        ("BattlEye Enabled", "battl_eye"),
        ("Raw INI Override", "use_raw_ini"),
    ]:
        app._row_check(scroll, label, key)
    for key, lo, hi in [
        ("passive_growth_per_min", 0.0, 0.2),
        ("quest_growth_multiplier", 0.0, 20.0),
        ("quest_marks_multiplier", 0.0, 50.0),
        ("min_growth_after_death", 0.0, 1.0),
        ("in_combat_duration", 15, 3600),
        ("server_dead_body_time", 0, 86400),
        ("server_respawn_time", 0, 1440),
        ("server_footprint_lifetime", 0, 3600),
        ("start_time", 0, 2400),
        ("day_length", 5, 1440),
        ("night_length", 5, 1440),
        ("max_group_size", 1, 100),
        ("max_group_leader_communication_distance", 1000, 200000),
        ("max_players", 20, 500),
    ]:
        app._row_slider(scroll, key.replace("_", " ").title(), key, lo, hi)
    app._row_entry(scroll, "MOTD", "motd_text", multiline=True)
    app._row_entry(scroll, "Rules", "rules_text", multiline=True)
    app._row_entry(
        scroll,
        "Extra IGameSession Settings (key=value per line)",
        "extra_igamesession_ini",
        multiline=True,
    )
    app._row_entry(
        scroll,
        "Extra IGameMode Settings (key=value per line)",
        "extra_igamemode_ini",
        multiline=True,
    )
