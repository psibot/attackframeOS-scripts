# AttackFrame SDR Testing & Calibration

Receive-side calibration for SDR cards, with a **terminal** and a **GUI**
front-end that both write to the same report (and to a saved file).

Starts with the three cards characterised in this project; add more in
`sdrcal/devices.py` as you go.

| Card | Soapy driver | Range | RX | Notes |
|------|--------------|-------|----|-------|
| ADALM-Pluto+ | `plutosdr` | 70 MHz–6 GHz | 2 | string args; MTU 65536 |
| bladeRF1 (x40) | `bladerf` | 237.5 MHz–3.8 GHz | 1 (SISO) | MTU 4096; keep gain ≤25 on strong bands; `--dc-correct` |
| SignalSDR Pro (B210) | `uhd,type=b200` | 50 MHz–6 GHz | 2 | GPSDO; may need USB re-enumerate |
| HackRF One | `hackrf` | 1 MHz–6 GHz | 1 (SISO) | MTU 131072; gain 0–116; 8-bit ADC; strong centre DC spike (no HW correction) |
| RTL-SDR Blog V4 | `rtlsdr` | ~24 MHz–1766 MHz (HF via upconverter) | 1 (SISO) | MTU 131072; tuner gain 0–49.6; AGC; 8-bit ADC; max ~2.4 MSps |

## Requirements

Everything is already installed on this box. Always use **`/usr/bin/python3`**
(the `/usr/local/bin/python3` shadow lacks the modules).

- SoapySDR + the per-card module (`soapysdr0.8-module-{plutosdr,bladerf,uhd}`)
- numpy, matplotlib, tkinter  (`python3-numpy python3-matplotlib python3-tk`)

## Run

GUI (default when a display is present):

```bash
./sdrcal.sh
```

Terminal:

```bash
./sdrcal.sh --cli --list                 # show known + attached cards
./sdrcal.sh --cli -d bladerf             # calibrate with sensible defaults
./sdrcal.sh --cli -d pluto --extra uri=usb:1.6.5 -f 98e6 -r 2.4e6 -g agc
./sdrcal.sh --cli -d b210 --extra master_clock_rate=23.04e6 -c 0 -f 942.5e6
```

Or explicitly: `/usr/bin/python3 -m sdrcal [--gui|--cli] ...`

### Useful flags
- `-d` card key, `-f` freq Hz, `-r` rate Hz, `-g` gain dB or `agc`, `-c` channel
- `--all` quick-check every detected card (also the no-argument default in `--cli`)
- `--dc-correct` run the hardware DC-offset calibration first (bladeRF: `calibrate
  lms` + `calibrate dc rx` via bladeRF-cli, which drops RX DC by ~37 dB). In the
  GUI this is the "DC correct (bladeRF)" checkbox.
- `--ref-freq <Hz>` a **known** carrier (lab CW source / GPSDO reference) to get
  a real frequency-error (ppm). Without it, the frequency test is informational
  only (it just reports the strongest bin near centre).
- `--no-sweep` skip the gain sweep, `--extra` extra Soapy args, `--report-dir`

Examples:

```bash
./sdrcal.sh --cli --all                       # check every attached card
./sdrcal.sh --cli -d bladerf --dc-correct     # calibrate DC, then measure
```

## What it measures (receive-side)

| Test | Tells you |
|------|-----------|
| Signal level | RMS/peak headroom and clipping → sets a safe gain |
| DC offset | LO self-mix / ADC bias → whether to enable DC correction |
| IQ imbalance | gain/phase mismatch + estimated image rejection |
| Noise floor / spectrum | baseline sensitivity, spurs (plotted in the GUI) |
| Frequency error | TCXO/GPSDO accuracy in ppm **vs a known reference** |
| Gain response | that the gain control actually moves, and its usable span |

Reports are saved to `reports/cal_<card>_<timestamp>.txt` and `.json`.

## Adding a card

Append a `Card(...)` to `KNOWN_CARDS` in `sdrcal/devices.py` with its Soapy
args, frequency limits, RX channels and sensible defaults. Everything else
(CLI, GUI, measurements) picks it up automatically.

## Layout

```
sdrcal/        devices.py  measurements.py  reporter.py  runner.py  cli.py  gui.py
reports/       saved calibration reports
archive/       this session's scripts, notes and transcript
```

See `archive/SESSION-NOTES.md` for the hardware findings and gotchas behind
this tool.
