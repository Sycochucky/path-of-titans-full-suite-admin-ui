import core.security as security
from core.security import is_probably_truncated_token, redact_sensitive


def test_redact_auth_token_flag():
    text = "-AuthToken=abcd1234"
    assert "***REDACTED***" in redact_sensitive(text)


def test_redact_long_flag():
    text = "--auth-token mysecret"
    assert "***REDACTED***" in redact_sensitive(text)


def test_redact_rcon_password_flag():
    text = "-RconPassword=mysecret"
    assert "***REDACTED***" in redact_sensitive(text)


def test_redact_mcrcon_password_flag():
    text = "mcrcon -H 127.0.0.1 -P 27015 -p mysecret status"
    assert "***REDACTED***" in redact_sensitive(text)


def test_redact_jwt_like_token():
    text = "token eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ.signaturevalue"
    assert "***REDACTED.JWT***" in redact_sensitive(text)


def test_truncated_token_detector_exact_1023():
    token = "a" * 1023
    assert is_probably_truncated_token(token)


def test_truncated_token_detector_non_1023():
    assert not is_probably_truncated_token("a" * 1022)
    assert not is_probably_truncated_token("a" * 1024)


def test_resolve_auth_token_prefers_ui_token(monkeypatch):
    monkeypatch.setattr(security, "read_user_env_token", lambda: "from-user-env")
    monkeypatch.setenv("AG_AUTH_TOKEN", "from-process-env")
    assert security.resolve_auth_token("from-ui") == "from-ui"
    tok, source = security.resolve_auth_token_with_source("from-ui")
    assert tok == "from-ui"
    assert source == "session"


def test_resolve_auth_token_prefers_user_env_over_process_env(monkeypatch):
    monkeypatch.setattr(security, "read_user_env_token", lambda: "from-user-env")
    monkeypatch.setenv("AG_AUTH_TOKEN", "from-process-env")
    assert security.resolve_auth_token("") == "from-user-env"
    tok, source = security.resolve_auth_token_with_source("")
    assert tok == "from-user-env"
    assert source == "user_env"


def test_resolve_auth_token_falls_back_to_process_env(monkeypatch):
    monkeypatch.setattr(security, "read_user_env_token", lambda: "")
    monkeypatch.setenv("AG_AUTH_TOKEN", "from-process-env")
    assert security.resolve_auth_token("") == "from-process-env"
    tok, source = security.resolve_auth_token_with_source("")
    assert tok == "from-process-env"
    assert source == "process_env"
