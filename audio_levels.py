"""Lydniveau for salens indikator. Mobilkalibreringen er vejledende, ikke SPL-certificeret."""
from __future__ import annotations

import math
import threading
import time
from collections import deque

import numpy as np


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, float(value)))


def status_for(level: float, lower_limit: float, upper_limit: float) -> tuple[str, str]:
    if level < lower_limit:
        return "FOR LAVT", "low"
    if level >= upper_limit:
        return "FOR HØJT", "high"
    return "PASSENDE", "good"


def dbfs_from_rms(rms: float) -> float:
    """dBFS som repræsentation af det digitale mikrofonsignals RMS."""
    if not math.isfinite(rms) or rms < 0:
        raise ValueError("Ugyldigt RMS")
    return 20 * math.log10(max(rms, 1e-9))


def validate_calibration(data: dict) -> dict:
    """To inputniveauer + to telefonaflæsninger.

    Skråningen korrigerer også for en stabil forskel i opførsel mellem input og
    telefon. Ekstremt lille inputspænd kan ikke kalibreres pålideligt.
    """
    try:
        a = float(data["dbfs_low"])
        b = float(data["dbfs_high"])
        x = float(data["phone_low"])
        y = float(data["phone_high"])
    except (KeyError, ValueError, TypeError) as exc:
        raise ValueError("Der mangler gyldige målepunkter") from exc
    if not all(math.isfinite(z) for z in (a, b, x, y)):
        raise ValueError("Ugyldige målepunkter")
    if not (-115 <= a <= 0 and -115 <= b <= 0):
        raise ValueError("Inputniveauet ligger uden for normalt interval")
    if not (20 <= x <= 100 and 20 <= y <= 100):
        raise ValueError("Telefonens niveauer skal være mellem 20 og 100 dB")
    if b - a < 5:
        raise ValueError("Der er for lille forskel mellem de to digitale lydniveauer (mindst 5 dB)")
    if y - x < 4:
        raise ValueError("Der skal være mindst 4 dB forskel på telefonmålingerne")
    slope = (y - x) / (b - a)
    if not 0.35 <= slope <= 3.0:
        raise ValueError("Ustabil kalibrering: signalet ændrer sig meget anderledes end telefonen. Tjek automatisk gain/komprimering.")
    return {"dbfs_low": round(a, 4), "dbfs_high": round(b, 4),
            "phone_low": round(x, 2), "phone_high": round(y, 2)}


def calibrated_level(raw_dbfs: float, cal: dict) -> float:
    slope = (cal["phone_high"] - cal["phone_low"]) / (cal["dbfs_high"] - cal["dbfs_low"])
    return clamp(cal["phone_low"] + slope * (raw_dbfs - cal["dbfs_low"]), 0, 100)


class LevelProcessor:
    """Tidsglattet 0-100-indikator med valgfri to-punktsmobilkalibrering."""

    def __init__(self, gain: float = 350.0, attack_s: float = 0.20,
                 release_s: float = 1.0, calibration: dict | None = None):
        self.gain = clamp(gain, 1, 10000)  # bagudkompatibel værdi ved manglende kalibrering
        self.attack_s = float(attack_s)
        self.release_s = float(release_s)
        self.calibration = validate_calibration(calibration) if calibration else None
        self.level = 0.0
        self.raw_dbfs = -120.0
        self._started = False
        self.silence_s = 0.0

    def reset(self) -> None:
        self.level = 0.0
        self._started = False
        self.silence_s = 0.0
        self.raw_dbfs = -120.0

    @property
    def quiet(self) -> bool:
        return self.silence_s >= 1.0

    def process(self, block: np.ndarray, samplerate: float) -> float:
        if samplerate <= 0:
            raise ValueError("samplerate skal være positiv")
        samples = np.asarray(block, dtype=np.float64)
        if samples.size == 0:
            return self.level
        rms = float(np.sqrt(np.mean(np.square(samples))))
        if not math.isfinite(rms):
            raise ValueError("Ugyldige audio-samples")
        self.raw_dbfs = dbfs_from_rms(rms)
        target = (calibrated_level(self.raw_dbfs, self.calibration)
                  if self.calibration is not None else clamp(rms * self.gain, 0, 100))
        duration = max(0.00001, samples.shape[0] / samplerate)
        # Stilhed er ikke en vurdering af talevolumen. Registrér ud fra INPUT,
        # ikke fra en vilkårlig kalibreret dB-værdi.
        is_silence = rms < 0.0035
        self.silence_s = self.silence_s + duration if is_silence else 0.0
        self._started = True
        tau = self.attack_s if target > self.level else self.release_s
        alpha = 1.0 - math.exp(-duration / max(0.001, tau))
        self.level += alpha * (target - self.level)
        self.level = clamp(self.level, 0, 100)
        return self.level


class LevelHistory:
    """Rullende målepunkter uden lydoptagelse."""
    def __init__(self, max_points: int = 605):
        if max_points < 1:
            raise ValueError("max_points skal være positiv")
        self._points = deque(maxlen=max_points)
        self._lock = threading.Lock()

    def add(self, level: float | None, quiet: bool = False, timestamp_ms: int | None = None) -> None:
        timestamp = int(time.time() * 1000) if timestamp_ms is None else int(timestamp_ms)
        result = None if level is None or not math.isfinite(float(level)) else round(clamp(level, 0, 100), 1)
        with self._lock:
            self._points.append([timestamp, result, bool(quiet) if result is not None else False])

    def snapshot(self) -> list[list]:
        with self._lock:
            return [point.copy() for point in self._points]
