"""Receive-side calibration measurements.

Pure numpy; no SDR or GUI imports here so this stays unit-testable and the
CLI can run it headless. Each measurement returns a Result.

What these mean for calibration:
- DC offset      -> LO self-mixing / ADC bias. Large => enable DC correction.
- IQ imbalance   -> gain/phase mismatch between I and Q. Shows as an image.
- Level stats    -> RMS/peak headroom and clipping; sets a safe gain.
- Noise floor    -> baseline sensitivity / spur survey (PSD).
- Frequency error-> TCXO/GPSDO accuracy in ppm vs a known reference carrier.
- Gain response  -> that the gain control actually moves, and its usable span.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np


@dataclass
class Result:
    name: str
    values: dict = field(default_factory=dict)
    lines: list = field(default_factory=list)      # human-readable report lines
    ok: bool = True
    verdict: str = ""                               # short pass/warn note


def _dbfs(x: np.ndarray) -> float:
    """AC-coupled RMS power in dBFS: the DC component is removed first so a
    large LO/DC offset (e.g. the HackRF centre spike) does not mask the real
    signal level or flatten the gain sweep. DC itself is reported separately."""
    if x.size == 0:
        return -200.0
    xac = x - np.mean(x)
    p = float(np.mean(np.abs(xac) ** 2))
    return 10 * np.log10(p + 1e-20)


def level_stats(x: np.ndarray) -> Result:
    r = Result("Signal level")
    if x.size == 0:
        r.ok = False
        r.lines.append("no samples captured")
        return r
    rms = _dbfs(x)                                   # AC-coupled (DC removed)
    xac = x - np.mean(x)
    peak = 20 * np.log10(np.max(np.abs(xac)) + 1e-20)
    clip = float(np.mean((np.abs(x.real) > 0.99) | (np.abs(x.imag) > 0.99)))  # raw, incl DC
    r.values = {"rms_dbfs": rms, "peak_dbfs": peak, "clip_fraction": clip}
    r.lines = [
        "RMS level     : %+6.1f dBFS  (signal, DC removed)" % rms,
        "Peak level    : %+6.1f dBFS" % peak,
        "Clipping      : %.3f %% of samples" % (clip * 100),
    ]
    if clip > 0.001:
        r.verdict = "OVERLOAD - reduce gain"
        r.ok = False
    elif rms < -60:
        r.verdict = "very low - raise gain or check antenna"
    else:
        r.verdict = "healthy headroom"
    r.lines.append("-> " + r.verdict)
    return r


def dc_offset(x: np.ndarray) -> Result:
    r = Result("DC offset")
    if x.size == 0:
        r.ok = False
        return r
    mi, mq = float(np.mean(x.real)), float(np.mean(x.imag))
    mag = np.hypot(mi, mq)
    dc_dbfs = 20 * np.log10(mag + 1e-20)
    rms = np.sqrt(np.mean(np.abs(x) ** 2)) + 1e-20
    rel = 20 * np.log10(mag / rms + 1e-20)      # DC relative to signal RMS
    r.values = {"i_mean": mi, "q_mean": mq, "dc_dbfs": dc_dbfs, "dc_rel_db": rel}
    r.lines = [
        "I mean / Q mean: %+.5f / %+.5f" % (mi, mq),
        "DC magnitude   : %+6.1f dBFS (%.1f dB vs signal)" % (dc_dbfs, rel),
    ]
    r.verdict = "low" if rel < -30 else ("moderate" if rel < -15 else "HIGH - enable DC correction")
    r.ok = rel < -15
    r.lines.append("-> DC offset " + r.verdict)
    return r


def iq_imbalance(x: np.ndarray) -> Result:
    r = Result("IQ imbalance")
    if x.size == 0:
        r.ok = False
        return r
    i = x.real - np.mean(x.real)
    q = x.imag - np.mean(x.imag)
    ai = np.std(i) + 1e-20
    aq = np.std(q) + 1e-20
    gain_imb = 20 * np.log10(aq / ai)                       # dB
    rho = float(np.mean(i * q) / (ai * aq))
    rho = max(-1.0, min(1.0, rho))
    phase_err = np.degrees(np.arcsin(rho))                  # deg from quadrature
    # image rejection ratio estimate from imbalance
    g = aq / ai
    eps = (g - 1)
    phi = np.radians(phase_err)
    image = ((eps ** 2) + (phi ** 2)) / 4 + 1e-12
    irr = -10 * np.log10(image)
    r.values = {"gain_imbalance_db": gain_imb, "phase_error_deg": phase_err,
                "image_rejection_db": irr}
    r.lines = [
        "Gain imbalance : %+.2f dB" % gain_imb,
        "Phase error    : %+.2f deg" % phase_err,
        "Est. image rej.: %5.1f dB" % irr,
    ]
    r.ok = abs(gain_imb) < 1.0 and abs(phase_err) < 5.0
    r.verdict = "good" if r.ok else "poor - consider IQ correction / calibration"
    r.lines.append("-> IQ balance " + r.verdict)
    return r


def spectrum(x: np.ndarray, rate: float, fc: float, nfft: int = 65536):
    """Averaged power spectrum. Returns (freqs_MHz, db, noise_floor_db)."""
    if x.size < nfft:
        nfft = 1 << int(np.floor(np.log2(max(x.size, 256))))
    win = np.hanning(nfft)
    acc = np.zeros(nfft)
    n = 0
    for k in range(x.size // nfft):
        seg = x[k * nfft:(k + 1) * nfft] * win
        acc += np.abs(np.fft.fftshift(np.fft.fft(seg))) ** 2
        n += 1
    if n == 0:
        acc = np.abs(np.fft.fftshift(np.fft.fft(x[:nfft] * win[:x.size] if x.size < nfft else x[:nfft] * win))) ** 2
        n = 1
    db = 10 * np.log10(acc / n + 1e-20)
    db[nfft // 2 - 20:nfft // 2 + 20] = np.median(db)       # hide DC spike
    freqs = (np.linspace(-rate / 2, rate / 2, nfft) + fc) / 1e6
    return freqs, db, float(np.median(db))


def noise_floor(x: np.ndarray, rate: float, fc: float) -> Result:
    r = Result("Noise floor / spectrum")
    if x.size == 0:
        r.ok = False
        return r
    freqs, db, nf = spectrum(x, rate, fc)
    peak_i = int(np.argmax(db))
    peak_db = float(db[peak_i])
    r.values = {"noise_floor_db": nf, "peak_db": peak_db,
                "peak_freq_mhz": float(freqs[peak_i]),
                "peak_over_floor_db": peak_db - nf}
    r.lines = [
        "Median floor   : %+6.1f dB (relative)" % nf,
        "Strongest bin  : %.4f MHz, %+.1f dB over floor" % (freqs[peak_i], peak_db - nf),
    ]
    r.verdict = "signal present" if (peak_db - nf) > 10 else "quiet band"
    r.lines.append("-> " + r.verdict)
    # stash arrays for the GUI plot (not printed)
    r.values["_freqs"] = freqs
    r.values["_db"] = db
    return r


def frequency_error(x: np.ndarray, rate: float, fc: float,
                    ref_freq: Optional[float] = None,
                    search_hz: float = 100e3) -> Result:
    """Measure carrier offset vs an expected reference (e.g. a lab CW tone,
    or a known broadcast carrier). ppm = offset / ref_freq * 1e6."""
    r = Result("Frequency error")
    if x.size == 0:
        r.ok = False
        return r
    has_ref = ref_freq is not None
    ref = ref_freq if has_ref else fc
    freqs, db, nf = spectrum(x, rate, fc)
    freqs_hz = freqs * 1e6
    mask = np.abs(freqs_hz - ref) <= search_hz
    if not mask.any():
        mask = np.ones_like(freqs_hz, bool)
    idx = np.where(mask)[0]
    peak = idx[int(np.argmax(db[idx]))]
    measured = freqs_hz[peak]
    offset = measured - ref
    ppm = offset / ref * 1e6
    snr = db[peak] - nf
    r.values = {"ref_hz": ref, "measured_hz": measured, "offset_hz": offset,
                "ppm": ppm, "tone_snr_db": snr}
    r.lines = [
        "Reference      : %.6f MHz" % (ref / 1e6),
        "Measured peak  : %.6f MHz  (SNR %+.1f dB)" % (measured / 1e6, snr),
        "Offset         : %+.0f Hz  =  %+.3f ppm" % (offset, ppm),
    ]
    if not has_ref:
        r.ok = True
        r.verdict = ("informational only - this is just the strongest bin near centre, "
                     "not a true ppm. Supply --ref-freq with a known CW carrier "
                     "(signal generator or GPSDO reference) for real calibration.")
    elif snr < 10:
        r.ok = False
        r.verdict = "no clear reference tone at --ref-freq (SNR %.0f dB) - check the source" % snr
    else:
        r.verdict = ("excellent" if abs(ppm) < 0.5 else
                     "good" if abs(ppm) < 2 else "off - needs correction")
    r.lines.append("-> " + r.verdict)
    return r


def summarize_gain_sweep(gains, rms_list) -> Result:
    r = Result("Gain response")
    r.values = {"gains": list(gains), "rms_dbfs": list(rms_list)}
    r.lines = ["Gain %5.1f dB -> RMS %+6.1f dBFS" % (g, v) for g, v in zip(gains, rms_list)]
    if len(rms_list) >= 2:
        span = rms_list[-1] - rms_list[0]
        r.values["total_span_db"] = span
        r.lines.append("Total RMS change over sweep: %+.1f dB" % span)
        r.ok = span > 5
        r.verdict = "gain control responsive" if r.ok else "gain barely moves - check AGC/driver"
        r.lines.append("-> " + r.verdict)
    return r
