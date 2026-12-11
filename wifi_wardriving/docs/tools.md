# The tool registry

Everything afwifi knows about lives in one file: `afwifi/tools.py`. Each tool is
a single record — how to **detect** it, how to **install** it (prefer the distro
package, fall back to the current upstream git repo), and how to **launch** it.
The CLI and GUI only ever present these records.

!!! warning "Authorised use only"
    Many of these are offensive tools. Use them only against networks and
    devices you are authorised to test. The **disruption** category (deauth /
    jam) is especially disruptive and illegal to run against networks you don't
    own or have written permission to assess.

## Install strategy

For `--install <key>`, afwifi tries, in order:

1. **distro package** — `apt` on Debian/Kali/Parrot, `pacman` on Arch/BlackArch
2. **pip** — into a shared venv under `/opt/afwifi/venv`
3. **git clone + build** — into `/opt/afwifi/<key>`

The `needs` column below lists runtime prerequisites afwifi checks before
launch: **root**, a **monitor**-mode interface, or that the tool opens its own
**gui**. **stale** marks an abandoned upstream kept for parity — see
[below](#stale-tools).

## What's in each category

### Recon & discovery

| Key | Tool | Needs | Upstream |
|-----|------|-------|----------|
| `aircrack` | aircrack-ng suite | root, monitor | [link](https://github.com/aircrack-ng/aircrack-ng) |
| `kismet` | Kismet | root | [link](https://www.kismetwireless.net/) |
| `iw` | iw / wireless-tools | - | [link](https://git.kernel.org/pub/scm/linux/kernel/git/jberg/iw.git) |
| `wifiarsenal` | wifi-arsenal (reference list) | - | [link](https://github.com/0x90/wifi-arsenal) |

### Handshake / PMKID capture

| Key | Tool | Needs | Upstream |
|-----|------|-------|----------|
| `hcxdumptool` | hcxdumptool | root, monitor | [link](https://github.com/ZerBea/hcxdumptool) |
| `hcxtools` | hcxtools | - | [link](https://github.com/ZerBea/hcxtools) |
| `bettercap` | bettercap | root | [link](https://github.com/bettercap/bettercap) |

### WPS attacks

| Key | Tool | Needs | Upstream |
|-----|------|-------|----------|
| `reaver` | reaver (t6x fork) | root, monitor | [link](https://github.com/t6x/reaver-wps-fork-t6x) |
| `bully` | bully | root, monitor | [link](https://github.com/aanarchyy/bully) |
| `pixiewps` | pixiewps | - | [link](https://github.com/wiire-a11y/pixiewps) |

### Offline cracking & wordlists

| Key | Tool | Needs | Upstream |
|-----|------|-------|----------|
| `hashcat` | hashcat | - | [link](https://github.com/hashcat/hashcat) |
| `wifibroot` | WiFiBroot | root | [link](https://github.com/hash3liZer/WiFiBroot) |
| `pskracker` | PSKracker | - | [link](https://github.com/soxrok2212/PSKracker) |
| `fritzbox-wl` | FritzBox wordlist generator | - | [link](https://github.com/rwx-777/WPA2-FritzBox-Pswd-Wordlist-Generator) |

Crack the modern WPA hash format with hashcat mode 22000:
`hashcat -m 22000 capture.22000 wordlist.txt` (get `capture.22000` from
`hcxpcapngtool`).

### Rogue AP / evil twin / phishing

| Key | Tool | Needs | Upstream |
|-----|------|-------|----------|
| `eaphammer` | EAPHammer | root, monitor | [link](https://github.com/s0lst1c3/eaphammer) |
| `wifipumpkin3` | wifipumpkin3 | root | [link](https://github.com/P0cL4bs/wifipumpkin3) |
| `wifiphisher` | Wifiphisher | root | [link](https://github.com/wifiphisher/wifiphisher) |
| `fluxion` | Fluxion | root, monitor | [link](https://github.com/FluxionNetwork/fluxion) |
| `fern` | Fern Wi-Fi Cracker | root, gui | [link](https://github.com/savio-code/fern-wifi-cracker) |
| `ghost-phisher` | Ghost Phisher | root, gui | [link](https://github.com/savio-code/ghost-phisher) |

### All-in-one frameworks

| Key | Tool | Needs | Upstream |
|-----|------|-------|----------|
| `wifite` | wifite2 | root, monitor | [link](https://github.com/kimocoder/wifite2) |
| `airgeddon` | airgeddon | root, monitor | [link](https://github.com/v1s1t0r1sh3r3/airgeddon) |
| `h4rpy` | h4rpy | root, monitor | [link](https://github.com/MS-WEB-BN/h4rpy) |

### Disruption (deauth / jam) — USE WITH CAUTION

| Key | Tool | Needs | Upstream |
|-----|------|-------|----------|
| `mdk4` | mdk4 | root, monitor | [link](https://github.com/aircrack-ng/mdk4) |
| `aireplay-deauth` | aireplay-ng deauth | root, monitor | [link](https://github.com/aircrack-ng/aircrack-ng) |
| `wifijammer` | wifijammer | root, monitor, **stale** | [link](https://github.com/DanMcInerney/wifijammer) |
| `wifikill` | wifikill | root, **stale** | [link](https://github.com/roglew/wifikill) |

### Adapter drivers

| Key | Tool | Needs | Upstream |
|-----|------|-------|----------|
| `rtl8814au` | RTL8814AU driver (Alfa AWUS1900) | root | [link](https://github.com/morrownr/8814au) |
| `rtl8812au` | RTL8812AU driver (Alfa AWUS036ACH) | root | [link](https://github.com/aircrack-ng/rtl8812au) |
| `rtl88x2bu` | RTL8812BU/8822BU driver | root | [link](https://github.com/morrownr/88x2bu-20210702) |

## Repointed upstreams

The old scripts pointed at repos that have since moved or died. The registry
now carries the current homes:

| Old | Now |
|-----|-----|
| WiFi-Pumpkin (py2) | `P0cL4bs/wifipumpkin3` |
| refluxion / wi-fi-analyzer/fluxion | `FluxionNetwork/fluxion` |
| 3vilTwinAttacker | `s0lst1c3/eaphammer` |
| derv82/wifite | `kimocoder/wifite2` (Kali packages it as `wifite`) |
| bettercap `go get` + `make` | `go install github.com/bettercap/bettercap/v2@latest` |
| aircrack-ng/rtl8814au | `morrownr/8814au` |

## Stale tools

`wifijammer` and `wifikill` are genuinely abandoned (py2-era) but kept for
parity with the old menus. They're flagged **stale** everywhere and point you at
the maintained alternative — usually `mdk4` (its deauth/flood modes) or
bettercap. Prefer those.
