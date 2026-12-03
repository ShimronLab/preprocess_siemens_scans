import numpy as np
from twixtools.geometry import Geometry

RPS_TO_PRS = np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1]], float)   # twixtools Geometry.rps_to_prs
LPS_TO_RAS = np.diag([-1.0, -1.0, 1.0])                              # Siemens patient coordinates (Sag, Cor, Tra) to RAS


def affine_from_twix(meas, shape, axes=("ro", "lin", "par")):
    """
    4x4 affine from voxel index to scanner RAS (mm) for an image reconstructed from one measurement.

    Directions: twixtools Geometry (prs_to_pcs from the slice quaternion in the line headers, RPS convention), converted from
    Siemens patient coordinates to RAS. Centre: the slab position (sSliceArray.asSlice[0].sPosition) at voxel N/2 of every axis
    (centred FFT). The image must have the readout oversampling removed.

    :param meas:   one measurement from twixtools.read_twix(..., parse_geometry=False) (needs 'hdr' and 'mdb').
    :param shape:  image shape.
    :param axes:   name of each image axis: 'ro' (readout), 'lin' (phase encoding), 'par' (partition).
    """
    g = Geometry(meas, n_slice=0)
    unit = {"ro": np.array([1.0, 0, 0]), "lin": np.array([0, 1.0, 0]), "par": np.array([0, 0, 1.0])}     # RPS
    vox = {"ro": g.voxelsize[0], "lin": g.voxelsize[1], "par": g.voxelsize[2]}
    R = LPS_TO_RAS @ g.prs_to_pcs() @ RPS_TO_PRS
    A = np.eye(4)
    for i, a in enumerate(axes):
        A[:3, i] = R @ unit[a] * vox[a]
    centre = LPS_TO_RAS @ np.array(g.offset, float)
    A[:3, 3] = centre - A[:3, :3] @ (np.array(shape, float) / 2)
    return A


def resample(vol, affine_src, shape_dst, affine_dst, order=1):
    """Sample vol (grid affine_src) at the voxel centres of another grid (shape_dst, affine_dst), both in scanner RAS."""
    from scipy.ndimage import map_coordinates
    M = np.linalg.inv(affine_src) @ affine_dst
    idx = np.stack(np.meshgrid(*[np.arange(n, dtype=np.float32) for n in shape_dst], indexing="ij"), 0).reshape(3, -1)
    src = M[:3, :3] @ idx + M[:3, 3:4]
    return map_coordinates(vol, src, order=order, mode="nearest").reshape(shape_dst).astype(np.float32)
