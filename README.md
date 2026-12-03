# Siemens Scan Preprocessing

This repository covers the preprocessing steps between the raw k-space of a Siemens TWIX file and the final images. For each
step the raw file's header or the flags on its lines say what the scanner did; we redo the step with a published method.

The steps:

* the header of the scan;
* noise whitening;
* readout oversampling and reference lines;
* GRAPPA;
* coil combination;
* Prescan Normalize;
* gradient distortion correction.

It continues [`read_siemens_scans`](https://github.com/ShimronLab/read_siemens_scans), which reads the k-space and reconstructs
per-coil images.

## Features
- **The header of the scan:** compares the measurements of a file, because the adjustment measurement has its own header.
  Decodes the header values of each step where a source exists.
- **Scanner geometry:** each image's position in scanner coordinates, from the header (`geometry.affine_from_twix`).
- **Noise whitening:** coil noise covariance from the noise lines (flag NOISEADJSCAN), and whitening (W = L⁻¹, Ψ = LLᴴ).
- **Reference lines:**
  - integrated or separate (header `sPat.ucRefScanMode`);
  - GRAPPA for scans with integrated reference lines (pygrappa).
- **Coil combination:** sum of squares, and Walsh's adaptive combination (numpy, or BART `walsh` + `ecaltwo`).
- **Prescan Normalize:**
  - head-coil and body-coil images from the adjustment measurement;
  - three ways to compute the correction map;
  - mapping onto the image grid, with the encoding direction of the calibration found from the data.
- **Gradient distortion correction:** FreeSurfer's `mri_gradunwarp` with the coefficient file of the scanner's gradient coil
  (named in the header). It also returns the displacement map.

Every statement points to a source in `SOURCES.md`: a paper or a patent, or a `file:line` in the source code of twixtools,
mapVBVD, siemens_to_ismrmrd, dcm2niix or BART. Where no source exists, it says **not publicly documented**.

## Requirements

`pip install -r requirements.txt` (twixtools, numpy, scipy, matplotlib, nibabel, pygrappa).

Optional:
- [BART](https://github.com/mrirecon/bart) for the Walsh maps of a full 3D scan (set the environment variable `BART`);
- FreeSurfer 7.4 for distortion correction.

## No data in this repository

There are no raw files, images or scanner files in this repository; bring your own TWIX file. The gradient coefficient file
comes from your scanner and must not be shared.

The notebooks are stored without outputs. Before committing, run `sh tools/install_hook.sh` once. It installs a hook that runs
`tools/check_no_data.py`, which blocks the commit if a staged file:
- has a data or image format;
- is larger than 300 kB;
- is a notebook with saved outputs;
- contains a local data path or a session identifier.

## Usage

**Demos**
- `demos/demo.ipynb`: the header, noise, reference lines, coil images and Prescan Normalize on the adjustment measurement.
  Fast.
- `demos/compare_steps.ipynb`: the effect of each step on a full 3D scan with integrated reference lines:
  - whitening on and off;
  - sum of squares vs Walsh;
  - Prescan Normalize, three methods;
  - distortion correction.

  Needs about 110 GB of memory and 40 minutes.

**Header and geometry**
```
from preprocess_siemens_scans import header, geometry

twix = header.read_measurements(twix_path)
header.compare_measurements(twix)                                # same parameter, every measurement
header.preprocessing_table(twix[-1]['hdr'])                      # (step, parameter, value, meaning, source)
A = geometry.affine_from_twix(twix[-1], shape, ('par', 'lin', 'ro'))
```

**Noise whitening, GRAPPA, coil combination**
```
from preprocess_siemens_scans import noise, grappa, bart, coil_combine

psi, _ = noise.noise_covariance(noise.noise_lines(twix))
W = noise.whitening_matrix(psi)
k = grappa.grappa_kspace(twix[-1], W)                            # [par, lin, coil, ro]
I = grappa.coil_images(k)
x_sos = coil_combine.sum_of_squares(I, coil_axis=2)
x_walsh = coil_combine.combine_with_maps(I, bart.walsh_maps(k), coil_axis=2)
```

**Prescan Normalize**
```
from preprocess_siemens_scans import adjust_scan, prescan_normalize as P

adj = adjust_scan.find_adjust_measurement(twix)
head, body = adjust_scan.adjust_images(adj, W)                   # [par, lin, coil, ro]
H, B = coil_combine.sum_of_squares(head, 2), coil_combine.sum_of_squares(body, 2)
A_adj = geometry.affine_from_twix(adj, H.shape, ('par', 'lin', 'ro'))
flips, centred, _ = P.align_calibration(H, A_adj, x_walsh, A)
C = P.correction_on_image(P.correction_A(H, B), P.flip_affine(A_adj, H.shape, flips, centred), x_walsh.shape, A)
x_corrected = x_walsh * C
```

**Gradient distortion correction**
```
from preprocess_siemens_scans import distortion

x_unwarped, displacement_mm = distortion.gradunwarp(x_corrected, A, '/path/to/your/scanner/coefficient_file')
```

## Checks

These were run on our own data, which is not shared:
- **Geometry:** `affine_from_twix` agrees with the axis mapping our pipeline found by registration, for a sagittal scan and an
  oblique coronal scan.
- **Prescan Normalize:** the map reproduces our pipeline's map.
- **Reconstruction:** GRAPPA plus BART Walsh reproduces our pipeline's reconstruction.

## Acknowledgements

Built on [twixtools](https://github.com/pehses/twixtools) (P. Ehses). Continues
[`read_siemens_scans`](https://github.com/ShimronLab/read_siemens_scans). Uses
[pygrappa](https://github.com/mckib2/pygrappa), [BART](https://github.com/mrirecon/bart) and
[FreeSurfer](https://surfer.nmr.mgh.harvard.edu). See `SOURCES.md` for every source.
