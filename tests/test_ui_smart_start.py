from ui.app import choose_smart_start_path


def test_smart_start_prefers_service_conflict_gate():
    assert choose_smart_start_path(service_running=True, updater_exists=True, server_exists=True) == "service_conflict"


def test_smart_start_chooses_repair_when_binaries_missing():
    assert choose_smart_start_path(service_running=False, updater_exists=False, server_exists=True) == "repair_update"
    assert choose_smart_start_path(service_running=False, updater_exists=True, server_exists=False) == "repair_update"


def test_smart_start_chooses_start_when_environment_ready():
    assert choose_smart_start_path(service_running=False, updater_exists=True, server_exists=True) == "start"
