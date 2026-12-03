import collections
import numpy as np


def find_adjust_measurement(twix):
    """
    The adjustment measurement 'AdjCoilSens', recorded before the scan in the same file (if present).
    It holds the noise lines and low-resolution head-coil and body-coil reference images.
    """
    for meas in twix:
        if 'AdjCoilSens' in str(meas['hdr']['MeasYaps'].get('tProtocolName')):
            return meas
    return None


def line_summary(meas):
    """Number of lines per (Set counter, number of channels), and the channel counts of the first lines in order."""
    lines = [m for m in meas['mdb'] if not (m.is_flag_set('SYNCDATA') or m.is_flag_set('NOISEADJSCAN') or m.is_flag_set('ACQEND'))]
    counts = collections.Counter((int(m.mdh.Counter.Set), np.asarray(m.data).shape[0]) for m in lines)
    return dict(counts), [np.asarray(m.data).shape[0] for m in lines[:8]]


def centered_ifft(k: np.ndarray, axes):
    """Centred inverse FFT over the given axes (orthonormal)."""
    from numpy.fft import fftshift, ifftshift, ifftn
    return fftshift(ifftn(ifftshift(k, axes=axes), axes=axes, norm='ortho'), axes=axes)


def remove_readout_oversampling(img: np.ndarray, factor: int = 2, axis: int = -1):
    """Keep the central 1/factor of the field of view along the readout (image domain; twixtools recon_helpers.py:26-32)."""
    n = img.shape[axis]; keep = n // factor; s = (n - keep) // 2
    return np.take(img, range(s, s + keep), axis=axis)


def adjust_kspace(meas):
    """
    k-space of the head-coil lines (more than two channels) and of the body-coil lines (two channels) of the
    adjustment measurement, placed at their (Par, Lin) counters; lines measured more than once are averaged.

    :return:    head [Par, Lin, channels, Col], body [Par, Lin, 2, Col] (complex).
    """
    y = meas['hdr']['MeasYaps']['sKSpace']
    npar, nlin = int(y['lPartitions']), int(y['lPhaseEncodingLines'])
    acc = {}
    for m in meas['mdb']:
        if m.is_flag_set('SYNCDATA') or m.is_flag_set('NOISEADJSCAN') or m.is_flag_set('ACQEND'):
            continue
        d = np.asarray(m.data)
        key = 'head' if d.shape[0] > 2 else 'body'
        if key not in acc:
            acc[key] = [np.zeros((npar, nlin) + d.shape, np.complex64), np.zeros((npar, nlin), int)]
        acc[key][0][m.cPar, m.cLin] += d; acc[key][1][m.cPar, m.cLin] += 1
    out = {}
    for key, (k, n) in acc.items():
        k[n > 0] /= n[n > 0][:, None, None]
        out[key] = k
    return out['head'], out['body']


def adjust_images(meas, W: np.ndarray = None):
    """
    Low-resolution coil images of the adjustment measurement: inverse FFT over Par, Lin and Col (readout), then
    readout oversampling removed. The head-coil data are whitened first if W is given.

    :return:    head [Par, Lin, channels, Col], body [Par, Lin, 2, Col] (complex images).
    """
    head, body = adjust_kspace(meas)
    if W is not None:
        head = np.einsum('ij,pljc->plic', W, head)
    out = []
    for k in (head, body):
        x = centered_ifft(k, axes=(0, 1, 3))
        out.append(remove_readout_oversampling(x, 2, axis=3))
    return out[0], out[1]
