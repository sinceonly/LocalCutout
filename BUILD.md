# Build and test

Use Python 3.12 x64 on Windows. Run commands from the repository root.
For the browser service without the tray, create a virtual environment first:

```powershell
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -r history-beta/LocalCutout-History/requirements.txt
.venv/Scripts/python history-beta/LocalCutout-History/run.py
```

Tests additionally require pytest and httpx. Browser integration checks require Playwright with Chromium. Run from history-beta/LocalCutout-History: `python -m pytest tests`. From the root use `node test-panel.cjs` for Photoshop mocks.

## Windows installer

Use NSIS 3 Unicode and Python 3.12. The update targets compatible existing runtimes and cannot be installed from scratch.

```powershell
py -3.12 package_panel.py
makensis -DUPGRADE_ONLY installer/localcutout-upgrade.nsi
```

For a full build, put the Windows embedded Python distribution, wheels and VC runtime matching RUNTIME_MANIFEST.json in history-beta/LocalCutout-History/runtime. Include licenses. Omit -DUPGRADE_ONLY. Never commit this directory.

To enable voluntary support, pass -DSUPPORT_URL=https://... with the creator's verified public HTTPS donation page before the NSIS script path. Without a URL the link is hidden. Changing the display name does not require replacing the existing Photoshop plugin ID.

## Full release build / 完整安装包构建

The `Build and publish full Windows installer` GitHub Actions workflow assembles a fresh Windows x64 runtime, checks Python and wheel hashes against RUNTIME_MANIFEST.json, runs application tests and panel mocks, checks runtime imports, and compiles the full NSIS installer. The first model download still needs internet access.

完整安装包在 Windows runner 上构建：校验 Python 与依赖哈希、执行应用测试和插件模拟测试、验证内置运行库加载，然后编译安装程序。安装包不包含 AI 模型权重，首次准备仍需联网。

Download the **Setup ZIP** from Releases for a new computer. Update-only publishing has been retired. Automated tests do not certify every Photoshop version or hardware configuration.

新电脑请下载 Releases 中的 **Setup ZIP**。已停用仅升级包发布流程。自动化测试不等于所有 Photoshop 版本与硬件配置均已通过实机验收。
