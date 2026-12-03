import collections
import numpy as np
from preprocess_siemens_scans.header import get


def split_lines(meas):
    """
    Image lines (twixtools is_image_scan, mdh_def.py:327-338) and reference lines (PATREFSCAN or
    PATREFANDIMASCAN; a line with both is also an image line, siemens_to_ismrmrd main.cpp:1228-1234).
    """
    image = [m for m in meas['mdb'] if m.is_image_scan()]
    reference = [m for m in meas['mdb'] if m.is_flag_set('PATREFSCAN') or m.is_flag_set('PATREFANDIMASCAN')]
    return image, reference


def reference_mode(hdr: dict):
    """sPat.ucRefScanMode and its meaning (siemens_to_ismrmrd IsmrmrdParameterMap_Siemens.xsl:668-674)."""
    v = get(hdr['MeasYaps'], 'sPat.ucRefScanMode')
    return v, {2: 'integrated', 4: 'separate', 8: 'separate', 16: 'interleaved', 32: 'interleaved', 64: 'interleaved'}.get(v, 'other')


def centres(lines):
    """k-space centres recorded in the line headers: Counter of (CenterLin, CenterPar, CenterCol)."""
    return collections.Counter((int(m.mdh.CenterLin), int(m.mdh.CenterPar), int(m.mdh.CenterCol)) for m in lines)


def reference_offset(image_lines, reference_lines):
    """
    Offset (Lin, Par) that places a separate reference grid in the image k-space: image centre minus reference
    centre, from the line headers.
    """
    (il, ip, _), = [c for c, _ in centres(image_lines).most_common(1)]
    (rl, rp, _), = [c for c, _ in centres(reference_lines).most_common(1)]
    return il - rl, ip - rp
