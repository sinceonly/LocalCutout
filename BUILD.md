# LocalCutout 2.0

This source export contains the Windows desktop app, the studio workspace, Photoshop CCX and plugin sources, tests and installer source. No model, Python runtime or user data is included.

Use Python 3.12. Run python package_panel.py to verify the included CCX. For a new plugin release, update the plugin, manifest, version metadata and matching checksum in app/panel_check.py. Run node test-panel.cjs and node test-panel-connect.cjs. Under history-beta/LocalCutout-History run python -m pytest tests with the dependencies, pytest, httpx, pymatting and Playwright installed. Set LC_BROWSER to a local Chromium executable. Tests use synthetic input and processors.

Restore the original Windows x64 runtime directory under history-beta/LocalCutout-History/runtime from the verified desktop package, matching RUNTIME_MANIFEST.json. From the root, run makensis installer/localcutout-upgrade.nsi using NSIS 3.11. Define UPGRADE_ONLY for the smaller in-place updater. Keep the legacy registry keys for migration. Use a Windows machine for final installation and Photoshop validation.

## Release build

Use the manual Windows build workflow in .github/workflows/publish-full.yml on a clean checkout. It rebuilds the runtime via scripts/build_runtime.py, checks the application, packages Setup and Update, runs a Windows smoke test, and uploads workflow artifacts for review. It does not publish a Release. Recalculate checksums for any rebuilt artifacts. The public version is 2.0 and the Adobe package counter is 2.0.20 to allow in-place upgrades.
