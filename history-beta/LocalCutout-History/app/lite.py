"""Mask-only adapter for the already verified desktop BiRefNet Lite model.

Uses the same RGB normalization, 1024 input, sigmoid and resize as the
bundled rembg BiRefNet session. No model download or alternate provider.
"""
import os
from pathlib import Path
from PIL import Image

def prepared_path():
    if not os.environ.get('CUTOUT_DATA_DIR'):
        return None
    from portable_bootstrap import MODEL_MD5, model_unchanged
    root=Path(os.environ['CUTOUT_DATA_DIR'])
    target=root/'models-cache/models/birefnet-general-lite/birefnet-general-lite.onnx'
    if model_unchanged(target, root/'model-lite-ready.json',MODEL_MD5):
        return target
    return None

def predict(session,image):
    import numpy as np
    small=image.convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)
    pixels=np.asarray(small)
    scaled=pixels/max(np.max(pixels),1e-6)
    data=(scaled-(.485,.456,.406))/(.229,.224,.225)
    tensor=np.ascontiguousarray(data.transpose(2,0,1)[None],dtype=np.float32)
    raw=session.run(None,{session.get_inputs()[0].name:tensor})[0]
    if raw.ndim!=4 or raw.shape[:2]!=(1,1):
        raise ValueError('Unexpected mask shape')
    with np.errstate(over='ignore'):
        prob=1/(1+np.exp(-raw[0,0]))
    lo,hi=prob.min(),prob.max()
    if not np.isfinite([lo,hi]).all() or hi<=lo:
        raise ValueError('Invalid model output')
    mask=Image.fromarray(((prob-lo)/(hi-lo)*255).astype('uint8'))
    return mask.resize(image.size,Image.Resampling.LANCZOS)
