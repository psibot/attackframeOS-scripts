---
title: lanrecce
description: Internal network assessment from a web console or CLI, exporting to Dossier.
---
# lanrecce

Internal network assessment, and the sibling of [recce](recce.md). It runs
discovery, port and service scans, web checks and nuclei, then ranks what it
finds using KEV and EPSS. Each run is a plain folder in
`~/Documents/AttackFrame/lanrecce`, with no database to look after.

![lanrecce console showing a finished scan, its stages, host and severity counts, and a findings table](images/lanrecce.webp){ loading=lazy }

*A finished run, shown with sample data.*

## Start it

```bash
cd lanrecce
mkdir -p ~/Documents/AttackFrame/lanrecce
cp .env.example .env
docker compose up -d --build     # console on http://localhost:8088
```

Or scan from the command line:

```bash
docker compose run --rm lanrecce scan 10.0.0.0/24 --yes
```

!!! note "Linux only"
    The container has to sit on your LAN. Docker Desktop on macOS and Windows
    runs containers in a VM that can't see it.

## Safe defaults

- The console listens on `127.0.0.1`. Any other address needs `LANRECCE_TOKEN`.
- It refuses to save results inside a git repo.
- It only scans private ranges unless you allow public ones.
- It runs one scan at a time.

Scan profiles, native install and Dossier export are in the
[lanrecce README](https://github.com/psibot/attackframeOS-scripts/tree/main/lanrecce).
