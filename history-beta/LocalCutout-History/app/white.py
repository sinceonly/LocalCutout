"""Photoshop only. Estimate a flat neutral background, reject uncertain edges."""
from PIL import Image

def white_mask(image, diagnostics=None):
    def reject(reason):
        if diagnostics is not None:
            diagnostics['reason'] = reason
        return None

    w,h=image.size
    if min(w,h)<48 or w*h>25_000_000:
        return reject('size')
    if 'A' in image.getbands():
        opacity=image.getchannel('A')
        if opacity.getextrema()!=(255,255):
            return _layer_mask(image,opacity,diagnostics,reject)
    import numpy as np
    rgb=image if image.mode=='RGB' else image.convert('RGB')
    # A single JPEG speck at the edge should not determine the whole route.
    border=np.concatenate([np.asarray(rgb.crop(box)).reshape(-1,3) for box in
        [(0,0,w,1),(0,h-1,w,h),(0,1,1,h-1),(w-1,1,w,h-1)]])
    bg=np.rint(np.median(border,axis=0)).astype(np.int16)
    if bg.min()<238 or np.ptp(bg)>9:
        return reject('background')
    spread=np.max(np.abs(border-bg),axis=1)
    if np.mean(spread>7)>.005 or spread.max()>32:
        return reject('border')
    # Work in short strips to limit temporary arrays on large documents.
    ink=np.empty((h,w),dtype=np.uint8)
    for top in range(0,h,256):
        block=np.asarray(rgb.crop((0,top,w,min(top+256,h))))
        ink[top:top+len(block)]=np.max(np.abs(block-bg),axis=2)
    del rgb,block
    threshold=max(5,min(10,int(np.percentile(spread,99))+4))
    if np.count_nonzero(ink<=threshold)<.18*w*h or np.count_nonzero(ink>=50)<.005*w*h:
        return reject('contrast')
    from scipy import ndimage as ndi
    # Allow a narrow band of JPEG ringing or faint shadows outside sharp edges.
    # Protect internal white labels by removing only exterior-connected pixels.
    strong=ink>=max(16,threshold+7)
    if strong[0].any() or strong[-1].any() or strong[:,0].any() or strong[:,-1].any():
        return reject('border')
    labels,n=ndi.label(strong)
    if n>1024:
        return reject('texture')
    sizes=np.bincount(labels.ravel())
    keep=sizes>=max(5,min(24,w*h//200000))
    keep[0]=False
    if not keep.any() or keep.sum()>48:
        return reject('texture')
    if np.sum(sizes[1:][~keep[1:]])>max(32,w*h*.00012):
        return reject('texture')
    strong=keep[labels]
    del labels
    left,right=strong.any(axis=0).nonzero()[0][[0,-1]]
    top,bottom=strong.any(axis=1).nonzero()[0][[0,-1]]
    if left<2 or top<2 or right>=w-2 or bottom>=h-2:
        return reject('border')
    # Restrict expensive filters to the product bounds.
    box=np.s_[top-2:bottom+3,left-2:right+3]
    body=ndi.binary_fill_holes(strong[box])
    del strong
    area=body.sum()
    if area>.84*w*h or area<.005*w*h:
        return reject('coverage')
    core=ndi.minimum_filter(body,size=7)
    if core.sum()<.52*area:
        return reject('detail')
    del core
    rim=body & ~ndi.minimum_filter(body,size=3)
    delta=ink[box]
    peak=ndi.maximum_filter(delta,size=5)
    # Pale or soft boundaries are unsafe for colour separation.
    if not rim.any() or np.percentile(peak[rim],1)<42 or peak[rim].min()<26:
        return reject('soft')
    if np.mean((delta[rim].astype(float)/peak[rim])<.55)>.78:
        # A resampled hard edge often starts with one pale pixel. Require
        # strong, rapid transitions along most of a compact outline before
        # overriding this check. Keep the pale-edge and shadow guards.
        if rim.sum()**2 > 36*area or ndi.label(body)[1]!=1:
            return reject('soft')
        local_max=ndi.maximum_filter(delta,size=3)[rim]
        local_min=ndi.minimum_filter(delta,size=3)[rim]
        rise=local_max-local_min
        if np.mean((rise>=40) & (rise>=.60*peak[rim])) < .80:
            return reject('soft')
    outer=ndi.maximum_filter(body,size=3) & ~body
    faint=(ink>threshold) & (ink<16)
    faint[box] &= ~body
    if np.count_nonzero(faint)>max(128,5*rim.sum()):
        return reject('shadow')
    alpha=np.zeros((h,w),dtype=np.uint8)
    region=alpha[box]
    region[body]=255
    # Preserve antialiasing at the original resolution.
    edge=rim | (outer & (delta>threshold) & (peak>=42))
    region[edge]=np.rint(255.*delta[edge]/peak[edge]).astype(np.uint8)
    if diagnostics is not None:
        diagnostics['route']='white' if bg.min()>=251 and spread.max()<=4 else 'neutral'
    return Image.fromarray(alpha)

def _layer_mask(image, opacity, diagnostics, reject):
    """Ignore transparent padding only if a solid white-backed image is present.

    Photoshop retains the layer's own alpha when applying a user mask. Never
    multiply it into the mask again or flatten the user's layer.
    """
    import numpy as np
    solid=opacity.point([0]*250+[255]*6)
    bounds=solid.getbbox()
    if not bounds:
        return reject('alpha')
    x,y,r,b=bounds
    area=(r-x)*(b-y)
    if min(r-x,b-y)<48:
        return reject('size')
    # A tilted layer, a cutout on transparency or a translucent product
    # should not get an invented white backdrop.
    if area-solid.histogram()[255]>max(8,area//1000):
        return reject('alpha')
    # Check strips outside the opaque rectangle for other visible content.
    w,h=image.size
    for left,top,right,bottom in ((0,0,w,y),(0,b,w,h),(0,y,x,b),(r,y,w,b)):
        if right<=left or bottom<=top:
            continue
        for row in range(top,bottom,128):
            box=(left,row,right,min(bottom,row+128))
            a=np.asarray(opacity.crop(box))
            if a.max()<=4:
                continue
            visible=np.asarray(image.crop(box).convert('RGB'))[a>4]
            if visible.min()<225 or np.ptp(visible,axis=1).max()>18:
                return reject('alpha')
    # Use the actual colour of the white border, not RGB values stored
    # in transparent pixels. Protect isolated holes and anti-aliased corners.
    rgb=image.crop(bounds).convert('RGB')
    inside=solid.crop(bounds)
    if inside.getextrema()[0]==0:
        border=[]
        cw,ch=rgb.size
        for rect in ((0,0,cw,1),(0,ch-1,cw,ch),(0,0,1,ch),(cw-1,0,cw,ch)):
            border.append(np.asarray(rgb.crop(rect))[np.asarray(inside.crop(rect))!=0])
        samples=np.concatenate(border)
        if len(samples)<cw+ch:
            return reject('alpha')
        colour=tuple(int(c) for c in np.median(samples,axis=0))
        rgb.paste(colour,(0,0,cw,ch),inside.point([255]+[0]*255))
    info={}
    candidate=white_mask(rgb,info)
    if candidate is None:
        return reject(info['reason'])
    if inside.getextrema()[0]==0:
        from PIL import ImageFilter, ImageChops
        unsafe=ImageChops.invert(inside)
        if ImageChops.multiply(candidate.filter(ImageFilter.MaxFilter(5)),unsafe).getbbox():
            return reject('alpha')
    output=Image.new('L',image.size,0)
    output.paste(candidate,(x,y))
    if diagnostics is not None:
        diagnostics.update(info)
    return output
