# What it measures (receive-side)

| Test | Tells you |
|------|-----------|
| Signal level | RMS/peak headroom and clipping → sets a safe gain |
| DC offset | LO self-mix / ADC bias → whether to enable DC correction |
| IQ imbalance | gain/phase mismatch + estimated image rejection |
| Noise floor / spectrum | baseline sensitivity, spurs (plotted in the GUI) |
| Frequency error | TCXO/GPSDO accuracy in ppm **vs a known reference** |
| Gain response | that the gain control actually moves, and its usable span |

!!! info "AC-coupled levels"
    Power measurements subtract the DC mean before computing RMS, so a large
    LO/DC spike doesn't mask the real signal level or flatten the gain sweep.

Reports are saved to `~/Documents/AttackFrame/sdrcal/cal_<card>_<timestamp>.txt` and `.json`.
