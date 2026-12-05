# 从源码运行 · Running from source

[中文使用指南](user-guide.md) · [English guide](user-guide.en.md)

发行包已经包含运行环境。下面是修改代码、跑测试和打包的步骤。The release packages include the runtime. Use these steps to run or build a checkout.

应用写文件时只使用安装目录、当前书库，或用户为导出、快捷方式等操作明确选择的目录。这也适用于密钥、日志、崩溃恢复、第三方组件的临时文件和写入过程中用的暂存文件。目标不可写时提示用户。迁移旧版数据时只清理已确认的旧记录。

Keep application writes inside the installation, the selected library, or a destination the user explicitly chooses. This includes keys, logs, recovery snapshots, third-party temporary files and atomic writes. Report an unwritable destination. During migration, remove only the identified legacy record.

## Windows

安装带 Tk 和 `py` 启动器的 64 位 Python 3.10 或更新版本，然后运行仓库里的 `Start JMFolio.cmd`。第一次运行会创建 `.venv` 并联网安装依赖，以后用同一个脚本启动。

Install 64-bit Python 3.10 or newer with Tk and the `py` launcher. Run `Start JMFolio.cmd`. On first use the script creates `.venv` and installs the dependencies. Use the same script on subsequent runs.

## macOS / Linux

使用带 Tk 的 Python，在仓库根目录运行以下命令。Run these commands from the checkout with a Python installation that includes Tk.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install Pillow openpyxl tesserocr tkinterdnd2 jmcomic==2.7.12 "boto3>=1.38,<2" "keyring>=25,<27" pycryptodome
.venv/bin/python folio.py
```

## 测试和打包 · Tests and packaging

激活虚拟环境后，在仓库根目录运行。Activate the virtual environment first, then run:

```sh
python -m unittest discover -s tests
python -m pip install pyinstaller
python -m PyInstaller --noconfirm JMFolio.spec
```

打包结果位于 `dist/`。手动运行 GitHub Actions 的 **Build packages** 可生成 Windows、两种 Mac 和 Linux 的试用包。源码检出用 Git 更新。要制作正式版，`app_paths.VERSION` 与 Git 标签 `vX.Y.Z` 需要一致。标签构建会创建 Release 草稿。发布前核对七个发行文件，以及用于应用内更新的 `update.json` 和 `update.json.sig`。项目发布的 JM 组件也可以随已签名清单分发。[构建工作流](../.github/workflows/build.yml)

Packages are written to `dist/`. Run **Build packages** manually in GitHub Actions for trial builds of the four targets. Use Git to update a source checkout. For a release, the `vX.Y.Z` tag must match `app_paths.VERSION`. A tag build creates a draft release. Check the seven distribution files and the `update.json` and `update.json.sig` files used by the updater before publishing. The project can also distribute a JM component through the signed update list. [Build workflow](../.github/workflows/build.yml)

JMFolio 使用 MIT 许可证。发行包里 `licenses/THIRD-PARTY-NOTICES.txt` 列出随附软件和许可，Mac 上位于 `JMFolio.app/Contents/Resources/licenses/`。JMFolio uses the MIT license. The packaged notices under `licenses/` list the components included in each build. [MIT](../LICENSE) · [OCR 数据声明 / OCR data notice](../tessdata/NOTICE.txt)
