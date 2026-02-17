from core.startup_guard import StartupGuard, stable_payload_signature


def _sig(seed: str) -> str:
    return stable_payload_signature({"ConfigJSON": seed})


def test_unsafe_lock_ready_then_crash_is_suppressed():
    guard = StartupGuard()
    guard.begin_heal_run()
    guard.begin_attempt()
    guard.observe_line("Failed to get a lock on the UnsafeShutdown file")
    guard.observe_line("LogGameMode: Display: Match State Changed from WaitingToStart to InProgress")
    action = guard.choose_crash_gated_recovery("crash_gated", "crash_gated")
    assert action == ""
    assert guard.recovery_chip_state() == "Crash-Gated Suppressed"


def test_unsafe_lock_before_ready_triggers_once():
    guard = StartupGuard()
    guard.begin_heal_run()
    guard.begin_attempt()
    guard.observe_line("Failed to get a lock on the UnsafeShutdown file")
    action1 = guard.choose_crash_gated_recovery("crash_gated", "crash_gated")
    action2 = guard.choose_crash_gated_recovery("crash_gated", "crash_gated")
    assert action1 == "unsafe_shutdown_lock"
    assert action2 == ""


def test_map_invalid_ready_then_crash_is_suppressed():
    guard = StartupGuard()
    guard.begin_heal_run()
    guard.begin_attempt()
    guard.observe_line("AlderonUGC: Travel URL Invalid: /Game/Maps/ServerEmptyLevel")
    guard.observe_line("LogGameMode: Display: Match State Changed from WaitingToStart to InProgress")
    action = guard.choose_crash_gated_recovery("crash_gated", "crash_gated")
    assert action == ""


def test_map_invalid_before_ready_triggers_once():
    guard = StartupGuard()
    guard.begin_heal_run()
    guard.begin_attempt()
    guard.observe_line("AlderonUGC: Travel URL Invalid: /Game/Maps/ServerEmptyLevel")
    action1 = guard.choose_crash_gated_recovery("crash_gated", "crash_gated")
    action2 = guard.choose_crash_gated_recovery("crash_gated", "crash_gated")
    assert action1 == "invalid_map_url"
    assert action2 == ""


def test_inprogress_is_treated_as_ready_signal():
    guard = StartupGuard()
    guard.begin_attempt()
    issue, ready, _new_issue, new_ready = guard.observe_line(
        "LogGameMode: Display: Match State Changed from WaitingToStart to InProgress"
    )
    assert issue == ""
    assert ready is True
    assert new_ready is True


def test_auto_heal_write_policy_write_once_backup_once():
    guard = StartupGuard()
    guard.begin_heal_run()
    sig_a = _sig("a")
    sig_b = _sig("b")

    w1, b1, _ = guard.should_write(sig_a, "write_once_backup_once")
    assert (w1, b1) == (True, True)
    guard.mark_write(sig_a, wrote=True, backup_performed=True)

    w2, b2, _ = guard.should_write(sig_a, "write_once_backup_once")
    assert (w2, b2) == (False, False)

    w3, b3, _ = guard.should_write(sig_b, "write_once_backup_once")
    assert (w3, b3) == (True, False)


def test_auto_heal_write_policy_write_each_backup_once():
    guard = StartupGuard()
    guard.begin_heal_run()
    sig_a = _sig("a")
    w1, b1, _ = guard.should_write(sig_a, "write_each_backup_once")
    assert (w1, b1) == (True, True)
    guard.mark_write(sig_a, wrote=True, backup_performed=True)
    w2, b2, _ = guard.should_write(sig_a, "write_each_backup_once")
    assert (w2, b2) == (True, False)
