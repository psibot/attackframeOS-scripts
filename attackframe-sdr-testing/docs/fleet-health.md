# Fleet health

Health-check **and calibrate every card across the whole fleet** — the local
box plus every endpoint in `hosts.toml` — in one command, with the result
written to the terminal, Markdown and JSON at once.

```bash
./sdrcal.sh --cli --fleet                 # local + all hosts, full calibrate
./sdrcal.sh --cli --fleet --quick-health  # faster pass, skip the gain sweeps
./sdrcal.sh --cli --health                # just this machine (still md + json)
```

In the GUI use the **Fleet health** button (the **Gain sweep** checkbox selects
full vs quick).

## Status rollup

Each card rolls up to one of:

| Status | Meaning |
|--------|---------|
| **ok** | all tests passed |
| **warn** | ran, but a test flagged |
| **fail** | device did not open / capture |

DC correction is applied automatically in full mode per card: the bladeRF gets
its hardware DC calibration, and HackRF-class direct-conversion cards get a
software DC block (the 0 Hz LO spike is removed from the stream).

## Output

- a terminal summary table (host · card · status · key metrics),
- `~/Documents/AttackFrame/sdrcal/health_<timestamp>.md` — summary table + per-card verdicts,
- `~/Documents/AttackFrame/sdrcal/health_<timestamp>.json` — the full structured results.
