"""Small input dialogs whose buttons follow the interface language.

tkinter's simpledialog always labels its buttons in English.
"""
import tkinter as tk
from tkinter import messagebox, ttk

from i18n import tr


def ask_text(parent, title, prompt, initial=""):
    """The entered text, or None when the dialog is canceled."""
    return _ask(parent, title, prompt, initial, lambda text: text)


def ask_number(parent, title, prompt, minimum, maximum, initial=None):
    """A whole number from minimum to maximum, or None when the dialog is canceled."""
    def convert(text):
        try:
            number = int(text.strip())
        except ValueError:
            raise ValueError(tr("Enter a whole number.")) from None
        if not minimum <= number <= maximum:
            raise ValueError(tr("Enter a number from {minimum} to {maximum}.", minimum=minimum, maximum=maximum))
        return number
    return _ask(parent, title, prompt, "" if initial is None else str(initial), convert)


def _ask(parent, title, prompt, initial, convert):
    dialog = tk.Toplevel(parent)
    dialog.withdraw()
    dialog.title(title)
    dialog.resizable(False, False)
    if parent.winfo_viewable():
        dialog.transient(parent)
    frame = ttk.Frame(dialog, padding=14)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text=prompt, justify="left", wraplength=440).pack(anchor="w")
    entry = ttk.Entry(frame, width=42)
    entry.insert(0, initial)
    entry.select_range(0, "end")
    entry.pack(fill="x", pady=(8, 12))
    result = []

    def accept(_=None):
        try:
            result.append(convert(entry.get()))
        except ValueError as error:
            messagebox.showwarning(title, str(error), parent=dialog)
            entry.focus_set()
            return
        dialog.destroy()

    buttons = ttk.Frame(frame)
    buttons.pack(anchor="e")
    ttk.Button(buttons, text=tr("Cancel"), command=dialog.destroy).pack(side="right")
    ttk.Button(buttons, text=tr("OK"), command=accept).pack(side="right", padx=(0, 6))
    for key in ("<Return>", "<KP_Enter>"):
        dialog.bind(key, accept)
    dialog.bind("<Escape>", lambda _: dialog.destroy())
    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    # Center over the parent window, or on the screen when the parent is hidden.
    dialog.update_idletasks()
    width, height = dialog.winfo_reqwidth(), dialog.winfo_reqheight()
    if parent.winfo_viewable():
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - height) // 3
    else:
        x = (dialog.winfo_screenwidth() - width) // 2
        y = (dialog.winfo_screenheight() - height) // 3
    dialog.geometry(f"+{max(0, x)}+{max(0, y)}")
    dialog.deiconify()
    try:
        dialog.wait_visibility()
        dialog.grab_set()
    except tk.TclError:
        pass
    entry.focus_set()
    dialog.wait_window()
    return result[0] if result else None
