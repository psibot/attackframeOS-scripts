# Usage

Two front-ends, one report: the GUI and the terminal write to the same
`Reporter`, and both save a `.txt` + `.json` under `~/Documents/AttackFrame/sdrcal/`.

## Run

=== "GUI"

    Default when a display is present:

    ```bash
    ./sdrcal.sh
    ```

=== "Terminal"

    ```bash
    ./sdrcal.sh --cli --list                 # show known + attached cards
    ./sdrcal.sh --cli -d bladerf             # calibrate with sensible defaults
    ./sdrcal.sh --cli -d pluto --extra uri=usb:1.6.5 -f 98e6 -r 2.4e6 -g agc
    ./sdrcal.sh --cli -d b210 --extra master_clock_rate=23.04e6 -c 0 -f 942.5e6
    ```

Or explicitly: `/usr/bin/python3 -m sdrcal [--gui|--cli] ...`

## Flags

| Flag | Meaning |
|------|---------|
| `-d` | card key |
| `-f` | frequency, Hz |
| `-r` | sample rate, Hz |
| `-g` | gain in dB, or `agc` |
| `-c` | channel |
| `--all` | quick-check every detected card (also the no-argument default in `--cli`) |
| `--dc-correct` | apply the card's DC correction (see below) |
| `--ref-freq <Hz>` | a **known** carrier for a real frequency-error (ppm) measurement |
| `--no-sweep` | skip the gain sweep |
| `--extra` | extra Soapy args |
| `--report-dir` | where reports are written (default `~/Documents/AttackFrame/sdrcal`, never inside a git repo) |

### `--dc-correct`

Applies the card's DC correction:

- **bladeRF** — hardware calibration (`calibrate lms` + `calibrate dc rx` via
  `bladeRF-cli`), drops RX DC by ~37 dB.
- **HackRF-class** cards with no hardware DC cal — a **software DC block** that
  removes the 0 Hz LO spike from the stream.

In the GUI this is the **DC correct** checkbox.

!!! note "Software DC block caveat"
    The software DC block removes the spike from *this tool's* stream. The
    hardware still emits it, so any other tool reading that card raw will still
    see the spike unless it does its own DC blocking.

### `--ref-freq`

Point this at a **known** carrier (lab CW source / GPSDO reference) to get a
real frequency-error in ppm. Without it, the frequency test is informational
only — it just reports the strongest bin near centre.

## Examples

```bash
./sdrcal.sh --cli --all                       # check every attached card
./sdrcal.sh --cli -d bladerf --dc-correct     # calibrate DC, then measure
```

Reports are saved to `~/Documents/AttackFrame/sdrcal/cal_<card>_<timestamp>.txt` and `.json`.
