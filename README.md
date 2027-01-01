<div align="center">

<img src="plugin/brand.png" width="94" alt="LocalCutout" />

<h1>LocalCutout 2.0</h1>

<p><strong>在本机批量去背景，在 Photoshop 里生成可编辑蒙版。</strong><br>
Local background removal for Windows and Photoshop.</p>

<p>
<a href="https://github.com/sinceonly/LocalCutout/releases/download/v2.0-windows/LocalCutout-2.0-Windows-x64-Setup.zip"><strong>下载 Windows 版</strong></a> &nbsp; · &nbsp;
<a href="https://www.youtube.com/watch?v=NKPQ2SWRTDk">观看演示</a> &nbsp; · &nbsp;
<a href="#install">安装与升级</a> &nbsp; · &nbsp;
<a href="https://github.com/sinceonly/LocalCutout/releases/tag/v2.0-windows">更新日志</a> &nbsp; · &nbsp;
<a href="#english">English</a>
</p>

<p>
<img alt="Version 2.0" src="https://img.shields.io/badge/LocalCutout-2.0-155EEF?style=flat-square">
<img alt="Windows 10 and 11 x64" src="https://img.shields.io/badge/Windows-10%20%2F%2011%20x64-225AB8?style=flat-square">
<img alt="Photoshop 25+" src="https://img.shields.io/badge/Photoshop-25%2B-082B50?style=flat-square">
</p>

<a href="https://www.youtube.com/watch?v=NKPQ2SWRTDk"><img src="media/preview.gif" width="860" alt="观看 LocalCutout 批量去背景与 Photoshop 蒙版操作演示"></a>

</div>

## 2.0 有哪些变化？

工作台与 Photoshop 统一使用 **BiRefNet Lite**。不限处理次数。已有历史记录和本机模型文件可保留，旧批次重试时使用 Lite。

| 工作场景 | 现在可以做什么 |
| --- | --- |
| 失败重试 | 直接重试失败的图片，已成功的结果留在原历史批次。右上角可导出诊断日志。 |
| 白底商品图 | 智能模式先检查背景与轮廓。适合快抠的图层直接生成蒙版，复杂素材自动交给 AI。 |
| 批量处理 | 在左侧队列单独移除选错的图片，在中央画布对比原图和结果，从右侧导出 PNG 或 ZIP。 |
| Photoshop 多图层 | 一键生成可编辑图层蒙版。需要精细处理时，直接在面板开启「仅用 AI 精抠」。 |
| 同时运行多个设计软件 | 可用内存不足 2 GiB 时，符合条件的图层仍能快抠。需要 AI 的图层会跳过，可稍后重试。 |
| 回看历史结果 | 按批次浏览缩略图、重新下载或删除本地记录。 |

<a id="install"></a>

## 安装与升级

**第一次使用，下载 [LocalCutout 2.0 完整安装包](https://github.com/sinceonly/LocalCutout/releases/download/v2.0-windows/LocalCutout-2.0-Windows-x64-Setup.zip)**（约 112 MB）。支持 Windows 10 / 11 x64，已内置运行环境和 Photoshop 插件。只使用网页工作台时无需安装 Photoshop。

1. 解压 ZIP，运行 Setup。首次启动时保持联网，唯一的 Lite 模型会在后台下载，约 224 MB，之后可复用本机缓存。
2. 双击系统托盘图标打开工作台。拖入图片，点击「开始抠图」，检查边缘后导出透明 PNG 或整批 ZIP。
3. 使用 Photoshop 时，在工作台的「插件」页安装内置插件，并通过 Creative Cloud 确认。打开 Photoshop 25 或更高版本，选择 8 位 RGB 文档中可见、未锁定且没有蒙版的普通像素图层。

<details>
<summary><strong>已安装 LocalCutout？下载小体积更新包</strong></summary>

先保存工作，备份安装目录中的 `data` 文件夹。关闭 Photoshop，从托盘退出 LocalCutout，再解压并运行 [2.0 更新包](https://github.com/sinceonly/LocalCutout/releases/download/v2.0-windows/LocalCutout-2.0-Windows-x64-Update.zip)（约 680 KB）。如提示缺少兼容运行环境，请使用完整安装包。

**先更新桌面端，再安装内置插件。** 旧版插件中心可能找不到新版。已升级桌面端的用户也可[单独下载 Photoshop 插件](https://github.com/sinceonly/LocalCutout/releases/download/v2.0-windows/LocalCutout-PS-2.0.ccx)。Adobe 安装时可能显示内部版本 2.0.21。

</details>

<details>
<summary>图片保存在哪里？为什么 Windows 提示发布者未知？</summary>

图片在本机处理。历史记录保存在本机，删除批次前请先导出重要结果。首次获取模型和主动检查插件更新需要联网。

Windows 安装程序和更新程序尚未进行代码签名。请从本仓库下载，对照 [SHA-256 校验清单](https://github.com/sinceonly/LocalCutout/releases/download/v2.0-windows/LocalCutout-2.0-SHA256.txt) 检查文件。无需关闭 Windows 安全防护。

</details>

<a id="english"></a>

## English

Use **Feedback** in the workspace or Photoshop panel to open an email draft. No images or logs are attached automatically.

**[Download LocalCutout 2.0 for Windows x64](https://github.com/sinceonly/LocalCutout/releases/download/v2.0-windows/LocalCutout-2.0-Windows-x64-Setup.zip)** · [Update an existing installation](https://github.com/sinceonly/LocalCutout/releases/download/v2.0-windows/LocalCutout-2.0-Windows-x64-Update.zip) · [Release notes](https://github.com/sinceonly/LocalCutout/releases/tag/v2.0-windows)

Retry failed images without reselecting files. Export diagnostics from the top bar. Process images locally in batches, compare edges and export transparent PNGs or a ZIP. The Photoshop panel creates editable masks. Automatic mode tries fast removal for suitable white backgrounds and uses AI for more complex images.

- **Install** on Windows 10 or 11 x64. Extract Setup and run the installer. BiRefNet Lite is the only model. It downloads once in the background (about 224 MB). Windows installers are unsigned. Check the release checksums before running.
- **Upgrade** by backing up the data folder, closing Photoshop and quitting LocalCutout from the tray. Update the desktop app first, then install the bundled panel from Plugins via Creative Cloud. Photoshop 25+ is required for the panel only.
- **Low memory** allows fast removal on eligible layers. AI needs at least 2 GiB available RAM. Retry skipped layers after freeing memory.

## 项目与反馈

在工作台右上角或 Photoshop 面板点击「问题反馈」，打开邮件草稿。也可直接写信至 [kristenstella688@gmail.com](mailto:kristenstella688@gmail.com?subject=Local%20cutout%E9%97%AE%E9%A2%98%E5%8F%8D%E9%A6%88)，请统一使用主题 **Local cutout问题反馈**。图片和日志不会自动附加。


[反馈问题](https://github.com/sinceonly/LocalCutout/issues) · [构建说明](BUILD.md) · [第三方组件](history-beta/LocalCutout-History/THIRD_PARTY_NOTICES.md)

反馈时请注明 Windows 和 Photoshop 版本、处理模式和耗时。请先遮挡私人素材、文件路径和配对码。

<details>
<summary>历史版本 / Previous releases</summary>

[2.0 初版](https://github.com/sinceonly/LocalCutout/releases/tag/v2.0) · [1.8.3](https://github.com/sinceonly/LocalCutout/releases/tag/v1.8.3) · 支持独立更新 Photoshop 插件。更早的测试版保留在 [Releases](https://github.com/sinceonly/LocalCutout/releases) 中，仅供回溯。

</details>

<details>
<summary>♡ 支持作者 / Support plxsd</summary>

谢谢你的打赏～ Thank you for supporting LocalCutout!

<img src="plugin/support-qr.png" alt="微信打赏 / WeChat" width="220">

</details>

<div align="center">

Made with love by <strong>plxsd</strong> · Built with ChatGPT (Codex)

</div>

