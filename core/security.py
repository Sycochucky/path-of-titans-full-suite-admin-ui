import os
import re
from typing import Final

try:
    import winreg  # type: ignore[attr-defined]
except Exception:  # pragma: no cover
    winreg = None


_TOKEN_TRUNCATED_LEN: Final[int] = 1023


def redact_sensitive(text: str) -> str:
    text = re.sub(r"(-AuthToken=)(\S+)", r"\1***REDACTED***", text, flags=re.IGNORECASE)
    text = re.sub(r"(-RconPassword=)(\S+)", r"\1***REDACTED***", text, flags=re.IGNORECASE)
    text = re.sub(r"(--auth-token\s+)(\S+)", r"\1***REDACTED***", text, flags=re.IGNORECASE)
    text = re.sub(r"(-p\s+)(\S+)", r"\1***REDACTED***", text, flags=re.IGNORECASE)
    text = re.sub(r"(AG_AUTH_TOKEN=)(\S+)", r"\1***REDACTED***", text, flags=re.IGNORECASE)
    # Mask JWT-like tokens even when they appear outside known CLI flags.
    text = re.sub(
        r"\b([A-Za-z0-9_-]{12,})\.([A-Za-z0-9_-]{12,})\.([A-Za-z0-9_-]{12,})\b",
        "***REDACTED.JWT***",
        text,
    )
    text = re.sub(
        r"(SET\s+AG_AUTH_TOKEN=)(.+)",
        r"\1***REDACTED***",
        text,
        flags=re.IGNORECASE,
    )
    return text


def is_probably_truncated_token(token: str) -> bool:
    return bool(token) and len(token.strip()) == _TOKEN_TRUNCATED_LEN


def read_user_env_token() -> str:
    if os.name == "nt" and winreg is not None:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ) as key:
                value, _ = winreg.QueryValueEx(key, "AG_AUTH_TOKEN")
                return str(value or "").strip()
        except Exception:
            pass
    return ""


def set_user_env_token(token: str) -> None:
    tok = (token or "").strip()
    if os.name == "nt" and winreg is not None:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "AG_AUTH_TOKEN", 0, winreg.REG_SZ, tok)
    os.environ["AG_AUTH_TOKEN"] = tok


def resolve_auth_token(ui_token: str) -> str:
    token, _source = resolve_auth_token_with_source(ui_token)
    return token


def resolve_auth_token_with_source(ui_token: str) -> tuple[str, str]:
    token = (ui_token or "").strip()
    if token:
        return token, "session"
    # Prefer persisted user environment token over process environment to avoid
    # stale/truncated inherited values from old shells.
    user_env_token = read_user_env_token()
    if user_env_token:
        return user_env_token, "user_env"
    proc = os.environ.get("AG_AUTH_TOKEN", "").strip()
    if proc:
        return proc, "process_env"
    return "", "missing"
