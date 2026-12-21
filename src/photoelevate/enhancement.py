"""Residual RGB U-Net and differentiable RGB SSIM for [0, 1] images."""
import torch
from torch import nn
from torch.nn import functional as F


def block(inputs, outputs):
    return nn.Sequential(
        nn.Conv2d(inputs, outputs, 3, padding=1), nn.ReLU(),
        nn.Conv2d(outputs, outputs, 3, padding=1), nn.ReLU(),
    )


class Up(nn.Module):
    def __init__(self, channels):
        super().__init__()
        self.reduce = nn.Conv2d(2 * channels, channels, 1)
        self.fuse = block(2 * channels, channels)

    def forward(self, x, skip):
        # Match the skip exactly, even for odd native image dimensions.
        x = F.interpolate(self.reduce(x), size=skip.shape[-2:], mode="bilinear",
                          align_corners=False)
        return self.fuse(torch.cat([skip, x], dim=1))


class ResidualUNet(nn.Module):
    def __init__(self, width=32):
        super().__init__()
        self.first = block(3, width)
        self.down = nn.ModuleList(
            nn.Sequential(nn.MaxPool2d(2), block(c, 2*c))
            for c in (width, 2*width, 4*width)
        )
        self.up = nn.ModuleList(Up(c) for c in (4*width, 2*width, width))
        self.correction = nn.Conv2d(width, 3, 1)
        # The untrained prediction is the original photograph.
        nn.init.zeros_(self.correction.weight)
        nn.init.zeros_(self.correction.bias)

    def forward(self, rgb):
        x = self.first(rgb)
        skips = []
        for layer in self.down:
            skips.append(x)
            x = layer(x)
        for layer, skip in zip(self.up, reversed(skips)):
            x = layer(x, skip)
        return (rgb + self.correction(x).float()).clamp(0, 1)


class EnhancementLoss(nn.Module):
    def __init__(self, weight=0.0):
        super().__init__()
        self.weight = weight
        axis = torch.arange(-5, 6, dtype=torch.float32)
        g = torch.softmax(-0.5 * (axis / 1.5).square(), dim=0)
        self.register_buffer("kernel", torch.outer(g, g)[None, None].repeat(3, 1, 1, 1))

    def ssim(self, x, y):
        def smooth(z):
            return F.conv2d(z, self.kernel, groups=3)

        a, b = smooth(x), smooth(y)
        va = (smooth(x*x) - a*a).clamp_min(0)
        vb = (smooth(y*y) - b*b).clamp_min(0)
        cov = smooth(x*y) - a*b
        light = (2*a*b + 0.01**2) / (a*a + b*b + 0.01**2)
        structure = (2*cov + 0.03**2) / (va + vb + 0.03**2)
        return (light * structure).mean()

    def forward(self, prediction, target):
        # Compute local variances outside mixed precision.
        with torch.autocast(prediction.device.type, enabled=False):
            x, y = prediction.float(), target.float()
            loss = F.l1_loss(x, y)
            if self.weight:
                loss = loss + self.weight * (1 - self.ssim(x, y))
            return loss
