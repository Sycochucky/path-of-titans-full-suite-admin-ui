from core import bootstrap


def test_ensure_runtime_dependencies_succeeds_when_modules_exist(monkeypatch):
    monkeypatch.setattr(bootstrap, "_is_module_available", lambda _name: True)
    ok, detail = bootstrap.ensure_runtime_dependencies([("customtkinter", "customtkinter")])
    assert ok
    assert "satisfied" in detail


def test_ensure_runtime_dependencies_installs_missing(monkeypatch):
    calls: list[str] = []

    def fake_is_module_available(name: str) -> bool:
        return name in calls

    def fake_ensure_pip():
        return True, ""

    def fake_install(package_name: str):
        calls.append(package_name)
        return True, "ok"

    monkeypatch.setattr(bootstrap, "_is_module_available", fake_is_module_available)
    monkeypatch.setattr(bootstrap, "_ensure_pip", fake_ensure_pip)
    monkeypatch.setattr(bootstrap, "_install_package", fake_install)
    ok, detail = bootstrap.ensure_runtime_dependencies([("customtkinter", "customtkinter")])
    assert ok
    assert "installed customtkinter" in detail


def test_ensure_runtime_dependencies_reports_install_failure(monkeypatch):
    monkeypatch.setattr(bootstrap, "_is_module_available", lambda _name: False)
    monkeypatch.setattr(bootstrap, "_ensure_pip", lambda: (True, ""))
    monkeypatch.setattr(bootstrap, "_install_package", lambda _pkg: (False, "boom"))
    ok, detail = bootstrap.ensure_runtime_dependencies([("customtkinter", "customtkinter")])
    assert not ok
    assert "Failed installing customtkinter" in detail
