# Spectrum

With an SDR attached, WarCarrier can show a live RF spectrum alongside the helm.

Start with `--spectrum` and press `f` to open the view; `p` resets the peak-hold,
and `Esc` / `f` / `q` go back to the helm.

```bash
warcarrier --spectrum ubertooth                  # Ubertooth One, 2.4 GHz (ubertooth-specan)
warcarrier --spectrum hackrf                      # HackRF, 2.4 GHz (hackrf_sweep)
warcarrier --spectrum hackrf --spectrum-range 2400:2500 --spectrum-bin 500
```

## How it behaves

Like Kismet, WarCarrier **never drives the radio itself**. It runs the vendor's
own sweep tool — `ubertooth-specan` or `hackrf_sweep` — and reads its output,
and only **while the view is open**. The SDR is free the rest of the time.

| Flag | Meaning |
|------|---------|
| `--spectrum TOOL` | `ubertooth` or `hackrf` |
| `--spectrum-range LOW:HIGH` | range in MHz (default: the tool's own) |
| `--spectrum-bin KHZ` | HackRF bin width in kHz (default: the tool's own) |
| `--spectrum-device ID` | which radio — Ubertooth `-U` number or HackRF serial |

## Checking the tool

```bash
warcarrier doctor --spectrum hackrf     # confirms hackrf_sweep is installed
warcarrier doctor --spectrum ubertooth  # confirms ubertooth-specan is installed
```

!!! tip "Pairs with the SDR calibration tool"
    The sibling `attackframe-sdr-testing` tool characterises the same radios
    (HackRF and others) on the receive side — handy before you rely on a card
    for the spectrum view.
