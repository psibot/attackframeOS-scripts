"""SDR card registry and a SoapySDR capture abstraction.

All cards are driven through SoapySDR so one code path serves them all.
To add a card, append an entry to KNOWN_CARDS with its Soapy args and limits.
"""
from __future__ import annotations

import shutil
import subprocess
import time
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

try:
    import SoapySDR
    from SoapySDR import SOAPY_SDR_RX, SOAPY_SDR_CF32
    _SOAPY_OK = True
    try:                             # quiet the chatty [INFO] device logging
        SoapySDR.setLogLevel(SoapySDR.SOAPY_SDR_WARNING)
    except Exception:
        pass
except Exception as _e:              # pragma: no cover - import guard
    _SOAPY_OK = False
    _SOAPY_ERR = _e


def set_log_level(level):
    """Temporarily change the SoapySDR log level (e.g. to silence expected
    setGain errors while sweeping gain extremes). No-op if Soapy is absent."""
    if _SOAPY_OK:
        try:
            SoapySDR.setLogLevel(level)
        except Exception:
            pass


@dataclass
class Card:
    """A known SDR card and its sensible defaults/limits."""
    key: str
    name: str
    soapy_args: str                  # e.g. "driver=bladerf"
    f_min: float
    f_max: float
    rx_channels: int
    default_freq: float
    default_rate: float
    default_gain: float
    gain_min: float
    gain_max: float
    notes: str = ""
    # a frequency region that is usually quiet, for noise-floor baselining
    quiet_freq: Optional[float] = None
    # DC-offset correction available for this card:
    #   "hardware" - on-device calibration (bladeRF: calibrate lms/dc rx)
    #   "software" - no HW cal; remove the centre/LO DC spike in software
    #   "none"     - DC is already low, nothing to do
    dc_strategy: str = "none"


# --- Registry. Add new cards here. -----------------------------------------
KNOWN_CARDS: dict[str, Card] = {
    "pluto": Card(
        key="pluto", name="ADALM-Pluto+", soapy_args="driver=plutosdr",
        f_min=70e6, f_max=6e9, rx_channels=2,
        default_freq=98e6, default_rate=2.4e6, default_gain=40,
        gain_min=0, gain_max=73, quiet_freq=250e6,
        notes="libiio. Open with string args. Soapy MTU 65536. ext fw 70 MHz-6 GHz.",
    ),
    "bladerf": Card(
        key="bladerf", name="bladeRF1 (x40)", soapy_args="driver=bladerf",
        f_min=237.5e6, f_max=3.8e9, rx_channels=1,
        default_freq=942.5e6, default_rate=4e6, default_gain=25,
        gain_min=-1, gain_max=60, quiet_freq=700e6, dc_strategy="hardware",
        notes="SISO. Soapy MTU 4096 - read in MTU chunks. Keep gain <=25 on strong bands.",
    ),
    "hackrf": Card(
        key="hackrf", name="HackRF One", soapy_args="driver=hackrf",
        f_min=1e6, f_max=6e9, rx_channels=1,
        default_freq=98e6, default_rate=2.4e6, default_gain=40,
        gain_min=0, gain_max=116, quiet_freq=250e6, dc_strategy="software",
        notes="SISO, RX-only half-duplex. Overall gain 0-116 (LNA/AMP/VGA). "
              "MTU 131072. No Soapy DC/IQ correction or AGC. 8-bit ADC - more "
              "quantisation noise than the others; keep strong signals ~ -10 dBFS.",
    ),
    "rtlsdr": Card(
        key="rtlsdr", name="RTL-SDR Blog V4", soapy_args="driver=rtlsdr",
        f_min=1e6, f_max=1766e6, rx_channels=1,
        default_freq=98e6, default_rate=2.4e6, default_gain=30,
        gain_min=0, gain_max=49.6, quiet_freq=250e6,
        notes="RTL2832U + R828D. 8-bit ADC, SISO, RX-only. ~24 MHz-1766 MHz "
              "(HF via V4 built-in upconverter). Single TUNER gain 0-49.6, AGC OK. "
              "Max ~2.4 MSps reliable (3.2 drops samples). No DC/IQ correction.",
    ),
    "b210": Card(
        key="b210", name="SignalSDR Pro (USRP B210)",
        soapy_args="driver=uhd,type=b200",
        f_min=50e6, f_max=6e9, rx_channels=2,
        default_freq=942.5e6, default_rate=4e6, default_gain=40,
        gain_min=0, gain_max=76, quiet_freq=700e6,
        notes="UHD. 2 RX. Built-in GPSDO. May drop off UHD after heavy use (USB re-enumerate).",
    ),
}


def soapy_available() -> tuple[bool, str]:
    if _SOAPY_OK:
        return True, ""
    return False, "SoapySDR not importable: %s (run with /usr/bin/python3)" % _SOAPY_ERR


def enumerate_devices() -> list[dict]:
    """Return the Soapy device dicts currently attached."""
    if not _SOAPY_OK:
        return []
    out = []
    for d in SoapySDR.Device.enumerate():
        out.append({k: d[k] for k in d.keys()})
    return out


def match_cards() -> list[tuple[Card, dict]]:
    """Pair attached Soapy devices with KNOWN_CARDS entries (by driver)."""
    found = []
    for dev in enumerate_devices():
        drv = dev.get("driver", "")
        for card in KNOWN_CARDS.values():
            if ("driver=" + drv) in card.soapy_args or drv in card.soapy_args:
                found.append((card, dev))
                break
    return found


def bladerf_dc_calibrate(freq: float, rate: float, gain: float,
                         serial: Optional[str] = None) -> tuple[bool, str]:
    """Run the bladeRF hardware LMS + DC-offset auto-calibration for the current
    frequency/gain, via bladeRF-cli. The device MUST be closed in Soapy first
    (exclusive access). The correction persists for the session (verified to
    drop RX DC by ~37 dB). Returns (ok, summary)."""
    cli = shutil.which("bladeRF-cli")
    if not cli:
        return False, "bladeRF-cli not found"
    script = ("set frequency rx %d; set samplerate rx %d; set gain rx %d; "
              "calibrate lms; calibrate dc rx"
              % (int(freq), int(rate), int(max(gain, 0))))
    cmd = [cli]
    if serial:
        cmd += ["-d", "*:serial=%s" % serial]
    cmd += ["-e", script]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except Exception as e:
        return False, "bladeRF-cli failed: %s" % e
    lines = [ln for ln in (p.stdout + p.stderr).splitlines()
             if "DC" in ln and "=" in ln and "table not found" not in ln]
    return (p.returncode == 0), ("\n".join(lines) if lines else "calibration run")


class Sdr:
    """A thin, MTU-aware SoapySDR receive wrapper for one card."""

    def __init__(self, card: Card, extra_args: str = "", channel: int = 0):
        if not _SOAPY_OK:
            raise RuntimeError("SoapySDR not available")
        self.card = card
        self.channel = channel
        args = card.soapy_args + (("," + extra_args) if extra_args else "")
        self.args = args
        self.dev = SoapySDR.Device(args)
        self._stream = None
        self.mtu = 0

    # -- configuration --
    def configure(self, freq: float, rate: float, gain, bandwidth: Optional[float] = None):
        ch = self.channel
        self.dev.setSampleRate(SOAPY_SDR_RX, ch, rate)
        if bandwidth:
            try:
                self.dev.setBandwidth(SOAPY_SDR_RX, ch, bandwidth)
            except Exception:
                pass
        self.dev.setFrequency(SOAPY_SDR_RX, ch, freq)
        self.set_gain(gain)

    def set_gain(self, gain):
        ch = self.channel
        if isinstance(gain, str) and gain.lower() == "agc":
            try:
                self.dev.setGainMode(SOAPY_SDR_RX, ch, True)
                return "agc"
            except Exception:
                gain = self.card.default_gain
        try:
            self.dev.setGainMode(SOAPY_SDR_RX, ch, False)
        except Exception:
            pass
        self.dev.setGain(SOAPY_SDR_RX, ch, float(gain))
        return float(gain)

    def gain_range(self):
        try:
            r = self.dev.getGainRange(SOAPY_SDR_RX, self.channel)
            return r.minimum(), r.maximum(), (r.step() or 1.0)
        except Exception:
            return self.card.gain_min, self.card.gain_max, 1.0

    def get_gain(self):
        try:
            return float(self.dev.getGain(SOAPY_SDR_RX, self.channel))
        except Exception:
            return float("nan")

    # -- capture --
    def capture(self, nsamples: int, settle: int = 8192, timeout_us: int = 2000000):
        """Capture nsamples complex64, MTU-aware, dropping a settling prefix."""
        ch = self.channel
        s = self.dev.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32, [ch])
        self._stream = s
        self.mtu = self.dev.getStreamMTU(s) or 4096
        buf = np.zeros(self.mtu, np.complex64)
        self.dev.activateStream(s)
        got = []
        want = nsamples + settle
        have = 0
        deadline = time.time() + 20.0
        while have < want and time.time() < deadline:
            r = self.dev.readStream(s, [buf], self.mtu, timeoutUs=timeout_us)
            if r.ret > 0:
                got.append(buf[:r.ret].copy())
                have += r.ret
            elif r.ret == -4:            # OVERFLOW - harmless
                continue
            else:                        # timeout / error
                break
        self.dev.deactivateStream(s)
        self.dev.closeStream(s)
        self._stream = None
        if not got:
            return np.zeros(0, np.complex64)
        x = np.concatenate(got)
        return x[settle:settle + nsamples] if len(x) > settle else x

    def close(self):
        try:
            if self._stream is not None:
                self.dev.closeStream(self._stream)
        except Exception:
            pass
        self.dev = None
