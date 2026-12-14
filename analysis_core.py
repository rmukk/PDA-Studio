"""Read Empower ASCII exports and quantify peaks using the recorded time axis."""

import csv, re, hashlib
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks, peak_widths
from scipy.integrate import trapezoid
from scipy.stats import linregress


@dataclass
class Run:
    path: Path
    meta: dict
    digest: str
    t: np.ndarray
    w: np.ndarray
    data: np.ndarray

    @property
    def name(self):
        return self.meta.get("SampleName") or self.path.stem

    def trace(self, nm, width=0):
        j = int(np.argmin(abs(self.w - nm)))
        if abs(self.w[j] - nm) > max(
            0.61, np.median(np.diff(self.w)) * 0.51 if len(self.w) > 1 else 0
        ):
            raise ValueError("Wavelength unavailable")
        if width and len(self.w) == 1:
            raise ValueError("Single channel only")
        cols = np.flatnonzero(abs(self.w - nm) <= width / 2) if width else []
        if len(cols) > 1:
            return self.data[:, cols[0] : cols[-1] + 1].mean(
                axis=1, dtype=float
            ), f"{self.w[cols[0]]:.2f}–{self.w[cols[-1]]:.2f}"
        return self.data[:, j].astype(float), f"{self.w[j]:.4f}"


def read_run(path):
    path = Path(path)
    raw = path.read_bytes()
    header = raw[:16384].splitlines()
    keys, values = list(
        csv.reader([s.decode("cp1252") for s in header[:2]], delimiter="\t")
    )
    meta = dict(zip(keys, values))
    if meta.get("Det. Units") not in ("AU", "mAU"):
        raise ValueError("Expected AU or mAU")
    if header[2].startswith(b"Wavelength"):
        w = np.array(header[2].split()[1:], float)
        skip = 4 if header[3].strip() == b"Time" else 3
    else:
        m = re.search(r"([\d.]+)\s*nm", meta.get("Channel", ""))
        if not m:
            raise ValueError("Unknown wavelength layout")
        w = np.array([float(m[1])])
        skip = 2
    if not len(w) or not np.isfinite(w).all() or np.any(np.diff(w) <= 0):
        raise ValueError("Invalid wavelength axis")
    if not raw.isascii():
        raise ValueError("Non-ASCII bytes • check original export")
    digest = hashlib.sha256(raw).hexdigest()
    import io

    with io.TextIOWrapper(io.BytesIO(raw), encoding="ascii", newline=None) as stream:
        a = np.loadtxt(stream, skiprows=skip, ndmin=2)
    if a.shape[1] != len(w) + 1 or len(a) < 3 or not np.isfinite(a).all():
        raise ValueError("Incomplete matrix")
    t = a[:, 0].copy()
    dt = np.diff(t)
    if dt.min() <= 0 or dt.max() > 1.6 * np.median(dt):
        raise ValueError("Time gap or repeated time")
    if meta.get("Run Time") and abs(t[-1] - float(meta["Run Time"])) > max(
        0.01, 2 * np.median(dt)
    ):
        raise ValueError("Incomplete run")
    data = (a[:, 1:] * (1000 if meta["Det. Units"] == "AU" else 1)).astype("f4")
    return Run(path, meta, digest, t, w, data)


def suggest(t, y, x):
    # Select a nearby positive peak, using prominence bases to limit the search.
    p, info = find_peaks(
        y, prominence=0, distance=max(1, int(0.025 / np.median(np.diff(t))))
    )
    near = np.flatnonzero(abs(t[p] - x) < 0.075)
    if not len(near):
        raise ValueError("No nearby peak")
    k = near[np.argmax(info["prominences"][near])]
    i = p[k]
    width = max(6, int(peak_widths(y, [i])[0][0] * 2.5))
    l = max(0, i - width, info["left_bases"][k])
    r = min(len(t) - 1, i + width, info["right_bases"][k])
    return float(t[l + np.argmin(y[l:i])]), float(
        t[i + 1 + np.argmin(y[i + 1 : r + 1])]
    )


def integrate(run, nm, width, left, right, label, source="Manual", minimum=0.1):
    t = run.t
    y, band = run.trace(nm, width)
    if left < t[0] - 0.00001 or right > t[-1] + 0.00001:
        raise ValueError("Window outside run")
    i, j = [int(np.argmin(abs(t - v))) for v in (left, right)]
    if j - i < 3:
        raise ValueError("Select a wider interval")
    x = t[i : j + 1]
    z = y[i : j + 1] - np.interp(x, t[[i, j]], y[[i, j]])
    k = int(z.argmax())
    area = float(trapezoid(z, x) * 60)
    status = "OK"
    if z[k] < minimum or area <= 0:
        status = "Weak / absent"
    elif min(k, j - i - k) < max(2, 0.07 * (j - i)):
        status = "Near edge"
    elif len(find_peaks(z, prominence=max(minimum, 0.15 * z[k]))[0]) > 1:
        status = "Multiple peaks"
    return dict(
        target=label,
        nm=nm,
        width=width,
        band=band,
        start=float(t[i]),
        end=float(t[j]),
        rt=float(x[k]),
        height=float(z[k]),
        area=area,
        status=status,
        source=source,
        minimum=minimum,
    )


def fit_curve(points):
    if len(set(x for x, y in points)) < 2:
        return None
    fit = linregress(*zip(*points))
    if fit.slope <= 0:
        return None
    return (
        fit.slope,
        fit.intercept,
        fit.rvalue**2,
        min(x for x, y in points),
        max(x for x, y in points),
    )
