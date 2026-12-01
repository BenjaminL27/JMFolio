"""Interface language. English text doubles as the key; Simplified Chinese comes from ZH.

The catalog keeps its field names and values in English, so a library and its Excel
exports work in either language. This module has no user interface.
"""
import os
import re
import subprocess
import sys

LANGUAGES = {"zh": "中文", "en": "English"}
language = "en"

# The catalog's stable field names with their Chinese names. Field labels and Excel
# headers both come from this one table, and importing accepts either name.
FIELD_ZH = {
    "JM number": "JM号",
    "Clean title": "标题",
    "Author": "作者",
    "Cover": "封面",
    "Tags": "标签",
    "Tag coverage": "标签完整度",
    "Pages": "页数",
    "Listed": "上架日期",
    "Updated": "更新日期",
    "Uploader": "上传者",
    "Listing title": "页面标题",
    "Description": "简介",
    "Work / series": "作品 / 系列",
    "Notes": "备注",
    "Characters": "角色",
}


def system_language():
    """zh when the system's display language is Chinese, otherwise en.

    JMFOLIO_LANG=zh or en overrides the system, for tests and automated checks.
    """
    override = os.environ.get("JMFOLIO_LANG", "").strip().lower()
    if override in LANGUAGES:
        return override
    if sys.platform == "win32":
        try:
            import ctypes
            # The primary language is the low 10 bits of a Windows LANGID; 0x04 is Chinese.
            return "zh" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x04 else "en"
        except (AttributeError, OSError):
            return "en"
    preferences = []
    if sys.platform == "darwin":
        # An app opened from Finder has no LANG; the preferred languages are in the user defaults.
        try:
            preferences.append(subprocess.run(["defaults", "read", "-g", "AppleLanguages"],
                                              capture_output=True, text=True, timeout=5).stdout)
        except (OSError, subprocess.SubprocessError):
            pass
    preferences += [os.environ.get(name, "") for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")]
    for text in preferences:
        for name in re.split(r'[\s,:;()"]+', text):
            if name and name.lower() not in ("c", "posix"):
                return "zh" if name.lower().startswith("zh") else "en"
    return "en"


def set_language(code):
    global language
    language = code if code in LANGUAGES else "en"


def tr(text, **values):
    """The interface text in the current language, with {name} placeholders filled in."""
    if language == "zh":
        text = ZH.get(text, text)
    return text.format(**values) if values else text


def field_name(field):
    """How a catalog field is labeled in the interface and in Excel headers."""
    return FIELD_ZH.get(field, field) if language == "zh" else field


def field_for_header(header):
    """The stored field an Excel header names, in either language; other headers are kept as they are."""
    text = "" if header is None else str(header).strip()
    return next((field for field, chinese in FIELD_ZH.items() if text in (field, chinese)), text or None)


def variants(text):
    """The text in every interface language, for reading back what either one wrote."""
    return {text, ZH.get(text, text)}


ZH = {
    # Main window
    "JMFolio {version} · Comic library": "JMFolio {version} · 漫画书库",
    "Export Excel": "导出 Excel",
    "Discover": "发现",
    "Open inbox": "打开 Inbox",
    "Scan inbox": "扫描 Inbox",
    "Import files": "导入文件",
    "Paste screenshot": "粘贴截图",
    "Switch library": "切换书库",
    "Search titles, authors, tags or JM number": "搜索标题、作者、标签或 JM 号",
    "Open / Resume": "打开 / 续读",
    "Edit metadata": "编辑信息",
    "Recheck screenshot": "重新识别截图",
    "Open folder": "打开文件夹",
    "Delete entry": "删除条目",
    "Review OCR": "核对识别结果",
    "Title": "标题",
    "Author": "作者",
    "Status": "状态",
    "Ready": "可阅读",
    "Cataloged": "仅目录",
    "{count} entries · {library}": "{count} 个条目 · {library}",
    "Copied {key}": "已复制 {key}",
    "Thumbnail unavailable": "缩略图不可用",
    "{listed} listed · {archived} in archive": "标注 {listed} 页 · 压缩包内 {archived} 页",
    "Check for updates": "检查更新",
    "Version {version}": "版本 {version}",
    "Unexpected error": "意外错误",
    "Details were saved to {path}": "详细信息已保存到 {path}",
    # Libraries
    "Choose or create a JMFolio library folder": "选择或新建 JMFolio 书库文件夹",
    "Create library": "新建书库",
    "This folder is not a JMFolio library yet:\n{folder}\n\nCreate a new library here?":
        "这个文件夹还不是 JMFolio 书库：\n{folder}\n\n要在这里新建书库吗？",
    "This folder is unavailable. Connect its drive or choose another folder.":
        "无法访问这个文件夹。请连接它所在的磁盘，或选择其他文件夹。",
    "This folder no longer contains a JMFolio library.": "这个文件夹里已经没有 JMFolio 书库了。",
    "Library in use": "书库已被占用",
    "Could not open library": "无法打开书库",
    "This catalog.sqlite does not have the JMFolio library structure.":
        "这个 catalog.sqlite 不是 JMFolio 书库的结构。",
    "The library catalog is read-only.": "书库的目录文件是只读的。",
    "{path} must be a regular folder. Choose another library or move the conflicting item.":
        "{path} 必须是普通文件夹。请选择其他书库，或移走同名的项目。",
    "JMFolio cannot write to this folder ({reason}).": "JMFolio 无法写入这个文件夹（{reason}）。",
    "This library is already open in another JMFolio window.": "这个书库已在另一个 JMFolio 窗口中打开。",
    "Import in progress": "正在导入",
    "Wait for the current import to finish before switching libraries.": "请等当前导入完成后再切换书库。",
    "Wait for the current import to finish before closing JMFolio.": "请等当前导入完成后再关闭 JMFolio。",
    "This library is already open": "这个书库已经打开",
    "Could not switch libraries": "无法切换书库",
    "Opening {path}…": "正在打开 {path}…",
    "The new window closed before it finished opening the library.": "新窗口在打开书库前就关闭了。",
    "Library: {path}": "书库：{path}",
    "Could not open folder": "无法打开文件夹",
    "Another JMFolio window opened this library. This window will close.":
        "另一个 JMFolio 窗口打开了这个书库，本窗口将关闭。",
    # Language
    "Switching to {language}…": "正在切换到 {language}…",
    "Could not change the language": "无法切换语言",
    "Wait for the current import to finish before changing the language.": "请等当前导入完成后再切换语言。",
    # Importing
    "Catalog files": "可导入的文件",
    "All files": "所有文件",
    "Importing {name}…": "正在导入 {name}…",
    "clipboard screenshot": "剪贴板截图",
    "Processed {count} file(s) · {visible} visible entries": "已处理 {count} 个文件 · 当前显示 {visible} 个条目",
    "Import report": "导入报告",
    "No comic pages found": "没有找到漫画页面",
    "Password-protected ZIP": "ZIP 文件有密码保护",
    "Duplicate page paths": "页面路径重复",
    "Page exceeds 128 MB": "页面超过 128 MB",
    "Choose a ZIP, XLSX, PNG, JPEG or WebP file": "请选择 ZIP、XLSX、PNG、JPEG 或 WebP 文件",
    "Match archive": "匹配压缩包",
    "JM number for {name}": "{name} 的 JM 号",
    "Enter the JM number using digits, optionally preceded by JM.": "请用数字输入 JM 号，前面可以加 JM。",
    "The first page did not decode. The other pages can still be opened.": "第一页无法解码，其他页面仍可打开。",
    "{key} cover could not be imported: {error}": "{key} 的封面无法导入：{error}",
    "Workbook needs a JM number column and at least one numbered entry":
        "工作簿需要有 JM号（或 JM number）列，并且至少有一条带编号的记录",
    # Screenshots and OCR
    "Copy a screenshot to the clipboard, then paste it here.": "请先把截图复制到剪贴板，再粘贴到这里。",
    "JMFolio is importing. Paste again when it finishes.": "JMFolio 正在导入，完成后再粘贴。",
    "Pasting screenshots on Linux needs wl-clipboard (Wayland) or xclip (X11). "
    "Install one of them with your package manager.":
        "在 Linux 上粘贴截图需要 wl-clipboard（Wayland）或 xclip（X11），请用软件包管理器安装其中一个。",
    "Cataloged {key}": "已收录 {key}",
    "OCR review available": "可核对识别结果",
    "Screenshot import canceled": "已取消导入截图",
    "Screenshot could not be imported": "截图无法导入",
    "Identify screenshot": "识别截图",
    "{reason}\nJM number:": "{reason}\nJM 号：",
    "The filename and screenshot contain different JM numbers.": "文件名和截图里的 JM 号不一致。",
    "Confirm the JM number for {name}.": "请确认 {name} 的 JM 号。",
    "JMFolio could not identify a single JM number.": "JMFolio 无法确定唯一的 JM 号。",
    "Verify screenshot": "核对截图",
    "OCR read {numbers}. Does this screenshot belong to {key}?": "识别出的编号是 {numbers}。这张截图属于 {key} 吗？",
    "no JM number": "没有 JM 号",
    "Cover thumbnail": "封面缩略图",
    "Select cover": "选择封面",
    "Drag a rectangle around the cover first.": "请先拖动鼠标框出封面。",
    "Adjust the rectangle by dragging over the full cover.": "拖动鼠标框住完整的封面，即可调整选框。",
    "Use crop": "使用此裁剪",
    "Skip thumbnail": "不要缩略图",
    "No saved screenshot": "没有保存的截图",
    "Paste a listing screenshot to run OCR for this entry.": "请先粘贴一张作品页截图，再为这个条目识别文字。",
    "Choose a saved listing screenshot": "选择已保存的作品页截图",
    "Listing screenshots": "作品页截图",
    "Choose a saved listing": "选择已保存的截图",
    "Select a listing screenshot saved for this entry.": "请选择这个条目已保存的作品页截图。",
    "Rechecking screenshot for {key}…": "正在重新识别 {key} 的截图…",
    "Screenshot recheck canceled": "已取消重新识别",
    "Screenshot checked for {key}": "已重新识别 {key} 的截图",
    "metadata agrees": "信息一致",
    "No author or tag text found in the screenshot.": "截图中没有找到作者或标签文字。",
    "Could not recheck screenshot": "无法重新识别截图",
    "Screenshot unavailable": "截图不可用",
    "Review OCR · {key}": "核对识别结果 · {key}",
    "Saved: {value}": "已保存：{value}",
    "Suggested value (editable)": "建议值（可修改）",
    "Tag coverage · saved: {value}": "标签完整度 · 已保存：{value}",
    "Apply this value": "应用此值",
    "Keep saved values": "保留现有内容",
    "Later": "稍后",
    "Apply selected": "应用所选",
    "Kept saved metadata for {key}": "已保留 {key} 的现有信息",
    "Choose a field": "请选择字段",
    "Select Apply on each field you want to change.": "请在每个要修改的字段上勾选「应用此值」。",
    "Enter a value": "请输入内容",
    "Enter the text from the screenshot for each selected field.": "请为每个勾选的字段填写截图中的文字。",
    "Metadata changed": "信息已变更",
    "Open Review OCR again to see the latest values.": "请重新打开「核对识别结果」查看最新内容。",
    "Could not save OCR changes": "无法保存识别结果的修改",
    "Updated OCR metadata for {key}": "已用识别结果更新 {key}",
    "The author readings differ or a name could not be verified.": "作者的两次识别结果不一致，或有名字无法确认。",
    "Suggested from the title.": "根据标题推测。",
    "The author text could not be read.": "无法识别作者文字。",
    "unreadable chip": "有标签无法识别",
    "unmatched text": "有文字未对上标签",
    "tag boundaries could not be verified": "无法确认标签边界",
    "Check the tag crop ({note}).": "请核对标签截图（{note}）。",
    "The tag readings differ.": "标签的两次识别结果不一致。",
    "Multiple tag sections were found. Check the listing.": "找到多处标签区域，请核对作品页。",
    "Confirm the JM number for this screenshot.": "请确认这张截图的 JM 号。",
    "OCR could not read this screenshot.": "无法识别这张截图。",
    "OCR is unavailable in this copy of JMFolio. Download it again from the releases page.":
        "这份 JMFolio 无法使用文字识别。请从发布页重新下载。",
    "OCR is unavailable. Run Start JMFolio.cmd to install it.": "文字识别不可用。请运行 Start JMFolio.cmd 安装。",
    "Partial": "部分",
    "All shown": "页面所示全部",
    "Full": "完整",
    # Editing, exporting and deleting
    "Edit {key}": "编辑 {key}",
    "Save changes": "保存修改",
    "Comic catalog.xlsx": "漫画目录.xlsx",
    "Catalog": "目录",
    "Export failed": "导出失败",
    "Exported {name}": "已导出 {name}",
    "Entry is open": "条目正在阅读",
    "Close its reader window before deleting the entry.": "请先关闭它的阅读窗口，再删除条目。",
    "Remove {entry} from the catalog?\n\nJMFolio will move its metadata and library files to Recently Deleted.":
        "要从书库中移除 {entry} 吗？\n\nJMFolio 会把它的信息和库内文件移到「Recently Deleted」文件夹。",
    "Could not delete entry": "无法删除条目",
    "Deleted {key} · files and metadata are in Recently Deleted": "已删除 {key} · 文件和信息在「Recently Deleted」文件夹",
    "JMFolio kept the catalog entry. Its files are in {path}.": "JMFolio 保留了这个条目，它的文件在 {path}。",
    # Reading
    "Catalog only": "只有目录信息",
    "Import the matching numeric ZIP to read.": "请导入对应编号的 ZIP 后再阅读。",
    "Choose edition": "选择版本",
    "{number}. {edition} · {pages} pages": "{number}. {edition} · {pages} 页",
    "Archive missing": "压缩包不见了",
    "Reimport the same ZIP to restore this edition and its reading position.":
        "重新导入同一个 ZIP，即可恢复这个版本和阅读进度。",
    "No pages": "没有页面",
    "Reimport this archive to rebuild its page list.": "请重新导入这个压缩包以重建页面列表。",
    "Previous": "上一页",
    "Next": "下一页",
    "Go to page": "跳到页",
    "Page number": "页码",
    "Single page": "单页",
    "Continuous": "连续",
    "Zoom": "缩放",
    "Reset zoom": "还原缩放",
    "Full screen": "全屏",
    "Exit full screen": "退出全屏",
    "Loading page…": "正在加载页面…",
    "Page could not open\n{error}": "页面无法打开\n{error}",
    "Loading page {page}…": "正在加载第 {page} 页…",
    "Page {page} could not open": "第 {page} 页无法打开",
    # Discover
    "Discover comics": "发现漫画",
    "Publisher feed: xkcd. Rank new strips by your own keywords.": "来源：xkcd 订阅。按你的关键词给新漫画排序。",
    "Manual": "手动",
    "Daily": "每天",
    "Weekly": "每周",
    "Fetching publisher feed…": "正在获取订阅…",
    "{count} recent strips · double-click to open": "{count} 篇新漫画 · 双击打开",
    "Save preferences and check feed": "保存设置并检查订阅",
    # Dialogs
    "OK": "确定",
    "Cancel": "取消",
    "Enter a whole number.": "请输入整数。",
    "Enter a number from {minimum} to {maximum}.": "请输入 {minimum} 到 {maximum} 之间的数字。",
}
