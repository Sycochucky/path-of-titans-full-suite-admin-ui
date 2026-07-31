from pathlib import Path
import zipfile

from core.service_nssm import ServiceManager
import subprocess


def test_discover_nssm_accepts_directory_with_win64_binary(tmp_path):
    nssm_dir = tmp_path / "nssm" / "win64"
    nssm_dir.mkdir(parents=True)
    exe = nssm_dir / "nssm.exe"
    exe.write_text("stub", encoding="utf-8")
    sm = ServiceManager(str(tmp_path / "nssm"))
    found = sm.discover_nssm()
    assert Path(found) == exe


def test_discover_nssm_accepts_explicit_exe_path(tmp_path):
    exe = tmp_path / "nssm.exe"
    exe.write_text("stub", encoding="utf-8")
    sm = ServiceManager(str(exe))
    found = sm.discover_nssm()
    assert Path(found) == exe


def test_ensure_nssm_uses_bootstrap_when_not_found(monkeypatch, tmp_path):
    sm = ServiceManager("")
    target = tmp_path / "tools" / "nssm" / "win64" / "nssm.exe"

    monkeypatch.setattr(sm, "discover_nssm", lambda: "")
    monkeypatch.setattr(sm, "_install_local_nssm", lambda _root: str(target))

    found = sm.ensure_nssm(str(tmp_path))
    assert Path(found) == target


def test_status_details_parses_utf16_style_nul_output(monkeypatch):
    sm = ServiceManager("")
    monkeypatch.setattr(
        sm,
        "status_service",
        lambda _name: "S\x00E\x00R\x00V\x00I\x00C\x00E\x00_\x00S\x00T\x00O\x00P\x00P\x00E\x00D\x00",
    )
    monkeypatch.setattr("subprocess.check_output", lambda *args, **kwargs: "")
    status = sm.status_details("PathOfTitansServer")
    assert status.state == "STOPPED"
    assert status.running is False


def test_run_nssm_maps_access_denied_to_permission_error(monkeypatch):
    sm = ServiceManager("")
    monkeypatch.setattr(sm, "_exe", lambda: "nssm.exe")

    class _Res:
        returncode = 3
        stdout = "OpenService(): Access is denied.".encode("utf-16-le")
        stderr = b""

    monkeypatch.setattr("subprocess.run", lambda *args, **kwargs: _Res())
    try:
        sm._run_nssm(["start", "PathOfTitansServer"])
        assert False, "expected PermissionError"
    except PermissionError:
        pass


def test_run_nssm_maps_missing_service_to_not_found(monkeypatch):
    sm = ServiceManager("")
    monkeypatch.setattr(sm, "_exe", lambda: "nssm.exe")

    class _Res:
        returncode = 3
        stdout = b"OpenService(): The specified service does not exist as an installed service."
        stderr = b""

    monkeypatch.setattr("subprocess.run", lambda *args, **kwargs: _Res())
    try:
        sm._run_nssm(["start", "PathOfTitansServer"])
        assert False, "expected FileNotFoundError"
    except FileNotFoundError:
        pass


def test_safe_extract_zip_blocks_parent_traversal(tmp_path):
    sm = ServiceManager("")
    zip_path = tmp_path / "bad.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("../evil.txt", "x")
    with zipfile.ZipFile(zip_path, "r") as zf:
        try:
            sm._safe_extract_zip(zf, tmp_path / "extract")
            assert False, "expected ValueError for unsafe archive member"
        except ValueError:
            pass
