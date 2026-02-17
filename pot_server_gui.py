from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox


def main() -> None:
    root = tk.Tk()
    root.withdraw()
    messagebox.showinfo(
        "Legacy Launcher",
        "pot_server_gui.py now forwards to the full-suite CustomTkinter UI.\n\nLaunching pot_server_gui_ctk.py...",
    )
    root.destroy()
    from pot_server_gui_ctk import main as launch_full_suite

    launch_full_suite()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
