"""Read listing screenshots locally. OCR engines never contact the listing site."""
import datetime
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unicodedata

from PIL import Image, ImageOps

JM = re.compile(r"(?<![A-Z0-9])J\s*M\s*[-:：#]?\s*([0-9]{3,12})(?![0-9])", re.I)
CJK = r"\u3040-\u30ff\u3400-\u9fff"
LABELS = {
    "Author": r"作者|Authors?",
    "Tags": r"分類標籤|分类标签|標籤|标签|Tags",
    "Pages": r"頁[數数]|页[數数]|Pages",
    "Uploader": r"上[傳传]者|Uploader",
    "Listed": r"上架日期|Listed",
    "Updated": r"更新日期|Updated",
    "Description": r"[敘叙]述|描述|Description",
    "Work / series": r"作品|Series|Work(?: / series)?",
    "Characters": r"登[場场]人物|Characters",
}
DATE = r"\d{4}\s*[-/.]\s*\d{1,2}\s*[-/.]\s*\d{1,2}"


def flags():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


def run(args, timeout=22):
    result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8-sig",
                            errors="replace", timeout=timeout, **flags())
    if result.returncode:
        raise ValueError("The local OCR engine could not read the screenshot.")
    return result.stdout


def make_scan(image):
    scan = ImageOps.autocontrast(image.convert("L"))
    factor = min(2, 3800 / max(scan.size))
    if factor != 1:
        scan = scan.resize(tuple(max(1, round(d * factor)) for d in scan.size),
                           Image.Resampling.LANCZOS)
    return ImageOps.expand(scan, border=10, fill=255)


def tag_strip(image):
    """Isolate outlined tag chips from the details pane, if that layout is visible."""
    gray = image.convert("L")
    w, h = gray.size
    grid = gray.load()
    rows = {}
    for y in range(h * 2 // 3):
        runs = []
        start = None
        for x in range(w):
            if 112 <= grid[x, y] <= 230:
                if start is None:
                    start = x
            elif start is not None:
                if x+1 < w and 112 <= grid[x+1, y] <= 230:
                    continue
                if 20 <= x - start <= 240:
                    runs.append((start, x))
                start = None
        if len(runs) >= 3:
            rows[y] = runs
    for top, runs in rows.items():
        for bottom in range(top + 21, min(top + 65, h)):
            if bottom not in rows:
                continue
            paired = [(x, right, top, bottom) for x, right in runs
                      if any(abs(x-a) <= 2 and abs(right-b) <= 2 for a,b in rows[bottom])]
            if len(paired) < 3:
                continue
            # A highlight around the expand/collapse chip can have a different height.
            color = image.convert("RGB")
            for y in range(top+1, min(top+7, bottom)):
                orange = [x for x in range(w) if color.getpixel((x,y))[0]>210
                          and 90 <= color.getpixel((x,y))[1] <= 190
                          and color.getpixel((x,y))[2]<40]
                if len(orange) >= 40 and orange[-1]-orange[0]+1 == len(orange):
                    x, right = orange[0], orange[-1]+1
                    if not any(left < right and end > x for left,end,_,_ in paired):
                        paired.append((x, right, y, bottom-4))
                    break
            crops = [gray.crop((x, a+3, right, b-2)) for x,right,a,b in sorted(paired)]
            strip = Image.new("L", (max(c.width for c in crops)+20,
                                    sum(c.height+8 for c in crops)+8), 255)
            y = 8
            for crop in crops:
                strip.paste(crop, (10, y))
                y += crop.height+8
            return strip
    return None


def screenshot_text(picture, bounds):
    if bounds:
        _, top, right, _ = bounds
        heading = picture.crop((0, 0, picture.width, top))
        details = picture.crop((min(right + 6, picture.width - 1), 0,
                                picture.width, picture.height))
    else:
        heading, details = None, picture

    data = Path(__file__).with_name("tessdata")
    title_lang = os.environ.get("FOLIO_OCR_LANG") or "jpn+chi_tra+eng"
    details_lang = os.environ.get("FOLIO_OCR_LANG") or "chi_tra+jpn+eng"
    engine = shutil.which("tesseract")
    if not engine and os.name == "nt":
        installed = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Tesseract-OCR" / "tesseract.exe"
        if installed.is_file():
            engine = str(installed)
    try:
        from tesserocr import PyTessBaseAPI
    except (ImportError, OSError):
        PyTessBaseAPI = None
    if not PyTessBaseAPI and not engine:
        return "", "", "", "OCR is unavailable. Run Start Folio.cmd to install it."

    with tempfile.TemporaryDirectory(prefix="folio-ocr-") as folder:
        def recognize(image, language, mode):
            if image is None:
                return ""
            scan = make_scan(image)
            if PyTessBaseAPI:
                try:
                    with PyTessBaseAPI(path=str(data), lang=language, psm=mode) as api:
                        api.SetImage(scan)
                        return api.GetUTF8Text()
                except (OSError, RuntimeError):
                    if not engine:
                        raise
            path = Path(folder) / "scan.png"
            scan.save(path)
            return run([engine, str(path), "stdout", "--tessdata-dir", str(data),
                        "-l", language, "--psm", str(mode)])

        try:
            title = recognize(heading, title_lang, 7)
            body = recognize(details, details_lang, 11)
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired):
            return "", "", "", "OCR could not read this screenshot."
        try:
            tags = recognize(tag_strip(details), "chi_tra", 6) if bounds else ""
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired):
            tags = ""
        return title, body, tags, ""


def clean_title(title):
    title = re.sub(r"^(?:\s*\[[^\]]*\]\s*)+", "", title)
    return re.sub(r"(?:\s*\[[^\]]*\]\s*)+$", "", title).strip()


def compact_cjk(text):
    return re.sub(fr"(?<=[{CJK}])\s+(?=[{CJK}])", "", text)


def parse_listing(title, body, chips=""):
    # Normalize labels and delimiters while keeping the spelling in the title.
    title = compact_cjk(unicodedata.normalize("NFKC", title)).strip()
    body = "\n".join(compact_cjk(line) for line in unicodedata.normalize("NFKC", body).splitlines())
    found = {f"JM{int(match[1])}" for match in JM.finditer(body) if int(match[1])}
    labels = "|".join(f"(?P<f{i}>{label})" for i, label in enumerate(LABELS.values()))
    marker = re.compile(rf"(?<![A-Za-z])(?:{labels})[ \t]*:", re.I)
    body = re.sub(rf"((?:{LABELS['Listed']}|{LABELS['Updated']})[ \t]+)(?={DATE})",
                  r"\1:", body, flags=re.I)
    fields = {}
    matches = list(marker.finditer(body))
    for i, match in enumerate(matches):
        end = matches[i+1].start() if i+1 < len(matches) else len(body)
        value = body[match.end():end].partition("\n")[0].strip()
        field = tuple(LABELS)[int(match.lastgroup[1:])]
        if field in ("Listed", "Updated"):
            date = re.match(DATE, value)
            if date:
                try:
                    fields[field] = datetime.date(*map(int, re.split(r"\s*[-/.]\s*", date[0]))).isoformat()
                except ValueError:
                    pass
        elif field == "Pages":
            count = re.match(r"[1-9]\d{0,4}\b", value)
            if count:
                fields[field] = count[0]
        elif field == "Tags" and value:
            expanded = re.search(r"[顯显]示[較较]少|Show less", value, re.I)
            value = re.split(r"[顯显]示[較较][多少]|Show (?:more|less)", value, maxsplit=1, flags=re.I)[0]
            tags = [tag.strip(" []|+") for tag in re.split(r"[,、，|]+| {2,}", value) if tag.strip(" []|+")]
            if tags:
                fields[field] = "、".join(dict.fromkeys(tags))
                fields["Tag coverage"] = "All shown" if expanded else "Partial"
        else:
            value = re.sub(r"\s*\[?\+\]?\s*$", "", value).strip(" []|")
            if value and (field not in ("Work / series", "Characters") or re.search(r"[\w]", value)):
                fields[field] = value
    if chips:
        tags = []
        expanded = False
        for text in chips.splitlines():
            text = compact_cjk(text).strip(" []|+")
            if re.search(r"[顯显]示[較较]少|Show less", text, re.I):
                expanded = True
                break
            elif text and re.search(fr"[{CJK}]|[A-Za-z]{{2,}}", text):
                if not re.search(r"[顯显]示[較较]多|Show more", text, re.I):
                    tags.append(text)
        if tags:
            fields["Tags"] = "、".join(dict.fromkeys(tags))
            fields["Tag coverage"] = "All shown" if expanded else "Partial"
    if title and not JM.search(title):
        candidate = clean_title(title)
        # An English-only OCR result of a CJK heading often consists of glyph noise.
        if "Author" not in fields:
            author = re.match(r"\[[^\]]*\(([^)]+)\)\]", title)
            if author and re.search(fr"[{CJK}]", author[1]):
                fields["Author"] = author[1].strip()
        if candidate and (re.search(fr"[{CJK}]", candidate) or not re.search(r"\[[^\]]+\]", title)):
            fields["Listing title"] = title
            fields["Clean title"] = candidate
    return next(iter(found)) if len(found) == 1 else None, fields
