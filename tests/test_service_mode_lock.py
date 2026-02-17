from core.config_model import ServerConfig
from core.service_nssm import ServiceManager


def test_service_mode_lock_manual_only_blocks():
    cfg = ServerConfig()
    cfg.runtime_mode = "Manual Only"
    sm = ServiceManager("")
    ok, reason = sm.can_control_service(cfg, manual_running=False, action="start")
    assert not ok
    assert "manual only" in reason.lower()


def test_service_mode_lock_manual_running_blocks_start():
    cfg = ServerConfig()
    cfg.runtime_mode = "Hybrid Safe"
    sm = ServiceManager("")
    ok, reason = sm.can_control_service(cfg, manual_running=True, action="start")
    assert not ok
    assert "manual server process is running" in reason.lower()
