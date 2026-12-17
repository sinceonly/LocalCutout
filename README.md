# <img src="plugin/brand.png" width="38" alt=""> LocalCutout 1.8.3

**作者 / Created by plxsd** · AI 协作 / Built with ChatGPT (Codex) · Windows x64 · Photoshop 插件与浏览器 · English / 简体中文

[下载 Windows 完整安装包 / Download Windows Setup](https://github.com/sinceonly/LocalCutout/releases/download/v1.8.3/LocalCutout-1.8.3-Windows-x64-Setup.zip) · [中文说明](#中文说明) · [English](#english)

**重大更新 · Photoshop 插件独立更新 / Photoshop updates via GitHub**

桌面版 **1.8.3** 已内置 **Photoshop 插件 1.8.5**。打开 **LocalCutout → 插件 → 检查更新**，查看 GitHub 正式版和一句话更新说明。发现新版后点击更新，在 Adobe Creative Cloud 确认即可，无需重装桌面端。连接失败仍可安装内置插件。

**Desktop 1.8.3 includes Photoshop panel 1.8.5.** Go to **Plugins → Check for updates** for the latest stable panel and a short summary. Choose Update and confirm in Creative Cloud. No desktop reinstall required.

| 选择下载 / Choose a download | 适用情况 / When to use |
|---|---|
| [Setup · Windows x64](https://github.com/sinceonly/LocalCutout/releases/download/v1.8.3/LocalCutout-1.8.3-Windows-x64-Setup.zip) | 首次安装，内置运行环境 / New PC, runtime included |
| [Update · Windows x64](https://github.com/sinceonly/LocalCutout/releases/download/v1.8.3/LocalCutout-1.8.3-Windows-x64-Update.zip) | 已装兼容的 1.8 系列，先退出托盘程序 / Quit the existing 1.8 tray app first |
| [Photoshop 1.8.5 · CCX](https://github.com/sinceonly/LocalCutout/releases/download/v1.8.3/LocalCutout-PS-1.8.5.ccx) | 只更新插件，需桌面端 / Panel only, requires the desktop engine |

### [▶ 在 YouTube 观看完整版 / Watch the full demo on YouTube](https://www.youtube.com/watch?v=NKPQ2SWRTDk)

[![LocalCutout · 批量去背景与 Photoshop 可编辑蒙版 / Batch background removal and editable Photoshop masks](media/preview.gif)](https://www.youtube.com/watch?v=NKPQ2SWRTDk)

## 中文说明

LocalCutout 是一款面向设计工作的本地抠图工具。可以直接在 Photoshop 中为图片生成可编辑蒙版，也可以在浏览器中批量处理并保存透明 PNG。图片在本机处理，无需上传云端。

### 为什么做这个项目

我是视觉设计师，希望减少日常抠图、导出和重新导入素材的重复操作。为了给 Photoshop 和 Illustrator 留出 GPU 资源，当前版本只使用 CPU 推理。PS 插件会先尝试适合白底素材的快速处理，条件不满足时再使用 AI 模型。

### 主要功能

- Photoshop 一键抠图，生成可编辑的图层蒙版。
- 适合条件的白底素材优先快速处理，可选择仅用 AI。
- 浏览器批量抠图，单张 PNG 或整批 ZIP 保存。
- 浏览器任务支持取消、进度与耗时显示、本机历史记录。
- 英文与简体中文切换，各界面分别记住语言偏好。
- Windows 图形化安装、安装位置选择和卸载程序。

### 安装与首次使用

**适用系统：Windows 10/11 64 位。PS 插件最低要求 Photoshop 25.0（2024）；旧版本不支持。macOS 版尚未发布。**

1. [下载 1.8.3 完整安装包](https://github.com/sinceonly/LocalCutout/releases/download/v1.8.3/LocalCutout-1.8.3-Windows-x64-Setup.zip)，解压后双击 **LocalCutout-1.8.3-Windows-x64-Setup.exe**。无需旧版或单独安装 Python。
2. 启动 LocalCutout，首次准备需联网下载约 224 MB 的默认模型。请保持托盘程序运行。
3. 需要 PS 插件时，打开 LocalCutout 的 **插件** 页，点击 **安装 Photoshop 插件**，并在 Adobe Creative Cloud 中确认。
4. 打开 Photoshop 的 **插件 → LocalCutout**。右键系统托盘的 LocalCutout 图标，选择复制 Photoshop 配对码，在五分钟内粘贴到插件并连接。
5. 使用 **RGB、8 位**文档，选中可见、无现有蒙版或效果的普通像素图层，点击 **一键抠图 / Remove background**。

[发布说明与校验值](https://github.com/sinceonly/LocalCutout/releases/tag/v1.8.3) · 安装包已包含插件，无需单独下载 CCX。Code → Download ZIP 只下载源码。

### 浏览器批量处理

双击系统托盘图标打开网页，选择图片后开始处理。每批最多 50 张，支持 JPG、PNG、WebP；每张文件不超过 20 MB、2500 万像素。完成后保存 PNG 或 ZIP。

原图与结果保存在本机历史，直到手动删除。请定期清理不需要的记录。PS 插件通过本机端口 8769 连接后台。

### 语言与常见问题

- **网页语言**：页面右上角切换。
- **PS 插件语言**：面板顶部切换。
- **桌面语言**：右键系统托盘图标 → Language。
- **模型下载慢或失败**：检查网络，从网页重试准备，必要时导出错误日志。
- **提示可用内存不足 2 GB**：当前版本会在内存不足或检测失败时停止 PS 任务；先查看任务管理器中的可用内存。
- **网页保存后找不到图片**：若选择了保存位置，请到所选文件夹查看；若交给浏览器下载，按 Ctrl+J 查看下载记录。
- **版本兼容**：PS 2026 已有用户实际使用反馈；PS 2024/2025 仍需更多实机测试。

### 开发与署名

产品设计与项目主导：**plxsd**。**ChatGPT（Codex）** 协助编写代码、测试和制作宣传片。源码构建与测试见 [BUILD.md](BUILD.md)。

本项目使用 rembg、BiRefNet、IS-Net 和 ONNX Runtime，底层模型属于第三方成果，详见 [第三方说明](history-beta/LocalCutout-History/THIRD_PARTY_NOTICES.md)。源码不包含 Windows 运行环境或模型权重。

如果这个工具帮你节省了时间，欢迎 Star 或提交问题反馈。提交日志前请去掉私人图片、路径、配对码等信息。点击下方“打赏 / Support plxsd”可查看收款码。

---

## English

Remove backgrounds in Photoshop without leaving your document, or turn a batch of images into transparent PNGs in your browser. Images are processed on your computer.

## Why I built this

I wanted a faster way to cut out product photos while working in Photoshop and Illustrator. LocalCutout runs inference on the CPU to leave the GPU available for design work. In Photoshop it tries a quick mask for suitable white backgrounds before falling back to an AI model.

## Get started

1. On Windows 10/11 x64, [download the full Setup ZIP](https://github.com/sinceonly/LocalCutout/releases/download/v1.8.3/LocalCutout-1.8.3-Windows-x64-Setup.zip), extract it and run **LocalCutout-1.8.3-Windows-x64-Setup.exe**. No prior version or Python installation is required. The Photoshop panel is included.
2. Launch LocalCutout. The default model downloads once (about 224 MB) and requires internet access. Keep the tray app running.
3. **Photoshop 25.0+**: open **LocalCutout → Plugins → Install Photoshop plugin** and confirm in Creative Cloud. Open **Plugins → LocalCutout**. Copy a pairing code from the tray menu and paste it within five minutes. Select visible pixel layers in an 8-bit RGB document. Choose **Remove background** for an editable mask.
4. **Browser**: double-click the tray icon. Select up to 50 JPG, PNG or WebP files, 20 MB and 25 megapixels per image. Download individual PNGs or a ZIP.

The browser stores originals and results locally until you delete them. The Photoshop panel uses the local service on port 8769. Each interface remembers its language separately. The Photoshop language button stays at the top of the panel.

## Project status

Windows 1.8.3 stable. This source snapshot does not include the Windows runtime, trained weights, or a macOS release. See [Build and test](BUILD.md).

## Credits

Product design and project direction: **plxsd**. **ChatGPT (Codex)** assisted with development, testing and the demo video.
LocalCutout uses rembg, BiRefNet, IS-Net and ONNX Runtime. The underlying models are third-party work. See [third-party notices](history-beta/LocalCutout-History/THIRD_PARTY_NOTICES.md).

If LocalCutout saves you time, star the project or share a reproducible issue. Please remove private images, paths and pairing codes from reports.

© 2026 plxsd · LocalCutout

**Made with love by plxsd.**

如果 LocalCutout 帮你节省了时间，欢迎请我喝杯咖啡，支持项目持续更新。

If LocalCutout saves you time, consider buying me a coffee to support future development.

<details>
<summary>♡ 打赏 / Support plxsd</summary>

谢谢你的打赏～

Thank you for your support!

<img src="plugin/support-qr.png" alt="WeChat support QR code" width="300">

</details>
