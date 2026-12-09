"""RF spectrum from an SDR: parse hackrf_sweep or ubertooth-specan, hold a per-frequency model.

WarCarrier never drives the radio itself — it spawns the vendor tool and reads its stdout, the
same hands-off stance it takes with Kismet. The parsing is pure and tested against the tools'
documented output; the model keeps the latest reading and a peak-hold for each frequency.

hackrf_sweep line:   date, time, hz_low, hz_high, hz_bin_width, num_samples, dB, dB, ...
                     (each dB is one bin; bin i spans hz_low + i*width .. + (i+1)*width)
ubertooth-specan:    default  "<timestamp>, <freq_MHz>, <rssi>"
                     -g       "<freq_MHz> <rssi>"       (blank line between sweeps)
                     -G       "<timestamp> <freq_MHz> <rssi>"
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

TOOLS = ("hackrf", "ubertooth")


def parse_hackrf_line(line: str) -> list[tuple[float, float]]:
    """One hackrf_sweep CSV line -> [(bin_centre_MHz, dBm), ...]. Garbage lines give []."""
    parts = [p.strip() for p in line.split(",")]
    if len(parts) < 7:
        return []
    try:
        hz_low = float(parts[2])
        bin_width = float(parts[4])
        dbs = [float(p) for p in parts[6:] if p != ""]
    except ValueError:
        return []
    return [((hz_low + (i + 0.5) * bin_width) / 1e6, db) for i, db in enumerate(dbs)]


def parse_specan_line(line: str) -> tuple[float, float] | None:
    """One ubertooth-specan line -> (freq_MHz, dBm). Blank/separator/garbage lines give None.

    Handles the default comma form and both feedgnuplot forms by position: the last two numbers
    on the line are frequency then signal (a leading timestamp, if any, is ignored).
    """
    line = line.strip()
    if not line:
        return None
    tokens = [t.strip() for t in (line.split(",") if "," in line else line.split())]
    if len(tokens) < 2:
        return None
    try:
        return float(tokens[-2]), float(tokens[-1])
    except ValueError:
        return None


class Spectrum:
    """Latest reading and peak-hold per 1 MHz bucket, built from a stream of (freq, dBm) samples."""

    def __init__(self) -> None:
        self.current: dict[int, float] = {}
        self.peak: dict[int, float] = {}
        self.samples: int = 0

    def add(self, freq_mhz: float, dbm: float) -> None:
        k = int(round(freq_mhz))
        self.current[k] = dbm
        p = self.peak.get(k)
        if p is None or dbm > p:
            self.peak[k] = dbm
        self.samples += 1

    def add_hackrf_line(self, line: str) -> None:
        for freq, dbm in parse_hackrf_line(line):
            self.add(freq, dbm)

    def add_specan_line(self, line: str) -> None:
        sample = parse_specan_line(line)
        if sample is not None:
            self.add(*sample)

    def clear_peak(self) -> None:
        """Restart peak-hold from the latest reading."""
        self.peak = dict(self.current)

    @property
    def count(self) -> int:
        return len(self.current)

    def freq_range(self) -> tuple[int, int] | None:
        if not self.current:
            return None
        keys = self.current.keys()
        return min(keys), max(keys)

    def dbm_range(self) -> tuple[float, float] | None:
        vals = list(self.current.values()) + list(self.peak.values())
        if not vals:
            return None
        return min(vals), max(vals)

    def rows(self) -> list[tuple[int, float, float]]:
        """(freq_MHz, current_dBm, peak_dBm) for every bucket, lowest frequency first."""
        return [(k, self.current[k], self.peak.get(k, self.current[k])) for k in sorted(self.current)]


def spectrum_command(tool: str, low: float | None = None, high: float | None = None,
                     bin_khz: float | None = None, device: str | None = None) -> list[str]:
    """argv for the chosen SDR tool. Frequencies are MHz; hackrf bin width is set in Hz."""
    if tool == "ubertooth":
        cmd = ["ubertooth-specan"]
        if low is not None:
            cmd += ["-l", str(int(low))]
        if high is not None:
            cmd += ["-u", str(int(high))]
        if device is not None:
            cmd += [f"-U{device}"]
        return cmd
    if tool == "hackrf":
        lo, hi = int(low or 2400), int(high or 2500)
        cmd = ["hackrf_sweep", "-f", f"{lo}:{hi}"]
        if bin_khz:
            cmd += ["-w", str(int(bin_khz * 1000))]
        if device is not None:
            cmd += ["-d", device]
        return cmd
    raise ValueError(f"unknown spectrum tool: {tool!r} (expected one of {', '.join(TOOLS)})")


async def spectrum_samples(cmd: list[str], tool: str) -> AsyncIterator[tuple[float, float]]:
    """Spawn the SDR tool and yield (freq_MHz, dBm) samples until it exits.

    Raises FileNotFoundError if the tool isn't installed. The subprocess is always stopped when
    the iterator is closed (the spectrum screen is torn down), so the radio is freed on exit.
    """
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
    try:
        assert proc.stdout is not None
        while True:
            raw = await proc.stdout.readline()
            if not raw:
                return
            line = raw.decode("ascii", "replace")
            if tool == "hackrf":
                for sample in parse_hackrf_line(line):
                    yield sample
            else:
                sample = parse_specan_line(line)
                if sample is not None:
                    yield sample
    finally:
        if proc.returncode is None:
            try:
                proc.terminate()
                await asyncio.wait_for(proc.wait(), 2)
            except (ProcessLookupError, asyncio.TimeoutError):
                try:
                    proc.kill()
                except ProcessLookupError:
                    pass
