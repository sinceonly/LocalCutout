# Build and test

Use Python 3.12 x64 on Windows. Run commands from the repository root.
For the browser service without the tray, create a virtual environment first:

```powershell
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -r history-beta/LocalCutout-History/requirements.txt
.venv/Scripts/python history-beta/LocalCutout-History/run.py
```

Tests additionally require pytest and httpx. Browser integration checks require Playwright with Chromium. Run from history-beta/LocalCutout-History: `python -m pytest tests`. From the root use `node test-panel.cjs` for Photoshop mocks.

## Full Windows installer / Windows 完整安装包

For a new PC, download the [Setup ZIP](https://github.com/sinceonly/LocalCutout/releases/tag/v1.8.3). Do not use the GitHub source archive.

新电脑请下载 [Setup 完整安装包](https://github.com/sinceonly/LocalCutout/releases/tag/v1.8.3)，无需安装旧版本。GitHub 自动生成的源码包不能直接安装。

The [Windows workflow](.github/workflows/publish-full.yml) is the build reference. Use a clean checkout, Python 3.12.10 x64, Visual Studio x64 CRT and OpenMP redistributables, Node and NSIS 3. Run `python scripts/build_runtime.py` to verify the embedded Python and pinned wheel hashes and bundle the redistributables. Run `python package_panel.py`, then compile as shown in the workflow without `UPGRADE_ONLY`. Do not commit the runtime or model files.

Before publishing, the workflow tests the application and panel mocks, installs the EXE on a disposable Windows runner, starts the installed web service, verifies the CCX archive, downloads the default model, checks a CPU-generated PNG and tests uninstall with retained data. Do not run the install/uninstall test on your daily workstation.

构建流程校验 Python 和依赖哈希，打包微软运行库，在临时 Windows 环境中安装程序，验证本机服务、插件压缩包、首次模型下载、CPU 抠图及卸载时保留数据。安装包不含模型权重。自动测试不能替代 Photoshop 实机验证。

## Photoshop release contract / 插件更新规范

Publish the standalone asset as `LocalCutout-PS-X.Y.Z.ccx` on a **stable** release in this repository. The desktop checks the first 100 releases, ignores drafts and prereleases, and compares the numeric panel version, not the desktop tag. Keep plugin ID `com.riva.localcutout.local14`, increment the Adobe manifest version separately, verify the package checksum and keep the CCX under 2 MiB. Include one short line per language at column one, as in [RELEASE.md](RELEASE.md):

    zh: 简要说明此次插件变更。
    en: Describe the panel change in one sentence.

插件单独更新时，上传版本号更高的独立 CCX 到正式 Release，保留 GitHub 的 SHA-256 摘要。不要只替换同名附件、上传 ZIP 或只发布预览版。插件单独发布时不要取代最新桌面版的 Latest 标记。桌面端每次正式发版前须同步修改工作流中的版本号、附件名与说明。
