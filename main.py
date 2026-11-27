import tkinter as tk
from tkinter import ttk
import sqlite3
import sys

from zsg_rental import ZsGRentalApp


if __name__ == "__main__":
    if sys.platform == "darwin" and tk.TkVersion < 8.6:
        raise SystemExit("Ehhez a programhoz Macen Tk 8.6 vagy újabb kell. Indítsd olyan Pythonnal, amelyhez frissebb Tk tartozik.")
    root = tk.Tk()
    root.title("Eszközkölcsönző")
    try:
        app = ZsGRentalApp(root)
    except sqlite3.Error:
        ttk.Label(root, text="Az adatbázis nem nyitható meg.", padding=12).grid()
    root.mainloop()
