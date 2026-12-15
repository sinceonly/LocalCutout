"""Conservative, opaque high-contrast artwork only. None => normal inference."""
from PIL import Image

def white_mask(image):
    w,h=image.size
    if min(w,h)<48 or w*h>12000000:return None
    if 'A' in image.getbands() and image.getextrema()[-1]!=(255,255):return None
    import numpy as np
    rgb=np.asarray(image.convert('RGB'))
    ink=255-np.minimum(np.minimum(rgb[:,:,0],rgb[:,:,1]),rgb[:,:,2])
    del rgb
    if max(ink[0].max(),ink[-1].max(),ink[:,0].max(),ink[:,-1].max())>4:return None
    if np.count_nonzero(ink<=4)<w*h*.24 or np.count_nonzero(ink>=85)<w*h*.01:return None
    from scipy import ndimage as ndi
    # Flood only from outside; preserve enclosed whites as part of subject.
    body=ndi.binary_fill_holes(ink>4)
    if body.mean()>.82:return None
    peak=ndi.maximum_filter(ink,size=5)
    rim=body & ~ndi.minimum_filter(body,size=5)
    if not rim.any() or peak[rim].min()<85:return None
    # Reject broad soft edges, pale borders and likely photographic shadows.
    core=ndi.minimum_filter(body,size=7)
    if core.sum()<.45*body.sum():return None
    if np.any((body & ~core) & (ink<50) & ~rim):return None
    alpha=body.astype(np.uint8)*255
    # Estimate edge coverage from contrast against nearby opaque pixels.
    alpha[rim]=np.rint(255.*ink[rim]/peak[rim]).astype(np.uint8)
    return Image.fromarray(alpha)
