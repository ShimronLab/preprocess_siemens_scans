import numpy as np
from scipy.ndimage import uniform_filter


def sum_of_squares(x: np.ndarray, coil_axis: int):
    """Sum of squares sqrt(sum_c |x_c|^2): no coil maps needed, magnitude only (Roemer et al., MRM 1990)."""
    return np.sqrt((np.abs(x) ** 2).sum(axis=coil_axis))


def adaptive_combine(x: np.ndarray, coil_axis: int, kernel: int = 5):
    """
    Adaptive combination (Walsh, Gmitro & Marcellin, MRM 2000) for noise-whitened coil images: the weights at each
    voxel are the principal eigenvector of the local signal correlation matrix R_s = sum over a kernel of x x^H.
    The phase of the weights is referenced to the coil with the largest summed signal. Memory grows with
    (voxels x coils^2): pass a 2D slice.

    :param x:           Whitened coil images.
    :param coil_axis:   Axis of the coils.
    :param kernel:      Side of the neighbourhood (voxels).
    :return:            Combined complex image.
    """
    xs = np.moveaxis(x, coil_axis, -1)
    sp = xs.ndim - 1
    R = xs[..., :, None] * xs[..., None, :].conj()
    size = (kernel,) * sp + (1, 1)
    R = uniform_filter(R.real, size=size) + 1j * uniform_filter(R.imag, size=size)
    _, v = np.linalg.eigh(R)
    w = v[..., -1]
    ref = np.argmax((np.abs(xs) ** 2).reshape(-1, xs.shape[-1]).sum(0))
    w = w * np.exp(-1j * np.angle(w[..., ref]))[..., None]
    return (w.conj() * xs).sum(-1)


def combine_with_maps(coil_images, maps, coil_axis):
    """Sensitivity-weighted combination |sum_c conj(S_c) I_c| with unit-norm maps (Roemer et al. MRM 1990)."""
    return np.abs(np.sum(np.conj(maps) * coil_images, axis=coil_axis))
