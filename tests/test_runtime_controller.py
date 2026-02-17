from core.config_model import ServerConfig
from core.runtime_controller import RuntimeController


def test_mode_lock_blocks_manual_start_when_service_running():
    ctl = RuntimeController(max_retries=2)
    ok, reason = ctl.validate_mode_lock(
        runtime_mode="Hybrid Safe",
        service_running=True,
        manual_running=False,
        action="start",
    )
    assert not ok
    assert "service is running" in reason.lower()


def test_runtime_retries_then_fails():
    ctl = RuntimeController(max_retries=1, base_backoff_ms=10)
    first = ctl.on_process_exit("server", 1)
    assert first
    assert first[0].action == "start"
    second = ctl.on_process_exit("server", 1)
    assert not second
    assert ctl.get_status().state == "FAILED"


def test_auth_log_locks_runtime():
    ctl = RuntimeController()
    actions = ctl.register_log_line("AlderonCoreNetwork: Warning: IGameSession - AuthResult != Success")
    assert actions == []
    status = ctl.get_status()
    assert status.auth_locked
    assert status.state == "FAILED"


def test_auto_heal_request_sets_update_flow():
    cfg = ServerConfig()
    ctl = RuntimeController(max_retries=3)
    action = ctl.auto_heal_and_start(cfg)
    assert action.action == "update"
    assert ctl.get_status().pending_start_after_update


def test_ready_then_crash_still_respects_retry_cap():
    ctl = RuntimeController(max_retries=2, base_backoff_ms=10)
    ctl.register_log_line("LogGameMode: Display: Match State Changed from WaitingToStart to InProgress")
    first = ctl.on_process_exit("server", 1)
    assert first and first[0].action == "start"
    ctl.register_log_line("LogGameMode: Display: Match State Changed from WaitingToStart to InProgress")
    second = ctl.on_process_exit("server", 1)
    assert second and second[0].action == "start"
    ctl.register_log_line("LogGameMode: Display: Match State Changed from WaitingToStart to InProgress")
    third = ctl.on_process_exit("server", 1)
    assert not third
    assert ctl.get_status().state == "FAILED"


def test_inprogress_state_marks_runtime_ready():
    ctl = RuntimeController(max_retries=2, base_backoff_ms=10)
    ctl.register_log_line("LogGameMode: Display: Match State Changed from WaitingToStart to InProgress")
    assert ctl.get_status().state == "READY"


def test_manual_stop_does_not_trigger_retry_loop():
    cfg = ServerConfig()
    ctl = RuntimeController(max_retries=2, base_backoff_ms=10)
    ctl.start(cfg)
    ctl.stop(cfg, force=False)
    actions = ctl.on_process_exit("server", 1)
    assert actions == []
    status = ctl.get_status()
    assert status.state == "IDLE"
    assert status.retry_count == 0


def test_intentional_stop_marker_suppresses_single_exit_retry():
    ctl = RuntimeController(max_retries=2, base_backoff_ms=10)
    ctl.mark_intentional_stop("internal recovery stop")
    actions = ctl.on_process_exit("server", 1)
    assert actions == []
    # A subsequent unexpected crash should still use normal retry logic.
    actions2 = ctl.on_process_exit("server", 1)
    assert actions2 and actions2[0].action == "start"
