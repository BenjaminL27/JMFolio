# JMFolio

*记得车牌号，就能找到。* · [English](#english)

JMFolio 是一个本地JMcomic书库：给电脑里的本本 ZIP 一个能搜索的家，导入导出 Excel 目录，粘贴作品页截图在本机识别信息，并记住每个版本读到哪一页。界面支持简体中文和英文，Windows、macOS、Linux 都能用。

## 下载

在[发布页](https://github.com/BenjaminL27/JMFolio/releases)下载对应系统的压缩包，解压即可使用，不用安装 Python。

| 系统 | 文件 | 启动 |
| --- | --- | --- |
| Windows 10 及以上，64 位 | `JMFolio-版本号-windows-x64.zip` | 解压后运行 `JMFolio\JMFolio.exe` |
| macOS 15 及以上，Apple 芯片 | `JMFolio-版本号-macos-arm64.zip` | 解压后打开 `JMFolio.app` |
| macOS 15 及以上，Intel | `JMFolio-版本号-macos-x86_64.zip` | 同上 |
| Linux x64（glibc 2.39 及以上，如 Ubuntu 24.04、Debian 13） | `JMFolio-版本号-linux-x64.tar.gz` | 解压后运行 `JMFolio/JMFolio` |

**第一次运行**：JMFolio 没有做代码签名，系统会拦一下。

- Windows：出现「Windows 已保护你的电脑」时，点「更多信息」，再点「仍要运行」。
- macOS：先把 `JMFolio.app` 放进一个你自己建的文件夹（例如「文稿」里的「JMFolio」），再打开。被拦截后，到「系统设置 → 隐私与安全性」，在页面下方点「仍要打开」并确认。直接在「下载」里运行时，系统可能把它放在只读位置，或者它放在「应用程序」文件夹里时，JMFolio 每次启动都会问书库在哪里。
- Linux：粘贴截图需要 `wl-clipboard`（Wayland）或 `xclip`（X11），用软件包管理器安装其中一个即可。

## 书库

第一次启动时选一个文件夹作为书库；它还不是书库时，确认后会在那里新建。数据库、漫画副本、封面、截图、阅读进度和设置都保存在书库里，原始文件留在原处。JMFolio 会在程序文件夹里记下上次的书库（`.folio-library`），下次直接打开；点「切换书库」可以换到另一个书库。同一个书库同时只能在一个窗口里打开。

JMFolio 只在书库和程序文件夹里留下文件，用完的临时文件会删掉。所以删掉程序文件夹就能完整卸载；书库是你的数据，留不留由你决定。要备份书库和阅读进度，关闭 JMFolio 后复制整个书库文件夹。

## 使用

- **导入**：点「导入文件」添加 ZIP、Excel 目录或作品页截图（PNG、JPEG、WebP），也可以把文件放进书库的 `Inbox` 文件夹，再点「扫描 Inbox」。文件名里有编号的 ZIP 会自动匹配，否则 JMFolio 会问 JM 号。同一编号的不同 ZIP 作为不同版本保存。
- **粘贴截图**：复制一张能看到标题、JM 号和详情的作品页截图，在主窗口按 Ctrl+V（macOS 为 Command+V）或点「粘贴截图」。JMFolio 在本机识别文字（包含日文、繁体中文和英文的识别数据，不联网），补全对应条目，能认出版面时会裁剪封面。已有的内容不会被覆盖；识别结果和现有内容不一致时，选中条目后点「核对识别结果」逐项确认。「重新识别截图」会对已保存的截图再识别一次，不会自动改动信息。
- **搜索**：按标题、作者、标签或 JM 号搜索。点表头排序，再点一次反向。点第一列的 JM 号可以复制。
- **阅读**：选中条目后点「打开 / 续读」。阅读器有「单页」和「连续」两种模式，切换时停在同一页。单页模式下滚轮、触控板或点击页面左右半边翻页；连续模式下用滚轮、触控板、滚动条或 Page Up / Page Down 滚动。←/→ 和「上一页 / 下一页」按页移动，Home / End 到开头和结尾，「跳到页」输入页码，空格前进一页或一屏。Ctrl+加号 / 减号（macOS 为 Command）或 Ctrl+滚轮缩放，Ctrl+0 还原；放大后可拖动页面。F11 全屏，Esc 退出全屏。每个版本的阅读进度会自动保存。
- **导出 Excel**：生成带封面缩略图和筛选的工作簿。表头跟随界面语言，导入时中英文表头都认，旧版本导出的表格也能导入。
- **删除条目**：选中后点「删除条目」或按 Delete，确认后条目的信息和库内文件会移到书库里的 `Recently Deleted` 文件夹。先关闭它的阅读窗口。
- **语言**：在窗口右下角选择「中文」或「English」，窗口会重新打开。选择保存在书库里。
- **发现**：「发现」会按你的关键词给 xkcd 的公开订阅排序。只在你打开它或到了你设定的检查时间时联网，不会发送书库或关键词。其他功能都离线工作。

## 更新

点「检查更新」会打开发布页。下载新版本，解压到一个新文件夹。把旧程序文件夹里的 `.folio-library` 复制到新文件夹，新版本就会直接打开原来的书库；不复制的话，启动时再选一次书库即可。确认新版本没问题后，删掉旧的程序文件夹。

## 许可

JMFolio 使用 [MIT 许可证](LICENSE)。发行包里的 `licenses` 文件夹（macOS 在 `JMFolio.app/Contents/Resources/licenses`）列出了随附的第三方软件和它们的许可证，见其中的 `THIRD-PARTY-NOTICES.txt`。识别用的语言数据使用 [Apache 2.0 许可证](tessdata/LICENSE.txt)，另见[附加声明](tessdata/NOTICE.txt)。

## 从源码运行

适合开发者。Windows 上安装 64 位 Python 3.10 及以上（带 Tk 和 `py` 启动器），然后运行 `Start JMFolio.cmd`：它会在项目文件夹里建 `.venv` 并安装依赖，第一次需要联网。其他系统：

```sh
python3 -m venv .venv
.venv/bin/pip install Pillow openpyxl tesserocr
.venv/bin/python folio.py
```

测试：`python -m unittest discover -s tests`。打包：安装 `pyinstaller` 后运行 `pyinstaller --noconfirm JMFolio.spec`，结果在 `dist/`。推送 `vX.Y.Z` 标签时，GitHub Actions 会构建四个发行包并创建 Release 草稿。

---

## English

*For when you remember the number.*

JMFolio is a local comic library. Give the comic ZIPs on your computer a searchable home, import and export your Excel catalog, paste a listing screenshot to fill in details with on-device text recognition, and pick up each edition on the page you left off. The interface is available in English and Simplified Chinese on Windows, macOS and Linux.

### Download

Get the package for your system from the [releases page](https://github.com/BenjaminL27/JMFolio/releases) and extract it. Python is not required.

| System | File | Start |
| --- | --- | --- |
| Windows 10 or later, 64-bit | `JMFolio-version-windows-x64.zip` | Run `JMFolio\JMFolio.exe` |
| macOS 15 or later, Apple silicon | `JMFolio-version-macos-arm64.zip` | Open `JMFolio.app` |
| macOS 15 or later, Intel | `JMFolio-version-macos-x86_64.zip` | Same as above |
| Linux x64 (glibc 2.39 or later, such as Ubuntu 24.04 or Debian 13) | `JMFolio-version-linux-x64.tar.gz` | Run `JMFolio/JMFolio` |

**First start.** JMFolio is not code-signed, so the system asks first.

- Windows: when "Windows protected your PC" appears, click **More info**, then **Run anyway**.
- macOS: move `JMFolio.app` into a folder of its own first (for example, a "JMFolio" folder in Documents), then open it. When macOS blocks it, open **System Settings → Privacy & Security** and click **Open Anyway** near the bottom. If you run it straight from Downloads, macOS may run it from a read-only location, and from the Applications folder JMFolio cannot remember the library, so it asks for it at every start.
- Linux: pasting screenshots needs `wl-clipboard` (Wayland) or `xclip` (X11). Install one with your package manager.

### Your library

On first start, choose a folder for your library; if it is not a library yet, JMFolio creates one there after you confirm. The database, comic copies, covers, screenshots, reading progress and settings all stay in the library, and your original files stay where they are. JMFolio remembers the last library in `.folio-library` in its program folder; **Switch library** opens another one. A library can be open in one JMFolio window at a time.

JMFolio writes only to the library and its program folder, and deletes its temporary files after use, so deleting the program folder removes it completely; the library is your data to keep or delete. To back up your collection and reading progress, close JMFolio and copy the whole library folder.

### Using JMFolio

- **Import**: **Import files** adds ZIPs, Excel catalogs or listing screenshots (PNG, JPEG, WebP). You can also put files in the library's `Inbox` folder and click **Scan inbox**. A ZIP named with its number matches automatically; otherwise JMFolio asks for the JM number. Different ZIPs for one number are kept as editions.
- **Paste a screenshot**: copy a listing screenshot showing the title, JM number and details, then press Ctrl+V (Command+V on macOS) in the main window or click **Paste screenshot**. JMFolio reads it on your computer (Japanese, Traditional Chinese and English recognition data are included; nothing is sent online), completes the matching entry and crops the cover when it recognizes the layout. Filled fields are kept. When a reading disagrees with saved values, select the entry and click **Review OCR**. **Recheck screenshot** reads a saved screenshot again without changing anything automatically.
- **Find**: search by title, author, tag or JM number. Click a column heading to sort, again to reverse. Click a JM number in the first column to copy it.
- **Read**: select an entry and click **Open / Resume**. Choose **Single page** or **Continuous**; the page carries over when you switch. In Single page, the wheel, the touchpad or a click on the left or right half turns the page. In Continuous, scroll with the wheel, touchpad, scrollbar or Page Up/Page Down. Left/Right and **Previous**/**Next** move by page, Home and End go to the start and end, **Go to page** jumps to a number, and Space advances one page or one screen. Ctrl+plus/minus (Command on macOS) or Ctrl+wheel zooms and Ctrl+0 resets; drag an enlarged page to pan. F11 toggles full screen and Escape leaves it. The page is saved per edition.
- **Export Excel**: writes a workbook with cover thumbnails and filters. Headers follow the interface language, and importing accepts English or Chinese headers, including workbooks from earlier versions.
- **Delete an entry**: select it and click **Delete entry** or press Delete, then confirm. Its metadata and library files move to `Recently Deleted` in the library. Close its reader first.
- **Language**: choose 中文 or English at the bottom right; the window reopens in that language. The choice is saved in the library.
- **Discover**: ranks the public xkcd feed by your keywords. It goes online only when you open it or when your chosen check is due, and sends no catalog or keyword data. Everything else works offline.

### Updating

**Check for updates** opens the releases page. Extract the new version into a new folder and copy `.folio-library` from the old program folder to open the same library directly, or choose the library once at the first start. Delete the old program folder when you are happy with the new version.

### License

JMFolio is released under the [MIT License](LICENSE). The `licenses` folder in each package (on macOS, `JMFolio.app/Contents/Resources/licenses`) lists the bundled third-party software and their licenses in `THIRD-PARTY-NOTICES.txt`. The OCR language data comes with an [Apache 2.0 license](tessdata/LICENSE.txt) and a [notice](tessdata/NOTICE.txt).

### Running from source

For developers. On Windows, install 64-bit Python 3.10 or newer with Tk and the `py` launcher, then run `Start JMFolio.cmd`; it creates `.venv` in the project folder and installs the dependencies (internet needed the first time). Elsewhere:

```sh
python3 -m venv .venv
.venv/bin/pip install Pillow openpyxl tesserocr
.venv/bin/python folio.py
```

Run the tests with `python -m unittest discover -s tests`. To build a package, install `pyinstaller` and run `pyinstaller --noconfirm JMFolio.spec`; the result is in `dist/`. Pushing a `vX.Y.Z` tag makes GitHub Actions build the four packages and create a draft release.
