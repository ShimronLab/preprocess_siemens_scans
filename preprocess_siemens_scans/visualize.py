import numpy as np
from matplotlib.axes import Axes


def imshow(ax: Axes, image: np.ndarray, title: str = '', **kwargs):
    """Greyscale image without axes (same convention as read_siemens_scans.visualize.imshow)."""
    ax.imshow(image, cmap=kwargs.pop('cmap', 'Greys_r'), origin='lower', **kwargs)
    ax.set_title(title)
    ax.set_axis_off()


def canonical(vol, affine):
    """Reorient a volume to RAS axis order (nibabel), for display in anatomical planes."""
    import nibabel as nib
    return nib.as_closest_canonical(nib.Nifti1Image(np.asarray(vol, np.float32), affine)).get_fdata(dtype=np.float32)


def planes(vol_ras, centre):
    """Sagittal (anterior left), coronal and axial slices through centre (RAS voxel indices) of a RAS-ordered volume."""
    x, y, z = centre
    return {"sagittal": np.fliplr(np.rot90(vol_ras[x, :, :])), "coronal": np.rot90(vol_ras[:, y, :]), "axial": np.rot90(vol_ras[:, :, z])}


def three_planes(rows, labels, centre, cmaps=None, limits=None, figsize_per=4.0):
    """Grid of rows (RAS-ordered volumes) x three planes. cmaps / limits: per row (default grey, 0 to 99.5th percentile)."""
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(len(rows), 3, figsize=(3 * figsize_per, len(rows) * figsize_per))
    ax = np.atleast_2d(ax)
    for i, v in enumerate(rows):
        cm = (cmaps or [None] * len(rows))[i] or "gray"
        lo, hi = (limits or [None] * len(rows))[i] or (0, np.nanpercentile(v, 99.5))
        for j, (name, sl) in enumerate(planes(v, centre).items()):
            im = ax[i, j].imshow(sl, cmap=cm, vmin=lo, vmax=hi)
            if i == 0: ax[i, j].set_title(name)
            ax[i, j].set_xticks([]); ax[i, j].set_yticks([])
            for s in ax[i, j].spines.values(): s.set_visible(False)
        ax[i, 0].set_ylabel(labels[i])
        if cm != "gray": fig.colorbar(im, ax=ax[i, :], fraction=0.02, pad=0.01)
    return fig
