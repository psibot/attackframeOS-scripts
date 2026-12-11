# SDR Setup & Testing — Session Notes (2026-12-10/11)

System: AttackFrame OS Warmachine (DragonOS Resolute base). System Python for SDR work:
**`/usr/bin/python3`** — `/usr/local/bin/python3` shadows it and lacks numpy/SoapySDR/uhd.

## Hardware characterised this session

| Radio | Bus / ID | Driver | Tuning range | RX chains | Notes |
|-------|----------|--------|--------------|-----------|-------|
| ADALM-Pluto+ | USB `0456:b673`, also `ip:192.168.2.1` | libiio / SoapySDR `plutosdr` | 70 MHz–6 GHz (ext fw) | 2 | fw v0.32 (custom). Soapy MTU 65536. |
| SignalSDR Pro | USB `2500:0020` (enumerates as Ettus **USRP B210**, serial 270858) | UHD `b200` | 50 MHz–6 GHz | 2 | Built-in GPSDO (GPSTCXO v3.2). |
| bladeRF1 (x40) | USB `2cf0:5246` (Nuand) | SoapySDR `bladerf` / srsRAN `-d bladeRF` | 237.5 MHz–3.8 GHz | 1 (SISO) | fw 2.6.0, FPGA 0.16.0. Soapy MTU 4096. |

## Key gotchas (also saved to Claude memory)

- **Pluto SoapySDR:** open with a string `"driver=plutosdr,uri=ip:..."`, not a dict.
- **bladeRF SoapySDR:** stream MTU is 4096 samples — read in `getStreamMTU()`-sized chunks or `readStream` returns 0. Real apps (GQRX/CubicSDR) handle this automatically. Keep RX gain ~20–25 dB on strong bands (40 overloads). gr-osmosdr args: `bladerf=0`.
- **bladeRF is SISO:** decodes MIB + measures fine, but gives ~100% PDSCH-BLER on 2-port (MIMO) LTE cells. Full MIMO decode needs the B210 (`-A 2`).
- **B210 drops off UHD** after heavy use (`No UHD Devices Found` while still on `lsusb`). Recover without replug: `sudo sh -c 'echo 0 > /sys/bus/usb/devices/2-1/authorized; sleep 2; echo 1 > .../authorized'` (node matches idVendor/idProduct 2500/0020).
- **srsRAN falls back to Pluto** via Soapy if the UHD device string is wrong. Force the B210 with `-a "type=b200,master_clock_rate=23.04e6"`.
- **gr-gsm broken:** `grgsm_scanner` / `import grgsm` crash silently (exit 1, no output) on Python 3.14 / this GNU Radio. `from gnuradio import gsm` imports but the scanner aborts. 2G is also off-air locally. Use srsRAN for LTE.

## What we verified

- **FM RX** (Pluto): clean, local stations 97.5–98.7 MHz. A sharp +42 dB spike at **98.4000 MHz** is a single-frequency interference tone (digital clock), NOT a station — ~0 channel power, <0.1 kHz wide.
- **LTE capture stack** (srsRAN 4G 25.10, LTESniffer, gr-gsm installed). Strong local LTE: band 8 (~942–948 MHz), band 3 (~1836–1863 MHz), band 1 (~2145 MHz).
- **LTE decode** (B210, `pdsch_ue`): locked cell 290 @ 942.5 MHz, decoded MIB, PDSCH **0.00% BLER**, SNR +11 dB, EVM 0.5% — full downlink decode working.
- **bladeRF LTE**: cell survey + MIB decode + measurement works (SNR +13 dB, EVM 1%); full data decode limited by SISO.
- **LTESniffer** (operator MCC/MNC via SIB1): blocked — this DragonOS build's downlink mode requires a GPSDO **GPS fix** (waits for PPS, exits if `gps_locked=false`). Needs a GPS antenna with sky view. Correct serial via `--serial-a 270858`; downlink mode `-m 0 -A 2`. GPS poll: 0 satellites over 10 min indoors → needs sky view / antenna-bias / correct GPS port.

## Declined (out of scope)

Active transmitting fake-BTS tooling — the `imsicatcher` directory and YateBTS testing — was declined: transmits on licensed spectrum, impersonates a carrier, and affects non-consenting phones. Receive-side analysis and wired/loopback TX bench testing remain fine.

## Archived scripts (`archive/session-scripts/`)

- `genrx.py` — generic SoapySDR capture + spectrum/peaks (MTU-aware). `genrx.py <dev> <freq> <rate> <gain|agc>`
- `blanalyze.py` — analyse a bladeRF `sc16q11` capture file.
- `bldebug.py` — print bladeRF SoapySDR `readStream` return codes / MTU.
- `osmo.py` — test opening the bladeRF through gr-osmosdr.

Full raw transcript: `archive/session-transcript/pluto-sdr-session-2026-12-11.zip`.
