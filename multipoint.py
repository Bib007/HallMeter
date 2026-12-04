"""Time-series calibration. Only levels are retained, never audio samples."""
from __future__ import annotations

import csv
import io
import math
import re
import statistics
import threading
import time
from datetime import datetime
from pathlib import Path

import numpy as np
from audio_levels import validate_calibration

MAX_SECONDS = 600
MAX_ROWS = 100000

class LevelRecorder:
    """One second energy averages of raw dBFS, including clipping flags."""
    def __init__(self):
        self.lock = threading.Lock()
        self.active = False
        self.started = 0.0
        self.epoch = 0.0
        self.finished_elapsed = 0
        self.rows = []
        self.bucket = None
        self.energy = self.duration = 0.0
        self.bad = False
        self.rejected = 0

    def start(self):
        with self.lock:
            self.started = time.monotonic()
            self.finished_elapsed = 0
            self.epoch = time.time()
            self.rows = []
            self.rejected = 0
            self.bucket = None
            self.energy = self.duration = 0.0
            self.bad = False
            self.active = True

    def _flush(self):
        if self.bucket is not None and self.duration >= 0.4:
            level = 10 * math.log10(max(self.energy / self.duration, 1e-18))
            if not self.bad and -85 <= level <= 0:
                self.rows.append((self.epoch + self.bucket + 0.5, level))
            else:
                self.rejected += 1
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
                self.finished_elapsed = MAX_SECONDS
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
                self.finished_elapsed = self.elapsed()
                self._flush()
            self.bucket = None
            self.active = False
            return list(self.rows)

    def snapshot(self):
        with self.lock:
            return list(self.rows)

    def elapsed(self):
        return min(MAX_SECONDS, max(0, int(time.monotonic() - self.started))) if self.active else self.finished_elapsed


def read_csv(path):
    """Load a single header row plus data; CSV, semicolon or tab separated."""
    path = Path(path)
    if path.stat().st_size > 12_000_000:
        raise ValueError("CSV_TOO_LARGE")
    return read_csv_bytes(path.read_bytes())


def read_csv_bytes(raw):
    """Read an uploaded level CSV without storing it on disk."""
    if len(raw) > 12_000_000:
        raise ValueError("CSV_TOO_LARGE")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "cp1252")
    lines = text.splitlines()
    def header_score(row):
        h = [x.strip().lower() for x in row]
        time = any(any(k in x for k in ("time", "elapsed", "timestamp", "second", "tid", "date")) for x in h)
        level = any(any(k in x for k in ("db", "spl", "level", "laeq", "lc eq", "lp", "leq")) for x in h)
        return int(time and level)
    chosen = None
    for i, line in enumerate(lines[:60]):
        for sep in (",", ";", "\t"):
            row = next(csv.reader([line], delimiter=sep), [])
            if len(row) >= 2 and header_score(row):
                chosen = (i, sep)
                break
        if chosen:
            break
    if chosen:
        index, delimiter = chosen
    else:
        index = 0
        try:
            delimiter = csv.Sniffer().sniff(text[:8192], delimiters=",;\t").delimiter
        except csv.Error:
            delimiter = max((",", ";", "\t"), key=(lines[0] if lines else "").count)
    reader = csv.reader(io.StringIO("\n".join(lines[index:])), delimiter=delimiter)
    header = [x.strip() for x in next(reader, [])]
    if not 2 <= len(header) <= 128:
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
    cleaned = re.sub(r"\s*(?:dB(?:\s*\([ACZ]\)|[ACZ])?)\s*$", "", value.strip(), flags=re.I)
    return float(cleaned.replace(",", "."))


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
                        "%d-%m-%Y %H:%M:%S", "%m/%d/%Y %I:%M:%S %p", "%d/%m/%Y %H:%M:%S.%f", "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %I:%M:%S.%f %p"):
                try:
                    return datetime.strptime(value, fmt).timestamp()
                except ValueError:
                    pass
            raise ValueError("CSV_TIME")
    if mode == "clock":
        parts = value.replace(",", ".").split(":")
        if len(parts) == 2:
            parts.insert(0,"0")
        if len(parts) != 3:
            raise ValueError("CSV_TIME")
        h, m, s = map(float, parts)
        if h < 0 or not 0 <= m < 60 or not 0 <= s < 60:
            raise ValueError("CSV_TIME")
        return h * 3600 + m * 60 + s
    raise ValueError("CSV_TIME")


def phone_series(rows, time_col, level_col, mode, date_col=-1):
    if not rows or not all(isinstance(i,int) for i in (time_col,level_col,date_col)) or not (0 <= time_col < len(rows[0]) and 0 <= level_col < len(rows[0]) and -1 <= date_col < len(rows[0])) or time_col == level_col or date_col in (time_col, level_col):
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
    if len(result) < 12:
        raise ValueError("TOO_FEW_ROWS")
    return sorted(result)


def per_second(rows):
    if len(rows) < 12:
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
    if len(pc) < 20:
        raise ValueError("PC_TOO_FEW")
    if len(phone) < 12:
        raise ValueError("PHONE_TOO_FEW")
    # Sparse exports (e.g. one reading every 5 s) are matched to actual PC
    # seconds. Never interpolate artificial phone samples.
    gaps = np.diff(sorted(phone))
    cadence = float(np.median(gaps)) if len(gaps) else 1
    if cadence > 10:
        raise ValueError("PHONE_INTERVAL")
    required = max(12, math.ceil(min(len(pc), len(phone)) * 0.50))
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
    def pc_stable(t):
        nearby = [pc[k] for k in range(t-1,t+2) if k in pc]
        return len(nearby)>=2 and max(nearby)-min(nearby)<=3.5
    stable = [t for t in times if pc_stable(t)]
    if len(stable) < 10:
        raise ValueError("TOO_FEW_STABLE")
    x = np.asarray([pc[t] for t in stable])
    y = np.asarray([phone[t+lag] for t in stable])
    if np.ptp(x) < 8 or np.ptp(y) < 6:
        raise ValueError("LEVEL_SPAN")
    # Give each 3 dB input band equal weight instead of over-weighting a long plateau.
    bins = np.floor(x / 2.5).astype(int)
    points = [(float(np.median(x[bins == b])), float(np.median(y[bins == b])))
              for b in np.unique(bins) if np.count_nonzero(bins == b) >= 2]
    if len(points) < 3:
        raise ValueError("LEVEL_COUNT")
    bx, by = np.asarray(points).T
    slope, intercept = np.polyfit(bx, by, 1)
    # Robust second pass against isolated disturbed level bands.
    residual = by - (slope * bx + intercept)
    center = np.median(residual)
    mad = np.median(np.abs(residual - center))
    keep = np.abs(residual - center) <= max(2.5, 3 * 1.4826 * mad)
    if keep.sum() >= 3 and np.ptp(bx[keep]) >= 8:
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
        "span": high-low, "pc_count": len(pc), "phone_count": len(phone), "cadence": cadence,
        "preview": [(t, float(phone[t+lag]), float(slope*pc[t]+intercept)) for t in times],
    }


def suggest_columns(headers, rows):
    """Offer editable guesses; the operator must confirm the interval dB column."""
    lower = [h.lower() for h in headers]
    ti = next((i for i,h in enumerate(lower) if "timestamp" in h or "elapsed" in h),
              next((i for i,h in enumerate(lower) if "time" in h or "tid" in h or "second" in h),0))
    def score(i):
        h=lower[i]
        if i==ti or any(k in h for k in ("min","max","cumulative","peak","dose","average","avg")):
            return -100
        return 3*int("laeq" in h or "lp" in h or "spl" in h)+2*int("db" in h)+int("level" in h)
    li=max((i for i in range(len(headers)) if i!=ti),key=score)
    sample=rows[0][ti].strip()
    di=next((i for i,h in enumerate(lower) if i!=ti and h in ("date","dato")),-1)
    mode="seconds"
    if di>=0 and ":" in sample:
        mode="datetime"
    else:
        di=-1
        if "ms" in lower[ti] or "millisecond" in lower[ti]:
            mode="milliseconds"
        elif ":" in sample:
            mode="datetime" if ("-" in sample or "/" in sample or " " in sample) else "clock"
        else:
            try:
                if number(sample)>1e11:mode="milliseconds"
            except ValueError:
                pass
    return dict(time_col=ti, level_col=li, date_col=di, mode=mode)
