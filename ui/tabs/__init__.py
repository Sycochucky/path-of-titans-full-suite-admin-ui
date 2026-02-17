from ui.tabs.config_catalog_tab import build_config_catalog_tab
from ui.tabs.gameplay_rules_tab import build_gameplay_rules_tab
from ui.tabs.logs_export_tab import build_logs_export_tab
from ui.tabs.mods_tab import build_mods_tab
from ui.tabs.operations_tab import build_operations_tab
from ui.tabs.profiles_backups_tab import build_profiles_backups_tab
from ui.tabs.quick_start_tab import build_quick_start_tab
from ui.tabs.raw_ini_tab import build_raw_ini_tab
from ui.tabs.runtime_control_tab import build_runtime_control_tab
from ui.tabs.service_manager_tab import build_service_manager_tab

__all__ = [
    "build_quick_start_tab",
    "build_runtime_control_tab",
    "build_gameplay_rules_tab",
    "build_mods_tab",
    "build_config_catalog_tab",
    "build_raw_ini_tab",
    "build_operations_tab",
    "build_service_manager_tab",
    "build_logs_export_tab",
    "build_profiles_backups_tab",
]
