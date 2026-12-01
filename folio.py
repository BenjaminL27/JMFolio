from pathlib import Path
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
import datetime, webbrowser
import hashlib, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, threading, time, traceback, zipfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageOps, ImageGrab
from app_paths import FROZEN, RELEASES_URL, VERSION, pointer_file, program_dir
from continuous_reader import ContinuousReader
from dialogs import Tooltip, ask_number, ask_text, explain_library
import i18n
from i18n import LANGUAGES, field_for_header, field_name, set_language, system_language, tr, variants
from library_store import (CATALOG, TEMP, LibraryError, LibraryInUse, LibraryLock, check_catalog, is_library,
                           library_file, open_catalog, read_pointer, read_settings, remove_abandoned_check_copies,
                           stored_path, timestamp, write_pointer, write_settings)
from library_files import (SCREENSHOT, TRASH, current_cover, edition_label, edition_path, free_path, move_to_comic,
                           rename_edition, replace_edition, restore, trash_comic, trash_file, trash_items)
from listing_ocr import comparable, verify_listing_metadata
import updater
from openpyxl import load_workbook, Workbook
from openpyxl.drawing.image import Image as ExcelImage

root = tk.Tk()
# Until a library is open, the interface follows the system language.
set_language(system_language())
WINDOWING = root.tk.call("tk", "windowingsystem")
# Shortcuts use Command on macOS and Control elsewhere.
MOD = "Command" if WINDOWING == "aqua" else "Control"
# Files can be dragged onto the windows when TkDnD, which tkinterdnd2 bundles, loads for this Tk.
# Without it, Import files… still adds them.
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    TkinterDnD.require(root)
    DROPS = True
except (ImportError, RuntimeError, tk.TclError):
    DROPS = False
SWITCH_CHILD = "--switch" in sys.argv[1:]
# Hidden options for automated checks of a built package (see run_self_test).
SELF_TEST = "--self-test" in sys.argv[1:]
SELF_TEST_CHILD = "--self-test-child" in sys.argv[1:]
# Set by the update helper when it starts a newly installed version.
AFTER_UPDATE = "--after-update" in sys.argv[1:]
FLAGS = ("--create", "--switch", "--self-test", "--self-test-child", "--after-update")
if AFTER_UPDATE:
    # Tells the helper this version starts; without it the helper puts the previous one back.
    updater.mark_started()
elif not (SWITCH_CHILD or SELF_TEST or SELF_TEST_CHILD):
    # An update downloaded earlier installs before the library opens: the helper swaps the program
    # files once this process has quit, then starts the new version.
    waiting = updater.pending()
    if waiting and not updater.why_not_updatable():
        try:
            updater.install_after_exit(waiting)
        except (OSError, updater.UpdateError):
            updater.discard()
        else:
            raise SystemExit
self_test_status = 0
if SWITCH_CHILD or SELF_TEST:
    root.withdraw()
root.title(tr("JMFolio {version} · Comic library", version=VERSION))
root.geometry("1060x740")
root.minsize(820,520)
# The last library is remembered next to the program, so deleting the program folder
# and the library leaves nothing behind. None means this copy saves no pointer.
POINTER = pointer_file()
# Earlier versions kept the pointer in the home folder.
LEGACY_POINTER = Path.home() / ".folio-library"

def requested_library():
    """Return a library folder named on the command line and whether creating it was confirmed."""
    arguments = sys.argv[1:]
    paths = [argument for argument in arguments if argument not in FLAGS]
    if not paths:
        return None, False
    folder = Path(paths[0]).expanduser()
    if not folder.is_absolute():
        folder = Path.cwd() / folder
    if folder.name.casefold() == CATALOG and folder.is_file():
        folder = folder.parent
    return folder, "--create" in arguments or SELF_TEST

def choose_library_folder(path):
    while path is not None:
        try:
            if path.is_dir():
                break
        except OSError:
            pass
        path = path.parent if path.parent != path else None
    picked = filedialog.askdirectory(parent=root, title=tr("Choose or create a JMFolio library folder"),
                                     initialdir=str(path) if path else None, mustexist=True)
    return Path(picked) if picked else None

def confirm_new_library(folder):
    return messagebox.askyesno(tr("Create library"), tr("Create a new library in this folder?\n{folder}\n\n"
                                                        "Files already in it are left as they are.", folder=folder),
                               parent=root)

def reply_to_switch(error=None):
    # One JSON line on the child's private stdout pipe. null means the catalog UI is ready.
    sys.stdout.buffer.write(json.dumps(error).encode("ascii") + b"\n")
    sys.stdout.buffer.flush()

def open_library():
    """Open the requested or remembered library, asking for a folder when neither works."""
    folder, confirmed = requested_library()
    chosen = folder is not None
    legacy = None
    if not chosen and POINTER is not None:
        folder = read_pointer(POINTER)
        if folder is None and not POINTER.exists() and LEGACY_POINTER != POINTER:
            folder = read_pointer(LEGACY_POINTER)
            legacy = LEGACY_POINTER
    hint = folder
    # A true first start (nothing requested or remembered yet) first explains what a library is.
    first_start = folder is None and not chosen and POINTER is not None and not POINTER.exists()
    while True:
        if folder is None:
            legacy = None
            if first_start:
                first_start = False
                if not explain_library(root):
                    raise SystemExit
            folder = choose_library_folder(hint)
            if folder is None:
                raise SystemExit
            chosen, confirmed = True, False
        lock = LibraryLock(folder)
        try:
            create = not is_library(folder)
            if create:
                if not folder.is_dir():
                    raise LibraryError(tr("This folder is unavailable. Connect its drive or choose another folder."))
                if not chosen or (SWITCH_CHILD and not confirmed):
                    raise LibraryError(tr("This folder no longer contains a JMFolio library."))
                if not confirmed and not confirm_new_library(folder):
                    hint, folder = folder, None
                    continue
            else:
                check_catalog(folder)
            lock.acquire()
            return folder, lock, open_catalog(folder, create, initialize_temp=True), legacy
        except (OSError, sqlite3.Error, LibraryError) as error:
            lock.release()
            if SWITCH_CHILD:
                reply_to_switch(str(error))
                raise SystemExit(1)
            if SELF_TEST:
                raise SystemExit(f"Self-test could not open {folder}: {error}")
            if isinstance(error, LibraryInUse):
                messagebox.showwarning(tr("Library in use"), f"{folder}\n\n{error}", parent=root)
            else:
                messagebox.showerror(tr("Could not open library"), f"{folder}\n\n{error}", parent=root)
        hint, folder = folder, None

# library_lock stays referenced for the whole session; the lock ends with the process.
library, library_lock, db, legacy = open_library()
# A language chosen in this library wins over the system language.
set_language(read_settings(library).get("language") or system_language())
root.title(tr("JMFolio {version} · Comic library", version=VERSION))
if os.name == "nt":
    # OCR then reaches its language data by an ASCII-only relative path (listing_ocr.tessdata_dir).
    try:
        os.chdir(program_dir())
    except OSError:
        pass
books = library / "Books"
# Import copies, cover and screenshot staging and openpyxl's worksheet files stay in the
# library. Whatever a crash left there is removed now.
temp_dir = library / TEMP
tempfile.tempdir = str(temp_dir)
remove_abandoned_check_copies()
ERROR_LOG = library / ".jmfolio-errors.log"

def report_callback_error(kind, value, trace):
    """Show unexpected errors and keep the details; a packaged build has no console."""
    details = "".join(traceback.format_exception(kind, value, trace))
    if sys.stderr is not None:
        sys.stderr.write(details)
    saved = None
    try:
        previous = ERROR_LOG.read_text(encoding="utf-8")[-200_000:] if ERROR_LOG.exists() else ""
        ERROR_LOG.write_text(f"{previous}[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] JMFolio {VERSION}\n"
                             f"{details}\n", encoding="utf-8")
        saved = ERROR_LOG
    except (OSError, UnicodeError):
        pass
    if SELF_TEST or SELF_TEST_CHILD:
        global self_test_status
        self_test_status = 1
        root.destroy()
        return
    try:
        messagebox.showerror(tr("Unexpected error"),
                             f"{value}" + ("\n\n" + tr("Details were saved to {path}", path=saved) if saved else ""),
                             parent=root)
    except tk.TclError:
        pass

root.report_callback_exception = report_callback_error
HEAD = ["JM number","Clean title","Author","Cover","Tags","Tag coverage","Pages","Listed","Updated","Uploader","Listing title","Description","Work / series","Notes","Characters"]
pool = ThreadPoolExecutor(max_workers=2)
imports = ThreadPoolExecutor(max_workers=1)
import_running = False
switch_pending = False
readers = {}
ocr_reviews = {}
formats = {".webp",".jpg",".jpeg",".png",".gif"}
SWIPE_PAGE = 60  # touchpad movement that turns a page in single-page reading
# Tag coverage is stored in English and shown in the interface language.
COVERAGE = ("Partial", "All shown", "Full")
def coverage_label(value):
    return tr(value) if value in COVERAGE else value
def coverage_value(text):
    """The stored coverage for text in either interface language; other text is kept as typed."""
    text = str(text).strip()
    return next((value for value in COVERAGE if text in variants(value)), text)
def canon(s):
    m = re.fullmatch(r"(?:JM)?(\d+)", str(s).strip(), re.I)
    return "JM"+str(int(m[1])) if m else None
def directory(key):
    d = books / key
    d.mkdir(exist_ok=True)
    return d
def natural(name):
    return [int(x) if i%2 else x.casefold() for i,x in enumerate(re.split(r"(\d+)",name))]
def index_zip(file):
    with zipfile.ZipFile(file) as z:
        infos = [i for i in z.infolist() if not i.is_dir() and Path(i.filename).suffix.lower() in formats and "__MACOSX" not in i.filename.split("/") and not Path(i.filename).name.startswith(".")]
        if not infos: raise ValueError(tr("No comic pages found"))
        if any(i.flag_bits & 1 for i in infos): raise ValueError(tr("Password-protected ZIP"))
        if len({i.filename for i in infos}) != len(infos): raise ValueError(tr("Duplicate page paths"))
        return sorted([i.filename for i in infos],key=natural)
def copy_atomic(src,dest):
    if src.resolve()==dest.resolve(): return
    tmp=tempfile.NamedTemporaryFile(dir=temp_dir,delete=False)
    try:
        with tmp,src.open("rb") as inp: shutil.copyfileobj(inp,tmp)
        os.replace(tmp.name,dest)
    finally: Path(tmp.name).unlink(missing_ok=True)
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""): h.update(chunk)
    return h.hexdigest()
def book(key):
    row=db.execute("SELECT meta FROM books WHERE id=?",(key,)).fetchone()
    return json.loads(row[0]) if row else {}
def save(key,meta):
    # A new comic records when it was added; an existing one counts as updated only when its details change.
    now=timestamp()
    db.execute("INSERT INTO books(id,meta,added,updated) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET "
               "meta=excluded.meta, updated=CASE WHEN books.meta IS excluded.meta THEN books.updated ELSE excluded.updated END",
               (key,json.dumps(meta,ensure_ascii=False),now,now))
def touch(key):
    """Record that a comic's cover or editions changed."""
    db.execute("UPDATE books SET updated=? WHERE id=?",(timestamp(),key))
def cover_jpeg(image):
    image=ImageOps.exif_transpose(image).convert("RGB")
    image.thumbnail((460,460),Image.Resampling.LANCZOS)
    with BytesIO() as buffer:
        image.save(buffer, "JPEG", quality=89)
        return buffer.getvalue()

def thumb(key,image,destination=None):
    f=destination or directory(key)/"cover.jpg"
    with tempfile.NamedTemporaryFile(dir=temp_dir,delete=False) as temp:
        staging=Path(temp.name)
    try:
        staging.write_bytes(cover_jpeg(image))
        db.execute("UPDATE books SET cover=? WHERE id=?",(stored_path(library,f),key))
        touch(key)
        staging.replace(f)
    finally:
        staging.unlink(missing_ok=True)
    return f

def replace_cover_image(key, image, previous):
    backup = trash_file(db, library, key, cover=True) if previous else None
    written = None
    try:
        with db:
            written = thumb(key, image, previous)
    except Exception:
        if written is not None:
            written.unlink(missing_ok=True)
        if backup is not None:
            restore(db, library, backup)
        raise
def cover_bounds(image):
    """Find the left cover panel in a wide desktop listing screenshot."""
    width, height = image.size
    if width < 220 or height < 180 or width < height * 1.2:
        return None
    scan = image.convert("L").resize((400, round(height * 400 / width)))
    w, h = scan.size
    pixels = scan.load()
    def edge_score(x):
        return sum(pixels[x+2,y] > 244 and pixels[x-2,y] < 230
                   for y in range(int(h*.10),int(h*.70)))
    right = max(range(int(w*.28),int(w*.62)), key=edge_score)
    if edge_score(right) < h*.24:
        return None
    def runs(values):
        for start in range(len(values)):
            if all(values[start:start+7]) and len(values[start:start+7])==7:
                return start
        return None
    lit = [sum(pixels[x,y]<227 for x in range(12,right-3))/(right-15)
           for y in range(h)]
    offset = round(h*.025)
    start = runs([v>.30 for v in lit[offset:int(h*.25)]])
    if start is not None: start += offset
    if start is None:
        return None
    left=min((x for x in range(14) if sum(pixels[x,y]<224 for y in range(start,int(h*.68)))>(int(h*.68)-start)*.32),default=0)
    square_end=start+right-left
    bottom=min(h,square_end)
    # Extend beyond a square when the same white gutter borders a portrait cover.
    window=min(h,square_end+12)
    if window>square_end and sum(pixels[right+2,y]>244 and pixels[right-2,y]<220 for y in range(square_end,window)) >= 9:
        bottom=h
    if bottom==h and lit[-1]<.09:
        while bottom>start+right-left and lit[bottom-1]<.09: bottom-=1
    scale=width/400
    return (max(0,round((left-1)*scale)),max(0,round((start-1)*scale)),
            min(width,round((right+1)*scale)),min(height,round(bottom*scale)))

def choose_crop(pic, bounds, *, replacing=None):
    dialog=tk.Toplevel(root)
    dialog.title(tr("Replace the cover for {key}?", key=replacing) if replacing else tr("Choose the cover"))
    preview=pic.copy()
    preview.thumbnail((min(1050,root.winfo_screenwidth()-90),min(680,root.winfo_screenheight()-170)))
    canvas=tk.Canvas(dialog,width=preview.width,height=preview.height,highlightthickness=0)
    canvas.pack()
    photo=ImageTk.PhotoImage(preview)
    canvas.create_image(0,0,image=photo,anchor="nw")
    sx,sy=pic.width/preview.width,pic.height/preview.height
    rect=canvas.create_rectangle(*(bounds[0]/sx,bounds[1]/sy,bounds[2]/sx,bounds[3]/sy) if bounds else (0,0,0,0),outline="#eebb36",width=3)
    start=[]; result=[]
    def press(event): start[:]=[event.x,event.y]
    def drag(event):
        if start: canvas.coords(rect,*start,event.x,event.y)
    def use():
        x,y,a,b=canvas.coords(rect)
        x,a=sorted((max(0,min(x,preview.width)),max(0,min(a,preview.width))))
        y,b=sorted((max(0,min(y,preview.height)),max(0,min(b,preview.height))))
        if a-x<min(8,preview.width) or b-y<min(8,preview.height):
            messagebox.showinfo(tr("Choose the cover"),tr("Drag a rectangle around the cover first."),parent=dialog)
            return
        result.append(pic.crop((round(x*sx),round(y*sy),round(a*sx),round(b*sy))))
        dialog.destroy()
    canvas.bind("<Button-1>",press)
    canvas.bind("<B1-Motion>",drag)
    canvas.bind("<ButtonRelease-1>",drag)
    dialog.bind("<Escape>",lambda _:dialog.destroy())
    dialog.bind("<Return>",lambda _:use())
    ttk.Label(dialog,text=tr("Adjust the rectangle by dragging over the full cover.")).pack(pady=5)
    ttk.Button(dialog,text=tr("Replace cover") if replacing else tr("Use as cover"),command=use).pack(side="right",padx=8,pady=6)
    ttk.Button(dialog,text=tr("Keep current cover") if replacing else tr("No cover"),command=dialog.destroy).pack(side="right")
    dialog.transient(root);dialog.grab_set();root.wait_window(dialog)
    return result[0] if result else None

def read_catalog(path):
    result=[]
    with path.open("rb") as source:
        workbook=load_workbook(source,data_only=True)
        try:
            for sheet in workbook:
                rows=iter(sheet.values)
                # English and Chinese headers name the same stored fields.
                headers=[field_for_header(header) for header in next(rows,())]
                if "JM number" not in headers:
                    continue
                illustrations={image.anchor._from.row+1:image for image in sheet._images
                               if hasattr(image.anchor,"_from") and image.anchor._from.col==headers.index("Cover")} if "Cover" in headers else {}
                for number,row in enumerate(rows,2):
                    data=dict(zip(headers,row))
                    key=canon(data.pop("JM number",None))
                    if key:
                        data={field:(value.strftime("%Y-%m-%d") if isinstance(value,datetime.datetime) else str(value))
                              for field,value in data.items() if field and value is not None and field!="Cover"}
                        if "Tag coverage" in data:
                            data["Tag coverage"]=coverage_value(data["Tag coverage"])
                        art=illustrations.get(number)
                        result.append((key,data,art._data() if art else None))
        finally:
            workbook.close()
    if not result:
        raise ValueError(tr("The workbook needs a JM number column and at least one row with a JM number"))
    return result

def page_image(path,name,size,include_dimensions=False,fit=False):
    with zipfile.ZipFile(path) as archive:
        info=archive.getinfo(name)
        if info.file_size>128*1024*1024:
            raise ValueError(tr("Page exceeds 128 MB"))
        with archive.open(info) as stream, Image.open(stream) as image:
            oriented=ImageOps.exif_transpose(image)
            dimensions=oriented.size
            if fit:
                scale=min(size[0]/oriented.width,size[1]/oriented.height)
                target=tuple(max(1,round(d*scale)) for d in dimensions)
                oriented=oriented.resize(target,Image.Resampling.LANCZOS)
            else:
                oriented.thumbnail(size,Image.Resampling.LANCZOS)
            result=oriented.convert("RGB")
            return (result,dimensions) if include_dimensions else result

def prepare_screenshot(picture):
    bounds = cover_bounds(picture)
    return picture, bounds, verify_listing_metadata(picture, bounds)

def prepare_clipboard(picture):
    with BytesIO() as stream:
        picture.save(stream, "PNG")
        contents = stream.getvalue()
    return prepare_screenshot(picture), contents

def prepare_import(path):
    extension=path.suffix.lower()
    if extension==".xlsx":
        return read_catalog(path)
    if extension in formats:
        with Image.open(path) as original:
            picture=ImageOps.exif_transpose(original)
        return prepare_screenshot(picture)
    if extension==".zip":
        return index_zip(path), digest(path)
    raise ValueError(tr("Choose a ZIP, XLSX, PNG, JPEG or WebP file"))

def apply_screenshot(prepared, path=None, contents=None, confirmed=None):
    """Catalog a listing screenshot. confirmed is a JM number the user already settled, as in the import preview."""
    picture, bounds, listing = prepared
    detected = listing.key
    warning = listing.warning
    fields = listing.fields.copy()
    candidates = listing.candidates
    named = canon(path.stem) if path else None
    key = confirmed or (None if warning else detected)
    if not confirmed and (path or not key):
        if named and detected and named != detected:
            reason = tr("The file name and the screenshot show different JM numbers.")
        elif path and detected:
            reason = tr("Confirm the JM number for {name}.", name=path.name)
        else:
            reason = warning or tr("JMFolio could not tell which JM number this is.")
        entry = ask_text(root, tr("Confirm JM number"), tr("{reason}\nJM number (JM is optional):", reason=reason),
                         detected or named or "")
        if entry is None:
            return None
        key = canon(entry)
        if not key:
            raise ValueError(tr("A JM number is digits only, such as 350234 or JM350234."))
        if listing.numbers and listing.numbers != {key}:
            numbers = ", ".join(sorted(listing.numbers))
            if not messagebox.askyesno(
                tr("Verify screenshot"),
                tr("The screenshot shows {numbers}. Does it belong to {key}?", numbers=numbers, key=key),
                parent=root,
            ):
                return None
    crop = choose_crop(picture, bounds) if path else None
    extension = path.suffix.lower() if path else ".png"
    fingerprint = digest(path) if path else hashlib.sha256(contents).hexdigest()
    destination = directory(key) / ("listing-" + fingerprint[:16] + extension)
    if path:
        copy_atomic(path, destination)
    elif not destination.exists():
        with tempfile.NamedTemporaryFile(dir=temp_dir, delete=False) as staged:
            staging = Path(staged.name)
            try:
                staged.write(contents)
                staged.close()
                staging.replace(destination)
            finally:
                staging.unlink(missing_ok=True)
    with db:
        meta = book(key)
        for field, value in fields.items():
            if not meta.get(field):
                meta[field] = value
        for field, candidate in candidates.items():
            if candidate.verified and len(listing.numbers) <= 1 and not meta.get(field):
                meta[field] = candidate.value
                if field == "Tags":
                    meta["Tag coverage"] = candidate.coverage
        save(key, meta)
        cover = db.execute("SELECT cover FROM books WHERE id=?", (key,)).fetchone()[0]
        if crop is not None:
            thumb(key, crop)
        elif not path and bounds and not (cover and library_file(library, cover).is_file()):
            thumb(key, picture.crop(bounds))
    queue_ocr_review(key, destination, candidates)
    return key

def queue_ocr_review(key, screenshot, candidates):
    meta = book(key)
    pending = {}
    for field, candidate in candidates.items():
        current_value = meta.get(field, "")
        same_value = comparable(current_value) == comparable(candidate.value)
        same_coverage = field != "Tags" or meta.get("Tag coverage", "") == candidate.coverage
        if not candidate.verified or not same_value or not same_coverage:
            pending[field] = candidate
    if pending:
        ocr_reviews[key] = (screenshot, pending)
    else:
        ocr_reviews.pop(key, None)


def review_ocr():
    key = current()
    if not key or key not in ocr_reviews:
        return
    screenshot, candidates = ocr_reviews[key]
    before = book(key)
    try:
        with Image.open(screenshot) as source:
            picture = ImageOps.exif_transpose(source).convert("RGB")
    except (OSError, ValueError) as error:
        messagebox.showerror(tr("Screenshot unavailable"), str(error), parent=root)
        return

    window = tk.Toplevel(root)
    window.title(tr("Review recognition · {key}", key=key))
    window.geometry("720x480")
    window.minsize(630, 420)
    window.transient(root)
    notebook = ttk.Notebook(window)
    notebook.pack(expand=True, fill="both", padx=12, pady=12)
    choices = {}
    for field, candidate in candidates.items():
        panel = ttk.Frame(notebook, padding=12)
        notebook.add(panel, text=field_name(field))
        crop = picture.crop(candidate.box)
        scale = min(2, 640 / crop.width, 180 / crop.height)
        crop = crop.resize((max(1, round(crop.width * scale)),
                            max(1, round(crop.height * scale))), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(crop)
        preview = ttk.Label(panel, image=photo)
        preview.image = photo
        preview.pack(anchor="w", pady=(0, 6))
        if candidate.note:
            ttk.Label(panel, text=candidate.note, wraplength=610).pack(anchor="w")
        saved = before.get(field, "")
        ttk.Label(panel, text=tr("Saved: {value}", value=saved or "—"), wraplength=610).pack(anchor="w", pady=(4, 0))
        ttk.Label(panel, text=tr("Suggested value (editable)")).pack(anchor="w")
        entry = ttk.Entry(panel)
        entry.insert(0, candidate.value)
        entry.pack(fill="x", pady=4)
        coverage = tk.StringVar(value=coverage_label(candidate.coverage))
        if field == "Tags":
            ttk.Label(panel, text=tr("Tag coverage · saved: {value}",
                                     value=coverage_label(before.get("Tag coverage")) or "—")).pack(anchor="w")
            ttk.Combobox(panel, textvariable=coverage, values=[coverage_label(value) for value in COVERAGE],
                         state="readonly").pack(anchor="w", pady=4)
        apply = tk.BooleanVar(value=False)
        ttk.Checkbutton(panel, text=tr("Apply this value"), variable=apply).pack(anchor="w")
        choices[field] = (apply, entry, coverage)

    def close():
        window.destroy()

    def keep():
        ocr_reviews.pop(key, None)
        close()
        set_actions()
        status.set(tr("Kept the saved details of {key}", key=key))

    def commit():
        selected = {field: (entry.get().strip(), coverage_value(coverage.get()))
                    for field, (apply, entry, coverage) in choices.items() if apply.get()}
        if not selected:
            messagebox.showinfo(tr("Choose a field"), tr("Select Apply on each field you want to change."),
                                parent=window)
            return
        if any(not value for value, _ in selected.values()):
            messagebox.showinfo(tr("Enter a value"), tr("Enter the text from the screenshot for each selected field."),
                                parent=window)
            return
        try:
            # Read and update under one SQLite write transaction, including across instances.
            db.execute("BEGIN IMMEDIATE")
            with db:
                row = db.execute("SELECT meta FROM books WHERE id=?", (key,)).fetchone()
                metadata = json.loads(row[0]) if row else None
                checked = set(selected)
                if "Tags" in checked:
                    checked.add("Tag coverage")
                stale = metadata is None or any(metadata.get(field) != before.get(field) for field in checked)
                if not stale:
                    for field, (value, coverage) in selected.items():
                        metadata[field] = value
                        if field == "Tags":
                            metadata["Tag coverage"] = coverage
                    save(key, metadata)
            if stale:
                messagebox.showwarning(tr("Details changed"), tr("Open Review recognition again to see the latest values."),
                                       parent=window)
                close()
                return
        except sqlite3.Error as error:
            messagebox.showerror(tr("Could not save the changes"), str(error), parent=window)
            return
        remaining = {field: candidate for field, candidate in candidates.items() if field not in selected}
        if remaining:
            ocr_reviews[key] = (screenshot, remaining)
        else:
            ocr_reviews.pop(key, None)
        close()
        refresh()
        status.set(tr("Updated the details of {key}", key=key))

    actions = ttk.Frame(window, padding=(12, 0, 12, 12))
    actions.pack(fill="x")
    ttk.Button(actions, text=tr("Keep saved values"), command=keep).pack(side="left")
    ttk.Button(actions, text=tr("Later"), command=close).pack(side="right")
    ttk.Button(actions, text=tr("Apply selected"), command=commit).pack(side="right", padx=6)
    window.bind("<Escape>", lambda _: close())
    window.grab_set()


def recheck_screenshot():
    global import_running
    key = current()
    if not key or import_running:
        return
    sources = []
    for path in (books / key).glob("listing-*"):
        if path.suffix.lower() not in formats:
            continue
        try:
            if path.is_file():
                sources.append((path.stat().st_mtime, path))
        except OSError:
            continue
    sources = [path for _, path in sorted(sources, reverse=True)]
    if not sources:
        messagebox.showinfo(tr("No saved screenshot"), tr("This comic has no saved screenshot yet. Copy its listing screenshot and click Recognize screenshot."),
                            parent=root)
        return
    screenshot = sources[0]
    if len(sources) > 1:
        chosen = filedialog.askopenfilename(title=tr("Choose a saved screenshot"),
                                            initialdir=screenshot.parent, initialfile=screenshot.name,
                                            filetypes=[(tr("Screenshots"), "listing-*")],
                                            parent=root)
        if not chosen:
            return
        screenshot = Path(chosen)
        if screenshot not in sources:
            messagebox.showinfo(tr("Choose a saved screenshot"), tr("Choose one of this comic's saved screenshots."),
                                parent=root)
            return
    import_running = True
    set_actions()
    status.set(tr("Recognizing the screenshot of {key} again…", key=key))
    future = imports.submit(prepare_import, screenshot)

    def finish():
        global import_running
        if not future.done():
            root.after(45, finish)
            return
        import_running = False
        try:
            _, _, listing = future.result()
            if listing.numbers != {key} and not messagebox.askyesno(
                tr("Verify screenshot"),
                tr("The screenshot shows {numbers}. Does it belong to {key}?",
                   numbers=", ".join(sorted(listing.numbers)) or tr("no JM number"), key=key), parent=root,
            ):
                status.set(tr("Screenshot recheck canceled"))
                return
            if listing.candidates:
                queue_ocr_review(key, screenshot, listing.candidates)
                status.set(tr("Recognized the screenshot of {key} again", key=key) + " · "
                           + (tr("recognition to review") if key in ocr_reviews else tr("details match")))
            else:
                status.set(listing.warning or tr("No author or tag text found in the screenshot."))
        except (OSError, RuntimeError, ValueError) as error:
            messagebox.showerror(tr("Could not recheck screenshot"), str(error), parent=root)
        finally:
            set_actions()

    root.after(30, finish)


def paste_screenshot(event=None):
    if root.grab_current() is not None:
        return
    if event is not None and getattr(event.widget, "winfo_toplevel", lambda: None)() != root:
        return
    missing_tool = False
    try:
        picture = ImageGrab.grabclipboard()
    except NotImplementedError:
        # On Linux, Pillow reads clipboard images through wl-paste (Wayland) or xclip (X11).
        picture, missing_tool = None, True
    except OSError:
        picture = None
    if not isinstance(picture, Image.Image):
        if missing_tool and (event is None or event.widget is not search_box):
            hint = tr("Pasting screenshots on Linux needs wl-clipboard (Wayland) or xclip (X11). "
                      "Install one of them with your package manager.")
            if event is None:
                messagebox.showinfo(tr("Recognize screenshot"), hint, parent=root)
            else:
                status.set(hint)
        elif event is None:
            status.set(tr("Copy a listing screenshot first, then click Recognize screenshot."))
        return
    if import_running:
        status.set(tr("JMFolio is importing. Try again when it finishes."))
        return "break"
    ingest([], picture=picture.convert("RGB"))
    return "break"

def import_catalog_cover(key, illustration):
    previous = current_cover(db, library, key)
    with Image.open(BytesIO(illustration)) as image:
        if previous:
            old = previous.read_bytes()
            if old == illustration or old == cover_jpeg(image):
                return
            picture = ImageOps.exif_transpose(image)
            image = choose_crop(picture, (0, 0, *picture.size), replacing=key)
            if image is None:
                return
        replace_cover_image(key, image, previous)

def apply_import(path,prepared,confirmed=None):
    """Write a prepared file into the library. confirmed is a JM number settled in the import preview."""
    extension=path.suffix.lower()
    key=confirmed or canon(path.stem)
    if extension==".xlsx":
        warnings=[]
        for key,data,illustration in prepared:
            with db:
                save(key,{**book(key),**data})
            if illustration:
                try:
                    import_catalog_cover(key, illustration)
                except (OSError,ValueError) as error:
                    warnings.append(tr("{key} cover could not be imported: {error}",key=key,error=error))
        return "\n".join(warnings)
    if extension in formats:
        return "" if apply_screenshot(prepared, path=path, confirmed=confirmed) else None
    if not key:
        entry=ask_text(root,tr("Confirm JM number"),tr("Which JM number is this ZIP?\n{name}",name=path.name))
        if entry is None:
            return None
        key=canon(entry)
        if not key:
            raise ValueError(tr("A JM number is digits only, such as 350234 or JM350234."))
    pages, fingerprint, staged = stage_zip(path)
    installed = None
    try:
        if (pages, fingerprint) != prepared:
            raise ValueError(tr("This ZIP changed after preview. Close the preview and add the file again."))
        try:
            cover = page_image(staged, pages[0], (460, 460))
        except (OSError, ValueError, zipfile.BadZipFile):
            cover = None
        known = edition_path(db, library, key, fingerprint)
        destination = known or directory(key) / (fingerprint + ".zip")
        if os.path.lexists(destination) and (not destination.is_file() or digest(destination) != fingerprint):
            destination = free_path(destination.parent, destination.name)
        with db:
            save(key, book(key))
            if not destination.is_file():
                destination.parent.mkdir(parents=True, exist_ok=True)
                staged.replace(destination)
                installed = destination
            db.execute("INSERT INTO editions(id,hash,path,pages) VALUES(?,?,?,?) ON CONFLICT(id,hash) DO UPDATE SET path=excluded.path,pages=excluded.pages",
                       (key, fingerprint, stored_path(library, destination), json.dumps(pages)))
            if known is None or installed is not None:
                touch(key)
            if cover and not db.execute("SELECT cover FROM books WHERE id=?", (key,)).fetchone()[0]:
                thumb(key, cover)
    except Exception:
        if installed is not None:
            installed.unlink(missing_ok=True)
        raise
    finally:
        staged.unlink(missing_ok=True)
    return "" if cover is not None else tr("The first page did not decode. The other pages can still be opened.")

def ingest(paths, picture=None):
    global import_running
    if import_running or switch_pending:
        return
    paths = iter(paths)
    problems = []
    completed = 0
    clipboard_pending = picture is not None
    pasted_key = None
    import_running = True
    set_actions()

    def advance():
        nonlocal clipboard_pending, completed, pasted_key
        global import_running
        from_clipboard = clipboard_pending
        clipboard_pending = False
        path = None if from_clipboard else next(paths, None)
        if not from_clipboard and path is None:
            import_running = False
            refresh()
            if pasted_key:
                if tree.exists(pasted_key):
                    tree.selection_set(pasted_key)
                    tree.see(pasted_key)
                status.set(tr("Added {key}", key=pasted_key)
                           + (" · " + tr("recognition to review") if pasted_key in ocr_reviews else ""))
            elif picture is not None:
                status.set(tr("Screenshot import canceled") if not problems else tr("Screenshot could not be imported"))
            else:
                status.set(tr("Processed {count} file(s) · {visible} comics shown",
                              count=completed, visible=len(tree.get_children())))
            if problems:
                messagebox.showwarning(tr("Import report"), "\n".join(problems[:15]), parent=root)
            return
        name = tr("clipboard screenshot") if from_clipboard else path.name
        status.set(tr("Importing {name}…", name=name))
        future = imports.submit(prepare_clipboard, picture) if from_clipboard else imports.submit(prepare_import, path)

        def finish():
            nonlocal completed, pasted_key
            if not future.done():
                root.after(45, finish)
                return
            try:
                if from_clipboard:
                    prepared, contents = future.result()
                    pasted_key = apply_screenshot(prepared, contents=contents)
                else:
                    warning = apply_import(path, future.result())
                    if warning is not None:
                        completed += 1
                    if warning:
                        problems.append(f"{name}: {warning}")
            except Exception as error:
                problems.append(f"{name}: {error}")
            root.after_idle(advance)
        root.after(30, finish)
    advance()

def choose(parent=None):
    paths=filedialog.askopenfilenames(parent=parent or root,filetypes=[(tr("Catalog files"),"*.zip *.xlsx *.png *.jpg *.jpeg *.webp"),(tr("All files"),"*.*")])
    if paths:
        preview.add(paths)

def dropped_paths(items):
    """The files of a drop. A folder brings the ZIPs and Excel catalogs directly inside it, but not its
    pictures: a folder of extracted pages would otherwise be read as screenshots one by one."""
    paths=[]
    for item in map(Path,items):
        inside=[]
        if item.is_dir():
            try:
                inside=sorted((p for p in item.iterdir() if p.suffix.lower() in (".zip",".xlsx") and p.is_file()),
                              key=lambda p:natural(p.name))
            except OSError:
                pass
        paths.extend(inside or [item])
    return paths

def accept_drops(window):
    """Files dropped anywhere on window go to the Import preview, unless a dialog is open or a library is opening."""
    if not DROPS:
        return
    def allowed():
        return not switch_pending and root.grab_current() is None
    def drop(data):
        if not allowed():
            return "refuse_drop"
        items=window.tk.splitlist(data)
        # Return first: the program the files come from waits for the drop to finish.
        root.after_idle(lambda:preview.add(dropped_paths(items)))
        return "copy"
    window.tk.call("tkdnd::drop_target","register",window._w,(DND_FILES,))
    window.tk.call("bind",window._w,"<<DropPosition>>",window.register(lambda:"copy" if allowed() else "refuse_drop"))
    window.tk.call("bind",window._w,"<<Drop:DND_Files>>",window.register(drop)+" %D")

class ImportPreview:
    """Files are read first and listed; only the rows the user checks are written to the library.

    Reading never writes anything, so closing the preview before importing leaves the library as it was.
    """
    IMPORTABLE=formats|{".zip",".xlsx"}
    # States a row can be checked in.
    CHOOSABLE=("ready","in library")

    def __init__(self):
        self.window=None

    def reset(self):
        self.rows={}; self.order=[]; self.queue=[]; self.reading=None; self.batch=[]; self.importing=False

    def build(self):
        self.reset()
        window=self.window=tk.Toplevel(root)
        window.title(tr("Import preview")); window.geometry("860x420"); window.minsize(640,300)
        window.transient(root)
        window.protocol("WM_DELETE_WINDOW",self.close)
        # Packed from the bottom first, so a short window shrinks the list and keeps the buttons.
        actions=ttk.Frame(window,padding=(12,0,12,12)); actions.pack(side="bottom",fill="x")
        frame=ttk.Frame(window,padding=12); frame.pack(fill="both",expand=True)
        columns=("check","file","result","number","status")
        self.table=ttk.Treeview(frame,columns=columns,show="headings",selectmode="browse")
        for column,label,width in (("check","",34),("file",tr("File"),230),("result",tr("Recognized"),200),
                                   ("number",tr("JM number"),100),("status",tr("Status"),260)):
            self.table.heading(column,text=label)
            self.table.column(column,width=width,minwidth=30,stretch=column in ("file","status"),
                              anchor="center" if column=="check" else "w")
        scrollbar=ttk.Scrollbar(frame,command=self.table.yview); self.table.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right",fill="y"); self.table.pack(fill="both",expand=True)
        self.table.bind("<ButtonRelease-1>",self.clicked)
        self.table.bind("<Double-1>",self.double_clicked)
        self.table.bind("<space>",lambda _:self.toggle(self.table.focus()) or "break")
        ttk.Button(actions,text=tr("Select all"),command=lambda:self.select_all(True)).pack(side="left")
        ttk.Button(actions,text=tr("Select none"),command=lambda:self.select_all(False)).pack(side="left",padx=6)
        ttk.Button(actions,text=tr("Add files…"),command=lambda:choose(window)).pack(side="left")
        self.close_button=ttk.Button(actions,text=tr("Cancel"),command=self.close)
        self.close_button.pack(side="right")
        self.import_button=ttk.Button(actions,command=self.import_selected)
        self.import_button.pack(side="right",padx=6)
        self.update_buttons()
        accept_drops(window)

    def add(self,paths):
        if self.window is None or not self.window.winfo_exists():
            self.build()
        known={row["path"] for row in self.rows.values()}
        for path in map(Path,paths):
            if path in known:
                continue
            known.add(path)
            iid=f"row{len(self.order)}"
            supported=path.suffix.lower() in self.IMPORTABLE and not path.is_dir()
            self.rows[iid]={"path":path,"state":"reading" if supported else "unsupported","checked":False,
                            "key":"","prepared":None,"result":"","detail":""}
            self.order.append(iid)
            self.table.insert("","end",iid=iid,values=self.values(iid))
            if supported:
                self.queue.append(iid)
        self.read_next()
        self.update_buttons()
        self.window.deiconify(); self.window.lift()

    def values(self,iid):
        row=self.rows[iid]
        texts={"reading":tr("Reading…"),"ready":tr("Ready to import"),
               "needs number":tr("JM number needed: double-click to enter"),"in library":tr("Already in the library"),
               "unsupported":tr("Unsupported format"),"waiting":tr("Waiting to import"),"importing":tr("Importing…"),
               "skipped":tr("Skipped")}
        state=row["state"]
        if state=="damaged":
            text=tr("Damaged file: {reason}",reason=row["detail"])
        elif state=="failed":
            text=tr("Import failed: {reason}",reason=row["detail"])
        elif state=="imported":
            text=tr("Imported · {note}",note=row["detail"]) if row["detail"] else tr("Imported")
        elif state=="unsupported" and row["path"].is_dir():
            text=tr("No ZIP or Excel catalog directly in this folder")
        else:
            text=texts[state]
        check=("☑" if row["checked"] else "☐") if state in self.CHOOSABLE+("needs number",) else ""
        return (check,row["path"].name,row["result"],row["key"] or "—",text)

    def refresh_row(self,iid):
        if self.table.exists(iid):
            self.table.item(iid,values=self.values(iid))

    def read_next(self):
        if self.reading is not None or not self.queue:
            return
        iid=self.queue.pop(0)
        self.reading=(iid,imports.submit(prepare_import,self.rows[iid]["path"]))
        self.window.after(40,self.poll)

    def poll(self):
        if self.window is None or not self.window.winfo_exists() or self.reading is None:
            return
        iid,future=self.reading
        if not future.done():
            self.window.after(40,self.poll)
            return
        self.reading=None
        self.analyzed(iid,future)
        self.read_next()

    def analyzed(self,iid,future):
        row=self.rows[iid]
        path=row["path"]
        try:
            prepared=future.result()
        except Exception as error:
            row.update(state="damaged",detail=str(error))
        else:
            row["prepared"]=prepared
            extension=path.suffix.lower()
            if extension==".xlsx":
                row.update(result=tr("Excel · {count} rows",count=len(prepared)),state="ready",checked=True)
            elif extension==".zip":
                row["result"]=tr("ZIP · {pages} pages",pages=len(prepared[0]))
                self.settle(iid,canon(path.stem))
            else:
                listing=prepared[2]
                title=listing.fields.get("Clean title") or listing.fields.get("Listing title") or ""
                row["result"]=tr("Screenshot · {title}",title=title) if title else tr("Screenshot")
                named,detected=canon(path.stem),listing.key
                if listing.warning or (named and detected and named!=detected):
                    row.update(state="needs number",key=detected or named or "")
                else:
                    self.settle(iid,detected or named)
        self.refresh_row(iid)
        self.update_buttons()

    def settle(self,iid,key):
        """Use key for a row: ready to import, unless that ZIP is already this comic's edition."""
        row=self.rows[iid]
        if not key:
            row.update(state="needs number",key="")
            return
        row["key"]=key
        existing = edition_path(db, library, key, row["prepared"][1]) if row["path"].suffix.lower() == ".zip" else None
        if existing is not None and existing.is_file():
            row.update(state="in library",checked=False)
        else:
            row.update(state="ready",checked=True)

    def clicked(self,event):
        if self.table.identify_region(event.x,event.y)=="cell" and self.table.identify_column(event.x)=="#1":
            self.toggle(self.table.identify_row(event.y))

    def double_clicked(self,event):
        iid=self.table.identify_row(event.y)
        if iid and self.table.identify_column(event.x)!="#1" and self.rows[iid]["state"] in self.CHOOSABLE+("needs number",):
            self.enter_number(iid)

    def toggle(self,iid):
        if not iid or iid not in self.rows or self.importing and iid in self.batch:
            return
        row=self.rows[iid]
        if row["state"]=="needs number":
            self.enter_number(iid)
        elif row["state"] in self.CHOOSABLE:
            row["checked"]=not row["checked"]
            self.refresh_row(iid); self.update_buttons()

    def enter_number(self,iid):
        row=self.rows[iid]
        if row["path"].suffix.lower()==".xlsx":
            return
        entry=ask_text(self.window,tr("Confirm JM number"),tr("Which JM number is this file?\n{name}",name=row["path"].name),
                       row["key"])
        if entry is None:
            return
        key=canon(entry)
        if not key:
            messagebox.showwarning(tr("Confirm JM number"),tr("A JM number is digits only, such as 350234 or JM350234."),
                                   parent=self.window)
            return
        self.settle(iid,key)
        self.refresh_row(iid); self.update_buttons()

    def select_all(self,checked):
        for iid,row in self.rows.items():
            if row["state"] in self.CHOOSABLE:
                row["checked"]=checked
                self.refresh_row(iid)
        self.update_buttons()

    def chosen(self):
        return [iid for iid in self.order if self.rows[iid]["checked"] and self.rows[iid]["state"] in self.CHOOSABLE]

    def update_buttons(self):
        if self.window is None or not self.window.winfo_exists():
            return
        count=len(self.chosen())
        self.import_button.configure(text=tr("Import selected ({count})",count=count),
                                     state="normal" if count and not self.importing and not switch_pending else "disabled")

    def import_selected(self):
        global import_running
        if self.importing or import_running or switch_pending:
            return
        # The batch is fixed now; files added while it runs wait for the next confirmation.
        self.batch=self.chosen()
        if not self.batch:
            return
        for iid in self.batch:
            self.rows[iid].update(state="waiting",checked=False)
            self.refresh_row(iid)
        self.importing=True; import_running=True; self.done=0
        set_actions(); self.update_buttons()
        self.window.after(30,self.import_next)

    def import_next(self):
        global import_running
        if not self.batch:
            self.importing=False; import_running=False
            refresh(); set_actions(); self.update_buttons()
            if self.window is not None and self.window.winfo_exists():
                self.close_button.configure(text=tr("Close"))
            status.set(tr("Imported {count} file(s)",count=self.done))
            return
        iid=self.batch.pop(0)
        row=self.rows[iid]
        row["state"]="importing"; self.refresh_row(iid); self.window.update_idletasks()
        try:
            note=apply_import(row["path"],row["prepared"],confirmed=row["key"] or None)
        except Exception as error:
            row.update(state="failed",detail=str(error))
        else:
            if note is None:
                row.update(state="skipped")
            else:
                row.update(state="imported",detail=note)
                self.done+=1
        self.refresh_row(iid)
        self.window.after(30,self.import_next)

    def close(self):
        if self.importing:
            messagebox.showinfo(tr("Import in progress"),tr("Importing. Try again when it finishes."),parent=self.window)
            return
        if self.reading is not None:
            self.reading[1].cancel()
        self.window.destroy()
        self.window=None

preview=ImportPreview()
def export():
    name=filedialog.asksaveasfilename(defaultextension=".xlsx",initialfile=tr("Comic catalog.xlsx"))
    if not name: return
    target=Path(name)
    try:
        write_workbook(target)
    except (OSError,ValueError) as error:
        messagebox.showerror(tr("Export failed"),str(error),parent=root)
        return
    status.set(tr("Exported {name}",name=target.name))
def write_workbook(target):
    # Headers and tag coverage follow the interface language; importing reads either language.
    w=Workbook(); s=w.active; s.title=tr("Catalog"); s.append([field_name(k) for k in HEAD])
    for n,(key,m,cover) in enumerate(db.execute("SELECT id,meta,cover FROM books ORDER BY id"),2):
        data=json.loads(m); data["JM number"]=key
        if "Tag coverage" in data: data["Tag coverage"]=coverage_label(data["Tag coverage"])
        s.append([data.get(k,"") for k in HEAD])
        for cell in s[n]:
            if cell.data_type=='f': cell.data_type='s'
        if cover and library_file(library,cover).is_file():
            im=ExcelImage(library_file(library,cover)); factor=min(106/im.width,106/im.height)
            im.width=round(im.width*factor); im.height=round(im.height*factor)
            s.add_image(im,"D"+str(n)); s.row_dimensions[n].height=84
    s.freeze_panes="A2"; s.auto_filter.ref=s.dimensions
    for c,width in zip("ABCDEFGHIJKLMNO",[16,44,22,18,55,15,10,18,18,20,65,50,35,40,35]): s.column_dimensions[c].width=width
    pending=None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent,delete=False,suffix=".xlsx") as temp:
            pending=Path(temp.name)
        w.save(pending)
        pending.replace(target)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)
        w.close()
def current():
    sel=tree.selection()
    return sel[0] if sel else None
def refresh(*_):
    old=current(); tree.delete(*tree.get_children())
    q=query.get().strip().casefold()
    sort_data.clear()
    for key,m,count,rowid,added,updated,read_at in db.execute(
            "SELECT b.id,b.meta,count(e.hash),b.rowid,b.added,b.updated,max(e.read_at) FROM books b "
            "LEFT JOIN editions e ON b.id=e.id GROUP BY b.id ORDER BY b.id"):
        data=json.loads(m)
        if q not in (key+" "+" ".join(map(str,data.values()))).casefold(): continue
        tree.insert("","end",iid=key,values=(key,data.get("Clean title") or key,data.get("Author",""),tr("Ready") if count else tr("No file")))
        sort_data[key]={"added":added,"updated":updated,"read":read_at,"rowid":rowid}
    if old and tree.exists(old): tree.selection_set(old)
    sort_catalog()
    status.set(tr("Library “{name}” · {count} comics",name=library.name,count=len(tree.get_children()))); detail()
    show_empty_state()
def show_empty_state():
    """Say what to do when the list is empty, either because the library is or because of the search."""
    if tree.get_children():
        empty_label.place_forget()
        return
    text=query.get().strip()
    if text:
        message=tr("Nothing in your library matches “{text}”.",text=text)
    elif DROPS:
        message=tr("Your library is empty. Drag ZIPs, an Excel catalog or listing screenshots here, or click Import files….")
    else:
        message=tr("Your library is empty. Click Import files… to add ZIPs, an Excel catalog or listing screenshots.")
    empty_label.configure(text=message)
    empty_label.place(in_=tree,relx=0.5,rely=0.4,anchor="center")
def detail(*_):
    key=current()
    cover_label.config(image="",text=""); cover_label.image=None
    details.set("")
    set_actions()
    if not key:
        details.set(tr("Select a comic to see its details"))
        return
    m=book(key); row=db.execute("SELECT cover FROM books WHERE id=?",(key,)).fetchone()
    if row and row[0] and library_file(library,row[0]).is_file():
        try:
            with Image.open(library_file(library,row[0])) as im:
                im.thumbnail((210,220)); photo=ImageTk.PhotoImage(im)
            cover_label.config(image=photo); cover_label.image=photo
        except (OSError,ValueError):
            cover_label.config(text=tr("Cover unavailable"))
    listed=m.get("Pages","")
    ep=db.execute("SELECT pages FROM editions WHERE id=? ORDER BY rowid DESC LIMIT 1",(key,)).fetchone()
    if ep and str(listed).isdigit() and int(listed)!=len(json.loads(ep[0])):m["Pages"]=tr("{listed} listed · {archived} in the ZIP",listed=listed,archived=len(json.loads(ep[0])))
    text="\n\n".join(f"{field_name(k)}\n{m[k]}" for k in ("Clean title","Author","Tags","Pages","Work / series") if m.get(k))
    added,updated,read_at=db.execute("SELECT b.added,b.updated,max(e.read_at) FROM books b LEFT JOIN editions e ON b.id=e.id "
                                     "WHERE b.id=? GROUP BY b.id",(key,)).fetchone()
    dates=[]
    if added: dates.append(tr("Added on {date}",date=local_date(added)))
    if updated: dates.append(tr("Updated on {date}",date=local_date(updated)))
    if read_at: dates.append(tr("Last read on {date}",date=local_date(read_at)))
    details.set("\n\n".join(part for part in (text,"\n".join(dates)) if part))
def local_date(stamp):
    """A stored UTC time as a date in the computer's time zone."""
    return datetime.datetime.fromisoformat(stamp).astimezone().strftime("%Y-%m-%d")
def edit():
    key=current()
    if not key: return
    m=book(key); window=tk.Toplevel(root); window.title(tr("Edit details · {key}",key=key)); fields={}
    for i,k in enumerate(x for x in HEAD if x not in ("Cover","JM number")):
        ttk.Label(window,text=field_name(k)).grid(row=i,column=0,sticky="w",padx=10,pady=3)
        value=m.get(k,"")
        field=ttk.Entry(window,width=64); field.insert(0,coverage_label(value) if k=="Tag coverage" else value); field.grid(row=i,column=1,padx=8); fields[k]=field
    def commit():
        changes={k:coverage_value(f.get()) if k=="Tag coverage" else f.get() for k,f in fields.items()}
        with db: save(key,{**m,**changes})
        window.destroy(); refresh()
    ttk.Button(window,text=tr("Save changes"),command=commit).grid(column=1,pady=8)
    window.transient(root); window.grab_set()
    window.bind("<Escape>",lambda _:window.destroy())

def delete_entry(event=None):
    key = current()
    if not key or import_running or switch_pending or root.grab_current() is not None:
        return "break"
    if any(entry == key for entry, _ in readers):
        messagebox.showinfo(tr("Comic is open"), tr("Close its reader window before moving it to Recently Deleted."),
                            parent=root)
        return "break"
    title = book(key).get("Clean title") or key
    label = key if title == key else f"{key} · {title}"
    if not messagebox.askyesno(
        tr("Move to Recently Deleted"),
        tr("Move {name} to Recently Deleted?\n\nYou can restore it later from Library → Recently Deleted.", name=label),
        parent=root,
        default="no",
    ):
        return "break"
    try:
        trash_comic(db, library, key)
    except (OSError, ValueError, sqlite3.Error) as error:
        messagebox.showerror(tr("Could not move to Recently Deleted"), str(error), parent=root)
        return "break"
    ocr_reviews.pop(key, None)
    refresh()
    status.set(tr("Moved {name} to Recently Deleted", name=label))
    return "break"


def recently_deleted():
    """What was moved to Recently Deleted, with a way to put it back."""
    if import_running or switch_pending or root.grab_current() is not None:
        return
    window = tk.Toplevel(root)
    window.title(tr("Recently Deleted"))
    window.geometry("720x400")
    window.minsize(520, 280)
    window.transient(root)
    actions = ttk.Frame(window, padding=(12, 0, 12, 12))
    actions.pack(side="bottom", fill="x")
    frame = ttk.Frame(window, padding=(12, 12, 12, 8))
    frame.pack(fill="both", expand=True)
    table = ttk.Treeview(frame, columns=("item", "kind", "deleted"), show="headings", selectmode="extended")
    for column, label, width in (("item", tr("Item"), 400), ("kind", tr("Kind"), 110), ("deleted", tr("Deleted on"), 120)):
        table.heading(column, text=label)
        table.column(column, width=width, minwidth=80, stretch=column == "item")
    scrollbar = ttk.Scrollbar(frame, command=table.yview)
    table.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    table.pack(fill="both", expand=True)
    empty = ttk.Label(frame, text=tr("Recently Deleted is empty."), style="Empty.TLabel", padding=12)
    kinds = {"comic": tr("Comic"), "edition": tr("Edition"), "cover": tr("Cover"), "screenshot": tr("Screenshot")}
    items = {}

    def describe(item):
        if item["kind"] == "comic":
            return f"{item['id']} · {item['title']}" if item["title"] else item["id"]
        return f"{item['id']} · {item['name']}"

    def fill():
        table.delete(*table.get_children())
        items.clear()
        for number, item in enumerate(trash_items(library)):
            items[f"item{number}"] = item
            table.insert("", "end", iid=f"item{number}",
                         values=(describe(item), kinds[item["kind"]], local_date(item["deleted"])))
        if items:
            empty.place_forget()
        else:
            empty.place(in_=table, relx=0.5, rely=0.4, anchor="center")
        update()

    def update(*_):
        restore_button.configure(state="normal" if table.selection() else "disabled")

    def put_back():
        # Comics first, so a file restored with its comic goes into the comic with its details.
        chosen = sorted((items[iid] for iid in table.selection()), key=lambda item: item["kind"] != "comic")
        restored = []
        for item in chosen:
            try:
                restored.append(restore(db, library, item["path"]))
            except (OSError, ValueError, sqlite3.Error) as error:
                messagebox.showerror(tr("Could not restore"), f"{describe(item)}\n\n{error}", parent=window)
                break
        fill()
        refresh()
        if restored:
            if tree.exists(restored[0]):
                tree.selection_set(restored[0])
                tree.see(restored[0])
            status.set(tr("Restored {name}", name=describe(chosen[0])) if len(restored) == 1
                       else tr("Restored {count} items", count=len(restored)))

    def show():
        chosen = table.selection()
        if len(chosen) == 1:
            reveal(items[chosen[0]]["path"])
        else:
            (library / TRASH).mkdir(exist_ok=True)
            open_folder(library / TRASH)

    restore_button = ttk.Button(actions, text=tr("Restore"), command=put_back)
    restore_button.pack(side="left")
    Tooltip(restore_button, lambda: "" if table.selection() else tr("Select what to restore first"))
    ttk.Button(actions, text=tr("Show in folder"), command=show).pack(side="left", padx=6)
    ttk.Button(actions, text=tr("Close"), command=window.destroy).pack(side="right")
    table.bind("<<TreeviewSelect>>", update)
    window.bind("<Escape>", lambda _: window.destroy())
    fill()
    try:
        window.grab_set()
    except tk.TclError:
        pass


def reveal(path):
    """Open the folder that holds path, with path selected where the file manager can do that."""
    try:
        if os.name == "nt":
            subprocess.Popen(["explorer", "/select,", str(path)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path.parent)])
    except OSError as error:
        messagebox.showerror(tr("Could not open folder"), str(error), parent=root)


def file_facts(path):
    """A file's size for people, such as 12.4 MB, and the day it last changed."""
    try:
        info = path.stat()
    except OSError:
        return "", ""
    size, unit = info.st_size, "B"
    for larger in ("KB", "MB", "GB"):
        if size < 1024:
            break
        size, unit = size / 1024, larger
    return (f"{size} B" if unit == "B" else f"{size:.1f} {unit}",
            datetime.datetime.fromtimestamp(info.st_mtime).strftime("%Y-%m-%d"))


def forget_review(key, screenshot):
    """Drop a pending recognition review whose screenshot left the comic."""
    if ocr_reviews.get(key, (None,))[0] == screenshot:
        ocr_reviews.pop(key)


def cover_from(key, kind, path):
    """Give key a cover from a file moved into it, as importing the file would have, unless it has one."""
    if current_cover(db, library, key) is not None:
        return
    try:
        if kind == "edition":
            image = page_image(path, index_zip(path)[0], (460, 460))
        else:
            with Image.open(path) as source:
                picture = ImageOps.exif_transpose(source).convert("RGB")
            bounds = cover_bounds(picture)
            if not bounds:
                return
            image = picture.crop(bounds)
        with db:
            thumb(key, image)
    except (OSError, ValueError, zipfile.BadZipFile, sqlite3.Error):
        pass  # The comic stays without a cover; Replace… in Manage files can add one.


def stage_zip(path):
    """Copy and hash a ZIP, then index the same bytes that will go into the library."""
    fingerprint = hashlib.sha256()
    staged = tempfile.NamedTemporaryFile(dir=temp_dir, delete=False)
    try:
        with staged, path.open("rb") as source:
            for chunk in iter(lambda: source.read(1048576), b""):
                fingerprint.update(chunk)
                staged.write(chunk)
        pages = index_zip(staged.name)
    except BaseException:
        Path(staged.name).unlink(missing_ok=True)
        raise
    return pages, fingerprint.hexdigest(), Path(staged.name)


def manage_files():
    """The comic's editions, cover and screenshots, and what can be done with each."""
    key = current()
    if not key or import_running or switch_pending or root.grab_current() is not None:
        return
    if any(entry == key for entry, _ in readers):
        messagebox.showinfo(tr("Comic is open"), tr("Close the reader of {key} first, then manage its files.", key=key),
                            parent=root)
        return
    window = tk.Toplevel(root)
    window.title(tr("Manage files · {key}", key=key))
    window.geometry("800x440")
    window.minsize(680, 320)
    window.transient(root)
    working = False
    # Packed from the bottom first, so a small window shrinks the list and keeps the buttons.
    actions = ttk.Frame(window, padding=(12, 0, 12, 12))
    actions.pack(side="bottom", fill="x")
    note = tk.StringVar(master=window)
    ttk.Label(window, textvariable=note, padding=(12, 2)).pack(side="bottom", fill="x")
    frame = ttk.Frame(window, padding=(12, 12, 12, 4))
    frame.pack(fill="both", expand=True)
    table = ttk.Treeview(frame, columns=("details", "date"), selectmode="browse")
    for column, label, width in (("#0", tr("File"), 340), ("details", tr("Details"), 250), ("date", tr("Modified"), 110)):
        table.heading(column, text=label)
        table.column(column, width=width, minwidth=90, stretch=column != "date")
    scrollbar = ttk.Scrollbar(frame, command=table.yview)
    table.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    table.pack(fill="both", expand=True)

    def selected():
        """("edition", fingerprint), ("cover", ""), ("cover", "none") without one, ("screenshot", name) or (None, "")."""
        kind, _, name = next(iter(table.selection()), "").partition(":")
        return (kind, name) if kind in ("edition", "cover", "screenshot") else (None, "")

    def path_of(kind, name):
        if kind == "edition":
            return edition_path(db, library, key, name)
        if kind == "cover":
            return current_cover(db, library, key)
        return books / key / name if kind == "screenshot" else None

    def describe(kind, name):
        path = path_of(kind, name)
        return tr("the cover") if kind == "cover" else path.name if path else name

    def fill(select=None):
        table.delete(*table.get_children())
        editions = db.execute("SELECT hash,path,pages FROM editions WHERE id=? ORDER BY rowid", (key,)).fetchall()
        table.insert("", "end", iid="editions", text=tr("Editions ({count})", count=len(editions)), open=True)
        for fingerprint, stored, pages in editions:
            path = library_file(library, stored)
            size, day = file_facts(path)
            details = tr("{pages} pages · {size}", pages=len(json.loads(pages)), size=size) if path.is_file() else tr("ZIP missing")
            table.insert("editions", "end", iid="edition:" + fingerprint, text=path.name, values=(details, day))
        table.insert("", "end", iid="covers", text=tr("Cover"), open=True)
        cover = current_cover(db, library, key)
        if cover is None:
            table.insert("covers", "end", iid="cover:none", text=tr("No cover yet"), values=("", ""))
        else:
            table.insert("covers", "end", iid="cover:", text=cover.name, values=file_facts(cover))
        home = books / key
        shots = sorted(path for path in home.glob(SCREENSHOT + "*")
                       if path.suffix.lower() in formats and path.is_file()) if home.is_dir() else []
        table.insert("", "end", iid="screenshots", text=tr("Screenshots ({count})", count=len(shots)), open=True)
        for path in shots:
            table.insert("screenshots", "end", iid="screenshot:" + path.name, text=path.name, values=file_facts(path))
        if select and table.exists(select):
            table.selection_set(select)
            table.focus(select)
            table.see(select)
        update()

    def reason(action):
        """Why action can't be used on the selected file now; empty when it can."""
        if working:
            return tr("Reading the new ZIP. Please wait.")
        kind, name = selected()
        if kind is None:
            return "" if action == "show" else tr("Select a file first")
        path = path_of(kind, name)
        missing = kind == "edition" and (path is None or not path.is_file())
        if action == "rename" and kind != "edition":
            return tr("Only an edition's ZIP can be renamed")
        if action == "move" and kind == "cover":
            return tr("A cover stays with its comic. Use Replace… to change it.")
        if action in ("rename", "move") and missing:
            return tr("The ZIP is missing. Import the same ZIP again to restore it.")
        if action == "replace" and kind == "screenshot":
            return tr("To use another screenshot, copy it and click Recognize screenshot")
        if action == "trash" and name == "none":
            return tr("This comic has no cover")
        return ""

    def update(*_):
        for action, button in buttons.items():
            button.configure(state="disabled" if reason(action) else "normal")

    def regrab():
        # A text dialog takes the grab while it is open.
        try:
            window.grab_set()
        except tk.TclError:
            pass

    def finish(message, select=None):
        fill(select)
        refresh()
        note.set(message)
        status.set(message)

    def failed(title, error):
        messagebox.showerror(title, str(error), parent=window)
        fill()
        refresh()

    def rename():
        _, fingerprint = selected()
        path = path_of("edition", fingerprint)
        text = ask_text(window, tr("Rename edition"), tr("New name for {name}:", name=path.name), path.stem)
        regrab()
        if text is None:
            return
        try:
            target = rename_edition(db, library, key, fingerprint, text)
        except (OSError, ValueError, sqlite3.Error) as error:
            return failed(tr("Could not rename"), error)
        finish(tr("Renamed to {name}", name=target.name), "edition:" + fingerprint)

    def move():
        kind, name = selected()
        label, old = describe(kind, name), path_of(kind, name)
        text = ask_text(window, tr("Move to another comic"), tr("Move {name} to which JM number?", name=label))
        regrab()
        if text is None:
            return
        target = canon(text)
        if not target:
            messagebox.showwarning(tr("Move to another comic"), tr("A JM number is digits only, such as 350234 or JM350234."),
                                   parent=window)
            return
        if target == key:
            return
        if not db.execute("SELECT 1 FROM books WHERE id=?", (target,)).fetchone() and not messagebox.askyesno(
                tr("Move to another comic"), tr("{key} is not in your library yet. Add it and move the file there?", key=target),
                parent=window):
            return
        try:
            destination = move_to_comic(db, library, key, target, **{"fingerprint" if kind == "edition" else "screenshot": name})
        except (OSError, ValueError, sqlite3.Error) as error:
            return failed(tr("Could not move the file"), error)
        if kind == "screenshot":
            forget_review(key, old)
        cover_from(target, kind, destination)
        finish(tr("Moved {name} to {key}", name=label, key=target))

    def replace():
        kind, name = selected()
        if kind == "cover":
            replace_cover()
        else:
            replace_zip(name)

    def replace_cover():
        chosen = filedialog.askopenfilename(parent=window, title=tr("Choose a cover image"),
                                            filetypes=[(tr("Images"), "*.png *.jpg *.jpeg *.webp *.gif")])
        regrab()
        if not chosen:
            return
        try:
            with Image.open(chosen) as source:
                picture = ImageOps.exif_transpose(source).convert("RGB")
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            return failed(tr("Could not use this image"), error)
        previous = current_cover(db, library, key)
        try:
            replace_cover_image(key, picture, previous)
        except (OSError, ValueError, sqlite3.Error) as error:
            return failed(tr("Could not replace the cover"), error)
        finish(tr("Replaced the cover. The old one is in Recently Deleted.") if previous else tr("Added a cover"), "cover:")

    def replace_zip(fingerprint):
        nonlocal working
        chosen = filedialog.askopenfilename(parent=window, title=tr("Choose the new ZIP"), filetypes=[("ZIP", "*.zip")])
        regrab()
        if not chosen:
            return
        working = True
        update()
        note.set(tr("Reading {name}…", name=Path(chosen).name))
        future = imports.submit(stage_zip, Path(chosen))

        def staged():
            nonlocal working
            if not future.done():
                window.after(60, staged)
                return
            working = False
            note.set("")
            try:
                pages, new_fingerprint, copy = future.result()
            except (OSError, ValueError, zipfile.BadZipFile) as error:
                return failed(tr("Could not use this ZIP"), error)
            try:
                replace_edition(db, library, key, fingerprint, copy, new_fingerprint, pages)
            except (OSError, ValueError, sqlite3.Error) as error:
                copy.unlink(missing_ok=True)
                return failed(tr("Could not replace the edition"), error)
            finish(tr("Replaced the edition. The old ZIP is in Recently Deleted."), "edition:" + new_fingerprint)

        window.after(60, staged)

    def discard():
        kind, name = selected()
        label, old = describe(kind, name), path_of(kind, name)
        if not messagebox.askyesno(tr("Move to Recently Deleted"),
                                   tr("Move {name} to Recently Deleted?\n\nYou can restore it later from Library → Recently Deleted.",
                                      name=label), parent=window, default="no"):
            return
        try:
            if kind == "edition":
                trash_file(db, library, key, fingerprint=name)
            elif kind == "cover":
                trash_file(db, library, key, cover=True)
            else:
                trash_file(db, library, key, screenshot=name)
        except (OSError, ValueError, sqlite3.Error) as error:
            return failed(tr("Could not move to Recently Deleted"), error)
        if kind == "screenshot":
            forget_review(key, old)
        finish(tr("Moved {name} to Recently Deleted", name=label))

    def show():
        kind, name = selected()
        path = path_of(kind, name)
        if path is not None and path.is_file():
            reveal(path)
        else:
            open_folder(directory(key))

    def close():
        if not working:
            window.destroy()

    buttons = {"rename": ttk.Button(actions, text=tr("Rename…"), command=rename),
               "move": ttk.Button(actions, text=tr("Move…"), command=move),
               "replace": ttk.Button(actions, text=tr("Replace…"), command=replace),
               "trash": ttk.Button(actions, text=tr("Move to Recently Deleted"), command=discard),
               "show": ttk.Button(actions, text=tr("Show in folder"), command=show)}
    for action, button in buttons.items():
        button.pack(side="left", padx=(0, 6))
        Tooltip(button, lambda action=action: reason(action))
    ttk.Button(actions, text=tr("Close"), command=close).pack(side="right")
    table.bind("<<TreeviewSelect>>", update)
    table.bind("<Delete>", lambda _: None if reason("trash") else discard())
    window.bind("<Escape>", lambda _: close())
    window.protocol("WM_DELETE_WINDOW", close)
    fill()
    regrab()

def read():
    key=current()
    if not key or import_running:return
    editions=db.execute("SELECT hash,path,pages,position FROM editions WHERE id=? ORDER BY rowid DESC",(key,)).fetchall()
    if not editions:
        messagebox.showinfo(tr("No ZIP yet"),tr("There is no ZIP for this comic yet. Drag its ZIP into the window, or add it with Import files….")
                            if DROPS else tr("There is no ZIP for this comic yet. Add it with Import files…."),parent=root)
        return
    idx=1
    if len(editions)>1:
        choices="\n".join(tr("{number}. {edition} · {pages} pages",number=i+1,edition=edition_label(p,h),pages=len(json.loads(pg))) for i,(h,p,pg,_) in enumerate(editions))
        idx=ask_number(root,tr("Choose edition"),choices,1,len(editions))
        if not idx:return
    fingerprint,path,names,pos=editions[idx-1]
    path=library_file(library,path)
    if not path.is_file():
        messagebox.showerror(tr("ZIP not found"),tr("This edition's ZIP is missing; it may have been moved or deleted. Import the same ZIP again to restore it. Your reading position is kept."),parent=root)
        return
    edition=(key,fingerprint)
    if edition in readers:
        readers[edition].lift()
        readers[edition].focus_force()
        return
    names=json.loads(names)
    if not names:
        messagebox.showerror(tr("No pages"), tr("Reimport this archive to rebuild its page list."), parent=root)
        return
    pos=max(0,min(pos or 0,len(names)-1))
    win=tk.Toplevel(root)
    readers[edition]=win
    win.geometry(f"{min(950,root.winfo_screenwidth()-60)}x{min(800,root.winfo_screenheight()-110)}")
    win.title(book(key).get("Clean title") or key)
    palette=ttk.Style(win)
    palette.configure("Reader.TFrame",background="#f3f3ef")
    palette.configure("Reader.TLabel",background="#f3f3ef",foreground="#343e3a")
    palette.configure("ReaderHint.TLabel",background="#f3f3ef",foreground="#a13a2b")
    palette.configure("Reader.TRadiobutton",background="#f3f3ef",foreground="#293d34",padding=3)
    palette.configure("Reader.TButton",padding=(9,4))
    bar=ttk.Frame(win,style="Reader.TFrame",padding=(12,7)); bar.pack(fill="x")
    tools_bar=ttk.Frame(win,style="Reader.TFrame",padding=(12,4,12,8)); tools_bar.pack(fill="x")
    win.minsize(min(650,root.winfo_screenwidth()-30),320)
    frame=ttk.Frame(win)
    frame.pack(fill="both",expand=True)
    frame.rowconfigure(0,weight=1)
    frame.columnconfigure(0,weight=1)
    viewport=tk.Canvas(frame,bg="#151b1b",highlightthickness=0,yscrollincrement=1)
    viewport.grid(row=0,column=0,sticky="nsew")
    mode=tk.StringVar(master=win,value="single")
    active={}
    render_job=None
    poll_job=None
    photo=None
    wheel_remainder=0
    swipe={"total":0,"last":0.0,"done":False}
    levels=(0.5,0.75,1.0,1.25,1.5,2.0,2.5)
    zoom=1.0
    fullscreen=False
    press_point=None
    dragged=False
    saved_pos=pos

    def save_position():
        nonlocal saved_pos
        if pos == saved_pos:
            return
        with db:
            db.execute("UPDATE editions SET position=?, read_at=? WHERE id=? AND hash=?",(pos,timestamp(),key,fingerprint))
        saved_pos=pos
        if key in sort_data:
            sort_data[key]["read"] = db.execute("SELECT max(read_at) FROM editions WHERE id=?", (key,)).fetchone()[0]
            if sort_column == "read":
                sort_catalog()

    def typing_page():
        try:
            return win.focus_get() is page_entry
        except (KeyError,tk.TclError):
            return False

    def update_controls():
        # Leave the page box alone while the user is typing a page number into it.
        if not typing_page():
            page_entry.delete(0,"end")
            page_entry.insert(0,str(pos+1))
        for button in (first_button,previous):
            button.configure(state="normal" if pos else "disabled")
        for button in (following,last_button):
            button.configure(state="normal" if pos+1<len(names) else "disabled")

    def continuous_position(page):
        nonlocal pos
        pos=page
        update_controls()
        save_position()

    continuous=ContinuousReader(
        viewport,win,len(names),
        lambda index,size:pool.submit(page_image,path,names[index],size,True,True),
        continuous_position,
    )
    scrollbar=ttk.Scrollbar(frame,orient="vertical",command=continuous.scroll_to)
    viewport.configure(yscrollcommand=scrollbar.set)

    horizontal=ttk.Scrollbar(frame,orient="horizontal",command=viewport.xview)
    viewport.configure(xscrollcommand=horizontal.set)

    def set_zoom(value):
        nonlocal zoom
        zoom=value
        zoom_label.configure(text=f"{zoom:.0%}")
        smaller.configure(state="disabled" if zoom==levels[0] else "normal")
        larger.configure(state="disabled" if zoom==levels[-1] else "normal")
        if zoom>1:
            horizontal.grid(row=1,column=0,sticky="ew")
        else:
            horizontal.grid_remove()
        continuous.set_zoom(zoom)
        if not continuous.enabled:
            show(pos)
        return "break"

    def zoom_step(step):
        return set_zoom(levels[max(0,min(len(levels)-1,levels.index(zoom)+step))])

    def toggle_fullscreen():
        nonlocal fullscreen
        fullscreen=not fullscreen
        win.attributes("-fullscreen",fullscreen)
        screen_button.configure(text=tr("Exit full screen") if fullscreen else tr("Full screen"))
        return "break"

    def stop_single():
        nonlocal poll_job,photo
        if poll_job is not None:
            win.after_cancel(poll_job)
            poll_job=None
        for future in active.values():
            future.cancel()
        active.clear()
        photo=None
        viewport.delete("all")

    def show(number):
        nonlocal pos,poll_job,photo
        number=max(0,min(number,len(names)-1))
        if continuous.enabled:
            continuous.goto(number)
            continuous_position(number)
            return
        if poll_job is not None:
            win.after_cancel(poll_job)
            poll_job=None
        pos=number
        save_position()
        size=(max(viewport.winfo_width()-12,1),max(viewport.winfo_height()-12,1))
        if min(size)<10:
            return
        size=tuple(min(3600,max(1,round(d*zoom))) for d in size)
        wanted=[(i,size) for i in range(pos,min(pos+3,len(names)))]
        for item in list(active):
            if item not in wanted:
                active.pop(item).cancel()
        for item in wanted:
            if item not in active:
                index,dimensions=item
                active[item]=pool.submit(page_image,path,names[index],dimensions,False,True)
        future=active[wanted[0]]
        update_controls()
        viewport.delete("all")
        center=(viewport.winfo_width()//2,viewport.winfo_height()//2)
        viewport.create_text(*center,text=tr("Loading page…"),fill="#e4e6e6")
        def display():
            nonlocal poll_job,photo
            poll_job=None
            if not future.done():
                poll_job=win.after(30,display)
                return
            viewport.delete("all")
            try:
                image=future.result()
                photo=ImageTk.PhotoImage(image,master=win)
                width=max(viewport.winfo_width(),image.width+12)
                height=max(viewport.winfo_height(),image.height+12)
                viewport.configure(scrollregion=(0,0,width,height))
                viewport.create_image(width//2,height//2,image=photo)
                viewport.xview_moveto(max(0,(width-viewport.winfo_width())/(2*width)))
                viewport.yview_moveto(0)
            except Exception as error:
                viewport.create_text(*center,text=tr("Page could not open\n{error}",error=error),fill="#f2e3e3",width=max(size[0]-40,100))
        display()
    def resized(_):
        nonlocal render_job
        if render_job is not None:
            win.after_cancel(render_job)
        def refit():
            nonlocal render_job
            render_job=None
            if continuous.enabled:
                continuous.resize(viewport.winfo_width(),viewport.winfo_height())
            else:
                show(pos)
        render_job=win.after(140,refit)

    def change_mode():
        nonlocal wheel_remainder
        want_continuous=mode.get()=="continuous"
        if want_continuous==continuous.enabled:
            viewport.focus_set()
            return
        wheel_remainder=0
        if want_continuous:
            stop_single()
            scrollbar.grid(row=0,column=1,sticky="ns")
            continuous.start(pos)
            viewport.xview_moveto(max(0,(continuous.strip_width-continuous.width)/(2*continuous.strip_width)))
        else:
            continuous_position(continuous.position())
            continuous.stop()
            scrollbar.grid_remove()
            viewport.configure(scrollregion=(0,0,viewport.winfo_width(),viewport.winfo_height()))
            viewport.yview_moveto(0)
            show(pos)
        viewport.focus_set()

    def close():
        if render_job is not None:
            win.after_cancel(render_job)
        if continuous.enabled:
            continuous_position(continuous.position())
            continuous.stop()
        stop_single()
        readers.pop(edition,None)
        win.destroy()
        if current() == key:
            detail()
    # Lets a restart close the reader the same way, saving the last position.
    win.close_reader=close
    def turn(amount):
        number = max(0, min(pos + amount, len(names) - 1))
        if number != pos:
            show(number)
        return "break"

    def start_pan(event):
        nonlocal press_point,dragged
        press_point=(event.x,event.y)
        dragged=False
        viewport.scan_mark(event.x,event.y)

    def pan(event):
        nonlocal dragged
        if not press_point or (zoom<=1 and not continuous.enabled):
            return
        if max(abs(event.x-press_point[0]),abs(event.y-press_point[1]))>=5:
            dragged=True
        if dragged:
            viewport.scan_dragto(event.x,event.y,gain=1)
            if continuous.enabled:
                continuous.schedule()

    def click_page_side(event):
        nonlocal press_point
        press_point=None
        if continuous.enabled or dragged:
            return
        return turn(-1 if event.x < viewport.winfo_width() / 2 else 1)

    def wheel_page(event):
        nonlocal wheel_remainder
        if not event.delta:
            return "break"
        # Tk 9 reports 120 per wheel notch on every system. Tk 8.6 on macOS reports
        # single steps, so each of its events counts as one notch there.
        legacy_aqua = WINDOWING == "aqua" and tk.TkVersion < 9
        if continuous.enabled:
            return scroll_strip(round(-event.delta * (16 if legacy_aqua else 1.2)))
        delta = (120 if event.delta > 0 else -120) if legacy_aqua else event.delta
        if wheel_remainder * delta < 0:
            wheel_remainder = 0
        # Precise wheels send parts of a notch; a page turns once they add up to one.
        wheel_remainder += delta
        steps, remainder = divmod(abs(wheel_remainder), 120)
        direction = 1 if wheel_remainder >= 0 else -1
        wheel_remainder = direction * remainder
        return turn(-direction * steps)

    def touchpad_scroll(event):
        # Tk 9 packs the horizontal and vertical touchpad movement into %D.
        try:
            dx, dy = (int(value) for value in win.tk.splitlist(win.tk.call("tk::PreciseScrollDeltas", event.delta)))
        except (tk.TclError, ValueError):
            return "break"
        scale = float(win.tk.call("tk", "scaling")) * 0.75  # the factor Tk's own widgets use
        if dx:
            pan_horizontally(round(-dx * scale))
        if not dy:
            return "break"
        if continuous.enabled:
            return scroll_strip(round(-dy * scale))
        # Single page: one swipe turns one page and the rest of it, including its
        # momentum, is ignored. A short pause starts a new swipe.
        now = time.monotonic()
        if now - swipe["last"] > 0.3:
            swipe.update(total=0, done=False)
        swipe["last"] = now
        if swipe["done"]:
            return "break"
        swipe["total"] += dy
        if abs(swipe["total"]) < SWIPE_PAGE:
            return "break"
        swipe["done"] = True
        return turn(-1 if swipe["total"] > 0 else 1)

    def pan_horizontally(pixels):
        first, last = viewport.xview()
        region = [float(value) for value in viewport.tk.splitlist(viewport.cget("scrollregion"))]
        if last - first >= 1 or len(region) != 4 or region[2] <= region[0]:
            return
        viewport.xview_moveto(max(0.0, first + pixels / (region[2] - region[0])))
        if continuous.enabled:
            continuous.schedule()

    def scroll_strip(pixels):
        continuous.scroll(pixels)
        return "break"

    def finish_book():
        if continuous.enabled:
            continuous.scroll_to("moveto",1)
        else:
            show(len(names)-1)
        return "break"

    def go_to_typed_page(_=None):
        text=page_entry.get().strip()
        if not text.isdigit() or not 1<=int(text)<=len(names):
            # Say what is valid and stay on the page being read.
            page_hint.configure(text=tr("Enter a page from 1 to {total}",total=len(names)))
            win.after(3000,lambda:page_hint.winfo_exists() and page_hint.configure(text=""))
            page_entry.selection_range(0,"end")
            return "break"
        page_hint.configure(text="")
        viewport.focus_set()
        show(int(text)-1)
        return "break"

    def restore_page(_=None):
        page_entry.delete(0,"end")
        page_entry.insert(0,str(pos+1))

    def leave_page_box(_=None):
        restore_page()
        viewport.focus_set()
        return "break"

    first_button=ttk.Button(bar,text=tr("First"),command=lambda:show(0))
    previous=ttk.Button(bar,text=tr("Previous"),command=lambda:turn(-1))
    page_entry=ttk.Entry(bar,width=5,justify="center")
    total_label=ttk.Label(bar,style="Reader.TLabel",text=f"/ {len(names)}")
    following=ttk.Button(bar,text=tr("Next"),command=lambda:turn(1))
    # In continuous reading this goes to the top of the last page, so a long page is read from its start.
    last_button=ttk.Button(bar,text=tr("Last"),command=lambda:show(len(names)-1))
    for widget in (first_button,previous,page_entry,total_label,following,last_button):
        widget.pack(side="left",padx=3)
    page_hint=ttk.Label(bar,style="ReaderHint.TLabel")
    page_hint.pack(side="left",padx=6)
    for key_event in ("<Return>","<KP_Enter>"):
        page_entry.bind(key_event,go_to_typed_page)
    page_entry.bind("<Escape>",leave_page_box)
    page_entry.bind("<FocusIn>",lambda _:page_entry.after_idle(lambda:page_entry.selection_range(0,"end")))
    page_entry.bind("<FocusOut>",restore_page)
    ttk.Radiobutton(bar,style="Reader.TRadiobutton",text=tr("Single page"),variable=mode,value="single",
                    command=change_mode).pack(side="left",padx=(14,3))
    ttk.Radiobutton(bar,style="Reader.TRadiobutton",text=tr("Scroll"),variable=mode,value="continuous",
                    command=change_mode).pack(side="left",padx=3)
    ttk.Label(tools_bar,style="Reader.TLabel",text=tr("Zoom")).pack(side="left",padx=(0,8))
    smaller=ttk.Button(tools_bar,style="Reader.TButton",text="−",width=3,command=lambda:zoom_step(-1))
    smaller.pack(side="left")
    zoom_label=ttk.Label(tools_bar,style="Reader.TLabel",text="100%",width=6,anchor="center")
    zoom_label.pack(side="left")
    larger=ttk.Button(tools_bar,style="Reader.TButton",text="+",width=3,command=lambda:zoom_step(1))
    larger.pack(side="left")
    ttk.Button(tools_bar,style="Reader.TButton",text=tr("Fit to window"),command=lambda:set_zoom(1.0)).pack(side="left",padx=8)
    screen_button=ttk.Button(tools_bar,style="Reader.TButton",text=tr("Full screen"),command=toggle_fullscreen)
    Tooltip(screen_button,tr("Shortcut: F11. Press Esc to leave full screen."))
    screen_button.pack(side="right")
    for key_event in ("plus","equal","KP_Add"):
        win.bind(f"<{MOD}-{key_event}>",lambda _:zoom_step(1))
    for key_event in ("minus","KP_Subtract"):
        win.bind(f"<{MOD}-{key_event}>",lambda _:zoom_step(-1))
    win.bind(f"<{MOD}-0>",lambda _:set_zoom(1.0))
    win.bind(f"<{MOD}-MouseWheel>",lambda e:zoom_step(1 if e.delta>0 else -1))
    win.bind("<F11>",lambda _:toggle_fullscreen())
    viewport.bind("<space>",lambda _:scroll_strip(max(1,viewport.winfo_height()-48)) if continuous.enabled else turn(1))
    viewport.bind("<ButtonPress-1>",start_pan)
    viewport.bind("<B1-Motion>",pan)
    def reader_key(action):
        # Keys typed into the page box edit the number instead of turning pages.
        return lambda event: None if event.widget is page_entry else action()
    win.bind("<Right>",reader_key(lambda:turn(1)))
    win.bind("<Left>",reader_key(lambda:turn(-1)))
    win.bind("<Home>",reader_key(lambda:show(0)))
    win.bind("<End>",reader_key(finish_book))
    win.bind("<Prior>",reader_key(lambda:scroll_strip(-max(1,viewport.winfo_height()-48))
                                  if continuous.enabled else turn(-1)))
    win.bind("<Next>",reader_key(lambda:scroll_strip(max(1,viewport.winfo_height()-48))
                                 if continuous.enabled else turn(1)))
    win.bind("<Escape>",lambda _:toggle_fullscreen() if fullscreen else close())
    win.protocol("WM_DELETE_WINDOW",close)
    viewport.bind("<Configure>",resized)
    viewport.bind("<ButtonRelease-1>",click_page_side)
    win.bind("<MouseWheel>",wheel_page)
    if tk.TkVersion>=9:
        win.bind("<TouchpadScroll>",touchpad_scroll)
    elif WINDOWING=="x11":
        # Tk 8.6 on Linux reports the wheel as buttons 4 and 5; Tk 9 sends MouseWheel.
        viewport.bind("<Control-Button-4>",lambda _:zoom_step(1))
        viewport.bind("<Control-Button-5>",lambda _:zoom_step(-1))
        viewport.bind("<Button-4>",lambda _:scroll_strip(-144) if continuous.enabled else turn(-1))
        viewport.bind("<Button-5>",lambda _:scroll_strip(144) if continuous.enabled else turn(1))
    viewport.focus_set()

# Column headings by column id.
COLUMN_LABELS={"JM":"JM number","Title":"Title","Author":"Author","Status":"Status"}
# Orders offered next to the search box; the three times come from the catalog, not the columns.
SORTS={"added":"Date added","updated":"Date updated","read":"Last read","JM":"JM number","Title":"Title","Author":"Author"}
TIME_SORTS=("added","updated","read")
sort_data={}
saved_sort=read_settings(library)
sort_column=saved_sort.get("sort") if saved_sort.get("sort") in {*SORTS,*COLUMN_LABELS} else "added"
sort_descending=bool(saved_sort.get("descending",sort_column in TIME_SORTS))

def sort_catalog(column=None):
    """Sort the list; choosing the current order again reverses it. The choice is kept in the library."""
    global sort_column,sort_descending
    if column is not None:
        # Times start with the newest; columns start from A or the lowest number.
        sort_descending=not sort_descending if column==sort_column else column in TIME_SORTS
        sort_column=column
        try:
            write_settings(library,{**read_settings(library),"sort":sort_column,"descending":sort_descending})
        except OSError:
            pass
    items=tree.get_children()
    if sort_column in TIME_SORTS:
        # Comics never read (or without a time) stay at the end in either direction.
        known=sorted((item for item in items if sort_data[item][sort_column]),
                     key=lambda item:(sort_data[item][sort_column],sort_data[item]["rowid"]),reverse=sort_descending)
        ordered=known+sorted((item for item in items if not sort_data[item][sort_column]),key=lambda item:sort_data[item]["rowid"])
    else:
        def key(item):
            value=tree.set(item,sort_column)
            return int(value[2:]) if sort_column=="JM" else value.casefold()
        ordered=sorted(items,key=key,reverse=sort_descending)
    tree.set_children("", *ordered)
    arrow=" ▼" if sort_descending else " ▲"
    for name in tree["columns"]:
        tree.heading(name,text=tr(COLUMN_LABELS[name])+(arrow if name==sort_column else ""))
    sort_choice.set(tr(SORTS.get(sort_column) or COLUMN_LABELS[sort_column])+arrow)

def switch_library():
    """Keep this session until the next JMFolio window reports a usable catalog."""
    global switch_pending
    if switch_pending:
        return
    if import_running:
        messagebox.showinfo(tr("Import in progress"), tr("Wait for the current import to finish before switching libraries."),
                            parent=root)
        return
    target = choose_library_folder(library.parent)
    if target is None:
        return
    if target == library:
        status.set(tr("This library is already open"))
        return
    create = not is_library(target)
    if create and not confirm_new_library(target):
        return
    reopen(target, create, tr("Opening {path}…", path=target), tr("Could not switch libraries"))

def reopen(target, create, progress, failure_title, undo=None):
    """Open target in a new JMFolio window and close this one once that window reports a
    usable catalog. On failure this window stays as it was and undo() runs."""
    global switch_pending
    same_library = target == library
    # A packaged build is its own executable; a source run needs the script path.
    arguments = [sys.executable] + ([] if FROZEN else [str(Path(__file__).resolve())]) + ["--switch", str(target)]
    if create:
        arguments.append("--create")
    if same_library:
        # The new window takes this library over, lock included.
        library_lock.release()

    def fail(error, child=None):
        if same_library:
            if child is not None:
                # The new window releases the lock when it exits.
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
            try:
                library_lock.acquire()
            except LibraryError:
                messagebox.showerror(tr("Library in use"), tr("Another JMFolio window opened this library. "
                                                              "This window will close."), parent=root)
                root.destroy()
                return
        if undo is not None:
            undo()
        messagebox.showerror(failure_title, f"{target}\n\n{error}", parent=root)

    try:
        child = subprocess.Popen(arguments, stdout=subprocess.PIPE)
    except OSError as error:
        fail(error)
        return
    switch_pending = True
    set_actions()
    status.set(progress)
    reply = pool.submit(child.stdout.readline)

    def finish():
        global switch_pending
        if not reply.done():
            root.after(50, finish)
            return
        try:
            line = reply.result()
            error = json.loads(line) if line else tr("The new window closed before it finished opening the library.")
        except (OSError, ValueError) as failure:
            error = str(failure)
        finally:
            child.stdout.close()
        if error is None:
            for reader in list(readers.values()):
                reader.close_reader()
            root.destroy()
            return
        switch_pending = False
        set_actions()
        status.set(tr("Library: {path}", path=library))
        fail(error, child)

    root.after(50, finish)

def change_language(_=None):
    """Save the chosen language in the library and reopen the window in it."""
    code = next(code for code, name in LANGUAGES.items() if name == language_choice.get())
    current_language = i18n.language
    if code == current_language:
        return
    if import_running or switch_pending:
        language_choice.set(LANGUAGES[current_language])
        messagebox.showinfo(tr("Import in progress"),
                            tr("Wait for the current import to finish before changing the language."), parent=root)
        return
    settings = read_settings(library)
    try:
        write_settings(library, {**settings, "language": code})
    except OSError as error:
        language_choice.set(LANGUAGES[current_language])
        messagebox.showerror(tr("Could not change the language"), str(error), parent=root)
        return

    def undo():
        language_choice.set(LANGUAGES[current_language])
        try:
            write_settings(library, settings)
        except OSError:
            pass

    reopen(library, False, tr("Switching to {language}…", language=LANGUAGES[code]),
           tr("Could not change the language"), undo)

def open_folder(path):
    try:
        if os.name=="nt":
            os.startfile(path)
        else:
            subprocess.Popen(["open" if sys.platform=="darwin" else "xdg-open",str(path)])
    except OSError as error:
        messagebox.showerror(tr("Could not open folder"),str(error),parent=root)

def set_actions():
    busy = import_running or switch_pending
    library_menu.entryconfigure(MENU_SWITCH, state="disabled" if switch_pending else "normal")
    library_menu.entryconfigure(MENU_EXPORT, state="disabled" if busy else "normal")
    library_menu.entryconfigure(MENU_TRASH, state="disabled" if busy else "normal")
    language_box.configure(state="disabled" if busy else "readonly")
    for button in import_buttons:
        button.configure(state="disabled" if busy else "normal")
    selected=current()
    for button in selection_buttons:
        button.configure(state="normal" if selected and not busy else "disabled")
    # Read says where it will start; a comic read before continues at its saved page.
    position=db.execute("SELECT position FROM editions WHERE id=? ORDER BY read_at IS NULL, read_at DESC, rowid DESC LIMIT 1",
                        (selected,)).fetchone() if selected else None
    read_button.configure(text=tr("Continue · page {page}",page=position[0]+1) if position and position[0] else tr("Read"))
    if selected and not busy:
        read_button.configure(state="normal" if position else "disabled")
    # Review recognition appears only when there is something to review.
    pending=ocr_reviews.get(selected,(None,{}))[1] if selected else {}
    if pending:
        review_button.configure(text=tr("Review recognition ({count})",count=len(pending)),state="disabled" if busy else "normal")
        if not review_button.winfo_manager():
            review_button.pack(fill="x",pady=2,after=selection_buttons[-1])
    else:
        review_button.pack_forget()

style=ttk.Style(); style.theme_use("clam"); style.configure("Treeview",rowheight=34)
# Occasional library actions live in the Library menu; the toolbar keeps the two ways to add comics.
menubar=tk.Menu(root)
library_menu=tk.Menu(menubar,tearoff=False)
library_menu.add_command(label=tr("Switch library…"),command=switch_library)
library_menu.add_command(label=tr("Export to Excel…"),command=export)
library_menu.add_command(label=tr("Recently Deleted…"),command=recently_deleted)
library_menu.add_separator()
library_menu.add_command(label=tr("Show in folder"),command=lambda:open_folder(library))
MENU_SWITCH,MENU_EXPORT,MENU_TRASH=0,1,2
menubar.add_cascade(label=tr("Library"),menu=library_menu)
root.configure(menu=menubar)
header=ttk.Frame(root,padding=14); header.pack(fill="x")
ttk.Label(header,text="JMFolio",font=("Georgia",26,"bold")).pack(side="left")
# Packed from the right, so the first button ends up rightmost.
recognize_button=ttk.Button(header,text=tr("Recognize screenshot"),command=paste_screenshot)
recognize_button.pack(side="right",padx=3)
import_button=ttk.Button(header,text=tr("Import files…"),command=choose)
import_button.pack(side="right",padx=3)
import_buttons=[import_button,recognize_button]
query=tk.StringVar(); status=tk.StringVar(); details=tk.StringVar()
search=ttk.Frame(root,padding=(14,0)); search.pack(fill="x")
# The sort choice is packed first so the search box takes only the remaining width.
sort_choice=tk.StringVar()
sort_box=ttk.Combobox(search,textvariable=sort_choice,values=[tr(label) for label in SORTS.values()],state="readonly",width=14)
sort_box.pack(side="right")
ttk.Label(search,text=tr("Sort:")).pack(side="right",padx=(12,4))
def choose_sort(_=None):
    chosen=sort_choice.get()
    sort_catalog(next((column for column,label in SORTS.items() if tr(label)==chosen),sort_column))
sort_box.bind("<<ComboboxSelected>>",choose_sort)
ttk.Label(search,text=tr("Search library: title, author, tag, JM number")).pack(side="left")
search_box=ttk.Entry(search,textvariable=query)
search_box.pack(side="left",fill="x",expand=True,padx=12)
root.bind(f"<{MOD}-v>", paste_screenshot)
def paste_into_search(event):
    if paste_screenshot(event) != "break":
        search_box.event_generate("<<Paste>>")
    return "break"

search_box.bind(f"<{MOD}-v>", paste_into_search)
body=ttk.Frame(root,padding=14); body.pack(fill="both",expand=True)
side=ttk.Frame(body,width=240,padding=8); side.pack(side="right",fill="y"); side.pack_propagate(False)
selection_buttons=[]
for action,func in [("Read",read),("Edit details…",edit),("Recognize screenshot again",recheck_screenshot),("Manage files…",manage_files),("Move to Recently Deleted",delete_entry)]:
    button=ttk.Button(side,text=tr(action),command=func)
    button.pack(fill="x",pady=2)
    selection_buttons.append(button)
read_button=selection_buttons[0]
review_button=ttk.Button(side,command=review_ocr)
cover_label=ttk.Label(side); cover_label.pack(pady=(10,0))
ttk.Label(side,textvariable=details,wraplength=220).pack(anchor="w",pady=8)
tree=ttk.Treeview(body,columns=("JM","Title","Author","Status"),show="headings",selectmode="browse")
scroll=ttk.Scrollbar(body,command=tree.yview); scroll.pack(side="right",fill="y"); tree.configure(yscrollcommand=scroll.set)
for c,w in zip(tree["columns"],(100,270,125,85)):
    tree.heading(c,text=tr(COLUMN_LABELS[c]),command=lambda name=c:sort_catalog(name)); tree.column(c,width=w,minwidth=50,stretch=c=="Title")
def copy_jm(event):
    if tree.identify_region(event.x,event.y)!="cell" or tree.identify_column(event.x)!="#1":
        return
    key=tree.identify_row(event.y)
    if key:
        root.clipboard_clear()
        root.clipboard_append(key)
        status.set(tr("Copied {key}", key=key))

tree.pack(fill="both",expand=True); tree.bind("<ButtonRelease-1>",copy_jm,add="+"); tree.bind("<<TreeviewSelect>>",detail); tree.bind("<Double-1>",lambda event:read() if tree.identify_row(event.y) else None); tree.bind("<Return>",lambda _:read())
tree.bind("<Delete>",delete_entry)
# Shown over the list when it is empty (see show_empty_state).
style.configure("Empty.TLabel",background=style.lookup("Treeview","fieldbackground") or "white",foreground="#5b6762")
empty_label=ttk.Label(body,style="Empty.TLabel",anchor="center",justify="center",wraplength=440,padding=12)
footer=ttk.Frame(root); footer.pack(fill="x")
status_label=ttk.Label(footer,textvariable=status,padding=8)
status_label.pack(side="left")
# Updates come from the signed list on the releases page (see updater.py). A newer version downloads
# in the background and installs when JMFolio restarts; copies that cannot update themselves open the page.
updates={"found":None,"ready":updater.pending(),"error":"","progress":None,"busy":False,"checked":False,"window":None}

def check_for_updates():
    """Look for a newer version and download it in the background. Errors wait in the update window."""
    if updates["busy"]:
        return
    updates.update(busy=True,error="",progress=None)
    result={}
    def work():
        try:
            found=updater.check()
            result["found"]=found
            ready=updates["ready"]
            if found and not (ready and ready["version"]==found["version"]):
                updates["progress"]=(0,found["package"]["size"])
                result["ready"]=updater.download(found,lambda done,total:updates.__setitem__("progress",(done,total)))
        except Exception as error:
            # A quiet check keeps the error for the update window instead of showing it.
            result["error"]=str(error) if isinstance(error,(updater.UpdateError,OSError)) else f"{type(error).__name__}: {error}"
    worker=threading.Thread(target=work,daemon=True)
    worker.start()
    def finish():
        if worker.is_alive():
            show_update_state()
            root.after(250,finish)
            return
        updates.update(busy=False,progress=None,found=result.get("found"),checked="error" not in result,
                       error=result.get("error",""))
        if result.get("ready"):
            updates["ready"]=result["ready"]
            status.set(tr("JMFolio {version} is ready. It installs the next time JMFolio starts; Check for updates can restart now.",
                          version=updates["ready"]["version"]))
        show_update_state()
    root.after(250,finish)

def show_update_state():
    window=updates["window"]
    if window is None or not window.winfo_exists():
        return
    ready,bar=updates["ready"],updates["bar"]
    bar.configure(value=0,maximum=1)
    if updates["progress"]:
        done,total=updates["progress"]
        found=updates["found"] or {}
        bar.configure(maximum=max(total,1),value=done)
        text=tr("Downloading JMFolio {version}… {done} of {total} MB",version=found.get("version","")or"",
                done=f"{done/1048576:.1f}",total=f"{total/1048576:.1f}")
    elif updates["busy"]:
        text=tr("Checking for updates…")
    elif ready:
        text=tr("JMFolio {version} is downloaded. Restart to update, or keep working: it installs the next time JMFolio starts.",
                version=ready["version"])
    elif updates["error"]:
        text=tr("Could not check for updates: {error}",error=updates["error"])
    elif updates["checked"]:
        text=tr("JMFolio is up to date.")
    else:
        text=""
    updates["text"].set(text)
    updates["restart"].configure(state="normal" if ready and not updates["busy"] else "disabled")
    updates["check"].configure(state="disabled" if updates["busy"] else "normal")

def restart_to_update():
    note=updater.pending()
    parent=updates["window"] or root
    if not note:
        return
    if import_running or switch_pending:
        messagebox.showinfo(tr("Check for updates"),tr("Wait for the current import to finish, then restart to update."),parent=parent)
        return
    try:
        updater.install_after_exit(note)
    except (OSError,updater.UpdateError) as error:
        updater.discard()
        updates["ready"]=None
        messagebox.showerror(tr("Could not update"),str(error),parent=parent)
        show_update_state()
        return
    request_close()

def open_updates():
    reason=updater.why_not_updatable()
    if reason:
        if messagebox.askyesno(tr("Check for updates"),tr("{reason}\n\nOpen the releases page?",reason=reason),parent=root):
            webbrowser.open(RELEASES_URL)
        return
    if updates["window"] is not None and updates["window"].winfo_exists():
        updates["window"].lift()
        return
    window=updates["window"]=tk.Toplevel(root)
    window.title(tr("Check for updates"))
    window.resizable(False,False)
    window.transient(root)
    frame=ttk.Frame(window,padding=16)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text=tr("Installed version: {version}",version=VERSION)).pack(anchor="w")
    updates["text"]=tk.StringVar(master=window)
    ttk.Label(frame,textvariable=updates["text"],wraplength=400,justify="left").pack(anchor="w",pady=(8,4))
    updates["bar"]=ttk.Progressbar(frame,length=400,mode="determinate")
    updates["bar"].pack(fill="x",pady=(0,8))
    automatic=tk.BooleanVar(master=window,value=read_settings(library).get("check_updates",True))
    def remember():
        settings=read_settings(library)
        settings["check_updates"]=automatic.get()
        try:
            write_settings(library,settings)
        except OSError:
            pass
    ttk.Checkbutton(frame,text=tr("Check for updates when JMFolio starts"),variable=automatic,command=remember).pack(anchor="w")
    buttons=ttk.Frame(frame)
    buttons.pack(fill="x",pady=(12,0))
    updates["restart"]=ttk.Button(buttons,text=tr("Restart and update"),command=restart_to_update)
    updates["restart"].pack(side="right")
    updates["check"]=ttk.Button(buttons,text=tr("Check again"),command=check_for_updates)
    updates["check"].pack(side="right",padx=6)
    ttk.Button(buttons,text=tr("Releases page"),command=lambda:webbrowser.open(RELEASES_URL)).pack(side="left")
    window.bind("<Escape>",lambda _:window.destroy())
    show_update_state()
    if not updates["busy"] and not updates["ready"]:
        check_for_updates()

update_button=ttk.Button(footer,text=tr("Check for updates"),command=open_updates)
update_button.pack(side="right",padx=8,pady=4)
ttk.Label(footer,text=tr("Version {version}",version=VERSION)).pack(side="right")
# The language is saved in the library; the window reopens to show it.
language_choice=tk.StringVar(value=LANGUAGES[i18n.language])
language_box=ttk.Combobox(footer,textvariable=language_choice,values=list(LANGUAGES.values()),state="readonly",width=8)
language_box.pack(side="right",padx=(0,10))
ttk.Label(footer,text=tr("Language:")).pack(side="right",padx=(0,4))
language_box.bind("<<ComboboxSelected>>",change_language)
# Hover hints say why a button cannot be used right now, or how to use it.
def busy_reason():
    if import_running:
        return tr("Importing. Try again when it finishes.")
    if switch_pending:
        return tr("Opening the other window. Please wait.")
    return ""
def selection_reason():
    return busy_reason() or ("" if current() else tr("Select a comic first"))
def read_reason():
    reason=selection_reason()
    if reason or str(read_button["state"])!="disabled":
        return reason
    return tr("No ZIP for this comic yet")
Tooltip(import_button,lambda:busy_reason() or (tr("You can also drag files into the window.") if DROPS else ""))
Tooltip(recognize_button,lambda:busy_reason() or tr("Copy a listing screenshot first. You can also press {shortcut} in the main window.",
                                                    shortcut="Command+V" if WINDOWING=="aqua" else "Ctrl+V"))
Tooltip(read_button,read_reason)
for button in selection_buttons[1:]:
    Tooltip(button,selection_reason)
Tooltip(language_box,busy_reason)
Tooltip(status_label,lambda:str(library))
accept_drops(root)
query.trace_add("write",refresh); refresh()
if AFTER_UPDATE:
    status.set(tr("Updated to JMFolio {version}",version=VERSION))
# A quiet check a few seconds after start, unless it is turned off in the update window.
if (read_settings(library).get("check_updates",True) and not (SELF_TEST or SELF_TEST_CHILD or SWITCH_CHILD)
        and not updates["ready"] and not updater.why_not_updatable()):
    root.after(4000,check_for_updates)
def request_close():
    if import_running:
        messagebox.showinfo(tr("Import in progress"),tr("Wait for the current import to finish before closing JMFolio."),parent=root)
        return
    root.destroy()
root.protocol("WM_DELETE_WINDOW",request_close)
if WINDOWING == "aqua":
    # Command-Q and the app menu's Quit go through the same check as the close button.
    root.createcommand("::tk::mac::Quit", request_close)

def run_self_test():
    """--self-test <folder>: exercise a built package without dialogs.

    The folder becomes a test library; the result goes to <folder>/self-test.json and
    the exit status. Nothing is written outside the folder, and no pointer is saved.
    """
    global self_test_status
    from PIL import ImageDraw, ImageFont
    from listing_ocr import tessdata_dir

    def import_archive():
        source = temp_dir / "123456.zip"
        with zipfile.ZipFile(source, "w") as archive:
            for index in (1, 2):
                page = BytesIO()
                Image.new("RGB", (60, 90), (90 * index, 40, 140)).save(page, "PNG")
                archive.writestr(f"{index:03d}.png", page.getvalue())
        try:
            previewed = prepare_import(source)
            with zipfile.ZipFile(source, "a") as archive:
                archive.comment = b"changed after preview"
            try:
                apply_import(source, previewed)
            except ValueError:
                pass
            else:
                raise RuntimeError("The import accepted a ZIP that changed after preview")
            apply_import(source, prepare_import(source))
        finally:
            source.unlink(missing_ok=True)
        path, pages = db.execute("SELECT path, pages FROM editions WHERE id='JM123456'").fetchone()
        names = json.loads(pages)
        return f"{len(names)} pages; first page decodes to {page_image(library_file(library, path), names[0], (60, 90)).size}"

    def recognize():
        picture = Image.new("RGB", (900, 260), "white")
        draw = ImageDraw.Draw(picture)
        font = ImageFont.load_default(size=48)
        draw.text((30, 40), "JM123456", fill="black", font=font)
        draw.text((30, 150), "Pages: 38", fill="black", font=font)
        listing = verify_listing_metadata(picture, None)
        if listing.numbers != {"JM123456"}:
            raise RuntimeError(listing.warning or f"Expected JM123456, read {sorted(listing.numbers)}")
        return sorted(listing.numbers)

    def export_workbook():
        target = library / "self-test.xlsx"
        write_workbook(target)
        workbook = load_workbook(target, read_only=True)
        try:
            return f"{workbook.active.max_row} rows"
        finally:
            workbook.close()

    def excel_round_trip():
        # A workbook exported with Chinese headers reads back in English with the same entry.
        with db:
            save("JM123456", {**book("JM123456"), "Clean title": "自检 Self-test", "Author": "作者",
                              "Tag coverage": "All shown"})
        target = library / "self-test-zh.xlsx"
        interface = i18n.language
        try:
            set_language("zh")
            write_workbook(target)
            set_language("en")
            rows = read_catalog(target)
        finally:
            set_language(interface)
        key, data, cover = next(row for row in rows if row[0] == "JM123456")
        if data != book(key) or not cover:
            raise RuntimeError(f"Read back {data} and cover={bool(cover)}; stored {book(key)}")
        return "Chinese headers, tag coverage and the cover read back in English"

    def chinese_text():
        interface = i18n.language
        try:
            set_language("zh")
            sample = (tr("Import files…"), field_name("JM number"))
        finally:
            set_language(interface)
        if sample != ("导入文件…", "车牌号"):
            raise RuntimeError(f"Chinese text is missing: {sample}")
        return f"interface {interface}; Chinese text available"

    def switch_handshake():
        target = library / "switch-target"
        target.mkdir(exist_ok=True)
        # The new window should open in the language saved in its library.
        write_settings(target, {"language": "zh"})
        command = ([sys.executable] + ([] if FROZEN else [str(Path(__file__).resolve())])
                   + ["--switch", str(target), "--create", "--self-test-child"])
        child = subprocess.Popen(command, stdout=subprocess.PIPE)
        try:
            output, _ = child.communicate(timeout=180)
        except subprocess.TimeoutExpired:
            child.kill()
            child.communicate()
            raise
        lines = output.splitlines()
        reply = json.loads(lines[0]) if lines else "The new window sent no reply."
        if reply is not None:
            raise RuntimeError(reply)
        title = json.loads(lines[1]) if len(lines) > 1 else ""
        if not title.endswith("漫画书库"):
            raise RuntimeError(f"The new window did not open in Chinese: {title!r}")
        return f"ready in Chinese; the new window exited with {child.returncode}"

    def manage_edition():
        # Rename the edition, move it to Recently Deleted and restore it; it keeps its name and page.
        fingerprint = db.execute("SELECT hash FROM editions WHERE id='JM123456'").fetchone()[0]
        with db:
            db.execute("UPDATE editions SET position=1 WHERE id='JM123456'")
        renamed = rename_edition(db, library, "JM123456", fingerprint, "自检 Self-test")
        restore(db, library, trash_file(db, library, "JM123456", fingerprint=fingerprint))
        row = db.execute("SELECT path, position FROM editions WHERE id='JM123456'").fetchone()
        if row != (stored_path(library, renamed), 1) or not renamed.is_file() or trash_items(library):
            raise RuntimeError(f"After restoring: {row}; file present={renamed.is_file()}")
        return f"renamed to {renamed.name}, deleted and restored"

    def drop_file():
        # A real drag needs a desktop session, so the drop goes through TkDnD's handlers that every platform shares.
        if not DROPS:
            import platform
            if sys.platform == "darwin" and platform.machine() == "x86_64" and tk.TclVersion >= 9:
                return "unavailable: tkinterdnd2 has no TkDnD for Tcl 9 on Intel Macs; Import files… still works"
            raise RuntimeError("TkDnD did not load")
        note = library / "self-test-drop.txt"
        note.write_text("drag and drop", encoding="utf-8")
        types = root.tk.call("tkdnd::platform_specific_types", (DND_FILES,))
        root.tk.call("tkdnd::generic::SetDroppedData", root.tk.call("list", str(note)))
        root.tk.call("tkdnd::generic::HandleEnter", root._w, 0, types, types, ("copy",), ())
        root.tk.call("tkdnd::generic::HandlePosition", root._w, "", (), 0, 0)
        action = str(root.tk.call("tkdnd::generic::HandleDrop", root._w, "", (), 0, 0, 0))
        root.tk.call("tkdnd::generic::HandleLeave")
        root.update()
        rows = [(preview.rows[iid]["path"], preview.rows[iid]["state"]) for iid in preview.order] if preview.window else []
        if preview.window is not None:
            preview.close()
        if action != "copy" or rows != [(note, "unsupported")]:
            raise RuntimeError(f"Drop returned {action}; the Import preview listed {rows}")
        return f"TkDnD {TkinterDnD.TkdndVersion}; a dropped file reached the Import preview"

    def update_flow():
        # A release made in the self-test folder and signed with a key made for this check: the real
        # list, signature check, download and unpacking run; nothing is installed.
        import base64
        from Crypto.PublicKey import ECC
        system = updater.platform_key()
        if system is None:
            return "no update packages for this system"
        key = ECC.generate(curve="Ed25519")
        release = library / "update-test"
        release.mkdir(exist_ok=True)
        if system.startswith("macos"):
            package = release / f"JMFolio-99.0.0-{system}.zip"
            with zipfile.ZipFile(package, "w") as archive:
                archive.writestr("JMFolio.app/Contents/Info.plist", b"test")
        elif system.startswith("linux"):
            import tarfile
            package = release / f"JMFolio-99.0.0-{system}.tar.gz"
            with tarfile.open(package, "w:gz") as archive:
                for entry in updater.ENTRIES[system]:
                    source = release / "entry"
                    source.write_bytes(b"test")
                    archive.add(source, f"JMFolio/{entry}/marker" if entry in ("_internal", "licenses") else f"JMFolio/{entry}")
                    source.unlink()
        else:
            package = release / f"JMFolio-99.0.0-{system}.zip"
            with zipfile.ZipFile(package, "w") as archive:
                for entry in updater.ENTRIES[system]:
                    archive.writestr(f"JMFolio/{entry}/marker" if entry in ("_internal", "licenses") else f"JMFolio/{entry}", b"test")
        data = json.dumps({"format": 1, "version": "99.0.0", "packages": {system: {
            "file": package.name, "url": package.as_uri(), "size": package.stat().st_size,
            "sha256": hashlib.sha256(package.read_bytes()).hexdigest()}}}).encode()
        (release / "update.json").write_bytes(data)
        (release / "update.json.sig").write_bytes(updater.sign(data, base64.b64encode(key.seed).decode()))
        saved = {name: os.environ.get(name) for name in ("JMFOLIO_UPDATE_URL", "JMFOLIO_UPDATE_KEY")}
        os.environ["JMFOLIO_UPDATE_URL"] = (release / "update.json").as_uri()
        os.environ["JMFOLIO_UPDATE_KEY"] = base64.b64encode(key.public_key().export_key(format="raw")).decode()
        try:
            found = updater.check()
            note = updater.download(found, folder=release)
            if not system.startswith("macos"):
                new = updater.stage(note, release)
                missing = [entry for entry in updater.ENTRIES[system] if not (new / entry).exists()]
                if missing:
                    raise RuntimeError(f"Unpacked update lacks {missing}")
        finally:
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
            shutil.rmtree(release, ignore_errors=True)
        return f"checked, downloaded and unpacked a signed test update for {system}"

    def temp_is_empty():
        leftovers = sorted(path.name for path in temp_dir.iterdir())
        if leftovers:
            raise RuntimeError(f"Left in {temp_dir}: {leftovers}")
        return "empty"

    checks = {}
    for name, step in (("import", import_archive), ("ocr", recognize), ("export", export_workbook),
                       ("excel", excel_round_trip), ("files", manage_edition), ("drop", drop_file),
                       ("update", update_flow), ("chinese", chinese_text), ("switch", switch_handshake),
                       ("temp", temp_is_empty)):
        try:
            checks[name] = {"ok": True, "detail": step()}
        except Exception as error:
            checks[name] = {"ok": False, "detail": f"{type(error).__name__}: {error}"}
    report = {"version": VERSION, "frozen": FROZEN, "platform": sys.platform, "program_dir": str(program_dir()),
              "pointer": str(POINTER), "tessdata": str(tessdata_dir()), "language": i18n.language,
              "tk": str(tk.TkVersion), "checks": checks, "ok": all(check["ok"] for check in checks.values())}
    (library / "self-test.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    self_test_status = 0 if report["ok"] else 1
    root.destroy()

if SWITCH_CHILD and not SELF_TEST_CHILD:
    root.deiconify()
    root.update_idletasks()
if POINTER is not None and not (SELF_TEST or SELF_TEST_CHILD):
    write_pointer(POINTER, library, legacy)
if SWITCH_CHILD:
    reply_to_switch()
if SELF_TEST_CHILD:
    # Tell the self-test which language this window was built in.
    try:
        sys.stdout.buffer.write(json.dumps(root.title()).encode("ascii") + b"\n")
        sys.stdout.buffer.flush()
    except OSError:
        pass
if SELF_TEST:
    root.after(100, run_self_test)
if SELF_TEST_CHILD:
    root.destroy()
else:
    root.mainloop()
imports.shutdown(wait=False,cancel_futures=True)
pool.shutdown(wait=False,cancel_futures=True)
db.close()
library_lock.release()
if SELF_TEST or SELF_TEST_CHILD:
    sys.exit(self_test_status)
