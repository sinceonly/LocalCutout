# LocalCutout 2.0

zh: 智能识别白底商品，按可用内存安排快抠，支持逐张移除图片和可编辑的 Photoshop 蒙版。
en: Smart white-background removal, memory-aware processing, individual queue removal and editable Photoshop masks.

## 选择下载文件

| 使用场景 | 文件 |
| --- | --- |
| 新电脑或需要修复运行环境 | LocalCutout-2.0-Windows-x64-Setup.zip |
| 已有兼容安装，保留本机运行环境 | LocalCutout-2.0-Windows-x64-Update.zip |
| 单独安装 Photoshop 插件，需先安装桌面端 | LocalCutout-PS-2.0.ccx |
| 查看源码和构建流程 | LocalCutout-2.0-Source.zip |

## 本次更新

- Photoshop 默认智能判断白底商品，保留浅色轮廓和商品内部文字。复杂素材可选择 AI 精抠，结果写入可编辑的图层蒙版。
- 智能模式按可用内存与图层大小判断是否可以快抠。低于 2 GiB 可用内存时，符合条件的图层仍可快抠。需要 AI 且内存不足的图层会跳过，可在释放内存后重试。
- 网页工作台使用左侧队列、中央预览和右侧设置。处理前可单独移除误选图片。历史记录采用缩略图预览，支持查看、下载和删除。
- 默认模型在首次使用时后台下载，约 224 MB，可复用本机缓存。图片在本机处理。

## 安装和升级

支持 Windows 10 / 11 x64，插件需要 Photoshop 25 或更高版本。请先保存工作并备份安装目录下的 data 文件夹。关闭 Photoshop，从系统托盘退出 LocalCutout，完整解压后运行安装程序。

**先升级桌面端，再从「插件」页面安装内置插件。** 旧版更新检查可能找不到 2.0 插件。Adobe 如显示内部版本 2.0.20，属于同一发行版。Windows 安装程序和更新程序未签名，请核对来源和校验值。

## English

Use Setup for a new Windows 10/11 x64 installation or Update for a compatible installation. Back up the data folder, close Photoshop, quit LocalCutout from the tray, extract the ZIP and run the executable. The Windows executables are unsigned. Verify the files against the checksums below.

Update the desktop app first. Then install the bundled Photoshop panel from Plugins through Creative Cloud. Photoshop 25 or later is required. Adobe may show the internal package version 2.0.20.

Automatic mode can process eligible white-background layers with less than 2 GiB available memory. AI processing still requires at least 2 GiB available. Retry skipped layers after freeing memory. The default model downloads once in the background (about 224 MB). Images are processed locally.

Made with love by plxsd.


LocalCutout-PS-2.0.ccx SHA256: 3bf5b4a72728b1e4e2f904ddd2f4e116aa6f8f810f3c8d502c0771e86a73d7a8

## SHA-256

```text
a2f734accba763ca36f55c29339b882e2b568a01eed8796f439c5fd82689394b  LocalCutout-2.0-Source.zip
6dd8304a294e766b81d5e01f8fddbe174eca50e26bd99fff9ca88a0831175f20  LocalCutout-2.0-Windows-x64-Setup.zip
e4a8f54a3c327187ae7838c350f92b39e33ed622e4c230d290deb2c49f8f229d  LocalCutout-2.0-Windows-x64-Update.zip
3bf5b4a72728b1e4e2f904ddd2f4e116aa6f8f810f3c8d502c0771e86a73d7a8  LocalCutout-PS-2.0.ccx
```
