from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox

from core.bootstrap import ensure_runtime_dependencies


def _show_dependency_error(message: str) -> None:
    try:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Missing Dependency", message)
        root.destroy()
    except Exception:
        pass


def main() -> None:
    ok, detail = ensure_runtime_dependencies(
        [
            ("customtkinter", "customtkinter"),
            ("psutil", "psutil"),
        ]
    )
    if not ok:
        msg = f"Unable to launch full-suite UI.\n\n{detail}"
        print(msg, file=sys.stderr)
        _show_dependency_error(msg)
        sys.exit(1)

    if detail and "already satisfied" not in detail:
        print(f"[bootstrap] {detail}")

    from ui.app import PotAdminApp

    app = PotAdminApp()
    app.mainloop()


if __name__ == "__main__":
    main()
