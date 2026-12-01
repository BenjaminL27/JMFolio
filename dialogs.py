"""Small input dialogs whose buttons follow the interface language.

tkinter's simpledialog always labels its buttons in English.
"""
import tkinter as tk
from tkinter import messagebox, ttk

from i18n import tr


class Tooltip:
    """A short hint shown while the pointer rests on a widget, also when the widget is disabled.

    text may be a function, so the hint can explain the widget's current state; an empty
    result shows nothing.
    """

    def __init__(self, widget, text, delay=450):
        self.widget, self.text, self.delay = widget, text, delay
        self.job = self.window = None
        widget.bind("<Enter>", self.schedule, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<ButtonPress>", self.hide, add="+")

    def current(self):
        return self.text() if callable(self.text) else self.text

    def schedule(self, _=None):
        self.hide()
        self.job = self.widget.after(self.delay, self.show)

    def show(self):
        self.job = None
        text = self.current()
        if not text or not self.widget.winfo_viewable():
            return
        self.window = tk.Toplevel(self.widget)
        self.window.wm_overrideredirect(True)
        if self.widget.tk.call("tk", "windowingsystem") == "aqua":
            # Keep the hint from taking focus away from the window on macOS.
            self.window.tk.call("::tk::unsupported::MacWindowStyle", "style", self.window._w, "help", "noActivates")
        tk.Label(self.window, text=text, justify="left", wraplength=360, background="#fffbe6", foreground="#1f2a26",
                 relief="solid", borderwidth=1, padx=6, pady=3).pack()
        self.window.wm_geometry(f"+{self.widget.winfo_rootx() + 8}+{self.widget.winfo_rooty() + self.widget.winfo_height() + 4}")

    def hide(self, _=None):
        if self.job is not None:
            self.widget.after_cancel(self.job)
            self.job = None
        if self.window is not None:
            self.window.destroy()
            self.window = None


def explain_library(parent):
    """First start: say what a library is before asking for its folder. False means quit."""
    dialog = tk.Toplevel(parent)
    dialog.title(tr("Welcome to JMFolio"))
    dialog.resizable(False, False)
    frame = ttk.Frame(dialog, padding=18)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text=tr("Welcome to JMFolio"), font=("Georgia", 16, "bold")).pack(anchor="w")
    ttk.Label(frame, wraplength=420, justify="left",
              text=tr("A library is a folder where JMFolio keeps copies of your comics, their covers and your "
                      "reading progress. Choose an empty folder to start a new library, or choose an existing one.")
              ).pack(anchor="w", pady=(8, 16))
    result = []

    def choose(_=None):
        result.append(True)
        dialog.destroy()

    buttons = ttk.Frame(frame)
    buttons.pack(anchor="e")
    ttk.Button(buttons, text=tr("Quit"), command=dialog.destroy).pack(side="right")
    ttk.Button(buttons, text=tr("Choose library folder…"), command=choose).pack(side="right", padx=(0, 6))
    dialog.bind("<Return>", choose)
    dialog.bind("<Escape>", lambda _: dialog.destroy())
    dialog.update_idletasks()
    dialog.geometry(f"+{(dialog.winfo_screenwidth() - dialog.winfo_reqwidth()) // 2}"
                    f"+{(dialog.winfo_screenheight() - dialog.winfo_reqheight()) // 3}")
    try:
        dialog.wait_visibility()
        dialog.grab_set()
    except tk.TclError:
        pass
    dialog.focus_set()
    dialog.wait_window()
    return bool(result)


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
