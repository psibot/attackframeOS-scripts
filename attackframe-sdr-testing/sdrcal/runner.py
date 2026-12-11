"""Glue: open a card, capture, run the measurement suite, report.

Used by both the CLI and the GUI so they behave identically."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

from . import devices, measurements as M


def _measure_dc_dbfs(cfg) -> float:
    """Open, grab a short capture, return DC magnitude in dBFS, close."""
    card = devices.KNOWN_CARDS[cfg.card_key]
    sdr = devices.Sdr(card, extra_args=cfg.extra_args, channel=cfg.channel)
    try:
        sdr.set_gain(cfg.gain)
        sdr.configure(cfg.freq, cfg.rate, cfg.gain)
        x = sdr.capture(1 << 18, settle=4096)
        if x.size == 0:
            return float("nan")
        import numpy as np
        m = complex(np.mean(x.real), np.mean(x.imag))
        return 20 * np.log10(abs(m) + 1e-20)
    finally:
        sdr.close()


def _dc_calibrate(cfg, card, reporter):
    res = M.Result("DC calibration")
    if card.dc_strategy == "software":
        # No on-device DC cal (HackRF-class direct conversion). The LO leakage
        # sits at 0 Hz (DC); run_full removes it from the stream in software.
        res.ok = True
        res.verdict = ("software DC block applied - %s is direct-conversion with "
                       "no hardware DC cal; the 0 Hz LO spike is removed from the "
                       "stream (mean removal)" % card.name)
        res.lines = ["-> " + res.verdict]
        reporter.result(res)
        return
    if card.dc_strategy != "hardware":
        res.ok = True
        res.verdict = "skipped - %s DC offset is already low" % card.name
        res.lines = ["-> " + res.verdict]
        reporter.result(res)
        return
    try:
        before = _measure_dc_dbfs(cfg)             # device now closed again
    except Exception as e:
        before = float("nan")
        reporter.log("  (could not measure DC before cal: %s)" % e)
    gain = cfg.gain if not isinstance(cfg.gain, str) else card.default_gain
    ok, summary = devices.bladerf_dc_calibrate(cfg.freq, cfg.rate, float(gain))
    try:
        after = _measure_dc_dbfs(cfg)
    except Exception:
        after = float("nan")
    res.values = {"before_dbfs": before, "after_dbfs": after, "cli": summary}
    res.lines = [
        "bladeRF LMS + DC auto-cal @ %.3f MHz, gain %s" % (cfg.freq / 1e6, gain),
        "cli: " + summary.replace("\n", " | "),
        "DC before: %+.1f dBFS   ->   after: %+.1f dBFS" % (before, after),
    ]
    improved = (after == after and before == before and after < before - 6)
    already_low = (after == after and after < -40)
    res.ok = ok and (improved or already_low)
    if improved:
        res.verdict = "applied - DC offset reduced %.0f dB" % (before - after)
    elif already_low:
        res.verdict = "DC already low (%.0f dBFS) - correction in effect" % after
    else:
        res.verdict = "ran, but little change - check gain/frequency"
    res.lines.append("-> " + res.verdict)
    reporter.result(res)


@dataclass
class CalConfig:
    card_key: str
    freq: float
    rate: float
    gain: object                      # float or "agc"
    channel: int = 0
    nsamples: int = 1 << 20           # ~1M samples
    extra_args: str = ""
    ref_freq: Optional[float] = None  # for frequency-error calibration
    do_gain_sweep: bool = True
    dc_correct: bool = False          # run hardware DC cal before capture (bladeRF)


def run_full(cfg: CalConfig, reporter) -> dict:
    ok, err = devices.soapy_available()
    if not ok:
        reporter.log("ERROR: " + err)
        return {}
    if cfg.card_key not in devices.KNOWN_CARDS:
        reporter.log("ERROR: unknown card '%s' (known: %s)"
                     % (cfg.card_key, ", ".join(devices.KNOWN_CARDS)))
        return {}
    card = devices.KNOWN_CARDS[cfg.card_key]

    reporter.section("Calibration: %s" % card.name)
    reporter.log("Soapy args : %s%s" % (card.soapy_args,
                 ("," + cfg.extra_args) if cfg.extra_args else ""))
    reporter.log("Frequency  : %.4f MHz   Rate: %.3f Msps   Gain: %s   Ch: %d"
                 % (cfg.freq / 1e6, cfg.rate / 1e6, cfg.gain, cfg.channel))
    if not (card.f_min <= cfg.freq <= card.f_max):
        reporter.log("WARNING: %.1f MHz is outside this card's %.0f-%.0f MHz range"
                     % (cfg.freq / 1e6, card.f_min / 1e6, card.f_max / 1e6))

    # Optional hardware DC-offset calibration (bladeRF). Must run with the
    # device free, so do it before opening the Soapy stream. Report before/after.
    if cfg.dc_correct:
        _dc_calibrate(cfg, card, reporter)

    try:
        sdr = devices.Sdr(card, extra_args=cfg.extra_args, channel=cfg.channel)
    except Exception as e:
        reporter.log("ERROR opening device: %s" % e)
        return {}

    try:
        applied = sdr.set_gain(cfg.gain)
        sdr.configure(cfg.freq, cfg.rate, applied)
        x = sdr.capture(cfg.nsamples)
        reporter.log("MTU        : %d samples   Captured: %d samples"
                     % (sdr.mtu, x.size))

        # Software DC block for cards with no hardware DC cal (HackRF): remove
        # the 0 Hz LO-leakage spike so it no longer dominates the stream.
        if cfg.dc_correct and card.dc_strategy == "software" and x.size:
            x = x - np.mean(x)
            reporter.log("DC block   : removed DC mean in software (no HW DC cal)")

        for res in (M.level_stats(x), M.dc_offset(x), M.iq_imbalance(x),
                    M.noise_floor(x, cfg.rate, cfg.freq)):
            reporter.result(res)

        # always run (falls back to centre freq; reports if no clear tone)
        reporter.result(M.frequency_error(x, cfg.rate, cfg.freq, cfg.ref_freq))

        if cfg.do_gain_sweep:
            gmin, gmax, step = sdr.gain_range()
            req = np.linspace(gmin, gmax, 5)
            applied, rms = [], []
            devices.set_log_level(devices.SoapySDR.SOAPY_SDR_FATAL)  # hush setGain edge errors
            try:
                for g in req:
                    sdr.set_gain(float(g))
                    sdr.configure(cfg.freq, cfg.rate, float(g))
                    actual = sdr.get_gain()           # device may clamp (e.g. HackRF max)
                    applied.append(actual if actual == actual else float(g))
                    xs = sdr.capture(1 << 17, settle=4096)
                    rms.append(M._dbfs(xs) if xs.size else -200.0)
            finally:
                devices.set_log_level(devices.SoapySDR.SOAPY_SDR_WARNING)
            reporter.result(M.summarize_gain_sweep(applied, rms))

        # expose spectrum arrays for a GUI plot
        nf_res = next((r for r in reporter.results if r.name.startswith("Noise")), None)
        spectrum = None
        if nf_res is not None and "_freqs" in nf_res.values:
            spectrum = (nf_res.values["_freqs"], nf_res.values["_db"])
        return {"samples": x, "spectrum": spectrum, "card": card}
    except Exception as e:
        reporter.log("ERROR during calibration: %s" % e)
        return {}
    finally:
        sdr.close()
