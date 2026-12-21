# Data sources and prior work

## Photo enhancement

- Bychkovsky et al. (2011), [Learning Photographic Global Tonal Adjustment with a Database of Input / Output Image Pairs](https://data.csail.mit.edu/graphics/fivek/). FiveK provides five expert renditions. Check the applicable license for each file before redistribution.
- Zeng et al. (2022), [Learning Image-adaptive 3D Lookup Tables for High Performance Photo Enhancement in Real-time](https://github.com/HuiZeng/Image-Adaptive-3DLUT). Proposed source for 480p sRGB input and Expert C pairs. Their learned color mapping provides a comparison with spatial residual prediction.
- Ronneberger et al. (2015), [U-Net](https://arxiv.org/abs/1505.04597). Adapt multiscale skip connections for RGB regression.

## Composition

- He et al. (2016), [Deep Residual Learning for Image Recognition](https://arxiv.org/abs/1512.03385). ResNet18 provides candidate features.
- Zeng et al. (2019), [Reliable and Efficient Image Cropping](https://github.com/HuiZeng/Grid-Anchor-based-Image-Cropping-Pytorch). Grid anchors limit the candidate search.
- Zeng et al. (2020), [Grid Anchor based Image Cropping](https://arxiv.org/abs/1909.08989). Use human ratings to evaluate within-image ranking. Verify the journal archive version, splits and data terms before use.

FiveK mirror details and verified split counts are recorded in the README. The GAIC journal release contains 3,336 source images. See README for the actual splits and the [author loader](https://github.com/HuiZeng/Grid-Anchor-based-Image-Cropping-Pytorch/blob/master/croppingDataset.py) for label conventions.
