"""Optional RGB post-processing. No model weights or GPU needed."""
import cv2
import numpy as np
from PIL import Image


def enhance_clarity(image):
    """Target a 2048 px long edge, up to 2x, without shrinking large images."""
    w, h = image.size
    scale = min(2, 2048 / max(w, h))
    if scale > 1:
        image = image.resize((max(1, round(w*scale)), max(1, round(h*scale))),
                             Image.Resampling.LANCZOS)

    # Strips with context keep temporary float buffers small for 25 MP inputs.
    rgb = np.asarray(image)
    output = np.empty_like(rgb)
    for start in range(0, image.height, 256):
        end = min(start + 256, image.height)
        top = max(0, start - 12)
        patch = rgb[top:end+12]
        y = cv2.cvtColor(patch, cv2.COLOR_RGB2GRAY).astype(np.float32)
        smooth = cv2.GaussianBlur(y, (5, 5), .85)
        # Estimate coherent edges after smoothing, and discount high-frequency noise.
        gx = cv2.Sobel(smooth, cv2.CV_32F, 1, 0, scale=.125)
        gy = cv2.Sobel(smooth, cv2.CV_32F, 0, 1, scale=.125)
        edge = cv2.magnitude(gx, gy)
        noise = cv2.blur(np.abs(y-smooth), (7, 7))
        gain = np.clip((edge - .65*noise - 1.5)/9, 0, 1)
        detail = y - cv2.GaussianBlur(y, (9, 9), 1.35)
        delta = np.clip(.72*gain*detail, -9, 9)
        # Apply one luminance correction to all channels, respecting RGB headroom.
        delta = np.clip(delta, -patch.min(axis=2).astype(np.float32), 255-patch.max(axis=2))
        rows = slice(start-top,end-top)
        output[start:end] = patch[rows].astype(np.int16) + np.rint(delta[rows]).astype(np.int16)[...,None]
    return Image.fromarray(output)
