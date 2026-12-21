"""Shared traditional methods and metrics. RGB arrays are uint8, H x W x 3."""
import cv2
import numpy as np


def enhance(rgb, method, shift):
    if method == "Original":
        return rgb
    if method == "Brightness":
        return cv2.add(rgb, (shift, shift, shift, 0))
    if method == "Gamma":
        return cv2.LUT(rgb, GAMMA)
    if method == "CLAHE":
        lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2Lab)
        lab[:, :, 0] = cv2.createCLAHE(clipLimit=2., tileGridSize=(8, 8)).apply(lab[:, :, 0])
        return cv2.cvtColor(lab, cv2.COLOR_Lab2RGB)
    raise ValueError(method)


GAMMA = np.rint(255 * (np.arange(256) / 255) ** 0.7).astype(np.uint8)


def blur(x):
    return cv2.GaussianBlur(x, (11, 11), 1.5)


def quality(pred, ref):
    """Per-image RGB SSIM, valid 11x11 windows, population moments."""
    if pred.shape != ref.shape or min(ref.shape[:2]) < 11:
        raise ValueError("Expected aligned images at least 11 pixels wide and tall")
    x, y = pred.astype(np.float32)/255, ref.astype(np.float32)/255
    d = x - y
    mse = np.mean(d*d, dtype=np.float64)
    a, b = blur(x), blur(y)
    va, vb = np.maximum(0, blur(x*x)-a*a), np.maximum(0, blur(y*y)-b*b)
    cov = blur(x*y)-a*b
    lum = (2*a*b + .01**2)/(a*a+b*b+.01**2)
    structure = (2*cov+.03**2)/(va+vb+.03**2)
    return dict(psnr=float(-10*np.log10(mse)) if mse else float("inf"),
                ssim=float((lum*structure)[5:-5, 5:-5].mean(dtype=np.float64)),
                mae=float(np.abs(d).mean(dtype=np.float64)))


def ranks(values):
    _, idx, counts = np.unique(values, return_inverse=True, return_counts=True)
    return (counts.cumsum() - (counts-1)/2)[idx]


def ranking(mos, scores=None):
    """None returns exact expectations over uniformly random permutations."""
    mos = np.asarray(mos)
    if len(mos) < 10:
        raise ValueError("Need at least ten candidates")
    srcc = np.nan
    if scores is None:
        chosen = mos
        if np.ptp(mos):
            srcc = 0.
    else:
        scores = np.asarray(scores)
        chosen = mos[scores == scores.max()]
        if np.ptp(scores) and np.ptp(mos):
            srcc = float(np.corrcoef(ranks(mos), ranks(scores))[0, 1])
    ordered = np.sort(mos)
    return dict(srcc=srcc, hit5=float(np.mean(chosen >= ordered[-5])),
                hit10=float(np.mean(chosen >= ordered[-10])), mos=float(chosen.mean()))


def crop_scores(rgb, boxes):
    """Score normalized center distance and retained detail near thirds intersections."""
    h, w = rgb.shape[:2]
    x, y, r, b = boxes.T
    center = -(((x+r-w)/w)**2 + ((y+b-h)/h)**2)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    small = cv2.resize(gray, (96, 96), interpolation=cv2.INTER_AREA)
    edge = cv2.magnitude(cv2.Sobel(small, cv2.CV_32F, 1, 0),
                         cv2.Sobel(small, cv2.CV_32F, 0, 1))
    # Separable spatial weighting. Detail outside the crop contributes nothing.
    def weights(lo, hi, length):
        pos = (np.arange(96)+.5)*length/96
        t = (pos[None, :] - lo[:, None])/(hi-lo)[:, None]
        dist = np.abs(t-.5)-1/6
        return np.exp(-.5*(dist/.15)**2)*((t>=0) & (t<=1))
    wx, wy = weights(x, r, w), weights(y, b, h)
    thirds = np.sum((wy @ edge)*wx, axis=1)
    return {"Random": None, "Center": center.round(12), "Edge thirds": thirds.round(8)}
