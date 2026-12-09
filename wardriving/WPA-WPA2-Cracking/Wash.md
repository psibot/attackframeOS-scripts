# Wash

Wash is the WPS reconnaissance scanner bundled with Reaver, used to discover which nearby access points have WPS enabled and whether they are locked before committing to a Reaver or Bully attack.

## Overview

Before brute-forcing a WPS PIN you need to know which APs even speak WPS, on what channel, which WPS version they run, and — critically — whether they are locked. Wash passively (and optionally actively) listens for WPS information elements in beacon and probe-response frames and prints a live table of candidate targets. It is the mandatory first step of any WPS engagement.

- Requires an adapter in **monitor mode**.
- Ships with the `reaver` package.
- Feeds the BSSID, channel, and lock state straight into [reaver](Reaver.md) or [bully](Bully.md).

> **Tip:** Wash is pure reconnaissance — no association or PIN traffic is sent by default — so it is the safe, low-noise first step before you commit to an active WPS attack.

---

## Installation

Wash is installed alongside Reaver:

```bash
sudo apt update
sudo apt install reaver
```

Verify:

```bash
wash --help
```

---

## Syntax

```bash
wash -i <interface> [options]
```

Enable monitor mode first:

```bash
sudo airmon-ng start wlan0
```

---

## Parameters

| Option | Argument | Description |
|---|---|---|
| `-i` | `<interface>` | Monitor-mode interface (e.g. `wlan0mon`) |
| `-c` | `<channel>` | Scan only a specific channel |
| `-s` | — | Use scan mode (probe/association scanning) |
| `-a` | — | Show all APs, even those without WPS |
| `-5` | — | Scan the 5 GHz band |
| `-j` | — | Use frame injection (802.11 probe requests) |
| `-p` | — | Show APs with locked WPS as well |
| `-g` | — | Set a maximum number of records to display |
| `-o` | `<file>` | Write output to a file |
| `-f` | `<pcap>` | Read from a capture file instead of a live interface |
| `-C` | — | Ignore frame checksum (FCS) errors |

---

## Examples

Basic scan of all channels:

```bash
wash -i wlan0mon
```

Scan a single channel to reduce noise:

```bash
wash -i wlan0mon -c 6
```

Scan the 5 GHz band:

```bash
wash -i wlan0mon -5
```

Ignore FCS errors (common with some drivers):

```bash
wash -i wlan0mon -C
```

Log results to a file:

```bash
wash -i wlan0mon -o wps_targets.txt
```

---

## Practical Usage

Typical output:

```text
BSSID              Ch  dBm  WPS  Lck  Vendor    ESSID
AA:BB:CC:DD:EE:FF   6  -42  2.0  No   Broadcom  HomeNet
11:22:33:44:55:66  11  -68  1.0  Yes  Ralink    OfficeAP
```

Read the key columns:

- **Ch** — the channel; pass this to Reaver/Bully with `-c` to lock the attack.
- **dBm** — signal strength; values closer to 0 (e.g. `-42`) are strong and far more likely to succeed.
- **WPS** — the WPS version. `1.0` is the older, more attackable version; `2.0` added protections but is still often brute-forceable.
- **Lck** — the lock state. `No` = attackable now; `Yes` = the AP is rate-limiting/locked, so an attack will stall.

**Target selection rule of thumb**: pick an AP with `Lck = No`, the strongest signal (highest dBm), and note its channel. That row becomes your Reaver/Bully command:

```bash
reaver -i wlan0mon -b AA:BB:CC:DD:EE:FF -c 6 -K 1 -vv
```

---

## Tips

- Locking to one channel (`-c`) makes the scan more stable than letting the interface hop.
- If the WPS/Lck columns look empty or garbled, add `-C` to ignore FCS errors.
- Re-run wash periodically — a locked AP (`Lck = Yes`) may unlock after its cooldown.
- Weak-signal targets (very negative dBm) waste hours; prefer strong candidates.
- Use `-o` to keep a record of discovered WPS APs for the engagement report.

---

## Security Considerations

> **Warning:** Wash itself is passive, but the Reaver/Bully attacks it enables are intrusive and can lock or crash a target AP. Only enumerate and attack networks you are explicitly authorized to test.

- Wash itself is passive reconnaissance, but it directly enables active WPS attacks — stay within your **authorized scope**.
- Seeing your own APs listed with `WPS` enabled and `Lck = No` is a finding: it means they are exposed to PIN brute-forcing.
- **Defense**: disable WPS so the AP stops advertising a WPS information element and drops off wash's radar entirely.

---

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| No APs listed | Not in monitor mode, or no WPS APs in range; run `airmon-ng start wlan0` |
| Garbled / empty WPS column | Add `-C` to ignore FCS errors |
| Missing 5 GHz networks | Add `-5` and use a 5 GHz-capable adapter |
| `wlan0mon` not found | Monitor mode not enabled |
| Target shown once then vanishes | Channel hopping; pin with `-c <CH>` |
| Interface busy / errors | Kill interfering processes: `airmon-ng check kill` |

---

## References

- Reaver-WPS-fork-t6x (includes wash) — https://github.com/t6x/reaver-wps-fork-t6x
- Kali Tools: wash — https://www.kali.org/tools/reaver/#wash

---

## Related
- [WPA/WPA2 Cracking](Readme.md) — parent module: handshake capture, offline cracking, and WPS abuse
- [Wi-Fi-Protected-Setup(WPS)](Wi-Fi-Protected-Setup(WPS).md) — the WPS feature wash detects and reports on
- [Reaver](Reaver.md) — consumes wash's BSSID/channel/lock output to brute-force the PIN
- [Bully](Bully.md) — alternative attacker fed by the same wash reconnaissance
- [WPA-and-WPA2-Cracking](WPA-and-WPA2-Cracking.md) — WPS recon is the entry point to recovering the PSK
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — suite providing the monitor-mode setup wash depends on
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — complementary scanner for full AP/client enumeration
