import os, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np


def bart_path():
    """BART executable: environment variable BART, else 'bart' on the PATH."""
    return os.environ.get("BART", shutil.which("bart") or "bart")


def write_cfl(base, a):
    a = np.asarray(a, np.complex64)
    Path(f"{base}.hdr").write_text("# Dimensions\n" + " ".join(str(n) for n in a.shape) + "\n")
    a.ravel(order="F").tofile(f"{base}.cfl")


def read_cfl(base):
    dims = [int(n) for n in Path(f"{base}.hdr").read_text().splitlines()[1].split()]
    return np.fromfile(f"{base}.cfl", np.complex64).reshape(dims, order="F")


def run(*args):
    subprocess.run([bart_path()] + [str(a) for a in args], check=True, capture_output=True)


def walsh_maps(kspace, cal=24, block=5, downsample=4, threads=None, tmp=None):
    """
    Coil sensitivity maps by Walsh's method (Walsh et al. MRM 2000) with BART, on k-space [par, lin, coil, ro].

    bart walsh -r cal^3 -b block^3 on the central (shape / downsample) of k-space (a coarse grid), then the local signal
    correlation is sinc-interpolated to the full grid along the readout and the dominant eigenvector is taken per voxel with
    bart ecaltwo -m 1 -c 0, one readout position at a time. Maps have unit norm over the coils.

    :return: maps [par, lin, coil, ro] (complex64).
    """
    tmp = Path(tempfile.mkdtemp(prefix="walsh_", dir=tmp or os.environ.get("TMPDIR", "/tmp")))
    try:
        kb = np.transpose(kspace, (3, 1, 0, 2))                                       # [ro, lin, par, coil] (BART order)
        full = kb.shape[:3]
        small = tuple(max(2, (n // downsample) // 2 * 2) for n in full)
        sl = tuple(slice(n // 2 - s // 2, n // 2 + s // 2) for n, s in zip(full, small))
        write_cfl(tmp / "ksmall", np.ascontiguousarray(kb[sl]))
        run("walsh", "-r", f"{cal}:{cal}:{cal}", "-b", f"{block}:{block}:{block}", tmp / "ksmall", tmp / "cov")
        run("fft", "-u", 1, tmp / "cov", tmp / "covk")
        run("resize", "-c", 0, full[0], tmp / "covk", tmp / "covk_big")
        run("fft", "-u", "-i", 1, tmp / "covk_big", tmp / "cov_int")
        cov = read_cfl(tmp / "cov_int")
        cov = cov.reshape(cov.shape[0], *cov.shape[1:4])

        def one(i):
            d = tmp / f"s{i:04d}"; d.mkdir()
            write_cfl(d / "c", np.ascontiguousarray(cov[i:i + 1]))
            run("ecaltwo", "-m", 1, "-c", 0, 1, full[1], full[2], d / "c", d / "s")
            s = np.array(np.squeeze(read_cfl(d / "s")).reshape(full[1], full[2], -1), np.complex64)
            shutil.rmtree(d, ignore_errors=True)
            return i, s

        S = np.zeros((full[2], full[1], kb.shape[3], full[0]), np.complex64)
        with ThreadPoolExecutor(threads or os.cpu_count() or 4) as ex:
            for i, s in ex.map(one, range(full[0])):
                S[:, :, :, i] = np.transpose(s, (1, 0, 2))
        return S
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
