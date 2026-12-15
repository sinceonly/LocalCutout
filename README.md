# LocalCutout

**Created by plxsd** · Windows x64 · Photoshop & browser · English / 简体中文

Remove backgrounds in Photoshop without leaving your document, or turn a batch of images into transparent PNGs in your browser. Images are processed on your computer.

## Why I built this

I wanted a faster way to cut out product photos while working in Photoshop and Illustrator. LocalCutout runs inference on the CPU to leave the GPU available for design work. In Photoshop it tries a quick mask for suitable white backgrounds before falling back to an AI model.

## Get started

1. On Windows 10/11 x64, extract the full **Setup** release and run the installer. Use **Update** only if you already have a compatible desktop installation. The source ZIP is not an installer.
2. Launch LocalCutout. The first model download needs an internet connection. Keep the tray app running.
3. **Photoshop 25.0+**: select the plugin option at the end of setup and confirm in Creative Cloud. Open **Plugins → LocalCutout**. Copy a pairing code from the tray menu and paste it within five minutes. Select visible pixel layers in an 8-bit RGB document. Choose **Remove background** for an editable mask.
4. **Browser**: double-click the tray icon. Select up to 50 JPG, PNG or WebP files, 20 MB and 25 megapixels per image. Download individual PNGs or a ZIP.

The browser stores originals and results locally until you delete them. The Photoshop panel uses the local service on port 8769. Each interface remembers its language separately.

## Project status

Windows beta. This source snapshot does not include the Windows runtime, trained weights, or a macOS release. See [Build and test](BUILD.md).

## Credits

Product design and project direction: **plxsd**. Developed with AI assistance.
LocalCutout uses rembg, BiRefNet, IS-Net and ONNX Runtime. The underlying models are third-party work. See [third-party notices](history-beta/LocalCutout-History/THIRD_PARTY_NOTICES.md).

If LocalCutout saves you time, star the project or share a reproducible issue. Please remove private images, paths and pairing codes from reports.

© 2026 plxsd · LocalCutout
