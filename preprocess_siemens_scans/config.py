############### CONFIG ###############
# Header parameters of the preprocessing steps: (section, parameter, step, value -> meaning, source).
# A meaning is given only where a source decodes the value (SOURCES.md); otherwise "not publicly documented".

ND = 'not publicly documented'
XSL = 'siemens_to_ismrmrd IsmrmrdParameterMap_Siemens.xsl'
DCM = 'dcm2niix nii_dicom_batch.cpp'

HEADER_PARAMS = [
    ('MeasYaps', 'sNoiseDecorrData.lNoiseDecorrDefaultMode', 'noise decorrelation', lambda v: ND, ND),
    ('Meas', 'flReadoutOSFactor', 'readout oversampling', lambda v: f'factor {v:g}', f'{XSL}:432'),
    ('MeasYaps', 'sPat.ucPATMode', 'parallel imaging',
     lambda v: {2: 'GRAPPA'}.get(v, 'sources disagree (none or SENSE); check the acceleration factors' if v == 1 else ND),
     f'{DCM}:901, 3158-3164; siemens_to_ismrmrd IsmrmrdParameterMap.xsl:272'),
    ('MeasYaps', 'sPat.lAccelFactPE', 'parallel imaging', lambda v: f'acceleration {v}', f'{XSL}:650-656'),
    ('MeasYaps', 'sPat.lAccelFact3D', 'parallel imaging', lambda v: f'acceleration {v}', f'{XSL}:657-664'),
    ('MeasYaps', 'sPat.ucRefScanMode', 'reference lines',
     lambda v: {1: 'other', 2: 'integrated', 4: 'separate', 8: 'separate', 16: 'interleaved', 32: 'interleaved', 64: 'interleaved'}.get(v, ND),
     f'{XSL}:668-674'),
    ('MeasYaps', 'ucCoilCombineMode', 'coil combination', lambda v: {1: 'sum of squares', 2: 'adaptive combine'}.get(v, ND), f'{DCM}:897-899, 3147-3150'),
    ('MeasYaps', 'sPreScanNormalizeFilter.ucOn', 'Prescan Normalize', lambda v: 'on' if v == 1 else 'off', 'parameter name'),
    ('MeasYaps', 'sPreScanNormalizeFilter.ucMode', 'Prescan Normalize', lambda v: ND, ND),
    ('MeasYaps', 'sDistortionCorrFilter.ucMode', 'distortion correction', lambda v: f'{ND}; check the DICOM ImageType (DIS2D, DIS3D, ND)', f'{DCM}:2250-2254'),
]

# Parameters compared between the measurements of one file
COMPARE_PARAMS = ['tProtocolName', 'ucCoilCombineMode', 'sKSpace.lBaseResolution', 'sKSpace.lPhaseEncodingLines',
                  'sKSpace.lPartitions', 'sPat.ucRefScanMode', 'sDistortionCorrFilter.ucMode']

############### END OF CONFIG ###############
