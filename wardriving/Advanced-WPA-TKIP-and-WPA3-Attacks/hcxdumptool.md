# hcxdumptool

**hcxdumptool (ZerBea) is a purpose-built capture tool that harvests WPA/WPA2 PMKIDs and EAPOL 4-way handshakes directly from access points — often without any connected client — writing a `.pcapng` you then convert for hashcat.**

Part of the [Advanced WPA-TKIP & WPA3 Attacks](Readme.md) module.

## Overview

hcxdumptool actively solicits crackable material from nearby APs. Its headline capability is the **clientless PMKID attack**: it sends association requests, and any AP that includes an RSN PMKID in its first EAPOL message (M1) hands over material you can crack offline — no client, and no deauthentication required. When clients are present it also captures full EAPOL handshakes. The captured `.pcapng` is then processed by [hcxpcapngtool](hcxpcapngtool.md) into the hashcat `-m 22000` format and cracked with [hashcat](../Cowpatty-and-Hash-Table-Attacks/Hashcat-WPA-WPA2-Cracking.md).

> **Version churn warning.** hcxdumptool's command-line interface changed substantially between v5, v6, and v6.3+. Older flags (`-o`, `--enable_status`, `--filterlist_ap`, `--do_rcascan`) were renamed or removed in newer releases (e.g. `-w` for the output file, `--rds`, `--bpf`, `-F`/`--active_beacon`). **Always check `hcxdumptool --help` against your installed version** — the examples below note which era each flag belongs to.

## Installation

```bash
sudo apt update
sudo apt install hcxdumptool hcxtools
```

Build the latest from source (recommended, given the fast-moving CLI):

```bash
git clone https://github.com/ZerBea/hcxdumptool.git
cd hcxdumptool
make
sudo make install
hcxdumptool --version
```

`hcxtools` (which provides [hcxpcapngtool](hcxpcapngtool.md)) is a separate repo/package — install both.

## Syntax

Classic v6 syntax (widely documented, still common on many distros):

```bash
hcxdumptool -i wlan0mon -o dump.pcapng --enable_status=1
```

Newer v6.3+ syntax (uses `-w` for output and BPF-based filtering):

```bash
hcxdumptool -i wlan0 -w dump.pcapng -F --rds=1
```

## Parameters

> Flag availability depends on version — confirm with `--help`.

| Flag | Description |
|------|-------------|
| `-i <iface>` | Interface to capture on (monitor-mode iface such as `wlan0mon`, or the raw device on newer builds) |
| `-o <file>` | Output `.pcapng` (v5/v6). Renamed to `-w` in v6.3+ |
| `-w <file>` | Output `.pcapng` (v6.3+) |
| `--enable_status=<n>` | Print live status (associations, PMKIDs, EAPOL). Replaced by `--rds`/status flags in newer builds |
| `--rds=<n>` | Real-time display / status output (v6.3+) |
| `-c <chan>` | Lock to a specific channel or channel list instead of hopping |
| `--filterlist_ap=<file>` | Restrict to APs by BSSID (allow/deny). Newer builds use `--bpf` / `-F`-style filters |
| `--filtermode=<n>` | Interpret the filter list as allow (`2`) or deny (`1`) |
| `--bpf=<file>` | Berkeley Packet Filter file to scope capture to specific BSSIDs (v6.3+) |
| `--do_rcascan` | Passive scan / channel survey without associating (older builds) |
| `-F` / `--active_beacon` | Active mode — solicit responses (verify meaning per version) |
| `--disable_deauthentication` | Do **not** transmit deauth frames (older builds deauth by default) |
| `-t <sec>` | Association/hold timing tuning |
| `--help` | Full, version-accurate flag list |

## Examples

Capture everything (PMKIDs + handshakes) with live status, v6 style:

```bash
sudo airmon-ng start wlan0
sudo hcxdumptool -i wlan0mon -o dump.pcapng --enable_status=1
```

Newer v6.3+ style writing to `-w`:

```bash
sudo hcxdumptool -i wlan0 -w dump.pcapng -F --rds=1
```

Target only listed BSSIDs (older filter-list approach) and lock to channel 6:

```bash
sudo hcxdumptool -i wlan0mon -o dump.pcapng -c 6 \
  --enable_status=1 --filterlist_ap=targets.txt --filtermode=2
```

Scope with a BPF filter on newer builds (safer for authorized-only capture):

```bash
sudo hcxdumptool -i wlan0 -w dump.pcapng --bpf=target.bpf --rds=1
```

Passive-only survey (no association/deauth) while you identify targets:

```bash
sudo hcxdumptool -i wlan0mon --do_rcascan
```

## Practical Usage

- **Convert then crack.** After capture, run `hcxpcapngtool -o hash.hc22000 dump.pcapng` and crack with `hashcat -m 22000`. See [hcxpcapngtool](hcxpcapngtool.md) and [Hashcat-WPA-WPA2-Cracking](../Cowpatty-and-Hash-Table-Attacks/Hashcat-WPA-WPA2-Cracking.md).
- **Prefer the clientless PMKID path** — it needs no connected client and no deauth, making it quieter and more reliable than handshake capture on APs that populate the PMKID.
- **Filter to authorized BSSIDs from the start.** Use a filter list or BPF so you never collect material from networks outside your scope — this is both an ethical and a legal requirement.
- **Lock the channel (`-c`)** of a known target to avoid hopping and increase capture reliability.
- **Watch the status output** for `FOUND PMKID` / `FOUND AUTHORIZED HANDSHAKE` style messages to know when you have crackable material and can stop.

## Tips

- Some Wi-Fi services interfere with capture — stop `NetworkManager`/`wpa_supplicant` on the interface (`sudo airmon-ng check kill`) before starting.
- Newer hcxdumptool can run against a raw interface and manage monitor mode itself; older versions expect a pre-made `wlan0mon`. Match the interface argument to your version.
- Combine with [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) for reconnaissance (channel/BSSID/client mapping) before pointing hcxdumptool at a specific target.
- Keep hcxdumptool and hcxtools on the **same release line** — a mismatch between capture and conversion tooling causes format oddities.

## Security Considerations

- **hcxdumptool can transmit deauthentication frames** and actively associate to APs by default in some versions. This is disruptive and must only be used against networks you are explicitly authorized to test. Use `--disable_deauthentication` (or the newer equivalent) and a strict BSSID filter to limit collateral impact.
- Clientless PMKID harvesting still touches third-party APs if unfiltered — always scope with a filter list / BPF to authorized targets only.
- **Defense:** APs should disable unnecessary PMKID/802.11r roaming features, enable Protected Management Frames (PMF / 802.11w) to reject forged deauths, and use long passphrases or WPA3-SAE to remove the offline-crackable primitive.
- The active association/deauth behavior is exactly what a WIDS/WIPS flags — assume it is noisy on monitored networks.

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| `unknown option` / flag rejected | Version mismatch — your build renamed the flag; run `hcxdumptool --help` and use the current name (`-o`→`-w`, `--enable_status`→`--rds`, etc.) |
| No PMKIDs captured | Target AP does not populate the PMKID — fall back to EAPOL handshake capture (needs a client) |
| Interface won't capture | Not in monitor mode or Wi-Fi services are interfering — run `sudo airmon-ng check kill` and confirm the monitor iface |
| Captures nothing on any AP | Adapter/driver lacks monitor+injection support — verify with a known-good adapter |
| Empty `.pcapng` after conversion | No valid material captured, or capture stopped too early — let it run and confirm status shows found PMKID/EAPOL |
| Deauthing networks you didn't intend | Add a BSSID filter (`--filterlist_ap`/`--bpf`) and disable deauth; never run unfiltered on live airspace |

## References

- hcxdumptool (ZerBea): <https://github.com/ZerBea/hcxdumptool>
- hcxtools (ZerBea) — companion conversion suite: <https://github.com/ZerBea/hcxtools>
- hashcat mode 22000 (PMKID+EAPOL): <https://hashcat.net/wiki/doku.php?id=hashcat>
- ZerBea wiki — capturing and filtering guidance: <https://github.com/ZerBea/hcxdumptool/wiki>

## Related
- [Advanced WPA-TKIP & WPA3 Attacks](Readme.md) — parent module index
- [hcxpcapngtool](hcxpcapngtool.md) — converts the `.pcapng` this tool produces into hashcat format
- [Hashcat-WPA-WPA2-Cracking](../Cowpatty-and-Hash-Table-Attacks/Hashcat-WPA-WPA2-Cracking.md) — cracks the PMKID/EAPOL material with `-m 22000`
- [WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md) — the clientless PMKID attack and WPA3 context
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — the broader capture-and-crack workflow
- [Cowpatty](../Cowpatty-and-Hash-Table-Attacks/Cowpatty.md) — CPU-based cracking alternative for captured handshakes
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — sibling suite for monitor mode, capture, and cracking
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — reconnaissance to identify BSSIDs/channels before capture
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — where WPA/WPA2 and the PMKID fit
