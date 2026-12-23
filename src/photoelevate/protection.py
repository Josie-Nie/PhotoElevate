"""Frozen scorer policy. Saliency estimates attention, not object boundaries."""
from itertools import product
import numpy as np
import cv2

# Minimum feasible area fraction, saliency fraction and required score gain.
STYLES = {"conservative": (.90, .94, .08), "balanced": (.75, .86, .045),
          "bold": (.55, .72, .015)}


def expanded(size, ratio, grid):
    w, h = size
    boxes = dict.fromkeys(grid)
    if ratio == "auto":
        for l,t,r,b in product((0,1), repeat=4):
            boxes[(round(l*w/24), round(t*h/24), w-round(r*w/24), h-round(b*h/24))] = None
    else:
        for x,y,r,b in grid:
            dx, dy = r-x, b-y
            for u,v in product((0,.5,1), repeat=2):
                i,j = round(u*(w-dx)), round(v*(h-dy))
                boxes[(i,j,i+dx,j+dy)] = None
    return list(boxes)


def attention(image):
    w,h = image.size
    scale = min(1, 320/max(w,h))
    rgb = np.asarray(image.resize((max(1,round(w*scale)),max(1,round(h*scale)))))
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    signal = np.zeros(lab.shape[:2], np.float32)
    for sigma in (2, 12):
        diff = lab - cv2.GaussianBlur(lab, (0,0), sigma)
        signal += np.linalg.norm(diff, axis=2)
    signal += .4*np.linalg.norm(lab - np.median(lab, axis=(0,1)), axis=2)
    return cv2.GaussianBlur(signal**2, (0,0), 3)


def coverage(image, boxes):
    w,h = image.size
    x,y,r,b = np.asarray(boxes,dtype=np.float64).T
    area = (r-x)*(b-y)/(w*h)
    heat = attention(image)
    ii = cv2.integral(heat, sdepth=cv2.CV_64F)
    if ii[-1,-1] < 1e-5:
        return area, area.copy()
    u,l,v,t = np.rint([x*heat.shape[1]/w,y*heat.shape[0]/h,
                        r*heat.shape[1]/w,b*heat.shape[0]/h]).astype(int)
    mass = (ii[t,v]-ii[l,v]-ii[t,u]+ii[l,u])/ii[-1,-1]
    return area, np.clip(mass,0,1)


def adjust(scores, area, mass, style, protect=True, fixed=False):
    floor, target, gain = STYLES[style]
    allowed = area >= floor*(area.max() if fixed else 1) - 1e-9
    if not allowed.any():  # Limited annotated pools may lack a large crop.
        allowed = area >= area.max()-1e-9
    values = np.asarray(scores, dtype=float).copy()
    if protect:
        best = mass[allowed].max()
        allowed &= mass >= min(target,best) - 1e-9
        values -= 1.6*np.maximum(area-mass,0) + .45*(1-mass)
    # Charge a small margin for changing the frame. The full frame wins ties.
    values -= (area < 1)*(gain + .15*(1-area))
    return np.where(allowed,values,values.min()-1+values*1e-6)

