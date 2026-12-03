import numpy as np


def noise_lines(twix):
    """
    All lines flagged NOISEADJSCAN (noise samples, no RF) with more than two channels, from every measurement.
    ISMRMRD: noise measurement (siemens_to_ismrmrd main.cpp:1223); mapVBVD: noise (mapVBVD.m:509).
    """
    return [m for meas in twix for m in meas['mdb'] if m.is_flag_set('NOISEADJSCAN') and np.asarray(m.data).shape[0] > 2]


def noise_covariance(lines):
    """
    Coil noise covariance Psi = E[n n^H] from noise lines.

    :return:    (Psi [channels x channels], number of samples per channel).
    """
    n = np.concatenate([np.asarray(m.data) for m in lines], axis=1)
    return n @ n.conj().T / n.shape[1], n.shape[1]


def whitening_matrix(psi: np.ndarray):
    """
    W = L^-1 with Psi = L L^H (Cholesky). Applied to coil data it gives independent noise with unit variance
    (Kellman & McVeigh, MRM 2005; erratum 2007).
    """
    return np.linalg.inv(np.linalg.cholesky(psi))


def whiten(data: np.ndarray, W: np.ndarray, coil_axis: int):
    """Apply the whitening matrix along the coil axis."""
    x = np.moveaxis(data, coil_axis, -1)
    return np.moveaxis(x @ W.T, -1, coil_axis)
