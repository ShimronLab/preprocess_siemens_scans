import os, shutil, subprocess, tempfile
from pathlib import Path
import numpy as np


def gradunwarp(image, affine, coeff_file, nthreads=4, interp="cubic", tmp=None):
    """
    Gradient non-linearity (distortion) correction with FreeSurfer's mri_gradunwarp (FreeSurfer 7.4; Janke et al. MRM 2004).

    The coefficient file is the one of the scanner's gradient coil (header tGradientCoil, e.g. AS82); it comes from the scanner
    and is not part of this repository. The affine must give scanner coordinates (geometry.affine_from_twix). FreeSurfer must be
    set up (FREESURFER_HOME, FS_LICENSE, mri_gradunwarp on the PATH).

    :return: corrected image, and the displacement of every voxel in mm [3, *shape] (from unwarping three coordinate volumes
             with the same transform).
    """
    import nibabel as nib
    exe = shutil.which("mri_gradunwarp")
    assert exe, "mri_gradunwarp not found: set up FreeSurfer first"
    d = Path(tempfile.mkdtemp(prefix="gradunwarp_", dir=tmp or os.environ.get("TMPDIR", "/tmp")))
    try:
        nib.save(nib.Nifti1Image(np.asarray(image, np.float32), affine), d / "image.nii")
        run = lambda *a: subprocess.run([exe, *map(str, a), "--nthreads", str(nthreads)], check=True, capture_output=True)
        run("--gradcoeff", coeff_file, "--i", d / "image.nii", "--o", d / "image_unwarped.nii", "--out_transtbl", d / "t.m3z",
            "--interp", interp)
        out = nib.load(d / "image_unwarped.nii").get_fdata(dtype=np.float32)
        grid = np.meshgrid(*[np.arange(n, dtype=np.float32) for n in image.shape], indexing="ij")
        disp = []
        for k in range(3):
            nib.save(nib.Nifti1Image(grid[k], affine), d / f"c{k}.nii")
            run("--load_transtbl", d / "t.m3z", "--i", d / f"c{k}.nii", "--o", d / f"c{k}_u.nii", "--interp", "trilinear")
            disp.append(nib.load(d / f"c{k}_u.nii").get_fdata(dtype=np.float32) - grid[k])
        vox = np.linalg.norm(affine[:3, :3], axis=0)
        return out, np.stack([dk * v for dk, v in zip(disp, vox)])
    finally:
        shutil.rmtree(d, ignore_errors=True)
