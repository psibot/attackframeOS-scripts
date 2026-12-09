import asyncio

import pytest

from warcarrier import spectrum
from warcarrier.spectrum import Spectrum, parse_hackrf_line, parse_specan_line, spectrum_command


# ------------------------------------------------------------------ hackrf_sweep parsing

def test_parse_hackrf_line_bins_centres():
    line = "2019-01-03, 11:57:34.967805, 2400000000, 2405000000, 1000000.00, 20, -64.72, -63.36, -60.91, -61.74, -58.58"
    out = parse_hackrf_line(line)
    assert len(out) == 5
    # five 1 MHz bins from 2400: centres at 2400.5, 2401.5, ...
    assert out[0] == pytest.approx((2400.5, -64.72))
    assert out[4] == pytest.approx((2404.5, -58.58))


@pytest.mark.parametrize("line", ["", "garbage", "a, b, c", "2019, 11:00, 2.4e9, x, y, z"])
def test_parse_hackrf_line_rejects_junk(line):
    assert parse_hackrf_line(line) == []


# ------------------------------------------------------------------ ubertooth-specan parsing

def test_parse_specan_default_comma():  # "<ts>, <freq>, <rssi>"
    assert parse_specan_line("1.234567, 2402, -84") == (2402.0, -84.0)


def test_parse_specan_feedgnuplot_2col():  # "-g": "<freq> <rssi>"
    assert parse_specan_line("2437 -70") == (2437.0, -70.0)


def test_parse_specan_feedgnuplot_3col():  # "-G": "<ts> <freq> <rssi>"
    assert parse_specan_line("1.2 2480 -90") == (2480.0, -90.0)


@pytest.mark.parametrize("line", ["", "   ", "\n", "2402"])
def test_parse_specan_blank_or_incomplete(line):
    assert parse_specan_line(line) is None


# ------------------------------------------------------------------ model

def test_spectrum_current_and_peak():
    s = Spectrum()
    s.add(2412, -70)
    s.add(2412, -55)   # stronger -> new peak, new current
    s.add(2412, -80)   # weaker  -> current updates, peak holds
    assert s.current[2412] == -80 and s.peak[2412] == -55
    assert s.count == 1 and s.samples == 3


def test_spectrum_buckets_to_mhz():
    s = Spectrum()
    s.add(2412.4, -60)
    s.add(2412.6, -58)  # rounds to 2413
    assert sorted(s.current) == [2412, 2413]


def test_spectrum_clear_peak_resets_to_current():
    s = Spectrum()
    s.add(2412, -50)
    s.add(2412, -90)
    assert s.peak[2412] == -50
    s.clear_peak()
    assert s.peak[2412] == -90


def test_spectrum_ranges_and_rows():
    s = Spectrum()
    for f, d in [(2402, -80), (2437, -60), (2472, -95)]:
        s.add(f, d)
    assert s.freq_range() == (2402, 2472)
    assert s.dbm_range() == (-95, -60)
    assert s.rows()[1] == (2437, -60, -60)


def test_spectrum_add_lines():
    s = Spectrum()
    s.add_hackrf_line("d, t, 2400000000, 2402000000, 1000000.00, 20, -50, -40")
    s.add_specan_line("1.0, 2450, -70")
    s.add_specan_line("")  # sweep separator, ignored
    # two 1 MHz bins centred at 2400.5 and 2401.5 -> buckets 2400 and 2402
    assert s.current[2400] == -50 and s.current[2402] == -40
    assert s.current[2450] == -70 and s.samples == 3


# ------------------------------------------------------------------ command builder + reader

def test_spectrum_command_ubertooth():
    assert spectrum_command("ubertooth") == ["ubertooth-specan"]
    assert spectrum_command("ubertooth", 2440, 2460, device="1") == \
        ["ubertooth-specan", "-l", "2440", "-u", "2460", "-U1"]


def test_spectrum_command_hackrf():
    assert spectrum_command("hackrf", 2400, 2500, bin_khz=500) == \
        ["hackrf_sweep", "-f", "2400:2500", "-w", "500000"]
    assert spectrum_command("hackrf") == ["hackrf_sweep", "-f", "2400:2500"]


def test_spectrum_command_unknown():
    with pytest.raises(ValueError):
        spectrum_command("rtlsdr")


async def test_spectrum_samples_reads_and_cleans_up():
    # a stand-in tool that prints hackrf-style lines then exits
    script = "import sys; print('d,t,2400000000,2401000000,1000000.00,20,-50'); sys.stdout.flush()"
    got = [s async for s in spectrum.spectrum_samples(["python3", "-c", script], "hackrf")]
    assert got == [pytest.approx((2400.5, -50.0))]


async def test_spectrum_samples_missing_tool():
    with pytest.raises(FileNotFoundError):
        async for _ in spectrum.spectrum_samples(["warcarrier-no-such-tool-xyz"], "hackrf"):
            pass
