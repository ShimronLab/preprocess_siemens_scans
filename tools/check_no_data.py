#!/usr/bin/env python3
"""Refuse to commit data. Checks the staged files (git diff --cached): forbidden extensions, files over 300 kB, notebooks with
saved outputs, and text that looks like a local data path or a session identifier. Run by the pre-commit hook
(tools/install_hook.sh); exit code 1 blocks the commit."""
import json, re, subprocess, sys
from pathlib import Path
FORBIDDEN = (".dat", ".npy", ".npz", ".nii", ".nii.gz", ".mgz", ".mgh", ".m3z", ".cfl", ".hdr", ".h5", ".mat", ".dcm", ".ima",
             ".grad", ".coef", ".png", ".jpg", ".jpeg", ".pdf")
PATTERNS = [r"/n/cnl_mridata", r"BucknerRAW", r"\b\d{6}_[A-Z0-9]{4,}\b", r"#M\d+#D\d{6}"]
files = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"], stdout=subprocess.PIPE, universal_newlines=True).stdout.split()
bad = []
for f in files:
    p = Path(f)
    if f.lower().endswith(FORBIDDEN): bad.append(f"{f}: data file type"); continue
    if p.stat().st_size > 300_000: bad.append(f"{f}: larger than 300 kB")
    text = p.read_text(encoding="utf-8", errors="ignore")
    if f.endswith(".ipynb") and any(c.get("outputs") for c in json.loads(text)["cells"] if c["cell_type"] == "code"):
        bad.append(f"{f}: notebook has saved outputs (clear them)")
    if f != "tools/check_no_data.py":
        bad += [f"{f}: matches {pat!r}" for pat in PATTERNS if re.search(pat, text)]
if bad:
    print("commit blocked:\n  " + "\n  ".join(bad)); sys.exit(1)
print(f"check_no_data: {len(files)} staged files ok")
