"""Time-series calibration. Only levels are retained, never audio samples."""
from __future__ import annotations

import csv
import io
import math
import statistics
import threading
import time
from datetime import datetime
from pathlib import Path

import numpy as np
from audio_levels import validate_calibration

MAX_SECONDS = 900
MAX_ROWS = 100000

class LevelRecorder:
    """One second energy averages of raw dBFS, including clipping flags."""
    def __init__(self):
        self.lock = threading.Lock()
        self.active = False
        self.started = 0.0
        self.epoch = 0.0
        self.rows = []
        self.bucket = None
        self.energy = self.duration = 0.0
        self.bad = False

    def start(self):
        with self.lock:
            self.started = time.monotonic()
            self.epoch = time.time()
            self.rows = []
            self.bucket = None
            self.energy = self.duration = 0.0
            self.bad = False
            self.active = True

    def _flush(self):
        if self.bucket is not None and self.duration >= 0.4:
            level = 10 * math.log10(max(self.energy / self.duration, 1e-18))
            if not self.bad and -65 <= level <= -1:
                self.rows.append((self.epoch + self.bucket + 0.5, level))
        self.energy = self.duration = 0.0
        self.bad = False

    def feed(self, dbfs, peak, duration, invalid=False):
        if not self.active:
            return
        with self.lock:
            if not self.active:
                return
            index = int(time.monotonic() - self.started)
            if index >= MAX_SECONDS:
                self._flush()
                self.bucket = None
                self.active = False
                return
            if index != self.bucket:
                self._flush()
                self.bucket = index
            if not all(math.isfinite(x) for x in (dbfs, peak, duration)) or duration <= 0:
                self.bad = True
                return
            self.energy += 10 ** (dbfs / 10) * duration
            self.duration += duration
            self.bad = self.bad or invalid or peak >= 0.99

    def stop(self):
        with self.lock:
            if self.active:
                self._flush()
            self.bucket = None
            self.active = False
            return list(self.rows)

    def snapshot(self):
        with self.lock:
            return list(self.rows)

    def elapsed(self):
        return min(MAX_SECONDS, max(0, int(time.monotonic() - self.started))) if self.started else 0


def read_csv(path):
    """Load a single header row plus data; CSV, semicolon or tab separated."""
    path = Path(path)
    if path.stat().st_size > 12_000_000:
        raise ValueError("CSV_TOO_LARGE")
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "cp1252")
    try:
        dialect = csv.Sniffer().sniff(text[:8192], delimiters=",;\t")
        reader = csv.reader(io.StringIO(text), dialect)
    except csv.Error:
        first = text.splitlines()[0] if text.strip() else ""
        delimiter = max((",", ";", "\t"), key=first.count)
        reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    header = next(reader, [])
    header = [x.strip() for x in header]
    if len(header) < 2:
        raise ValueError("CSV_HEADER")
    rows = []
    for row in reader:
        if len(rows) >= MAX_ROWS:
            raise ValueError("CSV_TOO_LARGE")
        if len(row) == len(header):
            rows.append(row)
    if not rows:
        raise ValueError("CSV_EMPTY")
    return header, rows


def number(value):
    return float(value.strip().replace(",", "."))


def timestamp(value, mode):
    value = value.strip()
    if mode == "seconds":
        return number(value)
    if mode == "milliseconds":
        return number(value) / 1000
    if mode == "datetime":
        # ISO 8601, common date/time exports, optional timezone.
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except ValueError:
            for fmt in ("%d/%m/%Y %H:%M:%S", "%d.%m.%Y %H:%M:%S", "%Y/%m/%d %H:%M:%S",
                        "%d-%m-%Y %H:%M:%S", "%m/%d/%Y %I:%M:%S %p"):
                try:
                    return datetime.strptime(value, fmt).timestamp()
                except ValueError:
                    pass
            raise ValueError("CSV_TIME")
    if mode == "clock":
        parts = value.replace(",", ".").split(":")
        if len(parts) != 3:
            raise ValueError("CSV_TIME")
        h, m, s = map(float, parts)
        if h < 0 or not 0 <= m < 60 or not 0 <= s < 60:
            raise ValueError("CSV_TIME")
        return h * 3600 + m * 60 + s
    raise ValueError("CSV_TIME")


def phone_series(rows, time_col, level_col, mode, date_col=-1):
    if time_col == level_col or date_col in (time_col, level_col):
        raise ValueError("CSV_COLUMNS")
    result = []
    last = None
    rollover = 0
    for row in rows:
        try:
            raw = row[time_col] if date_col < 0 else row[date_col] + " " + row[time_col]
            t = timestamp(raw, mode)
            y = number(row[level_col])
            if not math.isfinite(t) or not math.isfinite(y) or not 20 <= y <= 100:
                continue
            if mode == "clock":
                if last is not None and t + rollover < last - 43200:
                    rollover += 86400
                t += rollover
            last = t
            result.append((t, y))
        except (ValueError, IndexError, OverflowError, OSError):
            continue
    if len(result) < 30:
        raise ValueError("TOO_FEW_ROWS")
    return sorted(result)


def per_second(rows):
    if len(rows) < 30:
        raise ValueError("TOO_FEW_ROWS")
    origin = min(t for t, _ in rows)
    buckets = {}
    for t, y in rows:
        if not (math.isfinite(t) and math.isfinite(y)):
            continue
        dt = t - origin
        if not 0 <= dt <= MAX_SECONDS + 240:
            continue
        buckets.setdefault(int(round(dt)), []).append(y)
    return {t: statistics.median(values) for t, values in buckets.items()}


def _correlation(x, y):
    if np.ptp(x) < 1e-9 or np.ptp(y) < 1e-9:
        return -1.0
    return float(np.corrcoef(x, y)[0, 1])


def _stable(series, k):
    return k - 1 in series and k + 1 in series and max(
        abs(series[k] - series[k-1]), abs(series[k+1] - series[k])) <= 2.5


def fit_calibration(pc_rows, phone_rows, offset=None):
    """Align one-second bins, regress stable levels and return preview/quality.

    Offset is phone elapsed seconds minus PC elapsed seconds for the same event.
    No interpolation across missing rows; no extrapolation in the fit.
    """
    pc = per_second(pc_rows)
    phone = per_second(phone_rows)
    required = max(30, math.ceil(min(len(pc), len(phone)) * 0.55))
    candidates = []
    offsets = range(-120, 121) if offset is None else [int(offset)]
    for lag in offsets:
        times = sorted(t for t in pc if t + lag in phone)
        if len(times) < required:
            continue
        x = np.asarray([pc[t] for t in times])
        y = np.asarray([phone[t+lag] for t in times])
        corr = _correlation(x, y)
        if not math.isfinite(corr):
            continue
        # Discourage tiny overlapping snippets and repeated-pattern matches.
        coverage = len(times) / min(len(pc), len(phone))
        score = corr - 0.15 * (1 - coverage)
        candidates.append((score, lag, corr, times))
    if not candidates:
        raise ValueError("NO_OVERLAP")
    candidates.sort(key=lambda c: (c[0], -abs(c[1])), reverse=True)
    score, lag, corr, times = candidates[0]
    ambiguous = offset is None and any(
        abs(c[1] - lag) >= 5 and c[0] >= score - 0.025 for c in candidates[1:]
    )
    stable = [t for t in times if _stable(pc, t) and _stable(phone, t+lag)]
    if len(stable) < 25:
        raise ValueError("TOO_FEW_STABLE")
    x = np.asarray([pc[t] for t in stable])
    y = np.asarray([phone[t+lag] for t in stable])
    if np.ptp(x) < 10 or np.ptp(y) < 8:
        raise ValueError("LEVEL_SPAN")
    # Give each 3 dB input band equal weight instead of over-weighting a long plateau.
    bins = np.floor(x / 3).astype(int)
    points = [(float(np.median(x[bins == b])), float(np.median(y[bins == b])))
              for b in np.unique(bins) if np.count_nonzero(bins == b) >= 3]
    if len(points) < 4:
        raise ValueError("LEVEL_COUNT")
    bx, by = np.asarray(points).T
    slope, intercept = np.polyfit(bx, by, 1)
    # Robust second pass against isolated disturbed level bands.
    residual = by - (slope * bx + intercept)
    center = np.median(residual)
    mad = np.median(np.abs(residual - center))
    keep = np.abs(residual - center) <= max(2.5, 3 * 1.4826 * mad)
    if keep.sum() >= 4 and np.ptp(bx[keep]) >= 10:
        slope, intercept = np.polyfit(bx[keep], by[keep], 1)
    if not 0.35 <= slope <= 3:
        raise ValueError("BAD_SLOPE")
    low, high = float(np.min(x)), float(np.max(x))
    try:
        cal = validate_calibration(dict(dbfs_low=low, dbfs_high=high,
                                       phone_low=float(slope*low+intercept),
                                       phone_high=float(slope*high+intercept)))
    except ValueError as exc:
        raise ValueError("BAD_SLOPE") from exc
    prediction = slope * x + intercept
    errors = np.abs(prediction-y)
    mae, p90 = float(np.mean(errors)), float(np.percentile(errors, 90))
    fit_corr = _correlation(x, y)
    acceptable = bool(not ambiguous and corr >= .85 and fit_corr >= .9 and
                      mae <= 3 and p90 <= 6)
    return {
        "calibration": cal, "lag": lag, "ambiguous": ambiguous, "acceptable": acceptable,
        "correlation": fit_corr, "sync_correlation": corr, "mae": mae, "p90": p90,
        "stable_count": len(stable), "matched_count": len(times), "bands": len(points),
        "span": high-low,
        "preview": [(t, float(phone[t+lag]), float(slope*pc[t]+intercept)) for t in times],
    }
