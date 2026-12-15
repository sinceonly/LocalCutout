# Third-party sources and licenses

This package contains this project's application source, not a copy of model weights. Dependencies and weights are downloaded during installation or first inference.

- **rembg** — https://github.com/danielgatis/rembg — MIT license. Used as a Python dependency, not a fork of rembg-ui. Copyright and license are included with the installed dependency. Model weights have independent terms.
- **BiRefNet** — https://github.com/ZhengPeng7/BiRefNet — official repository identifies MIT license. rembg supplies ONNX-converted general, portrait and lite model downloads through its releases. Check each exact weight's accompanying terms if redistributing weights or running a commercial hosted service.
- **ISNet / DIS** — https://github.com/xuebinqin/DIS — official code is Apache-2.0; dataset has separate terms. The exact isnet-anime weight used by rembg has not been independently traced to an explicit commercial permission statement here. Do not infer its commercial rights from the DIS code license. Use BiRefNet by default and verify the anime weight's terms before commercial use.
- **FastAPI / Starlette / uvicorn / Pillow / python-multipart / ONNX Runtime** — installed from their upstream Python distributions; their license metadata travels with those packages. Preserve their notices when bundling or redistributing dependencies.

No RMBG-2.0, paid cloud API, account or credit key is required by this application. This notice is an inventory, not a blanket commercial license grant.


## Portable Beta runtime

Includes CPython 3.12.10 official Windows AMD64 embeddable distribution, from https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip. Python license is in runtime/LICENSE.txt. Windows wheels, their versions, source hashes and bundled Microsoft runtime hashes are recorded in RUNTIME_MANIFEST.json. Package licenses remain in their .dist-info and package directories. App-local Microsoft Visual C++ DLLs are extracted unchanged from the official https://aka.ms/vs/17/release/vc_redist.x64.exe distribution; license included as LICENSE-VC-RUNTIME.rtf. Numba uses its built-in workqueue backend, so Intel TBB is not required.


GPU Beta 2 replaces the CPU ONNX Runtime distribution with Microsoft onnxruntime-directml 1.24.4. Its license and bundled DirectML notices are included in runtime/Lib/site-packages/onnxruntime_directml-1.24.4.dist-info and onnxruntime directories. No NVIDIA CUDA/cuDNN runtime is redistributed.
