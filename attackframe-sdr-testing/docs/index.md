# AttackFrame SDR Testing & Calibration

Receive-side calibration for SDR cards, with a **terminal** and a **GUI**
front-end that both write to the same report (and to a saved file).

Starts with the cards characterised in this project; add more in
[`sdrcal/devices.py`](adding-a-card.md) as you go.

![sdrcal GUI](sdrcal-gui.png){ loading=lazy }

*The GUI: device and settings on the left, the live spectrum plot top-right, and
a shared log that also prints to the terminal. Run a single card, check them
all, or sweep the whole fleet's health.*

## Supported cards

| Card | Soapy driver | Range | RX | Notes |
|------|--------------|-------|----|-------|
| ADALM-Pluto+ | `plutosdr` | 70 MHz–6 GHz | 2 | string args; MTU 65536 |
| bladeRF1 (x40) | `bladerf` | 237.5 MHz–3.8 GHz | 1 (SISO) | MTU 4096; keep gain ≤25 on strong bands; `--dc-correct` |
| SignalSDR Pro (B210) | `uhd,type=b200` | 50 MHz–6 GHz | 2 | GPSDO; may need USB re-enumerate |
| HackRF One | `hackrf` | 1 MHz–6 GHz | 1 (SISO) | MTU 131072; gain 0–116; 8-bit ADC; centre DC spike removed by software DC block (`--dc-correct`) |
| RTL-SDR Blog V4 | `rtlsdr` | ~24 MHz–1766 MHz (HF via upconverter) | 1 (SISO) | MTU 131072; tuner gain 0–49.6; AGC; 8-bit ADC; max ~2.4 MSps |

## Quick start

```bash
./sdrcal.sh                       # GUI (when a display is present)
./sdrcal.sh --cli --list          # show known + attached cards
./sdrcal.sh --cli --all           # quick-check every detected card
./sdrcal.sh --cli -d bladerf --dc-correct   # calibrate DC, then measure
./sdrcal.sh --cli --fleet         # health-check + calibrate the whole fleet
```

!!! tip "Which Python"
    Always use **`/usr/bin/python3`** on this box — the `/usr/local/bin/python3`
    shadow lacks the modules. `sdrcal.sh` already points at the right one.

## Where to go next

- [Install](install.md) — what has to be present on each box.
- [Usage](usage.md) — flags, the GUI, and worked examples.
- [Remote control (SSH)](remote.md) — test cards on other endpoints.
- [Fleet health](fleet-health.md) — check + calibrate everything at once.
- [What it measures](measurements.md) — the receive-side tests.
- [Adding a card](adding-a-card.md) — extend `KNOWN_CARDS`.
