import collections
import numpy as np
from preprocess_siemens_scans.adjust_scan import remove_readout_oversampling


def fft1c(x, axis):
    return np.fft.fftshift(np.fft.fft(np.fft.ifftshift(x, axes=axis), axis=axis, norm="ortho"), axes=axis)


def ifft1c(x, axis):
    return np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(x, axes=axis), axis=axis, norm="ortho"), axes=axis)


def coil_images(kspace):
    """Centred inverse FFT over partitions, lines and readout of k-space [par, lin, coil, ro] (orthonormal)."""
    ax = (0, 1, 3)
    return np.fft.fftshift(np.fft.ifftn(np.fft.ifftshift(kspace, axes=ax), axes=ax, norm="ortho"), axes=ax)


def grappa_kspace(meas, W=None, kernel_size=(5, 5), lamda=0.01):
    """
    Full k-space per coil of a 3D scan with integrated reference lines (sPat.ucRefScanMode = 2), e.g. a GRAPPA MPRAGE.

    Image lines (no PATREFSCAN, or PATREFANDIMASCAN) and reference lines (PATREFSCAN or PATREFANDIMASCAN) are placed on the
    protocol grid (sKSpace.lPhaseEncodingLines x lPartitions) by the k-space centre in the line headers; lines measured more than
    once are averaged; noise, sync and end lines are skipped. Then whitening (W, coils x coils; None = no whitening), readout
    oversampling removal, and GRAPPA per partition with pygrappa (Griswold et al. MRM 2002; Tikhonov-regularised kernel fit).

    :return: k-space [par, lin, coil, ro] (complex64), readout oversampling removed.
    """
    from pygrappa import grappa
    y = meas["hdr"]["MeasYaps"]
    assert y["sPat"].get("ucRefScanMode") == 2, "only integrated reference lines (sPat.ucRefScanMode = 2) are supported"
    n_pe, n_par = int(y["sKSpace"]["lPhaseEncodingLines"]), int(y["sKSpace"]["lPartitions"])
    recs, shapes, centres = [], collections.Counter(), collections.Counter()
    for m in meas["mdb"]:
        if m.is_flag_set("NOISEADJSCAN") or m.is_flag_set("SYNCDATA") or m.is_flag_set("ACQEND"):
            continue
        d = np.asarray(m.data)
        if d.ndim == 2 and d.size:
            shapes[d.shape] += 1; centres[(int(m.mdh.CenterLin), int(m.mdh.CenterPar))] += 1
            recs.append((m.cLin, m.cPar, d, m.is_flag_set("PATREFSCAN"), m.is_flag_set("PATREFANDIMASCAN")))
    ncoil, nro = max(shapes, key=lambda s: (s[1], shapes[s]))
    clin, cpar = max(centres, key=centres.get)
    off_lin, off_par = n_pe // 2 - clin, n_par // 2 - cpar
    img = np.zeros((n_par, n_pe, ncoil, nro), np.complex64); ref = np.zeros_like(img)
    ci = np.zeros((n_par, n_pe), np.uint16); cr = np.zeros_like(ci)
    for ky, kz, d, pr, pri in recs:
        if d.shape != (ncoil, nro):
            continue
        ky, kz = ky + off_lin, kz + off_par
        if pri or not pr:
            img[kz, ky] += d; ci[kz, ky] += 1
        if pr or pri:
            ref[kz, ky] += d; cr[kz, ky] += 1
    img[ci > 0] /= ci[ci > 0][:, None, None]; ref[cr > 0] /= cr[cr > 0][:, None, None]
    del recs
    if W is not None:
        img = np.einsum("ij,zyjx->zyix", W, img, optimize=True).astype(np.complex64)
        ref = np.einsum("ij,zyjx->zyix", W, ref, optimize=True).astype(np.complex64)
    remove_os = lambda k: fft1c(remove_readout_oversampling(ifft1c(k, -1), 2, axis=-1), -1).astype(np.complex64)
    img, ref = remove_os(img), remove_os(ref)
    rec = np.zeros_like(img)
    for kz in range(n_par):
        us = np.transpose(img[kz], (2, 0, 1)); rf = np.transpose(ref[kz], (2, 0, 1))
        lines = np.where(np.any(np.abs(rf) > 0, axis=(0, 2)))[0]
        if len(lines) < 8:
            continue
        calib = rf[:, lines.min():lines.max() + 1, :].copy()
        rec[kz] = np.transpose(grappa(us, calib, kernel_size=kernel_size, coil_axis=-1, lamda=lamda, silent=True), (1, 2, 0))
    return rec
