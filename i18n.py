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
    "JM number": "车牌号",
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
# Headers written by earlier versions that importing still recognizes.
HEADER_ALIASES = {"JM号": "JM number"}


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


def tr(text, /, **values):
    """The interface text in the current language, with {name} placeholders filled in.

    text is positional-only, so a placeholder may itself be called {text}.
    """
    if language == "zh":
        text = ZH.get(text, text)
    return text.format(**values) if values else text


def field_name(field):
    """How a catalog field is labeled in the interface and in Excel headers."""
    return FIELD_ZH.get(field, field) if language == "zh" else field


def field_for_header(header):
    """The stored field an Excel header names, in either language; other headers are kept as they are."""
    text = "" if header is None else str(header).strip()
    text = HEADER_ALIASES.get(text, text)
    return next((field for field, chinese in FIELD_ZH.items() if text in (field, chinese)), text or None)


def variants(text):
    """The text in every interface language, for reading back what either one wrote."""
    return {text, ZH.get(text, text)}


ZH = {
    # Main window
    "JM Library": "JM书库",
    "Import files…": "导入文件…",
    "Recognize screenshot": "识别截图",
    "Library": "书库",
    "Switch library…": "切换书库…",
    "Export to Excel…": "导出到 Excel…",
    "Show in folder": "在文件夹中显示",
    "My library": "本地书库",
    "Explore JMComic": "探索 JMComic",
    "Title, author, tag or JM number · filters as you type": "标题、作者、标签或车牌号 · 输入即筛选",
    "JM number or keywords · press Enter to search online": "车牌号或关键字 · 按回车联网搜索",
    "Search JMComic": "搜索 JM",
    "Multi-select": "多选",
    "Tick several comics to act on them together. You can also hold {key} and click, "
    "or hold Shift and click to select a range.": "勾选多部作品一起操作。也可以按住 {key} 点选、按住 Shift 连选。",
    "JM number": "车牌号",
    "Select a comic to see its details": "选中一部作品查看信息",
    "Your library is empty. Drag ZIPs, an Excel catalog or listing screenshots here, or click Import files….":
        "书库还是空的。把 ZIP、Excel 目录或作品页截图拖进窗口，或点「导入文件…」。",
    "Your library is empty. Click Import files… to add ZIPs, an Excel catalog or listing screenshots.":
        "书库还是空的。点「导入文件…」添加 ZIP、Excel 目录或作品页截图。",
    "You can also drag files into the window.": "也可以把文件拖进窗口。",
    "Nothing in your library matches “{text}”.": "书库里没有和「{text}」匹配的作品。",
    "Importing. Try again when it finishes.": "正在导入，完成后再试。",
    "Opening the other window. Please wait.": "正在打开新窗口，请稍候。",
    "Select a comic first": "先选中一部作品",
    "No ZIP for this comic yet": "还没有这部作品的 ZIP",
    "Copy a listing screenshot first. You can also press {shortcut} in the main window.":
        "先复制作品页截图，也可以在主窗口按 {shortcut}。",
    "Shortcut: F11. Press Esc to leave full screen.": "快捷键 F11，按 Esc 退出全屏。",
    # The first start
    "Choose a location": "选择存放位置",
    "JMFolio keeps your comics, covers, reading progress and settings together in one folder, called the library.":
        "JMFolio 会把漫画、封面、阅读进度和设置都放在这一个文件夹里，这个文件夹叫「书库」。",
    "Location:": "位置：",
    "Change…": "更改…",
    "No folder chosen yet": "还没有选择文件夹",
    "{size} free on this disk.": "这个磁盘还有 {size} 可用。",
    "{first} {second}": "{first}{second}",
    "A new library will be created here.": "将在这里新建书库。",
    "A new library will be created here. Files already in this folder are left as they are.": "将在这里新建书库。文件夹里已有的文件不会被改动。",
    "This folder already holds a library. It will be opened.": "这个文件夹里已经有书库，将直接打开。",
    "JMFolio cannot write to its own folder here. Choose a folder for the library.": "JMFolio 无法写入这里的程序文件夹，请为书库选一个文件夹。",
    "You can change it later with Library → Switch library….": "以后可以在「书库 → 切换书库…」里更换。",
    "Use this location": "使用这个位置",
    "Open this library": "打开这个书库",
    "Choose a folder…": "选择文件夹…",
    "Could not use this folder": "无法使用这个文件夹",
    "Quit": "退出",
    "Language:": "语言：",
    "Appearance:": "外观：",
    "Follow system": "跟随系统",
    "Light": "浅色",
    "Dark": "深色",
    "The appearance could not be saved, so it lasts until JMFolio closes: {error}": "外观没能保存，只在这次运行里有效：{error}",
    "Sort:": "排序：",
    "View:": "视图：",
    "List": "列表",
    "Cards": "卡片",
    "Large icons": "大图标",
    "No cover picture": "无封面",
    "Date added": "添加时间",
    "Date updated": "更新时间",
    "Last read": "最近阅读",
    "Added on {date}": "添加于 {date}",
    "Updated on {date}": "更新于 {date}",
    "Last read on {date}": "上次阅读 {date}",
    "Read": "阅读",
    "Continue · page {page}": "继续阅读 · 第 {page} 页",
    "Edit details…": "编辑信息…",
    "Verify details": "校验信息",
    "Manage files…": "管理文件…",
    "Review recognition ({count})": "核对识别结果（{count}）",
    "Title": "标题",
    "Author": "作者",
    "Status": "状态",
    "Ready": "可阅读",
    "No file": "缺文件",
    "Library “{name}” · {count} comics": "书库「{name}」· {count} 部作品",
    "Library “{name}” · {shown} of {total} comics": "书库「{name}」· {shown} 部作品（共 {total} 部）",
    "Tags": "标签",
    "Tags ({count})": "标签（{count}）",
    "Tags:": "标签：",
    "(no tags)": "（无标签）",
    "Tag": "标签",
    "Comics": "作品数",
    "Clear": "清除",
    "Clear tags": "清除标签",
    "Find a tag:": "查找标签：",
    "Remove this tag from the filter": "不再按这个标签筛选",
    "Show only the comics that have the tags you choose.": "只显示带有所选标签的作品。",
    "Tags filter your library. JMComic results are not filtered.": "标签只筛选本地书库，不筛选 JM 的搜索结果。",
    "Click a tag to show only the comics that have it. With several tags chosen, a comic must have them all.":
        "点一个标签，只显示带这个标签的作品。选了多个标签时，作品要同时带有它们。",
    "No comic in your library has all the chosen tags.": "书库里没有同时带有所选标签的作品。",
    "Nothing in your library matches “{text}” and has all the chosen tags.": "书库里没有和「{text}」匹配、又带有所选标签的作品。",
    "Copied {key}": "已复制 {key}",
    "Cover unavailable": "封面不可用",
    "Copy": "复制",
    "{listed} listed · {archived} in the ZIP": "标注 {listed} 页 · ZIP 内 {archived} 页",
    "Check for updates": "检查更新",
    # Updates
    "This version cannot verify updates. Download new versions from the releases page.":
        "这个版本无法验证更新。请到发布页下载新版本。",
    "JMFolio runs from source here. Update it with git.": "这里是从源码运行的 JMFolio，请用 git 更新。",
    "There are no update packages for this system.": "没有适合这个系统的更新包。",
    "JMFolio.app is directly in Applications. Put it in a JMFolio folder there to update it in the app.":
        "JMFolio.app 直接放在「应用程序」里。把它放进那里的一个 JMFolio 文件夹，就能在应用内更新。",
    "JMFolio cannot write to its program folder ({path}). Download new versions from the releases page.":
        "JMFolio 无法写入程序文件夹（{path}）。请到发布页下载新版本。",
    "The update list is not signed by JMFolio's release key.": "更新列表没有 JMFolio 发布密钥的签名。",
    "The update list could not be read.": "无法读取更新列表。",
    "The update list is in a format this version does not know. Download the new version from the releases page.":
        "这个版本不认识更新列表的格式。请到发布页下载新版本。",
    "Could not reach the releases page: {error}": "连不上发布页：{error}",
    "Version {version} has no package for this system yet.": "{version} 版还没有适合这个系统的安装包。",
    "Download canceled.": "已取消下载。",
    "The downloaded update does not match the update list.": "下载的更新和更新列表不符。",
    "The update could not be downloaded: {error}": "无法下载更新：{error}",
    "The update could not be unpacked.": "无法解开更新包。",
    "{reason}\n\nOpen the releases page?": "{reason}\n\n打开发布页吗？",
    "Installed version: {version}": "当前版本：{version}",
    "Check for updates when JMFolio starts": "启动时检查更新",
    "Restart and update": "立即重启更新",
    "Check again": "重新检查",
    "Releases page": "发布页",
    "Checking for updates…": "正在检查更新…",
    "Downloading JMFolio {version}… {done} of {total} MB": "正在下载 JMFolio {version}… {done} / {total} MB",
    "JMFolio {version} is downloaded. Restart to update, or keep working: it installs the next time JMFolio starts.":
        "JMFolio {version} 已下载。可以立即重启更新，也可以继续使用，下次启动时自动安装。",
    "Could not check for updates: {error}": "无法检查更新：{error}",
    "JMFolio is up to date.": "JMFolio 已是最新版本。",
    "JMFolio {version} is ready. It installs the next time JMFolio starts; Check for updates can restart now.":
        "JMFolio {version} 已准备好，下次启动时安装；也可以在「检查更新」里立即重启更新。",
    "Wait for the current import to finish, then restart to update.": "请等当前导入完成，再重启更新。",
    "Could not update": "无法更新",
    "Updated to JMFolio {version}": "已更新到 JMFolio {version}",
    "Version {version}": "版本 {version}",
    "Unexpected error": "意外错误",
    "Details were saved to {path}": "详细信息已保存到 {path}",
    # Libraries
    "Choose or create a JMFolio library folder": "选择或新建 JMFolio 书库文件夹",
    "Create library": "新建书库",
    "Create a new library in this folder?\n{folder}\n\nFiles already in it are left as they are.":
        "在这个文件夹新建书库？\n{folder}\n\n里面已有的文件不会被改动。",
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
    "Switch library": "切换书库",
    "This library is already open. To switch, choose another folder.": "这个书库已经打开。要切换请选择别的文件夹。",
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
    "Import preview": "导入预览",
    "File": "文件",
    "Recognized": "识别结果",
    "Reading…": "正在识别…",
    "Ready to import": "可导入",
    "JM number needed: double-click to enter": "缺车牌号，双击填写",
    "Already in the library": "书库里已有这个版本",
    "Damaged file: {reason}": "文件损坏：{reason}",
    "Unsupported format": "不支持的格式",
    "No ZIP or Excel catalog directly in this folder": "这个文件夹里直接放着的没有 ZIP 或 Excel 目录",
    "Waiting to import": "等待导入",
    "Importing…": "正在导入…",
    "Imported": "已导入",
    "Imported · {note}": "已导入 · {note}",
    "Import failed: {reason}": "导入失败：{reason}",
    "Skipped": "已跳过",
    "Excel · {count} rows": "Excel · {count} 条",
    "ZIP · {pages} pages": "ZIP · {pages} 页",
    "Screenshot · {title}": "截图 · {title}",
    "Screenshot": "截图",
    "Select all": "全选",
    "Select none": "全不选",
    "Add files…": "添加文件…",
    "Import selected ({count})": "导入所选（{count}）",
    "Close": "关闭",
    "Which JM number is this file?\n{name}": "这个文件是哪个车牌号？\n{name}",
    "Imported {count} file(s)": "已导入 {count} 个文件",
    "Catalog files": "可导入的文件",
    "All files": "所有文件",
    "Importing {name}…": "正在导入 {name}…",
    "clipboard screenshot": "剪贴板截图",
    "Processed {count} file(s) · {visible} comics shown": "已处理 {count} 个文件 · 当前显示 {visible} 部作品",
    "Import report": "导入报告",
    "No comic pages found": "没有找到漫画页面",
    "Password-protected ZIP": "ZIP 文件有密码保护",
    "Duplicate page paths": "页面路径重复",
    "Page exceeds 128 MB": "页面超过 128 MB",
    "Choose a ZIP, XLSX, PNG, JPEG or WebP file": "请选择 ZIP、XLSX、PNG、JPEG 或 WebP 文件",
    "Confirm JM number": "确认车牌号",
    "Which JM number is this ZIP?\n{name}": "这个 ZIP 是哪个车牌号？\n{name}",
    "A JM number is digits only, such as 350234 or JM350234.": "车牌号只能是数字，例如 350234 或 JM350234。",
    "The first page did not decode. The other pages can still be opened.": "第一页无法解码，其他页面仍可打开。",
    "{key} cover could not be imported: {error}": "{key} 的封面无法导入：{error}",
    "This ZIP changed after preview. Close the preview and add the file again.":
        "预览后 ZIP 已更改。请关闭预览，重新添加这个文件。",
    "The workbook needs a JM number column and at least one row with a JM number": "工作簿需要有「车牌号」（或 JM号、JM number）列，并且至少有一行带车牌号",
    # Screenshots and OCR
    "There is no picture on the clipboard. Copy a listing screenshot first, then click Recognize screenshot. "
    "You can also press {shortcut} in the main window.":
        "剪贴板里没有图片。先复制一张作品页截图，再点「识别截图」，也可以在主窗口按 {shortcut}。",
    "JMFolio is importing. Try again when it finishes.": "JMFolio 正在导入，完成后再试。",
    "Pasting screenshots on Linux needs wl-clipboard (Wayland) or xclip (X11). "
    "Install one of them with your package manager.":
        "在 Linux 上粘贴截图需要 wl-clipboard（Wayland）或 xclip（X11），请用软件包管理器安装其中一个。",
    "Added {key}": "已收录 {key}",
    "recognition to review": "有识别结果待核对",
    "Screenshot import canceled": "已取消导入截图",
    "Screenshot could not be imported": "截图无法导入",
    "{reason}\nJM number (JM is optional):": "{reason}\n车牌号（可省略 JM）：",
    "The file name and the screenshot show different JM numbers.": "文件名和截图里的车牌号不一致。",
    "Confirm the JM number for {name}.": "请确认 {name} 的车牌号。",
    "JMFolio could not tell which JM number this is.": "JMFolio 无法确定是哪个车牌号。",
    "Verify screenshot": "核对截图",
    "The screenshot shows {numbers}. Does it belong to {key}?": "截图里识别出 {numbers}。它属于 {key} 吗？",
    "Choose the cover": "选择封面",
    "Replace the cover for {key}?": "替换 {key} 的封面？",
    "Replace cover": "替换封面",
    "Keep current cover": "保留当前封面",
    "Drag a rectangle around the cover first.": "请先拖动鼠标框出封面。",
    "Adjust the rectangle by dragging over the full cover.": "拖动鼠标框住完整的封面，即可调整选框。",
    "Use as cover": "用作封面",
    "No cover": "不要封面",
    # Verify details
    "Verify the details of the {count} selected comics?\n\nTheir titles, authors, tags, covers and other details "
    "are replaced with what JMComic has; a comic JMComic does not give is updated from its saved screenshot. "
    "Notes and reading progress stay as they are.":
        "校验所选 {count} 部作品的信息？\n\n它们的标题、作者、标签、封面等信息会替换成 JM 上的；JM 取不到的作品按保存的截图更新。"
        "笔记和阅读进度不变。",
    "Verifying the details of {count} comics · see the task list": "正在校验 {count} 部作品的信息，进度见任务列表",
    "Verifying the details of {key} · see the task list": "正在校验 {key} 的信息，进度见任务列表",
    "Verify selected details ({count})": "校验所选信息（{count}）",
    "Getting the details from JMComic…": "正在从 JM 获取信息…",
    "Recognizing the screenshot…": "正在识别截图…",
    "Canceled · the details are as they were": "已取消，信息没有变化",
    "Updated from JMComic: {fields}": "按 JM 更新：{fields}",
    "No changes · the details match JMComic": "没有变化，信息已和 JM 一致",
    "{reason} · updated from the screenshot: {fields}": "{reason}，按截图更新：{fields}",
    "{reason} · the screenshot gives nothing new": "{reason}，截图里没有新的信息",
    "{reason}, and {problem} · the details are as they were": "{reason}，{problem}，信息没有变化",
    "{count} to review": "{count} 项待核对",
    "Screenshots only": "只按截图",
    "Could not verify the details: {error}": "无法校验信息：{error}",
    "JMComic has no such comic, or it needs a login": "JM 查不到，或需要登录",
    "JMComic has no such comic for this account": "JM 查不到或当前账号不可见",
    "JM features are not available": "JM 功能不可用",
    "JMComic did not respond": "JM 没有响应",
    "JMComic could not be reached": "连不上 JM",
    "this comic has no saved screenshot": "这部作品没有保存的截图",
    "the saved screenshot shows {numbers}": "保存的截图上是 {numbers}",
    "replaced; the old one is in Recently Deleted": "已替换，旧封面在最近删除里",
    "added": "已添加",
    "{field}: {old} → {new}": "{field}：{old} → {new}",
    "{field}: {new}": "{field}：{new}",
    "、": "、",
    "Cancel this check": "取消校验",
    "Verify from screenshots only": "只按截图校验",
    "Task in progress": "还有任务",
    "{key} still has a task running or waiting. Cancel it in the task list first.": "{key} 还有任务在进行或等待，请先在任务列表里取消。",
    "{keys} still have tasks running or waiting. Cancel them in the task list first.": "{keys} 还有任务在进行或等待，请先在任务列表里取消。",
    "Screenshot unavailable": "截图不可用",
    "Review recognition · {key}": "核对识别结果 · {key}",
    "Saved: {value}": "已保存：{value}",
    "Suggested value (editable)": "建议值（可修改）",
    "Tag coverage · saved: {value}": "标签完整度 · 已保存：{value}",
    "Apply this value": "应用此值",
    "Keep saved values": "保留现有内容",
    "Later": "稍后",
    "Apply selected": "应用所选",
    "Kept the saved details of {key}": "已保留 {key} 的现有信息",
    "Choose a field": "请选择字段",
    "Select Apply on each field you want to change.": "请在每个要修改的字段上勾选「应用此值」。",
    "Enter a value": "请输入内容",
    "Enter the text from the screenshot for each selected field.": "请为每个勾选的字段填写截图中的文字。",
    "Details changed": "信息已变更",
    "Open Review recognition again to see the latest values.": "请重新打开「核对识别结果」查看最新内容。",
    "Could not save the changes": "无法保存修改",
    "Updated the details of {key}": "已更新 {key} 的作品信息",
    "The author readings differ or a name could not be verified.": "作者的两次识别结果不一致，或有名字无法确认。",
    "Suggested from the title.": "根据标题推测。",
    "The author text could not be read.": "无法识别作者文字。",
    "unreadable chip": "有标签无法识别",
    "unmatched text": "有文字未对上标签",
    "tag boundaries could not be verified": "无法确认标签边界",
    "Check the tag crop ({note}).": "请核对标签截图（{note}）。",
    "The tag readings differ.": "标签的两次识别结果不一致。",
    "Multiple tag sections were found. Check the listing.": "找到多处标签区域，请核对作品页。",
    "Confirm the JM number for this screenshot.": "请确认这张截图的车牌号。",
    "JMFolio could not read this screenshot.": "无法识别这张截图。",
    "Text recognition is unavailable in this copy of JMFolio. Download it again from the releases page.": "这份 JMFolio 无法使用文字识别。请从发布页重新下载。",
    "Text recognition is unavailable. Run Start JMFolio.cmd to install it.": "文字识别不可用。请运行 Start JMFolio.cmd 安装。",
    "Partial": "部分",
    "All shown": "页面所示全部",
    "Full": "完整",
    # Editing, exporting and deleting
    "Edit details · {key}": "编辑信息 · {key}",
    "Save changes": "保存修改",
    "Comic catalog.xlsx": "漫画目录.xlsx",
    "Catalog": "目录",
    "Export failed": "导出失败",
    "Exported {name}": "已导出 {name}",
    "Close its reader window before moving it to Recently Deleted.": "请先关闭它的阅读窗口，再移到最近删除。",
    "JMFolio kept the comic. Its files are in {path}.": "JMFolio 保留了这部作品，它的文件在 {path}。",
    # Recently Deleted
    "Recently Deleted…": "最近删除…",
    # The task list
    "Task list…": "任务列表…",
    "Task list": "任务列表",
    "Task": "操作",
    "Comic or file": "作品或文件",
    "No tasks yet.": "还没有任务。",
    "Only unfinished and failed": "只看未完成和失败的",
    "Cancel selected": "取消所选",
    "Retry selected": "重试所选",
    "Clear finished": "清除已结束的",
    "Download": "下载",
    "Done": "已完成",
    "{problem}: {reason}": "{problem}：{reason}",
    "Details: {error}": "详细信息：{error}",
    "{count} tasks selected": "选中了 {count} 个任务",
    "Tasks: {summary}": "任务：{summary}",
    ", ": "，",
    "{count} running": "{count} 个进行中",
    "{count} waiting": "{count} 个等待",
    "{count} failed": "{count} 个出错",
    "{count} finished": "{count} 个已完成",
    "{count} canceled": "{count} 个已取消",
    "Waiting tasks do not start: {reason}": "等待中的任务已暂停：{reason}",
    "Tasks paused: {error} · Retry in the task list continues them": "任务已暂停：{error} · 在任务列表里点「重试」继续",
    "Tasks in progress": "还有任务",
    "{count} tasks are still running or waiting. Cancel them and continue?": "还有 {count} 个任务在进行或等待。取消它们并继续吗？",
    "Recently Deleted": "最近删除",
    "Item": "项目",
    "Kind": "类型",
    "Deleted on": "删除日期",
    "Comic": "作品",
    "Edition": "版本",
    "Recently Deleted is empty.": "最近删除里没有东西。",
    "Restore": "还原",
    "Select what to restore first": "先选中要还原的项目",
    "Could not restore": "无法还原",
    "Restored {name}": "已还原「{name}」",
    "Restored {count} items": "已还原 {count} 项",
    "Delete permanently…": "彻底删除…",
    "Delete permanently": "彻底删除",
    "Select what to delete first": "先选中要彻底删除的项目",
    "Delete {name} permanently?\n\nIt is removed from the disk and cannot be restored.":
        "彻底删除「{name}」？\n\n它将从磁盘删除，无法还原。",
    "Delete these {count} items permanently?\n{names}\n\nThey are removed from the disk and cannot be restored.":
        "彻底删除这 {count} 项？\n{names}\n\n它们将从磁盘删除，无法还原。",
    "Could not delete": "无法删除",
    "Deleted {name} permanently": "已彻底删除「{name}」",
    "Deleted {count} items permanently": "已彻底删除 {count} 项",
    "{count} could not be deleted": "{count} 项没能删除",
    # Managing files
    "Comic is open": "作品正在阅读",
    "Close the reader of {key} first, then manage its files.": "请先关闭 {key} 的阅读窗口，再管理它的文件。",
    "Manage files · {key}": "管理文件 · {key}",
    "Details": "信息",
    "Modified": "修改日期",
    "Editions ({count})": "版本（{count}）",
    "{pages} pages · {size}": "{pages} 页 · {size}",
    "ZIP missing": "找不到 ZIP",
    "Cover": "封面",
    "No cover yet": "还没有封面",
    "Screenshots ({count})": "截图（{count}）",
    "the cover": "封面",
    "Rename…": "改名…",
    "Move…": "移动…",
    "Replace…": "替换…",
    "Move to Recently Deleted": "移到最近删除",
    "Reading the new ZIP. Please wait.": "正在读取新的 ZIP，请稍候。",
    "Select a file first": "先选中一个文件",
    "Only an edition's ZIP can be renamed": "只有版本的 ZIP 可以改名",
    "A cover stays with its comic. Use Replace… to change it.": "封面不能移到别的作品。要换封面请用「替换…」。",
    "The ZIP is missing. Import the same ZIP again to restore it.": "找不到这个 ZIP。重新导入同一个 ZIP 即可恢复。",
    "To use another screenshot, copy it and click Recognize screenshot": "要换一张截图，请复制它后点「识别截图」",
    "This comic has no cover": "这部作品没有封面",
    "Rename edition": "版本改名",
    "New name for {name}:": "「{name}」的新名字：",
    "Could not rename": "无法改名",
    "Renamed to {name}": "已改名为「{name}」",
    "Move to another comic": "移到别的作品",
    "Move {name} to which JM number?": "把「{name}」移到哪个车牌号？",
    "{key} is not in your library yet. Add it and move the file there?": "书库里还没有 {key}。要新建它并把文件移过去吗？",
    "Could not move the file": "无法移动文件",
    "Moved {name} to {key}": "已把「{name}」移到 {key}",
    "Choose a cover image": "选择封面图片",
    "Images": "图片",
    "Could not use this image": "无法使用这张图片",
    "Could not replace the cover": "无法替换封面",
    "Replaced the cover. The old one is in Recently Deleted.": "已替换封面，旧封面在最近删除里。",
    "Added a cover": "已添加封面",
    "Choose the new ZIP": "选择新的 ZIP",
    "Reading {name}…": "正在读取「{name}」…",
    "Could not use this ZIP": "无法使用这个 ZIP",
    "Could not replace the edition": "无法替换版本",
    "Replaced the edition. The old ZIP is in Recently Deleted.": "已替换版本，旧 ZIP 在最近删除里。",
    "Move {name} to Recently Deleted?\n\nYou can restore it later from Library → Recently Deleted.":
        "把「{name}」移到最近删除？\n\n之后可以在「书库 → 最近删除」里还原。",
    "Could not move to Recently Deleted": "无法移到最近删除",
    "Moved {name} to Recently Deleted": "已把「{name}」移到最近删除",
    "Enter a name for the ZIP.": "请输入 ZIP 的名字。",
    "A file name can't contain {characters}": "文件名不能包含 {characters}",
    "{name} can't be used as a file name. Choose another name.": "「{name}」不能用作文件名，请换一个名字。",
    "This edition is no longer in the library.": "这个版本已经不在书库里了。",
    "This edition's ZIP is missing. Import the same ZIP again first.": "找不到这个版本的 ZIP。请先重新导入同一个 ZIP。",
    "This comic already has a file named {name}.": "这部作品已经有名为「{name}」的文件。",
    "{name} is no longer in this comic's folder.": "「{name}」已经不在这部作品的文件夹里了。",
    "{key} already has this edition.": "{key} 已经有这个版本。",
    "{key} already has this screenshot.": "{key} 已经有这张截图。",
    "{key} is no longer in the library.": "{key} 已经不在书库里了。",
    "{key} has no cover.": "{key} 没有封面。",
    "JMFolio kept the file. It is in {path}.": "JMFolio 保留了这个文件，它在 {path}。",
    "This is the ZIP the edition already has.": "这就是这个版本现在的 ZIP。",
    "{key} already has this ZIP as another edition.": "{key} 的另一个版本已经是这个 ZIP。",
    "JMFolio can't restore this item.": "JMFolio 无法还原这一项。",
    "JMFolio can't delete this item.": "JMFolio 无法删除这一项。",
    "{name} is in use by another program. Close it there, then try again.": "「{name}」正被别的程序使用。请在那里关闭它，再重试。",
    "A file of this item is in use by another program. Close it there, then try again.": "这一项里有文件正被别的程序使用。请在那里关闭它，再重试。",
    "The ZIP at {path} has different contents. Move it aside before restoring.":
        "{path} 里的 ZIP 内容不同。请先移走该文件，再还原。",
    # Reading
    "No ZIP yet": "还没有 ZIP",
    "There is no ZIP for this comic yet. Click Download to library on the right to download it from JMComic. "
    "If you already have its ZIP, drag it into the window or click Import ZIP….":
        "这部作品还没有 ZIP。点右侧的「下载到书库」可以直接从 JM 下载。已经有 ZIP 的话，把它拖进窗口，或点「导入 ZIP…」。",
    "There is no ZIP for this comic yet. Click Download to library on the right to download it from JMComic. "
    "If you already have its ZIP, click Import ZIP….":
        "这部作品还没有 ZIP。点右侧的「下载到书库」可以直接从 JM 下载。已经有 ZIP 的话，点「导入 ZIP…」添加。",
    "Still downloading": "还在下载",
    "{key} is still downloading. You can read it when the download has finished.": "{key} 还在下载，下载完成后就可以阅读。",
    "Choose edition": "选择版本",
    "{number}. {edition} · {pages} pages": "{number}. {edition} · {pages} 页",
    "ZIP not found": "找不到 ZIP",
    "This edition's ZIP is missing; it may have been moved or deleted. Import the same ZIP again to restore it. Your reading position is kept.": "找不到这个版本的 ZIP，可能被移走或删除了。重新导入同一个 ZIP 即可恢复，阅读进度还在。",
    "No pages": "没有页面",
    "Reimport this archive to rebuild its page list.": "请重新导入这个压缩包以重建页面列表。",
    "Previous": "上一页",
    "Next": "下一页",
    "First": "首页",
    "Last": "末页",
    "Enter a page from 1 to {total}": "请输入 1 到 {total} 之间的页码",
    "Single page": "单页",
    "Scroll": "连续滚动",
    "Zoom": "缩放",
    "Fit to window": "适应窗口",
    "Full screen": "全屏",
    "Exit full screen": "退出全屏",
    "Read online": "在线阅读",
    "{title} · reading online": "{title} · 在线阅读",
    "Reading online · not in your library": "在线阅读，未入库",
    "Opening {key} to read online…": "正在打开 {key}，准备在线阅读…",
    "Could not open {key} to read online": "没能打开 {key}",
    "Reading {key} online. It is not in your library.": "正在在线阅读 {key}，它没有入库。",
    "Could not read online": "无法在线阅读",
    "{key} has no pages to read.": "{key} 没有可读的页面。",
    "Log in to JMComic and try again?": "登录 JM 账号后重试？",
    "The site did not respond": "网站没有响应",
    "Click here to try again": "点这里重试",
    "The later chapters could not be counted: {reason} Click here to try again.": "后面章节的页数没能读到：{reason} 点这里重试。",
    "Page could not open\n{error}": "页面无法打开\n{error}",
    "Loading page {page}…": "正在加载第 {page} 页…",
    "Page {page} could not open": "第 {page} 页无法打开",
    # JM: search, downloads, login and the connection test
    "Back to library": "返回书库",
    "More results": "更多结果",
    "Search JMComic for “{text}”": "到 JM 搜索「{text}」",
    "Searching JMComic for “{text}”…": "正在 JM 搜索「{text}」…",
    "JMComic results for “{text}”: {shown} of {total}": "JM 搜索结果「{text}」：显示 {shown} 个，共 {total} 个",
    "JMComic search": "JM 搜索结果",
    "Nothing on JMComic matches “{text}”.": "JM 上没有和「{text}」匹配的作品。",
    "Type a JM number or keywords, then press Enter or click Search JMComic.": "输入车牌号或关键字，按回车或点「搜索 JM」。",
    "Newest": "最新",
    "Most liked": "最多点赞",
    "Most viewed": "最多观看",
    "Most pictures": "最多图片",
    "Likes {count}": "点赞 {count}",
    "Views {count}": "观看 {count}",
    "On JMComic": "未入库",
    "In library": "已在书库",
    "Show in library": "在书库中查看",
    "Download and add": "下载并添加",
    "Download to library": "下载到书库",
    "Import ZIP…": "导入 ZIP…",
    "Choose the ZIP of {key}": "选择 {key} 的 ZIP",
    "Try again": "重试",
    "Cancel this download": "取消下载",
    "Loading details…": "正在读取详情…",
    "Loading the cover…": "正在加载封面…",
    "Cover unavailable for now": "封面暂不可用",
    "Chapters": "章节",
    "There is no ZIP for this comic yet.": "还没有这部作品的 ZIP。",
    "The ZIP is missing from the library folder.": "书库文件夹里找不到这部作品的 ZIP。",
    "Downloading…": "下载中…",
    "Waiting to download": "等待下载",
    "Download failed": "下载失败",
    "Download failed: {error}": "下载失败：{error}",
    "Waiting, number {position} in line": "等待中，第 {position} 位",
    "Canceling…": "正在取消…",
    "Reading the comic's details…": "正在获取作品信息…",
    "Waiting for page 1 ({seconds} s)": "正在等待第 1 页（已等 {seconds} 秒）",
    "Downloaded {pages} of {total} pages": "已下载 {pages}/{total} 页",
    "Downloaded {pages} pages": "已下载 {pages} 页",
    "Packing the pages…": "正在打包…",
    "Added to the library": "已入库",
    "Canceled · removed the {pages} downloaded pages": "已取消，已清理下载的 {pages} 页",
    "Canceled · temporary files are still in {path}": "已取消，但临时文件没能清理，还在 {path}",
    ". Nothing was added to the library; downloading again starts from the beginning.": "，本次未入库。重新下载将从头开始。",
    "The comic does not exist, or only logged-in accounts can see it": "作品不存在，或需要登录才能看到",
    "The comic does not exist, or this account cannot see it": "作品不存在或当前账号不可见",
    "Received {received} of {total} pages, then the site stopped responding": "已收到 {received}/{total} 页，之后网站没有响应",
    "Received {received} pages, then the site stopped responding": "已收到 {received} 页，之后网站没有响应",
    "Received {received} of {total} pages; the others did not download, and the reason is not known":
        "已收到 {received}/{total} 页，部分页面未下载，原因未确认",
    "Received {received} pages; the others did not download, and the reason is not known": "已收到 {received} 页，部分页面未下载，原因未确认",
    "The site did not respond while reading the comic's details": "获取作品信息时网站没有响应",
    "The site did not respond while reading the page list": "读取页面列表时网站没有响应",
    "The site did not respond while waiting for page 1": "等待第 1 页时网站没有响应",
    "Log in and try again": "登录后重试",
    "Downloads finished: {added} added, {failed} failed, {cancelled} canceled": "下载结束：入库 {added} 部，失败 {failed} 部，取消 {cancelled} 部",
    "Failed: {keys}": "失败：{keys}",
    "Queued {count} downloads · skipped {readable} that can be read and {queued} already queued":
        "已加入 {count} 个下载 · 跳过 {readable} 部可阅读的、{queued} 部已在队列里的",
    "Stopping the download…": "正在停止下载…",
    "Close the reader windows of {keys} first.": "请先关闭 {keys} 的阅读窗口。",
    "{count} comics selected": "选中了 {count} 部作品",
    "{readable} can be read · {missing} without a ZIP · {queued} downloading or waiting":
        "{readable} 部可阅读 · {missing} 部缺 ZIP · {queued} 部在下载或等待",
    "Download the missing ones ({count})": "下载所选缺失作品（{count}）",
    "Export selected to Excel…": "导出所选到 Excel…",
    "Move selected to Recently Deleted": "所选移到最近删除",
    "Move {count} comics to Recently Deleted?\n{keys}\n\nYou can restore them later from Library → Recently Deleted.":
        "把 {count} 部作品移到最近删除？\n{keys}\n\n之后可以在「书库 → 最近删除」里还原。",
    "Moved {count} comics to Recently Deleted": "已把 {count} 部作品移到最近删除",
    "{count} could not be moved": "{count} 部没能移动",
    "Log in to JMComic…": "登录 JM 账号…",
    "Log in to JMComic": "登录 JM 账号",
    "Log out of JMComic ({name})": "退出 JM 登录（{name}）",
    "Account": "账号",
    "Password": "密码",
    "Log in": "登录",
    "Logging in…": "正在登录…",
    "Enter the account name and the password.": "请输入账号和密码。",
    "The password is sent to JMComic only. JMFolio keeps the login until it closes and saves neither.":
        "密码只发给 JM 验证。登录只保留到 JMFolio 关闭，账号和密码都不会保存。",
    "Logged in to JMComic as {name}": "已用 {name} 登录 JM",
    "Logged out of JMComic": "已退出 JM 登录",
    "The account name or password was not accepted.": "账号或密码不正确。",
    "JMComic has no comic with this JM number, or only logged-in accounts can see it.":
        "JM 上没有这个车牌号，或者只有登录账号才能看到。",
    "JMComic has no comic with this JM number, or this account may not see it.": "JM 上没有这个车牌号，或者当前账号无权查看。",
    "Could not reach the site. Check the network and try again.": "连不上网站，请检查网络后重试。",
    "Some pages could not be downloaded. Try again later.": "有些页面没能下载，请稍后重试。",
    "Canceled": "已取消",
    "JM features need the jmcomic package, which could not be loaded: {reason}": "JM 功能需要 jmcomic 组件，但它没能加载：{reason}",
    "Test connection…": "测试连接…",
    "Test JMComic connection…": "测试 JM 连接…",
    "Test connection": "测试连接",
    "Test this comic's connection": "测试本书连接",
    "Catalog service": "目录服务",
    "Comic images": "漫画图片",
    "Not tested": "未测试",
    "Not tested · select one comic to test its images": "未测试 · 选中一部作品可以测试它的图片",
    "Testing…": "正在测试…",
    "The catalog is reachable": "目录可访问",
    "Images of {key} can be loaded": "{key} 的图片可以读取",
    "Last test: {time}": "最近一次测试：{time}",
    "JMFolio now uses JM component {version}": "JMFolio 已改用 JM 组件 {version}",
    "JM component {version} did not load, so JMFolio keeps the one it had.": "JM 组件 {version} 没能加载，JMFolio 继续用原来的。",
    "JM component {version} is ready. JMFolio uses it once you log out of JMComic, or the next time it starts.":
        "JM 组件 {version} 已准备好，退出 JM 登录后或下次启动时开始使用。",
    "JM component: {version}": "JM 组件：{version}",
    "JM component: {version} (built in)": "JM 组件：{version}（内置）",
    "Could not update the JM component: {error}": "无法更新 JM 组件：{error}",
    "The JM component could not be installed: {error}": "无法安装 JM 组件：{error}",
    # Dialogs
    "OK": "确定",
    "Cancel": "取消",
    "Enter a whole number.": "请输入整数。",
    "Enter a number from {minimum} to {maximum}.": "请输入 {minimum} 到 {maximum} 之间的数字。",
}
