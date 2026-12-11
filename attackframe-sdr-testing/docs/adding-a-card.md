# Adding a card

Append a `Card(...)` to `KNOWN_CARDS` in `sdrcal/devices.py` with its Soapy
args, frequency limits, RX channels and sensible defaults. Everything else
(CLI, GUI, measurements) picks it up automatically.

Set `dc_strategy` to control what `--dc-correct` does for the card:

| `dc_strategy` | Behaviour |
|---------------|-----------|
| `"hardware"` | run the card's hardware DC calibration (e.g. bladeRF) |
| `"software"` | subtract the DC mean from the stream (direct-conversion cards) |
| `"none"` | DC correction is skipped |

## Layout

```
sdrcal/        devices.py  measurements.py  reporter.py  runner.py
               cli.py  gui.py  remote.py  hosts.toml  health.py
docs/          this MkDocs site
reports/       saved calibration reports + health_<ts>.{md,json}
archive/       this session's scripts, notes and transcript
```

See `archive/SESSION-NOTES.md` for the hardware findings and gotchas behind
this tool.
