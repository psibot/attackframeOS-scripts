# hcxpcapngtool

Part of the [Advanced WPA-TKIP & WPA3 Attacks](Readme.md) module: **hcxpcapngtool (ZerBea, part of hcxtools) converts raw `.pcapng` Wi-Fi captures into the hash formats crackers expect — chiefly hashcat's modern `-m 22000` (PMKID+EAPOL) and the legacy `-m 16800` (PMKID-only) — extracting both PMKIDs and EAPOL handshakes from a single file.**

## Overview

hcxpcapngtool is the bridge between capture and cracking. You feed it the `.pcapng` produced by [hcxdumptool](hcxdumptool.md) (or a `.pcap`/`.cap` from [airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) converted to pcapng), and it parses out crackable material and writes it in the format your cracker needs. The default and preferred output is the **22000 format** (`.hc22000`), which unifies PMKID and EAPOL into one file that [hashcat -m 22000](../Cowpatty-and-Hash-Table-Attacks/Hashcat-WPA-WPA2-Cracking.md) reads directly.

It replaces the older `hcxpcaptool`. In the `.hc22000` output, each line is tagged:

| Prefix | Meaning | Legacy hashcat mode |
|--------|---------|---------------------|
| `WPA*01*` | PMKID (clientless) | `-m 16800` |
| `WPA*02*` | EAPOL 4-way handshake | `-m 2500` |

Both are handled by the single modern mode `-m 22000`, so you normally only need one output file.

## Installation

```bash
sudo apt update
sudo apt install hcxtools
```

Build the latest from source (keeps it in sync with hcxdumptool):

```bash
git clone https://github.com/ZerBea/hcxtools.git
cd hcxtools
make
sudo make install
hcxpcapngtool --version
```

## Syntax

Basic conversion to the hashcat 22000 format:

```bash
hcxpcapngtool -o hash.hc22000 dump.pcapng
```

Emit multiple formats at once (22000 for hashcat, plus a John the Ripper file):

```bash
hcxpcapngtool -o hash.hc22000 -j hash.john dump.pcapng
```

## Parameters

| Flag | Argument | Description |
|------|----------|-------------|
| `-o` | `file` | Write hashcat **22000** format (PMKID + EAPOL) — the primary output |
| `-j` | `file` | Write **John the Ripper** `wpapsk` format |
| `-E` | `file` | Dump ESSIDs found in the capture (useful as a targeted wordlist) |
| `-I` | `file` | Dump identities (usernames, EAP identities) seen in the capture |
| `-P` | `file` | Write PMKID-only material (feeds legacy `-m 16800` if needed) |
| `-R` | `file` | Dump raw/other extracted strings for wordlist building |
| `--all` | | Extract everything, including weak/incomplete material (may include uncrackable entries) |
| `--eapoltimeout` | `n` | Adjust the allowed EAPOL message time window when pairing M1–M4 |
| `--help` | | Full, version-accurate option list |

> Some flags vary by hcxtools version — confirm with `hcxpcapngtool --help`. The `-o` (22000) path is stable and is what you want in almost all cases.

## Examples

Convert a capture and immediately crack with hashcat:

```bash
hcxpcapngtool -o hash.hc22000 dump.pcapng
hashcat -m 22000 hash.hc22000 /usr/share/wordlists/rockyou.txt
```

Extract only PMKIDs for a legacy `-m 16800` workflow:

```bash
hcxpcapngtool -o pmkid.hc22000 -P pmkid_only.txt dump.pcapng
hashcat -m 16800 pmkid_only.txt /usr/share/wordlists/rockyou.txt
```

Mine ESSIDs from the capture to build a targeted wordlist:

```bash
hcxpcapngtool -o hash.hc22000 -E found_essids.txt dump.pcapng
```

Convert an aircrack-ng `.cap` (via a pcapng conversion) and produce a John the Ripper file:

```bash
hcxpcapngtool -o hash.hc22000 -j hash.john handshake.pcapng
```

Inspect the conversion summary hcxpcapngtool prints (how many PMKIDs vs handshakes it found):

```text
PMKID(s) written to 22000 hash file... 3
EAPOL M1M2ROGUE messages... 0
best handshakes written to 22000 hash file... 2
```

## Practical Usage

- **Capture → convert → crack** is the standard chain: [hcxdumptool](hcxdumptool.md) writes `dump.pcapng`, hcxpcapngtool writes `hash.hc22000`, [hashcat -m 22000](../Cowpatty-and-Hash-Table-Attacks/Hashcat-WPA-WPA2-Cracking.md) cracks it.
- **Read the summary output** — it tells you whether you actually captured a PMKID (`WPA*01*`), a full handshake (`WPA*02*`), or nothing worth cracking, so you know if you need to recapture.
- **Prefer `-o` / 22000** for everything; only reach for `-P`/`-m 16800` when a specific legacy toolchain requires PMKID-only files.
- **Filter to your target** by grepping the output for the authorized BSSID/ESSID so you crack only in-scope material:

```bash
grep -i "<essid_hex>" hash.hc22000 > target_only.hc22000
```

- **Harvest ESSIDs/identities** (`-E`, `-I`) as intelligence — captured network names and EAP identities make excellent targeted wordlist seeds.

## Tips

- Keep hcxtools and [hcxdumptool](hcxdumptool.md) on the **same release line** — a version skew between capture and conversion is the most common source of "no hashes loaded" errors downstream.
- `.hc22000` is plain text; you can open it, count lines, and split it per-BSSID before cracking.
- If your source is a `.cap`/`.pcap` from airodump-ng, convert it to `.pcapng` (e.g. with `tshark`/`editcap`) first, or capture natively with hcxdumptool.
- Feed the resulting file straight into [hashcat](../Cowpatty-and-Hash-Table-Attacks/Hashcat-WPA-WPA2-Cracking.md) with rules/masks; for CPU-only or precomputed-table cracking use [Cowpatty](../Cowpatty-and-Hash-Table-Attacks/Cowpatty.md) from the original capture instead.

## Security Considerations

- Only convert and crack material captured from networks you are authorized to test; the conversion step is where third-party data becomes obvious, so filter to in-scope BSSIDs/ESSIDs.
- The presence of a `WPA*01*` PMKID line proves the AP leaked clientless material — a finding worth reporting on its own. **Defense:** disable unneeded PMKID/802.11r roaming and enable PMF (802.11w).
- Extracted ESSIDs/identities (`-E`/`-I`) may contain sensitive information (usernames, internal SSIDs) — handle and store the output as engagement-sensitive data.
- The strongest remediation remains a long, high-entropy passphrase or WPA3-SAE, which removes the offline-crackable hash this tool exists to produce; see [WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md).

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| `0` PMKIDs / handshakes written | The capture contains no valid material — recapture with [hcxdumptool](hcxdumptool.md); the AP may not populate PMKID and no handshake was seen |
| hashcat later says `No hashes loaded` | Empty or malformed `.hc22000` — regenerate; ensure hcxtools/hcxdumptool versions match |
| `command not found: hcxpcapngtool` | Old package ships `hcxpcaptool` instead — install current hcxtools or build from source |
| Output has entries for the wrong network | Unfiltered capture — grep the output to your authorized BSSID/ESSID before cracking |
| John file (`-j`) won't load in JtR | Use a current John build with `wpapsk` support, or crack the `-o` file with hashcat instead |
| Handshake present but marked weak/incomplete | Missing EAPOL frames — recapture a full M1–M4 exchange, or adjust `--eapoltimeout` |

## References

- hcxtools / hcxpcapngtool (ZerBea): <https://github.com/ZerBea/hcxtools>
- hcxdumptool (ZerBea) — companion capture tool: <https://github.com/ZerBea/hcxdumptool>
- hashcat mode 22000 (PMKID+EAPOL) and 16800 (PMKID): <https://hashcat.net/wiki/doku.php?id=example_hashes>
- ZerBea wiki — capture/convert workflow: <https://github.com/ZerBea/hcxtools/wiki>

## Related
- [Advanced WPA-TKIP & WPA3 Attacks](Readme.md) — parent module
- [hcxdumptool](hcxdumptool.md) — captures the `.pcapng` this tool converts
- [Hashcat-WPA-WPA2-Cracking](../Cowpatty-and-Hash-Table-Attacks/Hashcat-WPA-WPA2-Cracking.md) — cracks the `.hc22000` output with `-m 22000`
- [WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md) — clientless PMKID attack that ends in this conversion step
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — the full capture-and-crack workflow
- [Cowpatty](../Cowpatty-and-Hash-Table-Attacks/Cowpatty.md) — CPU/precomputed-table alternative that cracks from the original capture
- [Rainbow-Tables-and-PMK-Precomputation](../Cowpatty-and-Hash-Table-Attacks/Rainbow-Tables-and-PMK-Precomputation.md) — precomputation tradeoffs for the cracking stage
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — sibling suite that produces the captures being converted
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — captures handshakes prior to conversion
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — where WPA/WPA2 PMKID/EAPOL fit
