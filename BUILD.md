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
