"""Small dialogs whose buttons follow the interface language, and text that wraps between Chinese characters.

tkinter's simpledialog always labels its buttons in English.
"""
import re
import shutil
import sys
import tkinter as tk
import unicodedata
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk

import theme
from i18n import tr
from library_store import is_library

# Punctuation that may not begin a line, and punctuation that may not end one.
NO_LINE_START = "，。、；：！？）」』》〉】…—·,.;:!?)]}%"
NO_LINE_END = "（「『《〈【([{"
# Paragraphs of up to this many lines get lines of even length.
BALANCED = 4


def wide(character):
    """Whether a character is Chinese, Japanese or Korean text, or full-width punctuation."""
    return unicodedata.east_asian_width(character) in "WF"


def wrap(text, font, width):
    """text with line breaks added so that no line is wider than width pixels in font.

    Tk breaks lines at spaces only. A Chinese sentence with a Latin word in it has few spaces, so Tk
    breaks it right after that word and leaves the rest of the line empty. Here a line may end between
    any two Chinese characters, but not before closing punctuation or after opening punctuation;
    Latin words stay whole. A short paragraph gets lines of even length, so its last line is not a
    few characters on their own. Text without Chinese is returned as it is, for Tk to wrap.
    """
    if not any(wide(character) for character in text):
        return text
    lines = []
    for paragraph in text.split("\n"):
        # Pieces that stay together: a Chinese character, or a Latin word with the spaces after it.
        pieces = []
        for character in paragraph:
            last = pieces[-1] if pieces else ""
            if last and (character in NO_LINE_START or last[-1] in NO_LINE_END
                         or character.isspace() or not (wide(character) or wide(last[-1]) or last[-1].isspace())):
                pieces[-1] += character
            else:
                pieces.append(character)
        filled = fill(pieces, font, width)
        if 1 < len(filled) <= BALANCED:
            # The narrowest width that needs no more lines makes them even.
            low, high = 1, width
            while low < high:
                middle = (low + high) // 2
                if len(fill(pieces, font, middle)) > len(filled):
                    low = middle + 1
                else:
                    high = middle
            filled = fill(pieces, font, low)
        lines += filled
    return "\n".join(lines)


def wrap_path(path, font, width):
    """A path with line breaks after folder names, so that all of it shows in width pixels."""
    lines = []
    for line in fill(re.findall(r"[^\\/]+[\\/]*|[\\/]+", str(path)), font, width):
        # A single name wider than the line is cut where it must be.
        while font.measure(line) > width and len(line) > 1:
            cut = next(end for end in range(len(line) - 1, 0, -1) if font.measure(line[:end]) <= width or end == 1)
            lines.append(line[:cut])
            line = line[cut:]
        lines.append(line)
    return "\n".join(lines)


def fill(pieces, font, width):
    """pieces joined into lines no wider than width, as long as a piece fits on a line at all."""
    lines, line = [], ""
    for piece in pieces:
        if line and font.measure((line + piece).rstrip()) > width:
            lines.append(line.rstrip())
            line = piece.lstrip()
        else:
            line += piece
    lines.append(line.rstrip())
    return lines


def set_placeholder(entry, variable, text):
    """Gray words in an empty entry that say what to type there; they go once something is typed.

    Tk 8.7 and later have them built in. Before that, a label lies over the entry while variable, the
    entry's text, is empty."""
    try:
        entry.configure(placeholder=text, placeholderforeground=theme.color("muted"))
        return
    except tk.TclError:
        pass
    label = getattr(entry, "placeholder_label", None)
    if label is None:
        label = entry.placeholder_label = ttk.Label(entry, foreground=theme.color("muted"), background=theme.color("window"), cursor="xterm")
        label.bind("<Button-1>", lambda _: entry.focus_set())

        def show(*_):
            if not entry.winfo_exists():
                return
            if variable.get():
                label.place_forget()
            else:
                label.place(x=6, rely=0.5, anchor="w")

        variable.trace_add("write", show)
        show()
    label.configure(text=text)


def screen_at(widget, x, y):
    """The room windows have on the screen that the point x, y is on, or the one nearest to it, as (left, top,
    right, bottom). With several screens the first one is not the only one, and those to its left or above
    it have negative coordinates. Windows says which screen it is and leaves out the taskbar; elsewhere the
    whole desktop is the room."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class Info(ctypes.Structure):
                _fields_ = [("size", wintypes.DWORD), ("screen", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]

            # A library object of its own, so that the types said here hold for nobody else's calls.
            user = ctypes.WinDLL("user32")
            user.MonitorFromPoint.restype = wintypes.HMONITOR
            user.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
            user.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(Info)]
            info = Info(size=ctypes.sizeof(Info))
            # 2 is MONITOR_DEFAULTTONEAREST.
            if user.GetMonitorInfoW(user.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 2), ctypes.byref(info)):
                return info.work.left, info.work.top, info.work.right, info.work.bottom
        except (AttributeError, OSError, TypeError, ValueError):
            pass
    left, top = widget.winfo_vrootx(), widget.winfo_vrooty()
    return left, top, left + widget.winfo_vrootwidth(), top + widget.winfo_vrootheight()


def on_screen(widget, x, y, width, height):
    """x, y moved as little as it takes for a window of width by height there to be on one screen, the one
    most of it would be on."""
    left, top, right, bottom = screen_at(widget, x + width // 2, y + height // 2)
    return max(left, min(x, right - width)), max(top, min(y, bottom - height))


def middle_of(window, width, height, over=None):
    """Where the frame of window goes for a window of width by height to be in the middle of over's window,
    as (x, y) on the screen. Without over, or while it is not on screen, it is the middle of the first
    screen, a little above. The place is kept on the screen."""
    if over is not None and over.winfo_viewable():
        over = over.winfo_toplevel()
        x = over.winfo_x() + (over.winfo_width() - width) // 2
        y = over.winfo_y() + (over.winfo_height() - height) // 2
    else:
        x = (window.winfo_screenwidth() - width) // 2
        y = (window.winfo_screenheight() - height) // 3
    return on_screen(window, x, y, width, height)


class Window(tk.Toplevel):
    """A window of JMFolio's own beside the main one. Unless its code gives it a place, it opens in the middle
    of the window it belongs to, which is the main window as a rule, and not where the system puts a new
    window: in the corner of the screen."""

    def __init__(self, master=None, *arguments, **options):
        super().__init__(master, *arguments, **options)
        self.asked_size = None
        # Tk shows a new window when the program next has nothing to do, after everything else that waits for
        # that moment. This does, so the window has its place before it is seen.
        self.after_idle(self.settle)

    def wm_geometry(self, newGeometry=None):
        size = re.match(r"=?(\d+)x(\d+)", str(newGeometry or ""))
        if size:
            # Until the window is on screen, Tk does not say which size it was asked to have.
            self.asked_size = int(size.group(1)), int(size.group(2))
        return super().wm_geometry(newGeometry)

    geometry = wm_geometry

    def settle(self):
        """Go to the middle of the master's window, unless the window was given a place, is hidden, or is on
        screen already."""
        try:
            if self.wm_positionfrom() or self.winfo_ismapped() or self.wm_state() != "normal" or self.wm_overrideredirect():
                return
            self.update_idletasks()
            width, height = self.asked_size or (self.winfo_reqwidth(), self.winfo_reqheight())
            super().wm_geometry("+%d+%d" % middle_of(self, width, height, self.master))
        except tk.TclError:
            # Closed meanwhile.
            pass


class WrapLabel(ttk.Label):
    """A label for text that may be Chinese: it wraps at wraplength between characters, not only at spaces.

    text and textvariable work as on a ttk.Label; cget("text") gives the text with its line breaks.
    """

    def __init__(self, master, wraplength, text="", textvariable=None, **options):
        # The width is given as at 100 %; it grows with the zoom, as the text does.
        wraplength = theme.px(wraplength)
        super().__init__(master, wraplength=wraplength, **options)
        self.width, self.variable, self.trace = wraplength, textvariable, None
        named = str(self.cget("font") or ttk.Style(master).lookup(str(self.cget("style")) or "TLabel", "font") or "TkDefaultFont")
        try:
            self.font = tkfont.nametofont(named)
        except tk.TclError:
            self.font = tkfont.Font(master, font=named)
        if textvariable is not None:
            self.trace = textvariable.trace_add("write", self.follow)
            self.bind("<Destroy>", self.forget, add="+")
            text = textvariable.get()
        self.set(text)

    def set(self, text):
        super().configure(text=wrap(str(text), self.font, self.width))

    def follow(self, *_):
        if self.winfo_exists():
            self.set(self.variable.get())

    def forget(self, _=None):
        if self.trace is not None:
            try:
                self.variable.trace_remove("write", self.trace)
            except tk.TclError:
                pass
            self.trace = None

    def configure(self, cnf=None, **options):
        if "text" in options:
            options["text"] = wrap(str(options["text"]), self.font, self.width)
        return super().configure(cnf, **options)

    config = configure

    def cget(self, key):
        # The variable is followed here, not by Tk, which would show its text without the line breaks.
        if key == "textvariable" and self.variable is not None:
            return str(self.variable)
        return super().cget(key)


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
        tk.Label(self.window, text=wrap(text, tkfont.nametofont("TkDefaultFont"), theme.px(360)), justify="left", wraplength=theme.px(360),
                 background=theme.color("tooltip"), foreground=theme.color("strong"),
                 relief="solid", borderwidth=1, padx=6, pady=3).pack()
        self.window.wm_geometry("+%d+%d" % self.place())

    def place(self):
        """Where the hint goes on the screen: just under the widget."""
        return self.widget.winfo_rootx() + 8, self.widget.winfo_rooty() + self.widget.winfo_height() + 4

    def hide(self, _=None):
        if self.job is not None:
            self.widget.after_cancel(self.job)
            self.job = None
        if self.window is not None:
            self.window.destroy()
            self.window = None


class CellTips(Tooltip):
    """For a table: while the pointer rests on a cell that is too narrow for its text, all of the text shows
    next to the pointer."""

    def __init__(self, table, delay=450):
        super().__init__(table, self.cut, delay)
        self.cell, self.point = None, (0, 0)
        table.bind("<Motion>", self.moved, add="+")
        table.bind("<Leave>", self.left, add="+")
        table.bind("<MouseWheel>", self.left, add="+")

    def moved(self, event):
        table = self.widget
        self.point = (event.x_root, event.y_root)
        cell = ((table.identify_row(event.y), table.identify_column(event.x))
                if table.identify_region(event.x, event.y) == "cell" else None)
        if cell != self.cell:
            # Another cell: its text shows once the pointer has rested on it.
            self.cell = cell
            if cell:
                self.schedule()
            else:
                self.hide()

    def left(self, _=None):
        self.cell = None
        self.hide()

    def cut(self):
        """The text of the cell under the pointer when its column is too narrow for it, else ""."""
        table = self.widget
        if not self.cell or not table.exists(self.cell[0]):
            return ""
        row, column = self.cell
        text = str(table.item(row, "text") if column == "#0" else table.set(row, column))
        named = str(ttk.Style(table).lookup(str(table.cget("style")) or "Treeview", "font") or "TkDefaultFont")
        try:
            font = tkfont.nametofont(named)
        except tk.TclError:
            font = tkfont.Font(table, font=named)
        return text if font.measure(text) > int(table.column(column, "width")) - theme.px(12) else ""

    def place(self):
        return self.point[0] + 12, self.point[1] + 18


class Hint(Tooltip):
    """What a button does, shown while the pointer rests on it. While the button is disabled the hint also says
    why, and a click on it says so in a dialog, since a click that does nothing leaves one guessing.

    what and why are texts or functions that give them; why says what to do about it too. A disabled
    button without a why gets a general sentence in the dialog.
    """

    def __init__(self, widget, what, why=None):
        self.what, self.why = what, why
        super().__init__(widget, self.words)
        widget.bind("<ButtonPress-1>", self.pressed, add="+")

    def disabled(self):
        try:
            return self.widget.instate(["disabled"])
        except (AttributeError, tk.TclError):
            return False

    @staticmethod
    def text_of(value):
        return (value() if callable(value) else value) or ""

    def reason(self):
        return self.text_of(self.why) if self.disabled() else ""

    def words(self):
        return "\n\n".join(part for part in (self.text_of(self.what), self.reason()) if part)

    def pressed(self, _=None):
        if not self.disabled():
            return
        try:
            title = str(self.widget.cget("text")).rstrip("….").strip()
        except tk.TclError:
            title = ""
        messagebox.showinfo(title or tr("Not available now"), self.reason() or tr("This cannot be used right now."),
                            parent=self.widget.winfo_toplevel())


def size_text(count):
    """A number of bytes in the unit that fits it."""
    for unit in ("KB", "MB", "GB", "TB"):
        count /= 1024
        if count < 1024 or unit == "TB":
            return f"{count:.0f} {unit}" if count >= 100 or unit == "KB" else f"{count:.1f} {unit}"


def free_space(folder):
    """How much room the disk of folder has, as text, or "" when that cannot be told."""
    folder = Path(folder)
    for place in (folder, *folder.parents):
        try:
            if place.is_dir():
                return tr("{size} free on this disk.", size=size_text(shutil.disk_usage(place).free))
        except OSError:
            break
    return ""


def choose_first_library(parent, default=None):
    """First start: say what a library is and where it will be kept, in one dialog.

    default is the folder to offer, or None when there is none to offer and the user must choose.
    Returns the folder to use, created when it did not exist, or None to quit.
    """
    dialog = tk.Toplevel(parent)
    dialog.title(tr("Choose a location"))
    dialog.resizable(False, False)
    frame = ttk.Frame(dialog, padding=18)
    frame.pack(fill="both", expand=True)
    heading = tkfont.nametofont("TkDefaultFont").copy()
    heading.configure(size=heading.cget("size") + 4, weight="bold")
    dialog.heading_font = heading
    ttk.Label(frame, text=tr("Choose a location"), font=heading).pack(anchor="w")
    WrapLabel(frame, 460, justify="left",
              text=tr("JMFolio keeps your comics, covers, reading progress and settings together in one folder, "
                      "called the library.")).pack(anchor="w", pady=(8, 12))
    row = ttk.Frame(frame)
    row.pack(fill="x")
    ttk.Label(row, text=tr("Location:")).pack(side="left", anchor="n")
    # The whole path, on as many lines as it needs.
    body_font = tkfont.nametofont("TkDefaultFont")
    path_label = ttk.Label(row, justify="left")
    path_label.pack(side="left", anchor="n", padx=8)
    note = tk.StringVar(master=dialog)
    WrapLabel(frame, 460, textvariable=note, justify="left", foreground=theme.color("muted")).pack(anchor="w", pady=(6, 0))
    WrapLabel(frame, 460, justify="left", foreground=theme.color("muted"),
              text=tr("You can change it later with Library → Switch library….")).pack(anchor="w", pady=(4, 14))
    chosen = {"folder": default}
    result = []

    def show():
        folder = chosen["folder"]
        if folder is None:
            path_label.configure(text=tr("No folder chosen yet"))
            note.set(tr("JMFolio cannot write to its own folder here. Choose a folder for the library."))
            use_button.configure(text=tr("Choose a folder…"))
            return
        path_label.configure(text=wrap_path(folder, body_font, 330))
        try:
            holds_files = folder.is_dir() and any(folder.iterdir())
        except OSError:
            holds_files = False
        if is_library(folder):
            state = tr("This folder already holds a library. It will be opened.")
        elif holds_files:
            state = tr("A new library will be created here. Files already in this folder are left as they are.")
        else:
            state = tr("A new library will be created here.")
        room = free_space(folder)
        note.set(tr("{first} {second}", first=room, second=state) if room else state)
        use_button.configure(text=tr("Open this library") if is_library(folder) else tr("Use this location"))

    def change():
        start = chosen["folder"]
        while start is not None and not start.is_dir():
            start = start.parent if start.parent != start else None
        picked = filedialog.askdirectory(parent=dialog, title=tr("Choose or create a JMFolio library folder"),
                                         initialdir=str(start) if start else None, mustexist=True)
        if picked:
            chosen["folder"] = Path(picked)
            show()

    def use(_=None):
        folder = chosen["folder"]
        if folder is None:
            change()
            return
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            messagebox.showerror(tr("Could not use this folder"), f"{folder}\n\n{error}", parent=dialog)
            return
        result.append(folder)
        dialog.destroy()

    change_button = ttk.Button(row, text=tr("Change…"), command=change)
    change_button.pack(side="right", anchor="n")
    Hint(change_button, tr("Choose another folder for the library, or the folder of a library you already have."))
    buttons = ttk.Frame(frame)
    buttons.pack(anchor="e")
    quit_button = ttk.Button(buttons, text=tr("Quit"), command=dialog.destroy)
    quit_button.pack(side="right")
    Hint(quit_button, tr("Close JMFolio without choosing a location."))
    use_button = ttk.Button(buttons, command=use)
    use_button.pack(side="right", padx=(0, 6))
    Hint(use_button, tr("Keep the library in this folder and open JMFolio."))
    show()
    dialog.bind("<Return>", use)
    dialog.bind("<Escape>", lambda _: dialog.destroy())
    dialog.update_idletasks()
    dialog.geometry(f"+{(dialog.winfo_screenwidth() - dialog.winfo_reqwidth()) // 2}"
                    f"+{(dialog.winfo_screenheight() - dialog.winfo_reqheight()) // 3}")
    # It is the first thing JMFolio shows: in front of whatever else is on the screen, and with the keyboard.
    dialog.lift()
    try:
        dialog.attributes("-topmost", True)
        dialog.after(500, lambda: dialog.winfo_exists() and dialog.attributes("-topmost", False))
    except tk.TclError:
        pass
    try:
        dialog.wait_visibility()
        dialog.grab_set()
    except tk.TclError:
        pass
    dialog.focus_force()
    use_button.focus_set()
    dialog.wait_window()
    return result[0] if result else None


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
    WrapLabel(frame, 440, text=prompt, justify="left").pack(anchor="w")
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
    cancel_button = ttk.Button(buttons, text=tr("Cancel"), command=dialog.destroy)
    cancel_button.pack(side="right")
    Hint(cancel_button, tr("Close this window and change nothing."))
    accept_button = ttk.Button(buttons, text=tr("OK"), command=accept)
    accept_button.pack(side="right", padx=(0, 6))
    Hint(accept_button, tr("Use what you entered."))
    for key in ("<Return>", "<KP_Enter>"):
        dialog.bind(key, accept)
    dialog.bind("<Escape>", lambda _: dialog.destroy())
    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    # In the middle of the parent's window, or of the screen when the parent is hidden.
    dialog.update_idletasks()
    dialog.geometry("+%d+%d" % middle_of(dialog, dialog.winfo_reqwidth(), dialog.winfo_reqheight(), parent))
    dialog.deiconify()
    try:
        dialog.wait_visibility()
        dialog.grab_set()
    except tk.TclError:
        pass
    entry.focus_set()
    dialog.wait_window()
    return result[0] if result else None
