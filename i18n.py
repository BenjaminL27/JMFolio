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


def variants(text):
    """The text in every interface language, for reading back what either one wrote."""
    return {text, ZH.get(text, text)}


ZH = {}
