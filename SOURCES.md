# Sources

Every statement in the package, the demo and the slides points to one of the sources below.
Source-code citations are `file:line` at the commit given here; line numbers can change in later versions.

Statements that no source supports are labelled **not publicly documented** and are not interpreted.

## Software (read on 2026-12-02 and 2026-12-03)

| Key | Repository | Commit (date) |
|---|---|---|
| twixtools | https://github.com/pehses/twixtools (P. Ehses, MIT license) | `ff16a9c` (2026-04-17) |
| mapVBVD | https://github.com/pehses/mapVBVD (P. Ehses, MIT license) | `c93adb7` (2026-11-19) |
| siemens_to_ismrmrd | https://github.com/ismrmrd/siemens_to_ismrmrd (Siemens to ISMRMRD Converter License v1.0) | `055eefc` (2025-09-26) |
| ISMRMRD | https://github.com/ismrmrd/ismrmrd | `98dfbbf` (2026-05-05) |
| dcm2niix | https://github.com/rordenlab/dcm2niix (C. Rorden) | `e66d2f3` (2026-10-29) |
| BART | https://github.com/mrirecon/bart | version v1.0.00 (commands listed by `bart`) |

### twixtools

| Location | What it supports |
|---|---|
| `README.md:33` | `read_twix` returns a list of measurements; "The last measurement usually corresponds to the imaging scan, earlier measurements often include calibration data." |
| `twixtools/twixtools.py:43-45` | ACQEND blocks are not included in the returned list of lines by default (`keep_acqend=False`) |
| `twixtools/mdh_def.py:54-71` | loop counters of each line: Lin, Ave, Sli, Par, Eco, Phs, Rep, Set, Seg, Ida–Ide |
| `twixtools/mdh_def.py:129-167` | line header (MDH) of VD/VE files: time stamp, EvalInfoMask, samples, channels, counters, CenterCol, CenterLin, CenterPar, … |
| `twixtools/mdh_def.py:191-254` | names of the 64 EvalInfoMask flags and their one-line comments; a flag's bit number is its position in this list (line 191 = bit 0) |
| `twixtools/mdh_def.py:280-310` | `is_flag_set`, `get_active_flags` |
| `twixtools/mdh_def.py:327-338` | `is_image_scan`: a line is not an image line if ACQEND, RTFEEDBACK, HPFEEDBACK, SYNCDATA, REFPHASESTABSCAN, PHASESTABSCAN, PHASCOR or NOISEADJSCAN is set, or PATREFSCAN without PATREFANDIMASCAN |
| `twixtools/map_twix.py:13-46` | `map_twix` sorts the lines into image, noise, refscan, phasecorr, phasestab, rt_feedback, vop, … |
| `twixtools/map_twix.py:386-387` | removing the readout oversampling halves the `Col` dimension: `Col` is the readout |
| `twixtools/map_twix.py:283-286` | `remove_os` and `apply_rawdatacorr` are off by default |
| `twixtools/map_twix.py:617-618` | lines flagged RAWDATACORRECTION are multiplied by the correction factor (when `apply_rawdatacorr` is on) |
| `twixtools/map_twix.py:628-629` | lines flagged SKIP_REGRIDDING are not regridded |
| `twixtools/map_twix.py:636-638` | lines flagged REFLECT are reversed along the readout |
| `twixtools/recon_helpers.py:26-32` | readout oversampling removal: keep the central half of the readout field of view |
| `twixtools/pmu.py:117` | PMU time stamps are converted to seconds with 2.5 ms per tick |

### mapVBVD

| Location | What it supports |
|---|---|
| `mapVBVD.m:120, 125` | options `removeOS` (remove factor-2 readout oversampling) and `doRawDataCorrect` |
| `mapVBVD.m:345` | raw-data correction factors are read from the header array `axRawDataCorrectionFactor` |
| `mapVBVD.m:394` | `sPat.ucRefScanMode == 2` is treated as in-place (integrated) reference lines |
| `mapVBVD.m:452-466` | one object per line category: image, noise, phasecor, phasestab, refscan, slicerefscan, RTfeedback, vop, … |
| `mapVBVD.m:501-620` | which flags put a line in each category (image 501, noise 509, refscan 517, slicerefscan 528, RTfeedback 539, vop 546, phasecor 556/563, phasestab 571-611, sync data 620) |
| `mapVBVD.m:909-925` | bit numbers of the flags mapVBVD uses, including SIGNREV (917) |
| `mapVBVD.m:945-953` | lines that are not image lines |
| `twix_map_obj.m:276, 693-695` | REFLECT lines are reversed along the readout |
| `twix_map_obj.m:833` | `doRawDataCorrect` is off by default |

### siemens_to_ismrmrd

| Location | What it supports |
|---|---|
| `main.cpp:848-851` | the default parameter map for VD/VE files is `IsmrmrdParameterMap_Siemens.xsl` |
| `main.cpp:950-953` | SYNCDATA lines are read as physiological waveforms |
| `main.cpp:973-974` | ACQEND ends the conversion ("Last scan reached") |
| `main.cpp:1223-1253` | mapping of Siemens flags to ISMRMRD flags: noise 1223, first/last in slice 1224-1225, last in repetition 1226, calibration and imaging 1229-1234 ("if a line is both image and ref, then do not set the ref flag"), reverse 1237, phase correction 1239, navigation/RT feedback 1240-1241, HP feedback 1242, dummy scan 1243, bit 10 to surface-coil correction scan 1244-1246, phase stabilisation 1252-1253 |
| `parameter_maps/IsmrmrdParameterMap_Siemens.xsl:37-44` | `sKSpace.ucPhasePartialFourier`: 1 = 0.5, 2 = 0.625, 4 = 0.75, 8 = 0.875, otherwise 1.0 (no partial Fourier) |
| `parameter_maps/IsmrmrdParameterMap_Siemens.xsl:369` | `sRXSPEC.alDwellTime` divided by 1000 (nanoseconds to microseconds) |
| `parameter_maps/IsmrmrdParameterMap_Siemens.xsl:432` | encoded readout field of view = `dReadoutFOV` × `flReadoutOSFactor` |
| `parameter_maps/IsmrmrdParameterMap_Siemens.xsl:650-664` | acceleration factors `sPat.lAccelFactPE`, `sPat.lAccelFact3D` |
| `parameter_maps/IsmrmrdParameterMap_Siemens.xsl:668-674` | `sPat.ucRefScanMode`: 1 = other, 2 = embedded, 4 or 8 = separate, 16/32/64 = interleaved |
| `parameter_maps/IsmrmrdParameterMap_Siemens.xsl:692-731` | `alTR`, `alTE`, `alTI` divided by 1000 (microseconds to milliseconds); `adFlipAngleDegree` |
| `parameter_maps/IsmrmrdParameterMap_Siemens.xsl:818-831` | reference lines `sPat.lRefLinesPE`, `sPat.lRefLines3D` |
| `parameter_maps/IsmrmrdParameterMap.xsl:272` | older parameter map: the parallel-imaging block is written only if `sPat.ucPATMode` is not 1 |

### ISMRMRD

| Location | What it supports |
|---|---|
| `include/ismrmrd/ismrmrd.h:156-166` | ISMRMRD acquisition flags: noise measurement, parallel calibration, calibration and imaging, reverse, phase correction, dummy scan, surface-coil correction scan |

### dcm2niix

| Location | What it supports |
|---|---|
| `console/nii_dicom_batch.cpp:897-899` | reads `ucCoilCombineMode`; "1 = Sum of Squares, 2 = Adaptive Combine" |
| `console/nii_dicom_batch.cpp:3147-3150` | writes BIDS `CoilCombinationMethod` "Sum of Squares" (1) or "Adaptive Combine" (2) |
| `console/nii_dicom_batch.cpp:901` | `sPat.ucPATMode` "field set even if PAT not enabled, e.g. will list SENSE for a R-factor of 1" |
| `console/nii_dicom_batch.cpp:3158-3164` | `sPat.ucPATMode` 1 = SENSE, 2 = GRAPPA (written only when an in-plane factor is present) |
| `console/nii_dicom_batch.cpp:2250-2254` | DICOM ImageType containing DIS2D or DIS3D: gradient nonlinearity corrected; ND: not corrected |

### BART (src/, version v1.0.00)

| Location | What it supports |
|---|---|
| `whiten.c:32-33, 45-75` | noise covariance from noise data; whitening matrix W = inv(L) with Ψ = L Lᴴ (Cholesky) |
| `walsh.c:24, 43-45`; `calib/walsh.c:34` | "Estimate coil sensitivities using walsh method (use with ecaltwo)"; options -r (calibration size), -b (block size) |
| `ecaltwo.c:30-31` | second part of the calibration: dominant eigenvector per voxel (used by `bart.walsh_maps`) |

### twixtools geometry (`twixtools/geometry.py`, same commit as above)

| Location | What it supports |
|---|---|
| `geometry.py:74-184` | `Geometry`: slice orientation from the line headers (`prs_to_pcs`), slab position, voxel size, `rps_to_prs` (slice axis reversed); used by `geometry.affine_from_twix` |

### pygrappa 0.26.3 (N. McKibben, github.com/mckib2/pygrappa)

| Location | What it supports |
|---|---|
| `grappa.py:35-36, 198-213` | `grappa(kspace, calib, kernel_size=(5, 5), lamda=0.01)`: Tikhonov-regularised kernel fit, W = (SᴴS + λ₀I)⁻¹SᴴT |

### FreeSurfer 7.4.1

| Program | What it supports |
|---|---|
| `mri_gradunwarp --gradcoeff <file> --i <in> --o <out>` | gradient non-linearity correction from the gradient coil's coefficient file (used by `distortion.gradunwarp`) |


## Literature

1. Inati SJ, Naegele JD, Zwart NR, et al. ISMRM Raw data format: A proposed standard for MRI raw datasets. Magn Reson Med. 2017;77:411–421. doi:10.1002/mrm.26089
2. Roemer PB, Edelstein WA, Hayes CE, Souza SP, Mueller OM. The NMR phased array. Magn Reson Med. 1990;16:192–225. doi:10.1002/mrm.1910160203
3. Walsh DO, Gmitro AF, Marcellin MW. Adaptive reconstruction of phased array MR imagery. Magn Reson Med. 2000;43:682–690.
4. Kellman P, McVeigh ER. Image reconstruction in SNR units: a general method for SNR measurement. Magn Reson Med. 2005;54:1439–1447. doi:10.1002/mrm.20713. Erratum: Magn Reson Med. 2007;58:211–212 (noise pre-whitening with the Cholesky factor of the noise covariance).
5. Griswold MA, Jakob PM, Heidemann RM, et al. Generalized autocalibrating partially parallel acquisitions (GRAPPA). Magn Reson Med. 2002;47:1202–1210. doi:10.1002/mrm.10171
6. Uecker M, Lai P, Murphy MJ, et al. ESPIRiT: an eigenvalue approach to autocalibrating parallel MRI: where SENSE meets GRAPPA. Magn Reson Med. 2014;71:990–1001.
7. Brey WW, Narayana PA. Correction for intensity falloff in surface coil magnetic resonance imaging. Med Phys. 1988;15:241–245. doi:10.1118/1.596255 (surface-coil profile from a low-resolution body-coil image).
7b. Pruessmann KP, Weiger M, Scheidegger MB, Boesiger P. SENSE: sensitivity encoding for fast MRI. Magn Reson Med. 1999;42:952–962. Fig. 2: “Division of a surface coil image (a) and a body coil image (b) of the same slice yields a raw sensitivity map (c)”, refined by local polynomial fitting.
8. Rehwald WG, Wendell DC, Jenista ER, Chen EL, Kim RJ. Magnetic resonance imaging coil normalization by using a reference image. US Patent 10,955,511 B2, 2021 (Siemens Healthcare GmbH; Duke University). Background section: describes the two-coil method with the vendor name "Prescan Normalize": low-resolution 3D reference images with the surface coil and the built-in volume coil, their ratio as the sensitivity map, the image divided by it; assumes the volume coil has homogeneous sensitivity.
9. Vovk U, Pernuš F, Likar B. A review of methods for correction of intensity inhomogeneity in MRI. IEEE Trans Med Imaging. 2007;26:405–421.
10. Janke A, Zhao H, Cowin GJ, Galloway GJ, Doddrell DM. Use of spherical harmonic deconvolution methods to compensate for nonlinear gradient effects on MRI images. Magn Reson Med. 2004;52:115–122.
11. Jovicich J, Czanner S, Greve D, et al. Reliability in multi-site structural MRI studies: effects of gradient non-linearity correction on phantom and human data. NeuroImage. 2006;30:436–443.
12. Bernstein MA, King KF, Zhou XJ. Handbook of MRI Pulse Sequences. Elsevier Academic Press; 2004.
13. Uecker M, Ong F, Tamir JI, et al. Berkeley Advanced Reconstruction Toolbox. Proc Intl Soc Mag Reson Med. 2015;23:2486.

14. Pruessmann KP, Weiger M, Scheidegger MB, Boesiger P. Coil sensitivity maps for sensitivity encoding and intensity correction. Proc Intl Soc Mag Reson Med. 1998;6:2087 (method C).
15. Schmitt T, Rieger JW. Recommendations of choice of head coil and prescan normalize filter depend on region of interest and task. Front Neurosci. 2021;15:735290. doi:10.3389/fnins.2021.735290 (describes Brey & Narayana as: smooth both images, then divide: method B; since VE11 the body-coil scan is the phase reference).
16. Lei X, Schniter P, Chen C, Sultan MA, Ahmad R. Surface coil intensity correction for MRI. IEEE ISBI 2024. arXiv:2312.00936 (regularised ratio; not used).
17. Jellus V, Kannengiesser SAR. Adaptive coil combination using a body coil scan as phase reference. Proc Intl Soc Mag Reson Med. 2014;22:4406.
18. Fischl B. FreeSurfer. NeuroImage. 2012;62:774–781. doi:10.1016/j.neuroimage.2012.01.021
19. Lustig M, Donoho D, Pauly JM. Sparse MRI: the application of compressed sensing for rapid MR imaging. Magn Reson Med. 2007;58:1182–1195. doi:10.1002/mrm.21391

## Not publicly documented (shown as values only)

`sPreScanNormalizeFilter.ucMode`, `sNoiseDecorrData.lNoiseDecorrDefaultMode`, `ucEnableNoiseAdjust` (meaning beyond the name),
`sDistortionCorrFilter.ucMode` (codes), `sKSpace.ucSlicePartialFourier` (not mapped by the readers), `AdaptiveCoilCombineAlgo`,
`sCommonIterRecon.dRegularization`, the scanner's internal processing order, and the exact algorithms behind Adaptive Combine
and Prescan Normalize. The meaning of the SIGNREV flag beyond its name ("sign reversal") is also not documented, and none of
the readers above applies it.
