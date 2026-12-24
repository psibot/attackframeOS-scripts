# AttackFrame SDR Testing & Calibration

Receive-side calibration for SDR cards, with a **terminal** and a **GUI**
front-end that both write to the same report (and to a saved file).

Starts with the three cards characterised in this project; add more in
`sdrcal/devices.py` as you go.

![sdrcal GUI](sdrcal-gui.png)

| Card | Soapy driver | Range | RX | Notes |
|------|--------------|-------|----|-------|
| ADALM-Pluto+ | `plutosdr` | 70 MHz–6 GHz | 2 | string args; MTU 65536 |
| bladeRF1 (x40) | `bladerf` | 237.5 MHz–3.8 GHz | 1 (SISO) | MTU 4096; keep gain ≤25 on strong bands; `--dc-correct` |
| SignalSDR Pro (B210) | `uhd,type=b200` | 50 MHz–6 GHz | 2 | GPSDO; may need USB re-enumerate |
| HackRF One | `hackrf` | 1 MHz–6 GHz | 1 (SISO) | MTU 131072; gain 0–116; 8-bit ADC; centre DC spike removed by software DC block (`--dc-correct`) |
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
- `--dc-correct` apply the card's DC correction: the bladeRF's hardware
  calibration (`calibrate lms` + `calibrate dc rx` via bladeRF-cli, drops RX DC
  by ~37 dB), or a **software DC block** for HackRF-class cards with no hardware
  DC cal (removes the 0 Hz LO spike). In the GUI this is the "DC correct" checkbox.
- `--ref-freq <Hz>` a **known** carrier (lab CW source / GPSDO reference) to get
  a real frequency-error (ppm). Without it, the frequency test is informational
  only (it just reports the strongest bin near centre).
- `--no-sweep` skip the gain sweep, `--extra` extra Soapy args, `--report-dir`

Examples:

```bash
./sdrcal.sh --cli --all                       # check every attached card
./sdrcal.sh --cli -d bladerf --dc-correct     # calibrate DC, then measure
```

## Remote control (SSH)

Test cards attached to **other endpoints** over SSH. The same `sdrcal` runs on
the remote box and its output streams back into the local terminal/GUI and a
saved transcript. Set up key-based auth first (`ssh-copy-id <host>`).

Each endpoint needs the *hardware* stack installed (SoapySDR + card drivers +
numpy + a `python3` that imports them); the `sdrcal` package itself is rsynced
over on demand into `~/.cache/sdrcal`, so you never hand-copy it.

Define endpoints in `sdrcal/hosts.toml`:

```toml
[hosts]
attackframe = "deamon@10.56.2.36"
```

```bash
./sdrcal.sh --cli --list-hosts                 # show configured endpoints
./sdrcal.sh --cli --host attackframe --list    # cards attached to that box
./sdrcal.sh --cli --host attackframe --all     # quick-check all its cards
./sdrcal.sh --cli --host attackframe -d hackrf --dc-correct
./sdrcal.sh --cli --host deamon@10.56.2.40:22 -d bladerf   # ad-hoc, no config
```

In the GUI, pick the endpoint from the **Endpoint** box (`local`, a configured
name, or a typed `user@host`); Run / Check all then execute there. A local copy
of each remote run is saved as `~/Documents/AttackFrame/sdrcal/cal_remote-<name>_<timestamp>.txt`, and
the endpoint also keeps its own report in its own `~/Documents/AttackFrame/sdrcal`.

## Fleet health

Health-check **and calibrate every card across the whole fleet** — the local
box plus every endpoint in `hosts.toml` — in one command, with the result
written to the terminal, Markdown and JSON at once.

```bash
./sdrcal.sh --cli --fleet                 # local + all hosts, full calibrate
./sdrcal.sh --cli --fleet --quick-health  # faster pass, skip the gain sweeps
./sdrcal.sh --cli --health                # just this machine (still md + json)
```

In the GUI use the **Fleet health** button (the "Gain sweep" checkbox selects
full vs quick).

Each card rolls up to **ok** (all tests passed), **warn** (ran, but a test
flagged), or **fail** (device did not open / capture). DC correction is applied
automatically in full mode per card: the bladeRF gets its hardware DC
calibration, and HackRF-class direct-conversion cards get a software DC block
(the 0 Hz LO spike is removed from the stream). Output:

- a terminal summary table (host · card · status · key metrics),
- `~/Documents/AttackFrame/sdrcal/health_<timestamp>.md` — summary table + per-card verdicts,
- `~/Documents/AttackFrame/sdrcal/health_<timestamp>.json` — the full structured results.

## What it measures (receive-side)

| Test | Tells you |
|------|-----------|
| Signal level | RMS/peak headroom and clipping → sets a safe gain |
| DC offset | LO self-mix / ADC bias → whether to enable DC correction |
| IQ imbalance | gain/phase mismatch + estimated image rejection |
| Noise floor / spectrum | baseline sensitivity, spurs (plotted in the GUI) |
| Frequency error | TCXO/GPSDO accuracy in ppm **vs a known reference** |
| Gain response | that the gain control actually moves, and its usable span |

Reports are saved to `~/Documents/AttackFrame/sdrcal/cal_<card>_<timestamp>.txt` and `.json`.

## Adding a card

Append a `Card(...)` to `KNOWN_CARDS` in `sdrcal/devices.py` with its Soapy
args, frequency limits, RX channels and sensible defaults. Everything else
(CLI, GUI, measurements) picks it up automatically.

## Layout

```
sdrcal/        devices.py  measurements.py  reporter.py  runner.py
               cli.py  gui.py  remote.py  hosts.toml  health.py
archive/       this session's scripts, notes and transcript
```

See `archive/SESSION-NOTES.md` for the hardware findings and gotchas behind
this tool.
