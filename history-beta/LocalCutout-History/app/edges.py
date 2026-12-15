"""Optional gentle mask antialiasing and boundary foreground colour recovery."""
from PIL import Image, ImageChops, ImageFilter

EDGE_MODES = {'natural', 'clean'}


def compose_cutout(image: Image.Image, mask: Image.Image, mode='natural') -> Image.Image:
    if mode not in EDGE_MODES:
        raise ValueError('Unsupported edge mode')
    image = image.convert('RGBA')
    mask = mask.convert('L')
    if mask.size != image.size:
        mask = mask.resize(image.size, Image.Resampling.LANCZOS)
    rgb = image.convert('RGB')
    if mode == 'clean':
        # Subpixel smoothing followed by very mild contrast keeps a narrow soft
        # transition. No binary threshold and no erosion of the silhouette.
        mask = mask.filter(ImageFilter.GaussianBlur(0.4)).point(
            [max(0, min(255, round((v - 127.5) * 1.08 + 127.5))) for v in range(256)]
        )
        if min(image.size) > 1 and mask.getextrema() == (0, 255):
            import numpy as np
            from numba import get_num_threads, set_num_threads
            from pymatting import estimate_foreground_ml
            set_num_threads(min(2, get_num_threads()))
            pixels = np.asarray(rgb)
            alpha = np.asarray(mask, dtype=np.float32) / 255
            foreground = estimate_foreground_ml(pixels.astype(np.float32) / 255, alpha)
            recovered = np.clip(np.round(foreground * 255), 0, 255).astype('uint8')
            # Keep opaque interior colours exactly. Recovery is boundary-only.
            boundary = (alpha > 0) & (alpha < 1)
            pixels = pixels.copy()
            pixels[boundary] = recovered[boundary]
            rgb = Image.fromarray(pixels)
    result = rgb.convert('RGBA')
    result.putalpha(ImageChops.multiply(image.getchannel('A'), mask))
    return result
