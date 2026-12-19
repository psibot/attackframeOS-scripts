# attackframeOS-scripts

Tools and installers for attackframeOS.

| Directory | What |
|---|---|
| [`warcarrier/`](warcarrier/) | Live wardriving helm: GPS, access points, security mix and channel use on one terminal screen (Kismet + gpsd) |
| [`recce/`](recce/) | Self-hosted recon framework: bash core, Go hot paths, FastAPI web/API |
| [`lanrecce/`](lanrecce/) | Local network assessment, the internal-network sibling of recce |
| [`attackframe-qvpn/`](attackframe-qvpn/) | VPN GUI and installer for VPN Gate servers |
| [`vpngate/`](vpngate/) | attackframeOS fork of davegallant/vpngate (submodule) |
| [`bashbunny-payloads/`](bashbunny-payloads/) | Hak5 Bash Bunny payload library — upstream [hak5/bashbunny-payloads](https://github.com/hak5/bashbunny-payloads) (submodule). Deployed to a Bunny by `af-bunny` on attackframeOS |
| [`attackframe-qvpn-old/`](attackframe-qvpn-old/) | Previous qvpn version, kept for reference |
| [`raspberrypi-picos/`](raspberrypi-picos/) | Raspberry Pi Pico W / Pico 2 W full-flash backup and restore (picotool 2.x) |
| [`attackframe-blackarch-pacman-fix/`](attackframe-blackarch-pacman-fix/) | Notes for fixing pacman on BlackArch |

## Cloning

`vpngate/` ([attackframeOS/vpngate](https://github.com/attackframeOS/vpngate)) and `bashbunny-payloads/` ([hak5/bashbunny-payloads](https://github.com/hak5/bashbunny-payloads)) are git submodules. Clone with:

```bash
git clone --recurse-submodules https://github.com/attackframeOS/attackframeOS-scripts.git
```

or, in an existing checkout: `git submodule update --init --remote`
