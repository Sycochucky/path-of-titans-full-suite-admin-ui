from core.config_model import ServerConfig
from core.diagnostics import DiagnosticResult, run_diagnostics


def _stub_service(_name: str) -> DiagnosticResult:
    return DiagnosticResult("Service state", True, "STOPPED")


def _stub_firewall(port: int) -> DiagnosticResult:
    return DiagnosticResult(f"Firewall rule for {port}", True, "present")


def test_diagnostics_flags_legacy_start_bat(monkeypatch, tmp_path):
    monkeypatch.setattr("core.diagnostics.resolve_auth_token", lambda _ui: "token")
    monkeypatch.setattr("core.diagnostics._check_service", _stub_service)
    monkeypatch.setattr("core.diagnostics._check_firewall_port", _stub_firewall)
    cfg = ServerConfig(install_dir=str(tmp_path))
    (tmp_path / "Start.bat").write_text(
        (
            "@echo off\n"
            r"%INSTALL_DIR%\PathOfTitans\Binaries\Win64\PathOfTitansServer-Win64-Shipping.exe "
            r"-Port=7777 -BranchKey=%BETA_BRANCH%\n"
        ),
        encoding="utf-8",
    )
    results = run_diagnostics(cfg)
    item = next(r for r in results if r.name == "Start script launch args")
    assert item.ok is False
    assert "legacy" in item.detail.lower()


def test_diagnostics_accepts_map_first_start_bat(monkeypatch, tmp_path):
    monkeypatch.setattr("core.diagnostics.resolve_auth_token", lambda _ui: "token")
    monkeypatch.setattr("core.diagnostics._check_service", _stub_service)
    monkeypatch.setattr("core.diagnostics._check_firewall_port", _stub_firewall)
    cfg = ServerConfig(install_dir=str(tmp_path))
    (tmp_path / "Start.bat").write_text(
        (
            "@echo off\n"
            r"%INSTALL_DIR%\PathOfTitans\Binaries\Win64\PathOfTitansServer-Win64-Shipping.exe "
            r"%SERVER_MAP% -Port=7777 -BranchKey=%BETA_BRANCH%\n"
        ),
        encoding="utf-8",
    )
    results = run_diagnostics(cfg)
    item = next(r for r in results if r.name == "Start script launch args")
    assert item.ok is True


def test_diagnostics_warns_when_rcon_password_missing(monkeypatch, tmp_path):
    monkeypatch.setattr("core.diagnostics.resolve_auth_token", lambda _ui: "token")
    monkeypatch.setattr("core.diagnostics._check_service", _stub_service)
    monkeypatch.setattr("core.diagnostics._check_firewall_port", _stub_firewall)
    cfg = ServerConfig(install_dir=str(tmp_path), rcon_password="")
    results = run_diagnostics(cfg)
    item = next(r for r in results if r.name == "RCON password")
    assert item.ok is False
    assert item.severity == "warn"


def test_diagnostics_adds_remote_database_checks(monkeypatch, tmp_path):
    monkeypatch.setattr("core.diagnostics.resolve_auth_token", lambda _ui: "token")
    monkeypatch.setattr("core.diagnostics._check_service", _stub_service)
    monkeypatch.setattr("core.diagnostics._check_firewall_port", _stub_firewall)
    cfg = ServerConfig(install_dir=str(tmp_path), database="Remote", database_cache_host="", database_cache_password="")
    results = run_diagnostics(cfg)
    host_item = next(r for r in results if r.name == "DatabaseCache host")
    pwd_item = next(r for r in results if r.name == "DatabaseCache password")
    assert host_item.ok is False
    assert pwd_item.ok is False
