# <img src="assets/JMFolio.png" width="48" height="48" align="center" alt=""> JMFolio

*记得车牌号，就能找到。* · [English](#english)

JMFolio 是一个本地JMcomic书库：给电脑里的本本 ZIP 一个能搜索的家，按车牌号在 JM 上搜索并整本下载入库，导入导出 Excel 目录，粘贴作品页截图在本机识别信息，并记住每个版本读到哪一页。界面支持简体中文和英文，Windows、macOS、Linux 都能用。

## 下载

在[发布页](https://github.com/expldfsh/JM-Folio/releases)下载对应系统的安装包，不用安装 Python。

| 系统 | 文件 | 安装 |
| --- | --- | --- |
| Windows 10 及以上，64 位 | `JMFolio-版本号-windows-x64-setup.exe` | 运行安装程序，选安装位置 |
| macOS 15 及以上，Apple 芯片 | `JMFolio-版本号-macos-arm64.dmg` | 打开后把 JMFolio 文件夹拖到「应用程序」，再打开里面的 JMFolio |
| macOS 15 及以上，Intel | `JMFolio-版本号-macos-x86_64.dmg` | 同上 |
| Linux x64（glibc 2.39 及以上，如 Ubuntu 24.04、Debian 13） | `JMFolio-版本号-linux-x64.tar.gz` | 解压后运行 `JMFolio/JMFolio` |

- **Windows 安装程序**默认装在 `%LOCALAPPDATA%\Programs\JMFolio`，也可以选别的文件夹，不需要管理员权限。可以勾选创建桌面快捷方式和开始菜单快捷方式。除了勾选的快捷方式，只往所选文件夹里写，不写注册表，所以系统「应用」列表里看不到 JMFolio。卸载时运行程序文件夹里的 `unins000.exe`，书库不受影响。不建议装进 Program Files：程序在那里记不住书库，也不能自动更新。
- **macOS** 请拖整个 JMFolio 文件夹，不要只拖 `JMFolio.app`：书库位置和更新都存在这个文件夹里，卸载时把文件夹移到废纸篓即可。
- 想免安装的话，Windows 和 macOS 也有 `.zip`：Windows 解压后运行 `JMFolio\JMFolio.exe`；macOS 把 `JMFolio.app` 放进一个你自己建的文件夹（例如「文稿」里的「JMFolio」）再打开。

**第一次运行**：JMFolio 没有做代码签名，系统会拦一下。

- Windows：运行安装程序或 `JMFolio.exe` 时出现「Windows 已保护你的电脑」，点「更多信息」，再点「仍要运行」。
- macOS：被拦截后，到「系统设置 → 隐私与安全性」，在页面下方点「仍要打开」并确认。直接在 dmg 或「下载」里运行时，系统会把它放在只读位置；`JMFolio.app` 直接放在「应用程序」里时，JMFolio 不在那里保存书库位置。这两种情况下每次启动都会问书库在哪里。
- Linux：粘贴截图需要 `wl-clipboard`（Wayland）或 `xclip`（X11），用软件包管理器安装其中一个即可。

## 书库

第一次启动时选一个文件夹作为书库；它还不是书库时，确认后会在那里新建。数据库、漫画副本、封面、截图、阅读进度和设置都保存在书库里，原始文件留在原处。JMFolio 会在程序文件夹里记下上次的书库（`.folio-library`），下次直接打开；在「书库 → 切换书库…」可以换到另一个书库。同一个书库同时只能在一个窗口里打开。

JMFolio 只在书库和程序文件夹里留下文件，用完的临时文件会删掉。所以删掉程序文件夹就能完整卸载；书库是你的数据，留不留由你决定。要备份书库和阅读进度，关闭 JMFolio 后复制整个书库文件夹。

## 使用

- **导入**：点「导入文件…」选择 ZIP、Excel 目录或作品页截图（PNG、JPEG、WebP），文件先列在「导入预览」里：ZIP 显示车牌号和页数，Excel 显示条数，截图显示识别出的车牌号和标题，损坏或不支持的文件写明原因。也可以把文件拖进主窗口或导入预览；拖入文件夹时，取其中直接放着的 ZIP 和 Excel 目录（Intel 芯片的 Mac 版暂时不能拖放，请用「导入文件…」）。勾选后点「导入所选」才写入书库，原件留在原处。文件名里有车牌号的 ZIP 会自动匹配，缺车牌号的行双击填写。同一车牌号的不同 ZIP 作为不同版本保存，书库里已有的版本会标出来。
- **识别截图**：复制一张能看到标题、车牌号和详情的作品页截图，点「识别截图」或在主窗口按 Ctrl+V（macOS 为 Command+V）。JMFolio 在本机识别文字（包含日文、繁体中文和英文的识别数据，不联网），补全对应作品，能认出版面时会裁剪封面。已有的内容不会被覆盖；识别结果和现有内容不一致时，详情里会出现「核对识别结果」，逐项确认。「重新识别截图」会对已保存的截图再识别一次，不会自动改动信息。
- **搜索和排序**：顶部搜索栏左边可以切换「书库」和「JM」。书库模式边输边按标题、作者、标签或车牌号筛选本地书库，不联网；搜一个完整车牌号而书库里没有时，可以一键转到 JM 搜索。旁边的「排序」可选添加时间、更新时间、最近阅读、车牌号、标题或作者，再选一次就反过来；点表头也能排序。选择保存在书库里。点第一列的车牌号可以复制。
- **JM 搜索与下载**：切到「JM」后输入车牌号或关键字，按回车在线搜索，结果显示在列表的位置；「更多结果」继续往下列，「返回书库」回到书库。选中一条结果可以看到作者、标签和章节数，点「下载并添加」放进下载队列，然后可以接着搜下一本。整本下载完并核对页数后，作品才和它的标题、作者、标签等信息一起加入书库；取消或失败不会留下空记录，书库里已有的标题、标签和笔记不会被覆盖。书库里只有目录、还没有 ZIP 的作品，详情里有「下载到书库」和「导入 ZIP…」。下载一次一本，进度显示在窗口底部；断网或磁盘已满时队列暂停，用「JM → 重试失败的下载」继续。
- **多选**：按住 Ctrl（macOS 为 Command）点选，按住 Shift 连选，列表有焦点时按 Ctrl+A 全选当前显示的作品。选中多部时，详情里显示数量和批量操作：「下载所选缺失作品」（已能阅读的和已在队列里的会跳过）、「导出所选到 Excel…」和「所选移到最近删除」。
- **阅读**：选中作品后点「阅读」，读过的作品显示「继续阅读 · 第 N 页」。阅读器有「单页」和「连续滚动」两种模式，切换时停在同一页。翻页栏依次是「首页」「上一页」、页码框、「下一页」「末页」，在页码框输入页码按回车即可跳转。单页模式下滚轮、触控板或点击页面左右半边翻页；连续模式下用滚轮、触控板、滚动条或 Page Up / Page Down 滚动。←/→ 按页移动，Home / End 到开头和结尾，空格前进一页或一屏。Ctrl+加号 / 减号（macOS 为 Command）或 Ctrl+滚轮缩放，「适应窗口」或 Ctrl+0 还原；放大后可拖动页面。F11 全屏，Esc 退出全屏。每个版本的阅读进度会自动保存。
- **管理文件**：详情里的「管理文件…」列出这部作品的版本、封面和截图。版本可以改名，阅读时按名字选版本；版本和截图可以移到别的车牌号，阅读进度跟着版本走。「替换…」换封面图片，或把版本换成新的 ZIP 并保留名字和进度。用不着的文件点「移到最近删除」。
- **最近删除**：整部作品或单个文件「移到最近删除」后，放在书库里的 `Recently Deleted` 文件夹。在「书库 → 最近删除…」里可以还原，作品信息和阅读进度一起回来。删除整部作品前先关闭它的阅读窗口。
- **JM 菜单**：「登录 JM 账号…」用于只有登录账号才能看到的作品。密码只发给 JM 验证，登录只保留到 JMFolio 关闭，账号和密码都不会保存。「测试连接…」分别测试目录服务和漫画图片，选中一部作品时测这一部。另有「重试失败的下载」和「取消等待中的下载」。连接 JM 时跟随系统的代理设置。
- **书库菜单**：「切换书库…」「导出到 Excel…」「最近删除…」「在文件夹中显示」。导出的工作簿带封面缩略图和筛选，表头跟随界面语言。导入时中英文表头都认，旧版本导出的「JM号」「JM number」表头也能导入。
- **语言**：在窗口右下角的「语言」里选择「中文」或「English」，窗口会重新打开。选择保存在书库里。

JMFolio 只在你用 JM 搜索、下载、登录、测试连接或检查更新时联网，其他功能都在本机完成。

## 更新

点窗口右下角的「检查更新」。有新版本时 JMFolio 在后台下载，下次启动时自动安装，也可以点「立即重启更新」。更新只替换程序文件，书库和书库位置都不变；新版本打不开时会自动换回旧版本。JMFolio 默认在启动后检查一次更新，可以在「检查更新」窗口里关掉。下载 JM 作品用的组件（jmcomic）也随检查更新单独更新，不必等 JMFolio 出新版：新组件下载后，正在下载的那本照常下完，下一本开始用新组件；登录 JM 时等退出登录或下次启动再换。新组件加载失败时继续用原来的。

从源码运行时请用 git 更新。程序装在不能写入的位置（例如 Program Files），或 macOS 上 `JMFolio.app` 直接放在「应用程序」里时，不能在应用内更新，「检查更新」会提供发布页链接：下载新版本覆盖安装，或解压到新文件夹并把旧程序文件夹里的 `.folio-library` 复制过去。

## 许可

JMFolio 使用 [MIT 许可证](LICENSE)。发行包里的 `licenses` 文件夹（macOS 在 `JMFolio.app/Contents/Resources/licenses`）列出了随附的第三方软件和它们的许可证，见其中的 `THIRD-PARTY-NOTICES.txt`。识别用的语言数据使用 [Apache 2.0 许可证](tessdata/LICENSE.txt)，另见[附加声明](tessdata/NOTICE.txt)。

## 从源码运行

适合开发者。Windows 上安装 64 位 Python 3.10 及以上（带 Tk 和 `py` 启动器），然后运行 `Start JMFolio.cmd`：它会在项目文件夹里建 `.venv` 并安装依赖，第一次需要联网。其他系统：

```sh
python3 -m venv .venv
.venv/bin/pip install Pillow openpyxl tesserocr tkinterdnd2 jmcomic==2.7.12
.venv/bin/python folio.py
```

测试：`python -m unittest discover -s tests`。打包：安装 `pyinstaller` 后运行 `pyinstaller --noconfirm JMFolio.spec`，结果在 `dist/`。推送 `vX.Y.Z` 标签时，GitHub Actions 会构建四个发行包并创建 Release 草稿。

---

## English

*For when you remember the number.*

JMFolio is a local comic library. Give the comic ZIPs on your computer a searchable home, search JMComic by JM number and download whole comics into it, import and export your Excel catalog, paste a listing screenshot to fill in details with on-device text recognition, and pick up each edition on the page you left off. The interface is available in English and Simplified Chinese on Windows, macOS and Linux.

### Download

Get the package for your system from the [releases page](https://github.com/expldfsh/JM-Folio/releases). Python is not required.

| System | File | Install |
| --- | --- | --- |
| Windows 10 or later, 64-bit | `JMFolio-version-windows-x64-setup.exe` | Run the installer and choose a folder |
| macOS 15 or later, Apple silicon | `JMFolio-version-macos-arm64.dmg` | Open it, drag the JMFolio folder to Applications, then open JMFolio inside it |
| macOS 15 or later, Intel | `JMFolio-version-macos-x86_64.dmg` | Same as above |
| Linux x64 (glibc 2.39 or later, such as Ubuntu 24.04 or Debian 13) | `JMFolio-version-linux-x64.tar.gz` | Extract it and run `JMFolio/JMFolio` |

- **The Windows installer** suggests `%LOCALAPPDATA%\Programs\JMFolio`; you can choose another folder, and no administrator rights are needed. You can tick a desktop shortcut and a Start menu shortcut. Apart from the shortcuts you tick, it writes only to the chosen folder and nothing to the registry, so JMFolio is not listed under Settings > Apps. To uninstall, run `unins000.exe` in the program folder; your library is not touched. Avoid Program Files: JMFolio cannot remember the library or update itself there.
- **On macOS**, drag the whole JMFolio folder, not just `JMFolio.app`: JMFolio keeps the library location and its updates in that folder. To uninstall, move the folder to the Trash.
- To skip installing, Windows and macOS also have a `.zip`. On Windows, extract it and run `JMFolio\JMFolio.exe`; on macOS, put `JMFolio.app` in a folder of its own (for example, a "JMFolio" folder in Documents) and open it.

**First start.** JMFolio is not code-signed, so the system asks first.

- Windows: when "Windows protected your PC" appears for the installer or `JMFolio.exe`, click **More info**, then **Run anyway**.
- macOS: when macOS blocks it, open **System Settings → Privacy & Security** and click **Open Anyway** near the bottom. Run straight from the disk image or from Downloads, JMFolio runs from a read-only location, and as a bare `JMFolio.app` in Applications it saves no library location there; either way it asks for the library at every start.
- Linux: pasting screenshots needs `wl-clipboard` (Wayland) or `xclip` (X11). Install one with your package manager.

### Your library

On first start, choose a folder for your library; if it is not a library yet, JMFolio creates one there after you confirm. The database, comic copies, covers, screenshots, reading progress and settings all stay in the library, and your original files stay where they are. JMFolio remembers the last library in `.folio-library` in its program folder; **Library → Switch library…** opens another one. A library can be open in one JMFolio window at a time.

JMFolio writes only to the library and its program folder, and deletes its temporary files after use, so deleting the program folder removes it completely; the library is your data to keep or delete. To back up your collection and reading progress, close JMFolio and copy the whole library folder.

### Using JMFolio

- **Import**: **Import files…** lets you choose ZIPs, Excel catalogs or listing screenshots (PNG, JPEG, WebP), and lists them in the Import preview first: a ZIP shows its JM number and page count, a catalog its rows, a screenshot the JM number and title it recognized, and a damaged or unsupported file says why. You can also drag files onto the main window or the Import preview; a folder brings the ZIPs and Excel catalogs directly inside it (the Intel Mac package cannot take drops yet, so use **Import files…** there). Nothing is written until you click **Import selected**, and your originals stay where they are. A ZIP named with its number matches automatically; double-click a row to enter a missing JM number. Different ZIPs for one number are kept as editions, and an edition already in the library is marked.
- **Recognize a screenshot**: copy a listing screenshot showing the title, JM number and details, then click **Recognize screenshot** or press Ctrl+V (Command+V on macOS) in the main window. JMFolio reads it on your computer (Japanese, Traditional Chinese and English recognition data are included; nothing is sent online), completes the matching comic and crops the cover when it recognizes the layout. Filled fields are kept. When a reading disagrees with saved values, **Review recognition** appears in the details to go through them. **Recognize screenshot again** reads a saved screenshot again without changing anything automatically.
- **Search and sort**: the switch at the left of the search bar chooses **Library** or **JM**. Library filters your library by title, author, tag or JM number as you type, without going online; when a whole JM number is not in your library, one click searches JMComic for it. **Sort** offers date added, date updated, last read, JM number, title or author; choose the same order again to reverse it, or click a column heading. The choice is saved in the library. Click a JM number in the first column to copy it.
- **JM search and downloads**: in **JM**, type a JM number or keywords and press Enter to search JMComic; the results take the place of the list, **More results** adds the next page and **Back to library** returns. Select a result to see its author, tags and chapters, and click **Download and add** to queue it, then search for the next one. A comic joins the library, with its title, author, tags and other details, only once every page has arrived and been counted; a canceled or failed download leaves no empty record, and titles, tags and notes you entered are kept. A catalog entry without a ZIP offers **Download to library** and **Import ZIP…** in its details. Downloads run one at a time with their progress at the bottom of the window; when the connection is lost or the disk is full the queue pauses, and **JM → Retry failed downloads** continues it.
- **Selecting several**: Ctrl-click (Command-click on macOS) adds a comic, Shift-click a range, and Ctrl+A in the list selects every comic shown. With several selected, the details show how many and the actions for them: **Download the missing ones** (comics that can be read or are queued are skipped), **Export selected to Excel…** and **Move selected to Recently Deleted**.
- **Read**: select a comic and click **Read**; a comic you have read shows **Continue · page N**. Choose **Single page** or **Scroll**; the page carries over when you switch. The page bar has **First**, **Previous**, a page box, **Next** and **Last**; type a number in the page box and press Enter to jump. In Single page, the wheel, the touchpad or a click on the left or right half turns the page. In Scroll, use the wheel, touchpad, scrollbar or Page Up/Page Down. Left/Right move by page, Home and End go to the start and end, and Space advances one page or one screen. Ctrl+plus/minus (Command on macOS) or Ctrl+wheel zooms, and **Fit to window** or Ctrl+0 resets; drag an enlarged page to pan. F11 toggles full screen and Escape leaves it. The page is saved per edition.
- **Manage files**: **Manage files…** in the details lists the comic's editions, cover and screenshots. Rename an edition to choose it by name when reading. Move an edition or a screenshot to another JM number; the reading position goes with the edition. **Replace…** sets a new cover image, or swaps an edition's ZIP and keeps its name and position. **Move to Recently Deleted** removes a file you don't need.
- **Recently Deleted**: a whole comic or a single file you move to Recently Deleted goes to the `Recently Deleted` folder in the library. **Library → Recently Deleted…** restores it, with its details and reading positions. Close a comic's reader before moving it there.
- **JM menu**: **Log in to JMComic…** is for comics only accounts may see. The password goes to JMComic only; the login lasts until JMFolio closes, and neither is saved. **Test connection…** tests the catalog and the comic images separately, the images of the selected comic when one is selected. **Retry failed downloads** and **Cancel waiting downloads** are here too. Connections to JMComic follow the system proxy settings.
- **Library menu**: **Switch library…**, **Export to Excel…**, **Recently Deleted…** and **Show in folder**. Exported workbooks have cover thumbnails and filters, and their headers follow the interface language. Importing accepts English or Chinese headers, including the "JM号" and "JM number" headers of earlier versions.
- **Language**: choose 中文 or English next to **Language** at the bottom right; the window reopens in that language. The choice is saved in the library.

JMFolio goes online only when you search, download, log in or test the connection on JMComic, or check for updates; everything else works on your computer.

### Updating

Click **Check for updates** at the bottom right. A new version downloads in the background and installs the next time JMFolio starts, or click **Restart and update**. An update replaces only the program files; your library and the remembered library stay as they are, and if the new version does not start, the previous one comes back. JMFolio checks once after it starts; turn that off in the **Check for updates** window. The component that downloads from JMComic (jmcomic) also updates through this check, without a new JMFolio: the comic downloading when it arrives finishes as it started, and the next one uses the new component; while you are logged in to JMComic it waits until you log out or JMFolio starts again. If a new component does not load, JMFolio keeps the one it had.

Update a source checkout with git. When the program is in a folder it cannot write to (such as Program Files), or on macOS when `JMFolio.app` is directly in Applications, it cannot update itself and **Check for updates** offers the releases page instead: install the new version over the old one, or extract it into a new folder and copy `.folio-library` from the old program folder.

### License

JMFolio is released under the [MIT License](LICENSE). The `licenses` folder in each package (on macOS, `JMFolio.app/Contents/Resources/licenses`) lists the bundled third-party software and their licenses in `THIRD-PARTY-NOTICES.txt`. The OCR language data comes with an [Apache 2.0 license](tessdata/LICENSE.txt) and a [notice](tessdata/NOTICE.txt).

### Running from source

For developers. On Windows, install 64-bit Python 3.10 or newer with Tk and the `py` launcher, then run `Start JMFolio.cmd`; it creates `.venv` in the project folder and installs the dependencies (internet needed the first time). Elsewhere:

```sh
python3 -m venv .venv
.venv/bin/pip install Pillow openpyxl tesserocr tkinterdnd2 jmcomic==2.7.12
.venv/bin/python folio.py
```

Run the tests with `python -m unittest discover -s tests`. To build a package, install `pyinstaller` and run `pyinstaller --noconfirm JMFolio.spec`; the result is in `dist/`. Pushing a `vX.Y.Z` tag makes GitHub Actions build the four packages and create a draft release.
