import re
import collections
import twixtools
from preprocess_siemens_scans.config import HEADER_PARAMS, COMPARE_PARAMS


def read_measurements(twix_path: str):
    """
    Read all measurements of a twix file (twixtools). The last one is usually the scan; earlier ones are
    adjustment measurements (twixtools README.md:33).

    :param twix_path:   TWIX (.dat) file path.
    :return:            List of measurements (dicts with 'hdr' and 'mdb').
    """
    assert twix_path.endswith('.dat')
    return twixtools.read_twix(twix_path, parse_pmu=False, parse_geometry=False, verbose=False)


def get(d: dict, path: str):
    """Value at a dotted header path, e.g. 'sPat.ucRefScanMode'; None if absent."""
    for p in path.split('.'):
        if isinstance(d, dict) and p in d:
            d = d[p]
        elif isinstance(d, list) and p.isdigit() and int(p) < len(d):
            d = d[int(p)]
        else:
            return None
    return d


def compare_measurements(twix, params=COMPARE_PARAMS):
    """
    The same parameters in every measurement of the file (MeasYaps). Each measurement has its own header, so read
    the values of the measurement you reconstruct.

    :return:    List of (parameter, [value per measurement], differs).
    """
    rows = []
    for p in params:
        vals = [get(m['hdr']['MeasYaps'], p) for m in twix]
        rows.append((p, vals, len(set(map(str, vals))) > 1))
    return rows


def preprocessing_table(hdr: dict):
    """
    Header parameters of the preprocessing steps, with the meaning of the value where a source decodes it
    (config.HEADER_PARAMS, SOURCES.md).

    :return:    List of (step, parameter, value, meaning, source).
    """
    rows = []
    for sec, p, step, fn, src in HEADER_PARAMS:
        v = get(hdr.get(sec, {}), p)
        rows.append((step, f'{sec}: {p}', '-' if v is None else v, '' if v is None else fn(v), src))
    return rows


def receive_coils(hdr: dict):
    """
    Receive coils selected in a measurement (MeasYaps sCoilSelectMeas.aRxCoilSelectData).

    :return:    {selection index: {coil ID: number of elements}}.
    """
    out = {}
    for i, r in enumerate(get(hdr.get('MeasYaps', {}), 'sCoilSelectMeas.aRxCoilSelectData') or []):
        els = [e for e in (r.get('asList', []) if isinstance(r, dict) else []) if isinstance(e, dict)]
        ids = collections.Counter(get(e, 'sCoilElementID.tCoilID') for e in els)
        if ids:
            out[i] = dict(ids)
    return out


def rawdata_correction_factors(hdr: dict):
    """
    Per coil element: (element, FFT scale, complex raw-data correction factor), from the Meas header text
    (the array mapVBVD reads, mapVBVD.m:345).
    """
    raw = str(hdr.get('Meas_raw', ''))
    i = raw.find('dRawDataCorrectionFactorIm')
    pat = r'\{\{\s*"(\w+)"\s*\}\{\s*([-\d.eE+]+)\s*\}\{\s*([-\d.eE+]+)\s*\}\{\s*([-\d.eE+]+)\s*\}\}'
    rows = re.findall(pat, raw[i:i + 20000]) if i >= 0 else []
    return [(r[0], float(r[1]), complex(float(r[2]), float(r[3]))) for r in rows]
