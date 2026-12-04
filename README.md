# <img src="assets/JMFolio.png" width="48" height="48" align="center" alt=""> JMFolio

*记得车牌号，就能找到。* · [English](#english)

JMFolio 是一个本地JMcomic书库：给电脑里的本本 ZIP 一个能搜索的家，按车牌号在 JM 上搜索并整本下载入库，导入导出 Excel 目录，不下载也能在线翻看，粘贴作品页截图在本机识别信息，并记住每个版本读到哪一页。列表可以换成带封面的卡片或大图标，可以按标签筛选，有浅色和深色两种外观。界面支持简体中文和英文，Windows、macOS、Linux 都能用。

## 下载

在[发布页](https://github.com/expldfsh/JM-Folio/releases)下载对应系统的安装包，不用安装 Python。

| 系统 | 文件 | 安装 |
| --- | --- | --- |
| Windows 10 及以上，64 位 | `JMFolio-版本号-windows-x64-setup.exe` | 运行安装程序，选安装位置 |
| macOS 15 及以上，Apple 芯片 | `JMFolio-版本号-macos-arm64.dmg` | 打开后把 JMFolio 文件夹拖到「应用程序」，再打开里面的 JMFolio |
| macOS 15 及以上，Intel | `JMFolio-版本号-macos-x86_64.dmg` | 同上 |
| Linux x64（glibc 2.39 及以上，如 Ubuntu 24.04、Debian 13） | `JMFolio-版本号-linux-x64.tar.gz` | 解压后运行 `JMFolio/JMFolio` |

- **Linux 用户**可以在解压后的 `JMFolio` 文件夹中运行 `./JMFolio --install-launcher`，把带图标的启动项添加到应用菜单。移动程序文件夹后，在新位置再运行一次。要移除菜单入口，删除命令输出的 `JMFolio.desktop` 文件。
- **Windows 安装程序**默认装在 `%LOCALAPPDATA%\Programs\JMFolio`，也可以选别的文件夹，不需要管理员权限。可以勾选创建桌面快捷方式和开始菜单快捷方式。除了勾选的快捷方式，只往所选文件夹里写，不写注册表，所以系统「应用」列表里看不到 JMFolio。不建议装进 Program Files：程序在那里不能把书库放在自己的文件夹里，也记不住书库、不能自动更新。
- **卸载（Windows）**：先关闭 JMFolio，再运行程序文件夹里的 `unins000.exe`。卸载器会显示上次在这份 JMFolio 中打开的书库路径，包括其他磁盘上的书库。「同时删除书库」默认不勾选。勾选并确认卸载后，显示的整个文件夹及其所有内容都会永久删除。找不到这个书库时，只卸载程序。
- **macOS** 请拖整个 JMFolio 文件夹，不要只拖 `JMFolio.app`：书库位置的记录和更新都存在这个文件夹里。书库本身默认在「文稿」里的 `JMFolio` 文件夹，所以卸载时把「应用程序」里的 JMFolio 文件夹移到废纸篓，或者用新下载的文件夹替换它，都不影响书库。
- 想免安装的话，Windows 和 macOS 也有 `.zip`：Windows 解压后运行 `JMFolio\JMFolio.exe`；macOS 把 `JMFolio.app` 放进一个你自己建的文件夹再打开。Linux 的 `.tar.gz` 也是解压即用。Windows 和 Linux 的免安装版，书库默认在解压出来的 `JMFolio` 文件夹的 `Data` 里：删除这个文件夹会连书库一起删掉。

**第一次运行**：JMFolio 没有做代码签名，系统会拦一下。

- Windows：运行安装程序或 `JMFolio.exe` 时出现「Windows 已保护你的电脑」，点「更多信息」，再点「仍要运行」。
- macOS：被拦截后，到「系统设置 → 隐私与安全性」，在页面下方点「仍要打开」并确认。第一次把书库放进「文稿」时，系统可能会问是否允许 JMFolio 访问「文稿」文件夹，请允许。直接在 dmg 或「下载」里运行，或者 `JMFolio.app` 直接放在「应用程序」里时，JMFolio 记不住书库位置；书库在默认位置（「文稿」里的 `JMFolio`）时照常直接打开，放在别处时每次启动都要重新选。
- Linux：粘贴截图需要 `wl-clipboard`（Wayland）或 `xclip`（X11），用软件包管理器安装其中一个即可。

## 书库

JMFolio 把漫画、封面、截图、阅读进度和设置都放在一个文件夹里，这个文件夹叫「书库」。你导入的原始文件留在原处。

**第一次启动**只有一个对话框「选择存放位置」，位置已经填好：

| 系统 | 书库的默认位置 |
| --- | --- |
| Windows、Linux | 程序文件夹里的 `Data`（安装版默认是 `%LOCALAPPDATA%\Programs\JMFolio\Data`） |
| macOS | 「文稿」里的 `JMFolio` |

对话框里写着完整路径和这个磁盘的剩余空间。点「使用这个位置」就建好书库进入主窗口；点「更改…」可以选别的文件夹：选到已有的书库时按钮变成「打开这个书库」，选到放着其他文件的文件夹时，那些文件不会被改动。程序文件夹不能写入时（例如装在 Program Files）没有默认位置，要先选一个文件夹。

JMFolio 在程序文件夹里记下上次的书库（`.folio-library`），下次直接打开；在「书库 → 切换书库…」可以换到另一个书库。书库在程序文件夹里时，整个文件夹改名、移到别的盘或拷到另一台电脑后，打开的仍是里面的书库。同一个书库同时只能在一个窗口里打开。

JMFolio 将漫画和设置保存在书库里，更新文件放在程序文件夹里，用完的临时文件会删掉。下载并发数保存在书库的 `settings.json`。勾选「保持登录」时，会话保存在同一书库的 `.jm-session.json`，退出 JM 登录会删除这个文件。

- 书库在程序文件夹的 `Data` 里时，**删除程序文件夹会连书库一起删掉**。想留着书库，先把 `Data` 文件夹移到别处，以后在第一次启动的对话框里点「更改…」选它，或用「切换书库…」打开它。
- 书库在别处时（macOS 的默认位置就是），删掉程序文件夹只卸载程序，书库原样留下。
- 要备份书库和阅读进度，关闭 JMFolio 后复制整个书库文件夹。

## 使用

- **导入**：点「导入文件…」选择 ZIP、Excel 目录或作品页截图（PNG、JPEG、WebP），文件先列在「导入预览」里：ZIP 显示车牌号和页数，Excel 显示条数，截图显示识别出的车牌号和标题，损坏或不支持的文件写明原因。也可以把文件拖进主窗口或导入预览；拖入文件夹时，取其中直接放着的 ZIP 和 Excel 目录（Intel 芯片的 Mac 版暂时不能拖放，请用「导入文件…」）。勾选后点「导入所选」才写入书库，原件留在原处。文件名里有车牌号的 ZIP 会自动匹配，缺车牌号的行双击填写。同一车牌号的不同 ZIP 作为不同版本保存，书库里已有的版本会标出来。 Excel 默认补全缺少的封面。勾选「用 Excel 封面替换已有封面」可对本批目录统一替换，原封面移入「最近删除」。导入预览会显示进度、封面数量和失败的车牌号。
- **识别截图**：复制一张能看到标题、车牌号和详情的作品页截图，点「识别剪贴板截图」或在主窗口按 Ctrl+V（macOS 为 Command+V）。JMFolio 在本机识别文字（包含日文、繁体中文和英文的识别数据，不联网），补全对应作品，能认出版面时会裁剪封面。已有的内容不会被覆盖；识别结果和现有内容不一致时，详情里会出现「核对识别结果」，逐项确认。剪贴板里没有图片时点「识别剪贴板截图」，会弹出说明。
- **搜索**：搜索框上方有两个大标签页，登录 JM 账号后多一个「我的收藏」，当前的一个是加粗带下划线的；搜索框里的灰字说明它现在搜什么。「本地书库」边输边按标题、作者、标签或车牌号筛选，不联网；书库里没有时，列表中间会出现「到 JM 搜索…」的按钮，点一下就用同样的词去 JM 搜。「探索 JMComic」输入车牌号或关键字后，按回车或点「搜索 JM」才搜索。切换标签页时，输入的内容保留。
- **探索 JMComic**：进入这一页、还没有搜索时，列表先显示「最新上架」，上方一排按钮可以换成「今日排行」「本周排行」「本月排行」。榜单和搜索结果一样可以选中、在线阅读、下载，三种视图都能用，「更多结果」往下翻页。同一个榜单在这次运行里只取一次，点「刷新」重新取。输入内容按回车后才换成搜索结果；清空搜索框再按回车，或点一个榜单按钮，回到榜单。
- **我的收藏**：登录 JM 账号后，「探索 JMComic」右边出现「我的收藏」，列出这个账号在 JM 上收藏的作品；主动退出登录会关闭这个标签页。刷新或载入中断时，已载入的收藏仍可按 JM 号加入下载队列。可以重试当前页，或在 JM 拒绝请求时点「重新登录…」。收藏是看到哪里取到哪里的：打开时先取前面的一两页（JM 每页给 20 部），往下滚动快到底时再取下一页，一直往下滚就能看完全部；列表上方写着已载入多少、共多少。想一次取完就点「载入全部」，收藏很多时这会向 JM 发很多次请求，中途可以点「停止载入」；某一页取不到时点「继续载入」再试。三种视图都能用，每部作品写明状态：「已在书库」「缺文件」（书库里有它的信息但没有文件）「未入库」，以及下载的进度。能做的事和探索页的结果一样：在线阅读、下载并添加、书库里有文件时直接阅读、在书库中查看；双击或回车直接读。在这一页，搜索框筛选已载入的收藏（标题、作者或车牌号），不联网；还没载入的收藏不在筛选范围内，列表上方会写明，要在全部收藏里找，先点「载入全部」；「排序」换成 JM 提供的两种，收藏时间和更新时间，换一种会重新载入。账号有多个收藏夹时，列表上方可以选收藏夹。收藏在这次运行里只取一次，点「刷新」重新取。JMFolio 只查看收藏，不会添加或取消收藏。
- **排序和列宽**：「排序」可选添加时间、更新时间、最近阅读、车牌号、标题或作者，再选一次就反过来；点表头也能排序。选择保存在书库里。「添加时间」和「最近阅读」是你书库里的时间；「更新时间」是作品自己的日期：详情里有「更新日期」就按它排，没有就按「上架日期」，两个都没有的排在最后。右侧详情的下方列出这两个日期，以及「添加于」「信息修改于」「最近阅读于」。拖动表头的分隔线可以调整列宽：只有分隔线两边的两列变化，每列有最小宽度；窗口变宽时，多出来的宽度给标题和作者。点第一列的车牌号可以复制。在「探索 JMComic」里搜索时，「排序」换成 JM 提供的四种：最新、最多点赞、最多观看、最多图片。排序是 JM 做的，所以换一种就会用同样的词重新搜索，从第一页开始；用车牌号查一本时不排序。
- **视图**：「视图」可选「列表」「卡片」「大图标」，本地书库和 JM 的结果都能用，选择保存在书库里；没选过的书库默认是大图标。菜单栏的「视图」里也能选。列表最紧凑；卡片一行一部，有封面、标题、作者、车牌号、标签和状态；大图标把封面排成多列，列数跟着窗口宽度变。三种视图里，点选、多选、双击或回车阅读、Delete 和方向键都一样；卡片和大图标没有表头，用「排序」排序。封面滚到才读取；JM 搜索结果的封面在滚动停下后才取，同时最多取三个，只放在内存里，不存到磁盘。
- **标签**：点「标签」打开标签面板，里面是书库里所有的标签和各有多少部作品，可以按数量或名称排，也可以输入几个字查找。点一个标签，列表只显示带这个标签的作品，再点一次取消；选了多个标签时，作品要同时带有它们，面板里的数字是再加上这个标签还剩多少部。已选的标签排在搜索框下面，点标签上的「×」去掉它，点「清除」全部去掉；它和搜索框、排序一起起作用。右侧详情里的标签也可以直接点。标签按顿号、逗号、分号、竖线、斜杠和换行拆开，大小写、全角半角不同的算同一个，没有标签的作品在「（无标签）」里。标签只筛选本地书库，选了哪些不保存。
- **JM 搜索与下载**：在「探索 JMComic」里，搜索结果显示在列表的位置；「更多结果」继续往下列，「返回书库」回到书库。选中一条结果，右侧先显示标题和作者，稍停一下再取它的标签、章节数和封面；封面只用来预览，不存到磁盘。点「下载并添加」开始下载，然后可以接着搜下一本。整本下载完并核对页数后，作品才和它的标题、作者、标签等信息一起加入书库；书库里已有的标题、标签和笔记不会被覆盖。JM 只在榜单和搜索结果里给出作品的更新日期，单部作品的详情里只有上架日期，所以从「探索 JMComic」下载的作品会把更新日期一起记下来；之后再下载到更晚的日期，以更晚的为准。「校验、更新信息」补不上这个日期。书库里只有目录、还没有 ZIP 的作品，详情里有「下载到书库」「导入 ZIP…」和「在线阅读」。选中结果后，详情里还有它的点赞数、观看数和评论数。
- **在线阅读**：选中一条 JM 搜索结果点「在线阅读」，或者双击它、按回车，不下载就能看。阅读器马上打开，读到哪一页取哪一页，并提前取后面 3 页；翻页、跳页、连续滚动、缩放和全屏都和平时一样。取到的页面放在书库的临时文件夹里，关掉阅读窗口就删除，书库里不增加任何东西。标题栏写着「在线阅读」，工具栏里有「下载到书库」，想留下就点它，下载照常进任务列表。某一页取不到时，这一页写明原因，点它重试，其他页照常。多章节的作品按章节顺序连成一本，后面各章的页数边读边数（同时数三话），没数完时页数后面带「…」。读到哪一页只在这次运行里记住；下载入库以后再打开，从在线读到的那一页继续。结果在书库里已经有 ZIP 时，双击读的是书库里的那一份。
- **评论**：书库里的作品、「探索 JMComic」和「我的收藏」里的结果，以及阅读器的工具栏，都有「查看评论」，打开这部作品在 JM 上的评论，不用登录。评论从新到旧排列，每条的回复缩进排在它下面，写着发表日期和点赞数。JM 每页给 10 条：打开时先取前面一两页，往下滚动快到底时再取下一页，窗口上方写着共多少条、已显示多少条。发评论的人标为剧透的评论先不显示，点「这条评论有剧透，点击显示」才显示。文字可以拖选、复制。某一页取不到时，窗口下方写明原因，点「重试」再取。评论在这次运行里只取一次，再打开同一部作品的评论不会重新取，点「刷新」从最新的重新取。JMFolio 只查看评论，不会发评论。
- **下载的进度和结果**：每次下载一本，其中默认同时下载 16 张图片。在「书库 → 下载设置…」可选 4、8、12、16，或输入 1 到 32 的整数。设置保存在当前书库，从下一部作品起对普通下载和 ZIP 更新生效。状态依次是「正在获取作品信息…」「正在等待第 1 页（已等 N 秒）」「已下载 12/40 页」「正在打包…」，入库后是「已入库」。网站连续 10 秒没有响应，这次请求就算失败（一直在传数据的大图不算）；重试两次还不行，这次下载就结束，提示会说卡在哪一步，并给出「重试」和「测试连接…」。查不到作品时，没登录会提示可能需要登录，点「登录后重试」登录后自动重下这一本。缺页时写明收到了几页。点「取消下载」马上显示「正在取消…」，下一本接着开始；清理完成后写明清理了多少页、本次未入库。断网或磁盘已满时，等待中的任务暂停，在任务列表里点「重试」继续。
- **校验、更新信息**　选中作品后点「校验、更新信息」，按车牌号核对 JM 上的标题、作者、标签、系列、角色、页数、日期、简介和封面。已有 ZIP 还会核对本地文件和 JM 的章节、页序及图片文件名。发现变化或 JM 版本损坏、缺失时，先下载完整新包，核对页数和 ZIP 后再替换。旧文件进「最近删除」，保留自定义文件名、笔记和阅读位置。只有目录的作品只更新资料。JM 取不到资料时，仍可用保存的截图核对文字。
- **导入版本的首次校验**　没有 JM 记录的旧 ZIP 可能需要下载一次来比对。能确认的 JM 旧版会接着更新。遇到无法对应的自制版或汉化版，会保留原件，记下网站当时的页面清单。以后发现 JM 更新时，另存一个 JM 版本。若网站在同一文件名下悄悄换图，章节和页面清单都没有变化，常规检查无法发现。
- **检查书库更新**　点「导入文件…」左侧的「检查书库更新」，确认一次即可检查整个书库，包括被搜索或标签筛选隐藏的作品。任务列表里每部作品占一行，可以看进度、取消或重试。关闭任务列表后仍会继续，底部状态行显示总进度和结果。全库检查不弹出主窗口中央的短提示。
- **多选**：点「排序」旁边的「多选」，列表左边出现一列方框：这时点哪一部作品就勾选或取消哪一部，点表头的方框全选或全不选当前显示的作品。不开「多选」也可以按住 Ctrl（macOS 为 Command）点选、按住 Shift 连选，或在列表里按 Ctrl+A 全选。选中多部时，右侧显示数量和批量操作：「下载所选缺失作品」（已能阅读的和已在下载的会跳过）、「校验、更新所选信息」（确认一次后逐部校验）、「导出所选到 Excel…」和「所选移到最近删除」。卡片和大图标视图里，方框在每张卡片的左上角。JM 搜索结果一次只能选一本。
- **任务列表**：下载和「校验、更新信息」都是任务。开始一个任务时，任务列表自动打开；也可以从「书库 → 任务列表…」或窗口底部的任务数量（例如「任务：1 个进行中，1 个出错」）打开。每一行是一个任务：操作、作品和状态；下载或更新 ZIP 时可查看页数和进度条。任务结束后，状态以结果开头：「成功」「已取消」或「失败」，后面才是细节，整行分别是绿色、黄色和红色。状态比这一列宽时，把指针停在上面会显示完整的内容。选中一行，下面显示完整的原因或结果和能做的操作；校验过的作品会列出每个改动的字段原来的值和现在的值。勾选几行后可以「取消所选」或「重试所选」；「移除所选」把勾选的已结束任务从列表里拿掉，失败的也可以（按 Delete 也行），「清除已结束的」把已完成和已取消的行拿掉，失败的留着。这些都不动书库。双击一行回到主列表里的这部作品。下载和校验可以同时进行，各自一次做一个；同一部作品一次只做一件事。移到最近删除、还原、彻底删除是当场完成的，不进任务列表；其中没做成的项会连同原因列在这里，可以重试。关掉任务列表不影响任务。
- **右侧详情**：按钮、封面和文字是一整块，放不下时一起滚动，滚轮或触控板在右侧任何地方都能滚；选中另一部作品时回到最上面。文字可以拖选，按 Ctrl+C（macOS 为 Command+C）或用右键菜单的「复制」复制出来。
- **阅读**：选中作品后点「阅读」，读过的作品显示「继续阅读 · 第 N 页」。阅读器有「单页」和「连续滚动」两种模式，切换时停在同一页。翻页栏依次是「首页」「上一页」、页码框、「下一页」「末页」，在页码框输入页码按回车即可跳转。分章节的作品多一行「章节」：在下拉框里选一话就到这一话的第一页，「上一话」「下一话」前后移动，在「本话页码」里输入页码按回车到这一话的那一页。从 JM 下载的作品每一话是 ZIP 里的一个文件夹，自己导入的 ZIP 按文件夹分章；在线阅读时用 JM 给的章节名，选到页数还没数完的后面章节，会先数完前面各话再跳过去。单页模式下滚轮、触控板或点击页面左右半边翻页；连续模式下用滚轮、触控板、滚动条或 Page Up / Page Down 滚动。←/→ 按页移动，Home / End 到开头和结尾，空格前进一页或一屏。Ctrl+加号 / 减号（macOS 为 Command）或 Ctrl+滚轮缩放，「适应窗口」或 Ctrl+0 还原；放大后可拖动页面。F11 全屏，Esc 退出全屏。每个版本的阅读进度会自动保存。
- **管理文件**：详情里的「管理文件…」列出这部作品的版本、封面和截图。版本可以改名，阅读时按名字选版本；版本和截图可以移到别的车牌号，阅读进度跟着版本走。「替换…」换封面图片，或把版本换成新的 ZIP 并保留名字和进度。用不着的文件点「移到最近删除」。
- **最近删除**：整部作品或单个文件「移到最近删除」后，放在书库里的 `Recently Deleted` 文件夹。在「书库 → 最近删除…」里勾选要处理的项目：「还原」把它们放回去，作品信息和阅读进度一起回来；「彻底删除…」确认后把它们从磁盘删掉，无法还原，用来腾出空间。有文件正被别的程序使用的项目不会被删掉一半：它原样留下，并列在任务列表里，关掉占用的程序后可以重试。删除整部作品前先关闭它的阅读窗口，并取消它还在进行的任务。
- **JM 账号和连接**　右上角的「登录 JM 账号…」用于只有登录账号才能看到的作品。默认勾选「保持登录」，会话只保存到当前书库，下次打开该书库时自动恢复。密码只发给 JM 验证。取消勾选则只在这次打开时登录。下次访问收藏或账号资料时会使用保存的会话。JM 拒绝请求时会提供重新登录的选项。
- **JM 账号窗口**　登录后，右上角的按钮变成「JM 账号（账号名）」，点它打开「JM 账号」窗口：
  - 账号信息：等级、经验、金币、收藏数和上限。点「刷新」向 JM 重新读取，只用登录会话，不用再输密码，保持登录时也一样。
  - 每日签到：本月的签到日历（✓ 已签到、– 漏签、★ 加成日，带框的是今天）、连续签到进度和连续 3 天、7 天的奖励。点「签到」签到今天，旁边和状态行写明获得的金币和经验；今天已经签过就提示已签到。保持登录时也能签。「今天」按 JM 的日期，也就是北京时间算，和你电脑上的日期不一定相同。
  - 「在 JM 网站上打开」：在浏览器中打开你在 JM 网站上的个人资料。网站地址会变，JMFolio 先通过 JM 的永久网址找到当前地址；找不到时打开 JM 网站首页。浏览器要单独登录网站。
  - 「退出 JM 登录」：退出，并清除保存在书库里的会话。
  - 这些信息不保存，每次打开 JMFolio 后第一次用到时向 JM 读取。「测试 JM 连接…」分别测试目录服务和漫画图片，选中作品时测这一部。连接跟随系统代理设置。
- **按钮的说明**：把指针停在任何一个按钮上，都会显示一句话说明它做什么。按钮是灰色的时候，说明里还写着为什么现在不能用；点一下灰色的按钮，会弹出同样的原因和该怎么做。例如作品还没有存到本地时点「阅读」，会提示下载到书库、在线阅读或导入 ZIP。还没存到本地的作品，右侧用红字写着「这部作品还没有存到本地。」
- **书库菜单**：「切换书库…」「导出到 Excel…」「最近删除…」「任务列表…」「下载设置…」「在文件夹中显示」。导出的工作簿带封面缩略图和筛选，表头跟随界面语言。导入时中英文表头都认，旧版本导出的「JM号」「JM number」表头也能导入。Windows 上，「书库」和「视图」两个菜单是窗口顶部的一行，点开的菜单和右键菜单由 JMFolio 自己绘制，这样才能跟随外观；用法不变，按 Tab 移到菜单名上再按回车也能打开。
- **视图菜单和缩放**：菜单栏的「视图」里除了三种视图，还有缩放：50% 到 200%。文字、按钮、列表的行、卡片和封面一起变大或变小。缩放保存在书库里；换一个倍率时窗口会重新打开。
- **窗口**：主窗口默认是 1680×1050，阅读器默认是 1050×1680，屏幕放不下时用屏幕能放下的大小。所有弹出的窗口都出现在屏幕正中，包括任务列表、标签面板、提示框和选择文件的窗口；有几块屏幕时，是主窗口所在的那一块屏幕。菜单也留在那一块屏幕上。（在 macOS 和 Linux 上，提示框和选择文件的窗口仍由系统摆放。）
- **状态行**：左下角较大的一行字是当前的状态，例如正在在线阅读哪一部、刚处理了几个文件。单部操作的新状态也会在主窗口中央显示约两秒；全库检查的汇总显示在底部。它的颜色表示结果：做成了是绿色，失败是红色，取消或没有做（不是出错）是黄色，其他是平常的颜色。一行放不下时，把指针停在上面会显示完整的内容。
- **语言**：在窗口右下角的「语言」里选择「中文」或「English」，窗口会重新打开。选择保存在书库里。
- **外观**：在窗口右下角的「外观」里选择「跟随系统」「浅色」或「深色」，马上生效，不用重开窗口，选择保存在书库里。默认是「跟随系统」：Windows 和 macOS 用系统的深浅色设置，系统改了以后，回到 JMFolio 的窗口时跟着变；Linux 上是浅色。主窗口、阅读器、各个对话框、菜单和下拉列表都跟着变，Windows 和 macOS 的标题栏也是。消息框和选文件的窗口由系统绘制，跟随系统自己的设置。

每次启动时，JMFolio 会在后台连接 JM 目录。此时点击「在线阅读」，连接成功后会接着打开所选作品。连接失败会弹窗提示，本地书库仍可使用。JMFolio 也会在你进入「探索 JMComic」（取榜单，以及卡片和大图标视图里看得见的封面）、打开「我的收藏」（取这个账号的收藏和看得见的封面）、用 JM 搜索（包括选中结果时取它的详情和封面）、在线阅读、查看评论、下载、校验和更新书库、登录或恢复保存的登录、打开「JM 账号」窗口（读账号信息和签到日历）、签到、点「在 JM 网站上打开」（找网站的当前地址）、测试连接或检查软件更新时联网，其他功能都在本机完成。

### Cloudflare R2 云书库

在「书库 → 连接数据库…」填写自己的 R2 S3 地址、存储桶、目录前缀和访问密钥。点「连接／刷新」读取书目，「测试连接…」可验证读写权限。也可以拖入 `.jmfolio-r2` 凭证；程序将副本保存在当前书库的 `Connections` 文件夹，收到的文件可以移动或删除。导出凭证时可以设置口令。给朋友阅读时，可为该桶单独创建只读密钥。删除本机连接会直接删除确认窗口列出的凭证文件，R2 中的作品和其他设备上的凭证仍然可用。

「我的书库」合并本地和云端版本。列表、卡片和大图标都会标明存储位置，探索和收藏也能看到同一信息。选中本地点「上传到云端」，选中云端点「保存到本地」。导入 ZIP 或从 JM 下载时可为整批选择本地、云端或两边。已有 ZIP 的桶可从连接窗口选择「导入桶内已有 ZIP…」，确认后建立书目，原始对象保留。

「在线阅读」先从 R2 读取已保存的版本，整包校验后打开，阅读窗口关闭后清理临时 ZIP；云端没有时从 JM 读。校验书库会检查两边已有的副本，云端有更新时同步给已有本地 JM 版本，仅云端的书仍仅存云端。笔记和阅读位置保存在本机。共享书库中的「删除云端副本…」影响连接该桶的所有设备。

## 更新

点窗口右下角的「检查更新」。有新版本时 JMFolio 在后台下载，下次启动时自动安装，也可以点「立即重启更新」。更新只替换程序文件，书库（包括程序文件夹里的 `Data`）和书库位置都不变；新版本打不开时会自动换回旧版本。JMFolio 默认在启动后检查一次更新，可以在「检查更新」窗口里关掉。下载 JM 作品用的组件（jmcomic）也随检查更新单独更新，不必等 JMFolio 出新版：新组件下载后，正在下载的那本照常下完，下一本开始用新组件；登录 JM 时等退出登录或下次启动再换。新组件加载失败时继续用原来的。

从源码运行时请用 git 更新。程序装在不能写入的位置（例如 Program Files），或 macOS 上 `JMFolio.app` 直接放在「应用程序」里时，不能在应用内更新，「检查更新」会提供发布页链接。Windows 安装版下载新的安装程序覆盖安装即可，`Data` 和书库位置都会保留。免安装版解压到新文件夹后，把旧程序文件夹里的 `.folio-library` 复制过去；书库在旧文件夹的 `Data` 里时，把 `Data` 文件夹也移过去，再删除旧文件夹。

## 许可

JMFolio 使用 [MIT 许可证](LICENSE)。发行包里的 `licenses` 文件夹（macOS 在 `JMFolio.app/Contents/Resources/licenses`）列出了随附的第三方软件和它们的许可证，见其中的 `THIRD-PARTY-NOTICES.txt`。识别用的语言数据使用 [Apache 2.0 许可证](tessdata/LICENSE.txt)，另见[附加声明](tessdata/NOTICE.txt)。

## 从源码运行

适合开发者。Windows 上安装 64 位 Python 3.10 及以上（带 Tk 和 `py` 启动器），然后运行 `Start JMFolio.cmd`：它会在项目文件夹里建 `.venv` 并安装依赖，第一次需要联网。其他系统：

```sh
python3 -m venv .venv
.venv/bin/pip install Pillow openpyxl tesserocr tkinterdnd2 jmcomic==2.7.12 "boto3>=1.38,<2" "keyring>=25,<27" pycryptodome
.venv/bin/python folio.py
```

测试：`python -m unittest discover -s tests`。打包：安装 `pyinstaller` 后运行 `pyinstaller --noconfirm JMFolio.spec`，结果在 `dist/`。在 GitHub Actions 里手动运行「Build packages」会得到七个产物，每个就是一个可以直接下载的文件：四个发行包、Windows 安装程序和两个 macOS 磁盘映像。推送 `vX.Y.Z` 标签时，还会用它们创建 Release 草稿。

---

## English

*For when you remember the number.*

JMFolio is a local comic library. Give the comic ZIPs on your computer a searchable home, search JMComic by JM number and download whole comics into it, import and export your Excel catalog, read a comic online without downloading it, paste a listing screenshot to fill in details with on-device text recognition, and pick up each edition on the page you left off. The list can show cards or a grid of covers, tags filter the library, and there is a light and a dark appearance. The interface is available in English and Simplified Chinese on Windows, macOS and Linux.

### Download

Get the package for your system from the [releases page](https://github.com/expldfsh/JM-Folio/releases). Python is not required.

| System | File | Install |
| --- | --- | --- |
| Windows 10 or later, 64-bit | `JMFolio-version-windows-x64-setup.exe` | Run the installer and choose a folder |
| macOS 15 or later, Apple silicon | `JMFolio-version-macos-arm64.dmg` | Open it, drag the JMFolio folder to Applications, then open JMFolio inside it |
| macOS 15 or later, Intel | `JMFolio-version-macos-x86_64.dmg` | Same as above |
| Linux x64 (glibc 2.39 or later, such as Ubuntu 24.04 or Debian 13) | `JMFolio-version-linux-x64.tar.gz` | Extract it and run `JMFolio/JMFolio` |

- **To add JMFolio to the Linux applications menu**, run `./JMFolio --install-launcher` in the extracted `JMFolio` folder. Run it again if you move that folder. To remove the menu entry, delete the `JMFolio.desktop` file at the path the command prints.
- **The Windows installer** suggests `%LOCALAPPDATA%\Programs\JMFolio`; you can choose another folder, and no administrator rights are needed. You can tick a desktop shortcut and a Start menu shortcut. Apart from the shortcuts you tick, it writes only to the chosen folder and nothing to the registry, so JMFolio is not listed under Settings > Apps. Avoid Program Files: there JMFolio cannot keep the library in its own folder, remember the library or update itself.
- **Uninstalling on Windows**: close JMFolio, then run `unins000.exe` in the program folder. The uninstaller shows the full path of the library this copy last opened, including a library on another drive. **Also delete the library** is unchecked by default. Checking it and confirming the uninstall permanently deletes the displayed folder and everything in it. If the library cannot be found, only the program is removed.
- **On macOS**, drag the whole JMFolio folder, not just `JMFolio.app`: JMFolio keeps the record of the library's location and its updates in that folder. The library itself is in the `JMFolio` folder in Documents by default, so moving the JMFolio folder in Applications to the Trash, or replacing it with a newer download, leaves the library alone.
- To skip installing, Windows and macOS also have a `.zip`. On Windows, extract it and run `JMFolio\JMFolio.exe`; on macOS, put `JMFolio.app` in a folder of its own and open it. The Linux `.tar.gz` runs where it is extracted, too. In these Windows and Linux copies the library is by default in `Data` inside the extracted `JMFolio` folder: deleting that folder deletes the library with it.

**First start.** JMFolio is not code-signed, so the system asks first.

- Windows: when "Windows protected your PC" appears for the installer or `JMFolio.exe`, click **More info**, then **Run anyway**.
- macOS: when macOS blocks it, open **System Settings → Privacy & Security** and click **Open Anyway** near the bottom. The first time the library goes into Documents, macOS may ask whether JMFolio may access the Documents folder; allow it. Run straight from the disk image or from Downloads, or as a bare `JMFolio.app` in Applications, JMFolio cannot remember where the library is: a library in the default place (`JMFolio` in Documents) still opens directly, and one kept elsewhere has to be chosen at every start.
- Linux: pasting screenshots needs `wl-clipboard` (Wayland) or `xclip` (X11). Install one with your package manager.

### Your library

JMFolio keeps your comics, covers, screenshots, reading progress and settings together in one folder, called the library. The files you import stay where they are.

**The first start** has one dialog, **Choose a location**, with the location filled in:

| System | Default location of the library |
| --- | --- |
| Windows, Linux | `Data` in the program folder (`%LOCALAPPDATA%\Programs\JMFolio\Data` for a default install) |
| macOS | `JMFolio` in Documents |

The dialog shows the whole path and the room left on its disk. **Use this location** creates the library and opens the main window. **Change…** chooses another folder: for a folder that already holds a library the button becomes **Open this library**, and files already in a chosen folder are left as they are. When JMFolio cannot write to its program folder (as in Program Files) there is no default, and you choose a folder first.

JMFolio remembers the last library in `.folio-library` in its program folder and opens it the next time; **Library → Switch library…** opens another one. A library inside the program folder is still found after the whole folder is renamed, moved to another disk or copied to another computer. A library can be open in one JMFolio window at a time.

JMFolio keeps your comics and settings in the library and stages software updates in the program folder. It deletes its temporary files after use. The download limit is in the library’s `settings.json`. Choosing **Keep me logged in** saves the session in the same library’s `.jm-session.json`, which is removed when you log out.

- When the library is `Data` in the program folder, **deleting the program folder deletes the library with it**. To keep the library, move the `Data` folder somewhere else first; later, choose it with **Change…** at a first start, or open it with **Switch library…**.
- When the library is elsewhere, as it is by default on macOS, deleting the program folder removes only the program.
- To back up your collection and reading progress, close JMFolio and copy the whole library folder.

### Using JMFolio

- **Import**: **Import files…** lets you choose ZIPs, Excel catalogs or listing screenshots (PNG, JPEG, WebP), and lists them in the Import preview first: a ZIP shows its JM number and page count, a catalog its rows, a screenshot the JM number and title it recognized, and a damaged or unsupported file says why. You can also drag files onto the main window or the Import preview; a folder brings the ZIPs and Excel catalogs directly inside it (the Intel Mac package cannot take drops yet, so use **Import files…** there). Nothing is written until you click **Import selected**, and your originals stay where they are. A ZIP named with its number matches automatically; double-click a row to enter a missing JM number. Different ZIPs for one number are kept as editions, and an edition already in the library is marked. Excel catalogs fill missing covers by default. Select **Replace existing covers with Excel covers** to replace differing covers across the selected catalogs and move their originals to Recently Deleted. The preview shows progress, cover counts and the JM numbers of any failures.
- **Recognize a screenshot**: copy a listing screenshot showing the title, JM number and details, then click **Recognize clipboard screenshot** or press Ctrl+V (Command+V on macOS) in the main window. JMFolio reads it on your computer (Japanese, Traditional Chinese and English recognition data are included; nothing is sent online), completes the matching comic and crops the cover when it recognizes the layout. Filled fields are kept. When a reading disagrees with saved values, **Review recognition** appears in the details to go through them. Clicking **Recognize clipboard screenshot** without a picture on the clipboard explains in a dialog.
- **Search**: two large tabs above the search box say where it searches, and **My favorites** joins them once you log in to JMComic; the current one is bold and underlined, and gray words in the box say what it searches. **My library** filters by title, author, tag or JM number as you type, without going online; when your library has nothing, **Search JMComic for "…"** in the middle of the list searches JMComic for the same words. In **Explore JMComic**, type a JM number or keywords, then press Enter or click **Search JMComic** to search. What you typed stays when you change tabs.
- **Explore JMComic**: until you search, this tab shows one of JMComic's own lists, **Newest uploads** at first; the buttons above the list change it to **Today's ranking**, **This week's ranking** or **This month's ranking**. A list works like search results: select, read online or download, in any of the three views, with **More results** for the next page. A list is fetched once while JMFolio runs; **Refresh** fetches it again. Search results replace the list when you press Enter with something in the box; Enter with an empty box, or one of the list buttons, brings a list back.
- **My favorites**: once you log in to JMComic, **My favorites** appears to the right of **Explore JMComic** and lists the comics the account has marked as favorites on JMComic; logging out closes the tab. If a refresh or another page fails, loaded favorites stay available to download by JM number. You can retry the page or choose **Log in again…** if JMComic refused the request. The favorites are fetched as you go: the first page or two when the tab opens (JMComic gives 20 to a page), then the next page whenever you scroll near the end of the list, so scrolling down goes through all of them; the row above the list says how many are loaded and how many there are. **Load all** fetches the rest in one go, which asks JMComic many times when there are many favorites, and **Stop loading** ends it; **Load the rest** tries again after a page that failed. All three views work, and each comic says where it stands: **In library**, **No file** (the library has its details without the file), **On JMComic**, or how far its download is. A favorite offers what a result in Explore offers: read online, download and add, read from the library when its file is there, show in the library; a double click or Enter reads it. In this tab the search box filters the favorites that are loaded, by title, author or JM number, without going online; favorites that are not loaded yet are not looked through, which the row above the list says, so click **Load all** first to search all of them. **Sort** offers JMComic's two orders, **Date favorited** and **Date updated**; another order loads the list again. An account with several folders of favorites can choose one above the list. The favorites are fetched once while JMFolio runs, and **Refresh** fetches them again. JMFolio only shows favorites: it does not add or remove any.
- **Sort and column widths**: **Sort** offers date added, date updated, last read, JM number, title or author; choose the same order again to reverse it, or click a column heading. The choice is saved in the library. Date added and last read are your library's own times. Date updated is the comic's own date: the **Updated** date in its details, or the **Listed** date when it has none; comics with neither come last. The details on the right list both dates, and when the comic was added, when its details last changed and when it was last read. Drag a divider in the heading to change column widths: only the two columns beside it change, down to a minimum width, and a wider window gives its extra width to the title and the author. Click a JM number in the first column to copy it. For a search in **Explore JMComic**, **Sort** offers the four orders of the site: **Newest**, **Most liked**, **Most viewed** and **Most pictures**. JMComic does the sorting, so another order searches the same words again, from the first page; a JM number looks up one comic and is not sorted.
- **Views**: **View** offers **List**, **Cards** and **Large icons**, for the library and for JMComic's results; the choice is saved in the library, and a library that has not chosen shows large icons. The **View** menu offers the same. The list is the most compact. A card is one comic to a row with its cover, title, author, JM number, tags and status. Large icons puts the covers side by side, in as many columns as the window is wide. Clicking, selecting several, a double click or Enter to read, Delete and the arrow keys work the same in all three; cards and large icons have no headings, so use **Sort**. A cover is read when its card comes into view. The covers of JMComic results are fetched once scrolling has stopped, three at a time at most, and are kept in memory only, never on disk.
- **Tags**: **Tags** opens the tag panel: every tag of the library with its number of comics, sorted by number or by name, and a box to find a tag. Click a tag and the list shows only the comics that have it; click it again to take it out. With several tags chosen a comic must have them all, and the numbers in the panel say how many comics would remain with that tag as well. The chosen tags sit under the search box: the **×** on a tag takes it out and **Clear** takes out all of them. They work together with the search box and the sort order. The tags in the details on the right can be clicked too. A comic's tags are split at commas, semicolons, vertical bars, slashes and line breaks, in half or full width; case and width do not make another tag; comics without tags are under **(no tags)**. Tags filter the library only, and the choice is not saved.
- **JM search and downloads**: in **Explore JMComic** the search results take the place of the list; **More results** adds the next page and **Back to library** returns. Select a result and the details show its title and author at once, then, after a moment, its tags, chapters and cover; the cover is only a preview and is not saved to disk. **Download and add** starts the download, and you can search for the next comic meanwhile. A comic joins the library, with its title, author, tags and other details, only once every page has arrived and been counted; titles, tags and notes you entered are kept. JMComic says when a comic was updated only in its lists and search results; the details of one comic have the day it was listed alone. So a comic downloaded from **Explore JMComic** keeps the update date with it, and a later download with a later date replaces it. **Verify and update details** cannot fill that date in. A catalog entry without a ZIP offers **Download to library**, **Import ZIP…** and **Read online** in its details. The details of a selected result also show its likes, views and number of comments.
- **Reading online**: select a JMComic result and click **Read online**, or double-click it or press Enter, to read it without downloading it. The reader opens at once and fetches each page as you reach it, and the three after it; turning and jumping to pages, scrolling, zooming and full screen work as usual. The pages go into the library's temporary folder and are deleted when the reader closes; nothing is added to the library. The title bar says **reading online**, and **Download to library** in the toolbar downloads the comic as usual, through the task list. A page that does not come says why; click it to try again, while the other pages go on. The chapters of a comic follow one another as one book; the later chapters are counted while you read, three at a time, and until then the number of pages ends in **…**. The page you reached is remembered until JMFolio closes; once the comic is downloaded, it opens in the library on that page. A result whose ZIP is already in the library is read from the library.
- **Comments**: a comic in your library, a result in **Explore JMComic** or **My favorites**, and the reader's toolbar offer **Comments**, which opens the comic's comments on JMComic; no login is needed. The newest come first, each with its replies set in below it, and each says the day it was posted and its likes. JMComic gives 10 to a page: the first page or two come when the window opens, and the next whenever you scroll near the end; the top of the window says how many there are and how many are shown. A comment its writer marked as giving the story away stays hidden until you click **This comment gives the story away. Click to show it.** The text can be selected and copied. When a page does not come, the bottom of the window says why, and **Try again** fetches it again. The comments are fetched once while JMFolio runs, so opening them again asks nothing; **Refresh** fetches them anew from the newest. JMFolio only shows comments: it does not post any.
- **Progress and results of a download**: one comic downloads at a time, with up to 16 images in parallel by default. In **Library → Download settings…**, select 4, 8, 12 or 16, or enter a whole number from 1 to 32. The setting is saved per library and applies from the next comic, for both downloads and ZIP updates. A download says **Reading the comic's details…**, **Waiting for page 1 (N s)**, **Downloaded 12 of 40 pages**, **Packing the pages…**, and **Added to the library** once it is in. A request ends when the site does not respond for 10 seconds (a large page that keeps arriving is not a time-out); after two more tries the download ends, says which step got no response, and offers **Try again** and **Test connection…**. When a comic is not found and you are not logged in, it may need an account: **Log in and try again** downloads the same comic after the login. Missing pages are counted. **Cancel this download** shows **Canceling…** at once and the next comic starts; when the clean-up is done the result says how many pages were removed and that nothing was added. When the connection is lost or the disk is full, waiting tasks pause; **Try again** in the task list continues them.
- **Verify and update details** checks the selected comic’s title, author, tags, series, characters, page count, dates, description and cover against JMComic. For saved editions, it also checks local ZIP integrity and compares the ordered chapters and page filenames. If the release changed or its local ZIP is damaged or missing, JMFolio downloads and verifies a complete replacement first. The old ZIP goes to Recently Deleted. Custom names, notes and reading positions are kept. Catalog-only entries receive details only. When JMComic cannot provide details, JMFolio can still check the saved listing screenshot.
- **First check of an imported ZIP** may download the current release to identify the edition. An identifiable older JMFolio download can be updated in place. For a translation or custom edition that cannot be matched, JMFolio keeps the original and records the current JM page list. A later JM update is added as a separate edition. A replacement image at the same filename with an identical chapter and page list cannot be detected by a routine check.
- **Check library for updates**, immediately to the left of **Import files…**, checks every entry after one confirmation, including comics hidden by search or tag filters. Each comic has a task showing its progress, with cancel and retry controls. Closing the task list lets it continue in the background. The footer shows overall progress and results without a notice in the center of the main window.
- **Selecting several**: **Multi-select** next to Sort shows a column of boxes: while it is on, a click on a comic ticks or unticks it, and the box in the heading selects every comic shown, or none. Without it, Ctrl-click (Command-click on macOS) adds a comic, Shift-click a range, and Ctrl+A in the list selects every comic shown. With several selected, the details show how many and the actions for them: **Download the missing ones** (comics that can be read or are downloading are skipped), **Verify and update selected details** (one confirmation, then one comic at a time), **Export selected to Excel…** and **Move selected to Recently Deleted**. In the card and large icon views the box is at the top left of each card. JMComic results are selected one at a time.
- **Task list**: downloads and **Verify and update details** are tasks. The task list opens when a task starts; **Library → Task list…** and the task count at the bottom of the window (such as **Tasks: 1 running, 1 failed**) open it too. Each row is a task: what it does, the comic and its status, with a progress bar under the list for the running download or ZIP update. Once a task is over, its status starts with how it ended, **Succeeded**, **Canceled** or **Failed**, before the details, and the row is green, yellow or red. Rest the pointer on a status that is wider than its column to see all of it. Select a row to see the whole reason or result and what can be done; a verified comic lists each changed field as it was and as it is. Tick rows to **Cancel selected** or **Retry selected**. **Remove selected** takes the ticked tasks that are over off the list, failed ones included (Delete does the same); **Clear finished** takes finished and canceled rows off and leaves the failed ones. Neither touches the library. A double click goes to the comic in the main list. Downloads and checks run side by side, one of each at a time, and a comic gets one task at a time. Moving to Recently Deleted, restoring and deleting permanently are done at once and are not tasks; what they could not do is listed here with the reason and can be tried again. Closing the task list stops nothing.
- **The details on the right**: the buttons, the cover and the text scroll together as one block when they do not fit, with the wheel or the touchpad anywhere on the right; selecting another comic goes back to the top. Text can be selected by dragging and copied with Ctrl+C (Command+C on macOS) or **Copy** in the right-click menu.
- **Read**: select a comic and click **Read**; a comic you have read shows **Continue · page N**. Choose **Single page** or **Scroll**; the page carries over when you switch. The page bar has **First**, **Previous**, a page box, **Next** and **Last**; type a number in the page box and press Enter to jump. A comic with chapters has a **Chapter** row as well: choose a chapter in the box to go to its first page, step with **Previous chapter** and **Next chapter**, and type a page in **Page in this chapter** to go to that page of it. A comic downloaded from JMComic has a folder in its ZIP for each chapter, and a ZIP of your own is divided by its folders; read online, the chapters have JMComic's names, and choosing a later chapter whose pages are not counted yet first counts the chapters before it, then goes there. In Single page, the wheel, the touchpad or a click on the left or right half turns the page. In Scroll, use the wheel, touchpad, scrollbar or Page Up/Page Down. Left/Right move by page, Home and End go to the start and end, and Space advances one page or one screen. Ctrl+plus/minus (Command on macOS) or Ctrl+wheel zooms, and **Fit to window** or Ctrl+0 resets; drag an enlarged page to pan. F11 toggles full screen and Escape leaves it. The page is saved per edition.
- **Manage files**: **Manage files…** in the details lists the comic's editions, cover and screenshots. Rename an edition to choose it by name when reading. Move an edition or a screenshot to another JM number; the reading position goes with the edition. **Replace…** sets a new cover image, or swaps an edition's ZIP and keeps its name and position. **Move to Recently Deleted** removes a file you don't need.
- **Recently Deleted**: a whole comic or a single file you move to Recently Deleted goes to the `Recently Deleted` folder in the library. In **Library → Recently Deleted…**, tick the items to act on: **Restore** puts them back, with their details and reading positions; **Delete permanently…** removes them from the disk after a confirmation, to free space, and cannot be undone. An item with a file that another program has open is not half deleted: it stays whole and is listed in the task list, where it can be tried again once that program is closed. Before moving a whole comic to Recently Deleted, close its reader and cancel its running tasks.
- **JMComic account and connection** lets you log in to view comics that require an account. **Keep me logged in** is checked by default. JMFolio saves the session in the current library and restores it when you reopen that library. Your password is sent only to JMComic. Clear the checkbox for a single session. Opening favorites or account details uses the restored session. If JMComic declines a private request, JMFolio offers to log in again.
- **JM account window**: once you are logged in, the button at the top right says **JM account (your name)** and opens the **JM account** window:
  - The account's level, experience, coins and favorites with their limit. **Refresh** reads them from JMComic again with the session alone, without the password, also for a kept login.
  - **Daily check-in**: this month's calendar (✓ checked in, – missed, ★ bonus day, today boxed), the progress toward the rewards and the rewards for 3 and 7 days in a row. **Check in** checks you in for today and says, beside it and in the status line, what coins and experience it brought, or that you were checked in today already. It works for a kept login too. The day is JMComic's, by China's time, which may not be the day on your computer.
  - **Open on JMComic's website** opens your page on the JMComic website in the browser. The website's address changes, so JMFolio finds the one in use through JMComic's permanent address first; without it, the website's home page opens. The browser logs in to the website on its own.
  - **Log out of JMComic** logs out and removes the session saved in the library.
  - Nothing of this is saved: JMFolio reads it from JMComic when it is first needed after a start. **Test JMComic connection…** checks the catalog and the images separately, using the selected comic when available. Connections follow the system proxy settings.
- **What buttons do**: rest the pointer on any button and a sentence says what it does. While a button is gray, the hint also says why it cannot be used now, and a click on the gray button says the same in a dialog, with what to do. Clicking **Read** on a comic that is not saved on this computer, for example, offers Download to library, Read online and Import ZIP. Such a comic says so in red on the right.
- **Library menu**: **Switch library…**, **Export to Excel…**, **Recently Deleted…**, **Task list…**, **Download settings…** and **Show in folder**. Exported workbooks have cover thumbnails and filters, and their headers follow the interface language. Importing accepts English or Chinese headers, including the "JM号" and "JM number" headers of earlier versions. On Windows the **Library** and **View** menus are a row at the top of the window, and JMFolio draws the menus they open and the right-click menu itself, so that they follow the appearance; they work as before, and Tab reaches the names, where Enter opens the menu.
- **View menu and zoom**: besides the three views, the **View** menu has the zoom, from 50% to 200%: the text, the buttons, the rows, the cards and the covers grow or shrink together. The zoom is saved in the library, and the window opens again when you change it.
- **Windows**: the main window opens at 1680×1050 and the reader at 1050×1680, or as much of that as the screen has room for. Every window that opens appears in the middle of the screen, the task list, the tag panel, message boxes and file choosers included; with several screens, of the one the main window is on, where menus stay too. (On macOS and Linux the system still places its message boxes and file choosers.)
- **Status line**: the larger line at the bottom left says what JMFolio is doing or has just done: which comic is being read online, how many files were just handled. Individual actions also show a notice in the center of the main window for about two seconds. The whole-library check shows its summary in the footer. Its color says how that went: green for what worked, red for what failed, yellow for what was canceled or left undone without an error, and the usual color otherwise. Rest the pointer on it to see all of a status that is cut short.
- **Language**: choose 中文 or English next to **Language** at the bottom right; the window reopens in that language. The choice is saved in the library.
- **Appearance**: choose **Follow system**, **Light** or **Dark** next to **Appearance** at the bottom right. It changes at once, without reopening the window, and is saved in the library. **Follow system**, the default, uses the light or dark setting of Windows or macOS and takes a changed setting when you come back to JMFolio's window; on Linux it is light. The main window, the reader, the dialogs, the menus and the drop-down lists all follow, and so does the title bar on Windows and macOS. Message boxes and file choosers are drawn by the system and follow its own setting.

JMFolio connects to the JMComic catalog in the background at startup. If you choose **Read online** during the check, the selected comic opens once the connection succeeds. A failed check shows a warning and you can keep using your local library. JMFolio also goes online when you open **Explore JMComic** (for its list, and the covers in view in the card and large icon views), open **My favorites** (for the account's favorites and the covers in view), search JMComic (which includes the details and the cover of a result you select), read online, open a comic's comments, download, verify or update comics, log in or restore a saved login, open the **JM account** window (for the account's details and its check-in), check in, click **Open on JMComic's website** (to find the website's address), test the connection, or check for software updates. Everything else works on your computer.

### Cloudflare R2 cloud library

Choose **Library → Connect to database…** and enter your R2 S3 endpoint, bucket, prefix and access keys. Connect or refresh to load the catalog, or test the connection to check its permissions. Drag in a `.jmfolio-r2` file to import a shared connection. JMFolio keeps its own copy under `Connections` in this library. Exports can have a passphrase. Give readers a separate read-only bucket credential. Deleting the saved connection removes the local file shown in the confirmation; the books in R2 stay available.

Storage labels appear in the list, cards and large icons, including Explore and My favorites. Upload local editions or save a cloud copy using the right panel. ZIP imports and JM downloads can target this device, R2 or both. **Import existing bucket ZIPs…** lets you select existing files to catalog without removing the originals.

**Read online** opens the R2 edition when available, downloading and checking a temporary ZIP that is cleared when the reader closes. It uses JM when the comic is absent from the cloud library. Library checks update existing copies and keep cloud-only books in R2. Notes and reading positions stay local. Deleting a cloud copy affects everyone using that bucket.

### Updating

Click **Check for updates** at the bottom right. A new version downloads in the background and installs the next time JMFolio starts, or click **Restart and update**. An update replaces only the program files; your library, also one in `Data` in the program folder, and the remembered library stay as they are, and if the new version does not start, the previous one comes back. JMFolio checks once after it starts; turn that off in the **Check for updates** window. The component that downloads from JMComic (jmcomic) also updates through this check, without a new JMFolio: the comic downloading when it arrives finishes as it started, and the next one uses the new component; while you are logged in to JMComic it waits until you log out or JMFolio starts again. If a new component does not load, JMFolio keeps the one it had.

Update a source checkout with git. When the program is in a folder it cannot write to (such as Program Files), or on macOS when `JMFolio.app` is directly in Applications, it cannot update itself and **Check for updates** offers the releases page instead. With the Windows installer, install the new version over the old one; `Data` and the remembered library are kept. With a package you extract, extract the new version into a new folder and copy `.folio-library` from the old program folder; when the library is in `Data` in the old folder, move the `Data` folder over as well, then delete the old folder.

### License

JMFolio is released under the [MIT License](LICENSE). The `licenses` folder in each package (on macOS, `JMFolio.app/Contents/Resources/licenses`) lists the bundled third-party software and their licenses in `THIRD-PARTY-NOTICES.txt`. The OCR language data comes with an [Apache 2.0 license](tessdata/LICENSE.txt) and a [notice](tessdata/NOTICE.txt).

### Running from source

For developers. On Windows, install 64-bit Python 3.10 or newer with Tk and the `py` launcher, then run `Start JMFolio.cmd`; it creates `.venv` in the project folder and installs the dependencies (internet needed the first time). Elsewhere:

```sh
python3 -m venv .venv
.venv/bin/pip install Pillow openpyxl tesserocr tkinterdnd2 jmcomic==2.7.12 "boto3>=1.38,<2" "keyring>=25,<27" pycryptodome
.venv/bin/python folio.py
```

Run the tests with `python -m unittest discover -s tests`. To build a package, install `pyinstaller` and run `pyinstaller --noconfirm JMFolio.spec`; the result is in `dist/`. Running **Build packages** by hand in GitHub Actions gives seven artifacts, each a file to download as it is: the four packages, the Windows installer and the two macOS disk images. Pushing a `vX.Y.Z` tag also creates a draft release from them.
