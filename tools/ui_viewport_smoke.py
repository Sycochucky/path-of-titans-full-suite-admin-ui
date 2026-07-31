from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ui.app import PotAdminApp
from ui.tab_names import (
    ADVANCED_TAB_NAMES,
    TAB_ORDER,
    TAB_QUICK_START,
    TAB_SERVER_MANAGEMENT,
)


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


def _find_by_text(root, text: str):
    stack = [root]
    while stack:
        node = stack.pop()
        try:
            if node.cget("text") == text:
                return node
        except Exception:
            pass
        try:
            stack.extend(node.winfo_children())
        except Exception:
            pass
    return None


def _apply_width(app: PotAdminApp, width: int) -> None:
    app.geometry(f"{width}x900")
    app.update_idletasks()
    app.update()
    app.update_idletasks()


def _row_count(widgets: list) -> int:
    rows = set()
    for widget in widgets:
        if widget.winfo_manager() == "grid":
            rows.add(int(widget.grid_info().get("row", 0)))
    return len(rows)


def _col_count(widgets: list) -> int:
    cols = set()
    for widget in widgets:
        if widget.winfo_manager() == "grid":
            cols.add(int(widget.grid_info().get("column", 0)))
    return len(cols)


def run_checks() -> list[CheckResult]:
    app = PotAdminApp()
    results: list[CheckResult] = []
    try:
        show_details = _find_by_text(app, "Show details")
        _apply_width(app, 1000)
        wide_row = int(show_details.grid_info().get("row", 0)) if show_details else -1
        _apply_width(app, 640)
        narrow_row = int(show_details.grid_info().get("row", 0)) if show_details else -1
        results.append(
            CheckResult(
                "action_bar_toggle_moves",
                wide_row == 0 and narrow_row == 1,
                f"wide_row={wide_row}, narrow_row={narrow_row}",
            )
        )

        status_row = app.status_token_label.master
        top = status_row.master
        controls_row = [c for c in top.winfo_children() if c is not status_row][0]
        controls_widgets = [
            c for c in controls_row.winfo_children() if c.winfo_manager() == "grid"
        ]
        status_widgets = [
            app.status_token_label,
            app.status_server_label,
            app.status_service_label,
            app.status_watchdog_label,
            app.status_mode_lock_label,
            app.status_recovery_label,
            app.status_write_label,
        ]

        _apply_width(app, 1200)
        controls_cols_wide = _col_count(controls_widgets)
        status_rows_wide = _row_count(status_widgets)
        _apply_width(app, 640)
        controls_cols_narrow = _col_count(controls_widgets)
        status_rows_narrow = _row_count(status_widgets)
        results.append(
            CheckResult(
                "top_rows_expand_when_narrow",
                controls_cols_narrow < controls_cols_wide
                and status_rows_narrow > status_rows_wide,
                (
                    "controls cols wide/narrow="
                    f"{controls_cols_wide}/{controls_cols_narrow}, "
                    "status rows wide/narrow="
                    f"{status_rows_wide}/{status_rows_narrow}"
                ),
            )
        )

        app.tabs.set(TAB_QUICK_START)
        quick_install = _find_by_text(app, "Quick Setup + Install")
        quick_actions_parent = (
            quick_install.master if quick_install is not None else None
        )
        quick_buttons = (
            [
                c
                for c in quick_actions_parent.winfo_children()
                if c.winfo_manager() == "grid"
            ]
            if quick_actions_parent is not None
            else []
        )
        _apply_width(app, 1200)
        quick_rows_wide = _row_count(quick_buttons)
        _apply_width(app, 640)
        quick_rows_narrow = _row_count(quick_buttons)
        results.append(
            CheckResult(
                "quick_actions_wrap_more_narrow",
                quick_rows_narrow > quick_rows_wide,
                f"quick rows wide/narrow={quick_rows_wide}/{quick_rows_narrow}",
            )
        )

        tabs_ok = True
        for tab_name in TAB_ORDER:
            app.tabs.set(tab_name)
            if app.tabs.get() != tab_name:
                tabs_ok = False
                break
        app.mode_var.set("Advanced")
        app._apply_mode()
        app.tabs.set(TAB_SERVER_MANAGEMENT)
        app.mode_var.set("Simple")
        app._apply_mode()
        simple_redirect_ok = app.tabs.get() == TAB_QUICK_START
        buttons = app.tabs._segmented_button._buttons_dict  # type: ignore[attr-defined]
        advanced_disabled = all(
            buttons[name].cget("state") == "disabled" for name in ADVANCED_TAB_NAMES
        )
        app.mode_var.set("Advanced")
        app._apply_mode()
        advanced_enabled = all(
            buttons[name].cget("state") == "normal" for name in ADVANCED_TAB_NAMES
        )
        results.append(
            CheckResult(
                "tab_names_and_mode_gate",
                tabs_ok
                and simple_redirect_ok
                and advanced_disabled
                and advanced_enabled,
                (
                    f"tabs_ok={tabs_ok}, simple_redirect_ok={simple_redirect_ok}, "
                    f"disabled={advanced_disabled}, enabled={advanced_enabled}"
                ),
            )
        )
        return results
    finally:
        app.destroy()


def main() -> int:
    results = run_checks()
    for item in results:
        print(f"{item.name}: {'PASS' if item.ok else 'FAIL'} ({item.detail})")
    return 0 if all(item.ok for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
