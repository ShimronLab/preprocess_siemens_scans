import numpy as np


def object_mask(image: np.ndarray, frac: float = 0.1):
    """Voxels above frac x the 99th percentile of the image."""
    return image > frac * np.percentile(image, 99)


def sensitivity_map(head: np.ndarray, body: np.ndarray, mask: np.ndarray):
    """
    Receive sensitivity map of the head coil: head-coil image / body-coil image, scaled to median 1 inside the
    mask (NaN outside). This is the two-coil method that US Patent 10,955,511 B2 (background) names 'Prescan
    Normalize'; see also Brey & Narayana, Med Phys 1988, and Pruessmann et al., MRM 1999 (Fig. 2). It assumes the
    body coil receives uniformly. The scanner's own smoothing and masking are not publicly documented.

    :param head:    Combined head-coil image (e.g. sum of squares).
    :param body:    Body-coil image (sum of squares of its channels).
    :param mask:    Where the ratio is computed.
    """
    r = np.full(head.shape, np.nan, np.float32)
    r[mask] = head[mask] / np.maximum(body[mask], 1e-12)
    return r / np.nanmedian(r)


def normalize(image: np.ndarray, smap: np.ndarray):
    """Divide the image by the sensitivity map (NaN where the map is undefined)."""
    return image / smap


# ------------------------------------------------------------------------------------------- correction maps, three methods
# All take the low-resolution head-coil (sum of squares) and body-coil images of the adjustment measurement and return the
# correction C = body / head (the inverse of the sensitivity map), smoothed, scaled to median 1 inside the head; the image is
# multiplied by C. Method A is our choice (best scan-rescan reproducibility in our data); see the talk for the comparison.
from scipy.ndimage import gaussian_filter


def _fill_outside(r, m, sigma=1.5):
    """Normalised-convolution extension of r (defined on m) to the whole grid; far voxels get the mean."""
    num = gaussian_filter(np.where(m, r, 0), sigma); den = gaussian_filter(m.astype(np.float32), sigma)
    rs = num / np.maximum(den, 1e-6); rs[den < 1e-3] = r[m].mean()
    return rs


def _unit_median(R, m):
    return (R / np.median(R[m])).astype(np.float32)


def correction_A(head, body, sigma=1.5):
    """A: ratio, then smooth: C = smooth(body / head) inside the head (head > 10 % of max), normalised Gaussian convolution."""
    m = head > 0.1 * head.max()
    r = np.where(m, body / (head + 1e-12), 0)
    num = gaussian_filter(r, sigma); den = gaussian_filter(m.astype(np.float32), sigma)
    rs = num / np.maximum(den, 1e-6)
    far = den < 1e-3
    if far.any():
        rs[far] = r[m].mean()
    return _unit_median(rs, m)


def correction_B(head, body, sigma=1.5):
    """B: smooth, then ratio: C = smooth(body) / smooth(head) (Brey & Narayana 1988, as described by Schmitt & Rieger 2021)."""
    m = head > 0.1 * head.max()
    den = np.maximum(gaussian_filter(m.astype(np.float32), sigma), 1e-6)
    bs = gaussian_filter(np.where(m, body, 0), sigma) / den
    hs = gaussian_filter(np.where(m, head, 0), sigma) / den
    r = np.where(m, bs / np.maximum(hs, 1e-12), 0)
    return _unit_median(_fill_outside(r, m, 1.0), m)


def correction_C(head, body, sigma=2.0, thr=0.1, ridge=1e-6):
    """C: local second-order polynomial fit of body / head on reliable voxels (both > 10 % of max) (Pruessmann et al. 1998)."""
    rel = (head > thr * head.max()) & (body > thr * body.max())
    r = np.where(rel, body / np.maximum(head, 1e-12), 0).astype(np.float64)
    w = rel.astype(np.float64); shp = r.shape
    x, y, z = np.meshgrid(*[np.linspace(-1, 1, n) for n in shp], indexing="ij")
    basis = [np.ones(shp), x, y, z, x * x, y * y, z * z, x * y, x * z, y * z]; K = len(basis)
    M = np.empty(shp + (K, K)); v = np.empty(shp + (K,))
    for i in range(K):
        v[..., i] = gaussian_filter(w * r * basis[i], sigma)
        for j in range(i, K):
            M[..., i, j] = M[..., j, i] = gaussian_filter(w * basis[i] * basis[j], sigma)
    M += ridge * np.eye(K)
    ok = gaussian_filter(w, sigma) > 0.05
    c = np.zeros(shp + (K,)); c[ok] = np.linalg.solve(M[ok], v[ok][..., None])[..., 0]
    fit = np.sum(c * np.stack(basis, -1), -1)
    good = ok & (head > 0.1 * head.max())
    return _unit_median(_fill_outside(np.where(good, fit, 0), good, 1.5), good)


CORRECTIONS = {"A": correction_A, "B": correction_B, "C": correction_C}


def correction_on_image(C_lowres, affine_adjust, image_shape, affine_image):
    """Resample a low-resolution correction (adjustment-measurement grid) onto the image grid, both in scanner coordinates
    (geometry.affine_from_twix of each measurement)."""
    from preprocess_siemens_scans.geometry import resample
    return resample(C_lowres, affine_adjust, image_shape, affine_image, order=1)


def flip_affine(A, shape, flips, centred=True):
    """Affine of the array with axes reversed where flips[i] == -1. centred=True: index i -> N - i (k-space reversal about the
    centred-FFT centre N/2); False: i -> N - 1 - i (plain array reversal)."""
    R = np.eye(4)
    for i, f in enumerate(flips):
        if f < 0:
            R[i, i] = -1.0; R[i, 3] = shape[i] if centred else shape[i] - 1
    return A @ R


def align_calibration(H, A_adj, image, A_img, step=4):
    """
    Header geometry gives the orientation of both measurements, but the encoding polarity of the adjustment measurement can
    differ from the scan's, which reverses image axes. For the 8 combinations of axis reversals, each about the centred-FFT
    centre (index N - i) or as a plain array reversal (N - 1 - i), the calibration head-coil image is resampled onto a coarse
    version of the image grid; the combination that correlates best with the smoothed image is chosen.

    :return: (flips, centred, {(flips, centred): normalised cross-correlation}).
    """
    import itertools
    from scipy.ndimage import gaussian_filter
    from preprocess_siemens_scans.geometry import resample
    xs = gaussian_filter(np.asarray(image, np.float32), step / 2)[::step, ::step, ::step]
    As = A_img @ np.diag([step, step, step, 1.0])
    m = xs > 0.1 * xs.max(); a = xs[m] - xs[m].mean()
    scores = {}
    for fl in itertools.product((1, -1), repeat=3):
        for centred in (True, False):
            if centred is False and all(f > 0 for f in fl):
                continue
            h = resample(H, flip_affine(A_adj, H.shape, fl, centred), xs.shape, As)
            b = h[m] - h[m].mean()
            scores[(fl, centred)] = float((a * b).sum() / np.sqrt((a ** 2).sum() * (b ** 2).sum()))
    (fl, centred) = max(scores, key=scores.get)
    return fl, centred, scores
