"""Bounded, scene-dependent finishing for already enhanced sRGB photos."""
import cv2
import numpy as np
from PIL import Image


def luminance(rgb):
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)


LOOKS = ("natural", "vivid", "cinematic", "portrait", "landscape", "night")


def grade(look, y, mask, local, delta, vibrance, chroma):
    """Return tone, chroma gain and RGB offsets before shared gamut protection."""
    t = y / 255
    mid = 4*t*(1-t)
    shadow = 9.48*t*(1-t)**3
    high = 17.65*t**6*(1-t)
    curve = (2*t-1)*mid
    tint = (0,0,0)
    if look == "vivid":
        delta += 19*curve + 3*mid
        vibrance += .38*mask*np.clip(1-chroma/200,0,1)
    elif look == "cinematic":
        delta += 20*curve + 6*shadow - 7*high
        vibrance = -.12*mask
        tint = (16*mid*t-10*shadow, 4*shadow+2*mid, 14*shadow-16*t*mid)
    elif look == "portrait":
        delta += 10*mid - 9*curve - .65*mask*local
        vibrance *= .25
        tint = (6*mid,mid,-4*mid)
    elif look == "landscape":
        delta += .85*mask*local + 15*curve - 4*high
        vibrance += .18*mask*np.clip(1-chroma/180,0,1)
        tint = (-4*mid,2*mid,7*mid)
    elif look == "night":
        delta += 12*shadow - 14*high - .45*mask*local
        vibrance *= .7
        tint = (-3*shadow,mid,6*shadow)
    return delta,vibrance,tint


def finish(image, strength=.8, *, detail=True, look="natural"):
    """Retain original dimensions. Strength controls the additional correction."""
    if look not in LOOKS:
        raise ValueError("Unsupported photo style")
    if not 0 <= strength <= 1:
        raise ValueError("Strength must be between 0 and 1")
    if strength == 0:
        return image
    rgb = np.asarray(image)
    w,h = image.size
    # Global statistics shared by every strip. Limit night and high-key shifts.
    sample = rgb[::max(1,h//512), ::max(1,w//512)]
    light = luminance(sample)
    low,mid,high = np.percentile(light,[5,50,95]).astype(np.float32)
    exposure = np.clip((115-mid)*.22,-10,18) * np.clip((248-high)/45,.28,1)
    exposure *= np.clip(mid/55,.35,1)
    lift = 5 + 10*np.clip((75-low)/70,0,1)*np.clip((135-mid)/90,.25,1)
    contrast = .14 + .20*np.clip((205-(high-low))/115,0,1)
    # Evaluate the tone curve once, anchoring black and white.
    v = np.arange(256,dtype=np.float32)/255
    curve = exposure*4*v*(1-v) + lift*9.48*v*(1-v)**3
    curve -= 9*np.clip((high-205)/43,0,1)*v**6*(1-v)*17.65
    curve = curve.astype(np.float32)
    output = np.empty_like(rgb)
    sigma = min(14,max(4,min(h,w)/80))
    radius = int(np.ceil(3*sigma))
    for start in range(0,h,256):
        end = min(h,start+256)
        top = max(0,start-radius)
        patch = rgb[top:end+radius]
        y8 = luminance(patch)
        y = y8.astype(np.float32)
        base = cv2.GaussianBlur(y,(2*radius+1,)*2,sigma)
        local = contrast*18*np.tanh((y-base)/18)
        if detail:
            smooth = cv2.GaussianBlur(y,(7,7),1.1)
            spread = cv2.blur(np.abs(y-smooth),(5,5))
            edge = np.abs(smooth-cv2.GaussianBlur(smooth,(9,9),2))
            local += .45*np.clip((edge-.5*spread)/5,0,1)*np.clip(y-smooth,-8,8)
        # Discard the blur halo before doing the remaining per-pixel work.
        rows = slice(start-top,end-top)
        patch, y8, y, local = patch[rows], y8[rows], y[rows], local[rows]
        mask = np.clip(y/40,0,1)*np.clip((245-y)/55,0,1)
        delta = curve[y8] + mask*local
        # Increase muted chroma more than vivid colors. Taper near the RGB limits.
        channels = cv2.split(patch)
        brightest = np.maximum(np.maximum(channels[0],channels[1]),channels[2]).astype(np.float32)
        darkest = np.minimum(np.minimum(channels[0],channels[1]),channels[2]).astype(np.float32)
        vibrance = .24*mask*np.clip(1-(brightest-darkest)/165,0,1)
        tint = (0,0,0)
        if look != "natural":
            delta,vibrance,tint = grade(look,y,mask,local,delta,vibrance,brightest-darkest)
        gain = strength*np.clip(1.5*strength,.35,1)
        for c in range(3):
            src = channels[c].astype(np.float32)
            change = gain*(delta + vibrance*(src-y) + tint[c])
            # Retain at least one code value of headroom even after rounding.
            change = np.clip(change, np.maximum(-.55*src, np.minimum(0,1-src)),
                             np.minimum(.55*(255-src), np.maximum(0,254-src)))
            output[start:end,:,c] = np.rint(src+change).astype(np.uint8)
    return Image.fromarray(output)
