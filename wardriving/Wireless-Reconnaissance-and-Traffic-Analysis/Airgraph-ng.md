# Airgraph-ng

Part of the [Wireless Reconnaissance & Traffic Analysis](Readme.md) module, Airgraph-ng is an Aircrack-ng suite utility that turns an [airodump-ng](Airodump-ng.md) CSV capture into a graph image, visualizing which clients are connected to which access points (CAPR) or which clients share common probe requests (CPG).

## Overview

Reconnaissance data in a CSV is hard to read at a glance. Airgraph-ng parses an airodump-ng `-01.csv` file and renders a relationship diagram with Graphviz, making it obvious which stations belong to which AP and which clients are probing for the same networks. Two graph types are supported:

- **CAPR** (Client-to-AP Relationship) — draws each AP and lines to every client associated with it.
- **CPG** (Common Probe Graph) — clusters clients by the ESSIDs they are probing for, exposing preferred-network lists useful for evil-twin targeting.

## Installation

Airgraph-ng is part of the `aircrack-ng` package but depends on Graphviz for rendering.

```bash
sudo apt update && sudo apt install aircrack-ng graphviz
```

Verify:

```bash
airgraph-ng --help
```

## Syntax

```bash
airgraph-ng -i <airodump.csv> -g <CAPR|CPG> -o <output.png>
```

## Parameters

| Option | Argument | Description |
|---|---|---|
| `-i`, `--input` | `<file.csv>` | Airodump-ng CSV file to read |
| `-o`, `--output` | `<file.png>` | Output image path |
| `-g`, `--graph` | `CAPR` / `CPG` | Graph type: client-AP relationship or common-probe graph |
| `-a`, `--ap` | | Print a list of access points found in the CSV |
| `-d`, `--dot` | `<file.dot>` | Emit the intermediate Graphviz `.dot` file instead of an image |

## Examples

First capture to CSV with airodump-ng (the `csv` output format produces `dump-01.csv`):

```bash
sudo airodump-ng --output-format csv -w dump wlan0mon
```

Generate a client-to-AP relationship graph:

```bash
airgraph-ng -i dump-01.csv -g CAPR -o capr.png
```

Generate a common-probe graph from the same capture:

```bash
airgraph-ng -i dump-01.csv -g CPG -o cpg.png
```

## Practical Usage

- Run a wide airodump-ng sweep for several minutes to gather enough associations, then feed the CSV to airgraph-ng at the end.
- The **CAPR** graph quickly answers "which network has the most clients?" — a good prioritization signal for an engagement.
- The **CPG** graph reveals the preferred-network lists broadcast by roaming clients; an ESSID that many devices probe for is a strong [evil-twin](../Wireless-MITM-and-Rogue-Access-Points/Fake-Access-Point(Evil-Twin-Attack).md) candidate.
- Combine with `-d` to export the `.dot` and post-process the layout in Graphviz if the image is too dense.

## Tips

> **Tip:** Airgraph-ng only reads the AP/station tables of the CSV, so the `csv` output format alone is enough — you do not need the pcap.

> **Tip:** On very large captures, CAPR images can become unreadable; filter the airodump run with `--bssid` or `--essid` first to keep the graph focused.

## Security Considerations

- The CSV and resulting graphs reveal client MAC addresses and preferred networks — personally-identifying data that should be scoped and stored securely.
- Only graph data captured within an authorized test; passive collection of nearby devices' probe requests can still raise privacy concerns.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| `command not found` | Install the package: `sudo apt install aircrack-ng` |
| Empty or blank image | Wrong CSV (used the `.kismet.csv` instead of the `-01.csv`) or no associations captured |
| `graphviz` / `dot` errors | Install Graphviz: `sudo apt install graphviz` |
| Garbled CSV parse | Truncated capture — stop airodump-ng cleanly with `Ctrl+C` so the CSV finalizes |

## References

- Aircrack-ng documentation: https://www.aircrack-ng.org/doku.php?id=airgraph-ng
- Graphviz: https://graphviz.org/

## Related

- [Airodump-ng](Airodump-ng.md) — produces the CSV that airgraph-ng consumes
- [Wireless-Reconnaissance-Methodology](Wireless-Reconnaissance-Methodology.md) — visualization stage of the recon workflow
- [Fake-Access-Point(Evil-Twin-Attack)](../Wireless-MITM-and-Rogue-Access-Points/Fake-Access-Point(Evil-Twin-Attack).md) — CPG probe data feeds evil-twin target selection
- [Kismet](Kismet.md) — alternative capture source with its own logging and mapping
- [Hidden-SSID-Discovery](Hidden-SSID-Discovery.md) — probe requests in CPG can expose hidden network names
- [Wireless Reconnaissance & Traffic Analysis](Readme.md) — parent module index
