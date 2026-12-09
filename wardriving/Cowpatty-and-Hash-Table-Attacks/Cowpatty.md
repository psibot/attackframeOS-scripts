# Cowpatty

**cowpatty is an offline WPA/WPA2-PSK dictionary cracker that recovers a passphrase from a captured 4-way handshake, and — via its companion `genpmk` — can crack from precomputed, SSID-salted PMK hash tables for a massive speed-up against known ESSIDs.** Part of the [Cowpatty & Hash-Table Attacks](Readme.md) module.

## Overview

cowpatty (written by Joshua Wright) performs an offline dictionary attack against WPA/WPA2 Pre-Shared Key networks. Given a capture file that contains a valid EAPOL 4-way handshake and the network's ESSID, it hashes each candidate passphrase and compares the derived Pairwise Master Key (PMK) against the handshake.

The key insight cowpatty is built around is that the **PMK is salted with the ESSID**:

```text
PMK = PBKDF2(HMAC-SHA1, passphrase, ESSID, 4096 iterations, 256 bits)
```

Because the ESSID (the network name) is part of the salt, a PMK computed for `linksys` is useless against a network called `dlink`. This is why cowpatty ships with `genpmk`: it lets you pay the expensive PBKDF2 cost **once per (wordlist × ESSID)** pair, store the results in a hash table, and then crack many captures of that same ESSID almost instantly. See [PMK precomputation](Rainbow-Tables-and-PMK-Precomputation.md) for the theory.

> **Note:** cowpatty is CPU-bound and single-threaded. For raw brute-force throughput against a fresh handshake, GPU cracking with [hashcat -m 22000](Hashcat-WPA-WPA2-Cracking.md) is far faster. cowpatty's niche today is precomputed hash-table attacks and lightweight, dependency-free CPU cracking on lab/exam machines.

## Installation

cowpatty is packaged in most offensive distributions and installs `genpmk` alongside it.

```bash
sudo apt update
sudo apt install cowpatty
```

Verify the binaries:

```bash
cowpatty --help
genpmk
```

Build from source if your distro lacks a package:

```bash
git clone https://github.com/joswr1ght/cowpatty.git
cd cowpatty
make
sudo make install
```

## Syntax

Dictionary attack directly against a capture:

```bash
cowpatty -r <capture.pcap> -f <wordlist> -s <ESSID>
```

Precompute a PMK hash table for one ESSID, then crack against it:

```bash
genpmk -f <wordlist> -d <hashfile> -s <ESSID>
cowpatty -r <capture.pcap> -d <hashfile> -s <ESSID>
```

## Parameters

### cowpatty

| Flag | Argument | Description |
|------|----------|-------------|
| `-r` | `file` | Read a packet capture (`.cap`/`.pcap`) containing the 4-way handshake |
| `-f` | `file` | Wordlist / dictionary file (one passphrase per line) |
| `-d` | `file` | Use a precomputed hash table produced by `genpmk` instead of a wordlist |
| `-s` | `ESSID` | Network name — used as the PBKDF2 salt (quote it if it contains spaces) |
| `-c` | | Check the capture for a valid handshake without cracking |
| `-2` | | Non-strict mode: accept a handshake even if not all four EAPOL frames are present |
| `-h` | | Help / usage |
| `-V` | | Version |

### genpmk

| Flag | Argument | Description |
|------|----------|-------------|
| `-f` | `file` | Wordlist to precompute PMKs from |
| `-d` | `file` | Output hash-table file to create |
| `-s` | `ESSID` | Network name to salt the PMKs with (the table is only valid for this ESSID) |
| `-h` | | Help / usage |

## Examples

Confirm a capture actually contains a usable handshake before spending time cracking:

```bash
cowpatty -c -r handshake-01.cap
```

Straight dictionary attack against a captured handshake for the ESSID `CorpWiFi`:

```bash
cowpatty -r handshake-01.cap -f /usr/share/wordlists/rockyou.txt -s "CorpWiFi"
```

Precompute a hash table for a common default ESSID, then crack:

```bash
genpmk -f /usr/share/wordlists/rockyou.txt -d rockyou_linksys.hash -s "linksys"
cowpatty -r linksys-handshake.cap -d rockyou_linksys.hash -s "linksys"
```

Successful output ties the recovered key to the ESSID:

```text
The PSK is "Sup3rSecret!".
```

## Practical Usage

- **Capture the handshake first.** Use [airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) to record the 4-way handshake (deauth a client with [aireplay-ng](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) to force a reconnect), then hand the resulting `.cap` to cowpatty.
- **Always verify with `-c`** before a long run — cracking a capture that has no complete handshake just wastes CPU time.
- **Match the ESSID exactly.** The salt is case- and whitespace-sensitive; `HomeNet` and `homenet` produce completely different PMKs.
- **Precompute for repeated targets.** If you will crack the same ESSID more than once (labs, common default SSIDs, an engagement with many APs sharing a name), `genpmk` a table once and reuse it — the PBKDF2 cost is paid a single time.
- **Convert captures if needed.** cowpatty reads pcap/cap handshakes; if you only have a hashcat-format file, re-derive from the original capture or use [hcxpcapngtool](../Advanced-WPA-TKIP-and-WPA3-Attacks/hcxpcapngtool.md) to inspect what your capture contains.

## Tips

- The pre-generated **coWPAtty hash-table sets** (e.g. the WPA-PSK hash tables built from the top ~1000 SSIDs against a large wordlist) are only useful if your target's ESSID is one of those common names — a custom SSID defeats them entirely. This is the whole argument for [SSID-specific precomputation](Rainbow-Tables-and-PMK-Precomputation.md).
- `airolib-ng` (from the aircrack-ng suite) is a database-backed alternative to `genpmk` that manages multiple ESSIDs and wordlists in one SQLite store and can feed aircrack-ng directly.
- cowpatty is single-threaded; if you need speed and have a GPU, export/crack with [hashcat](Hashcat-WPA-WPA2-Cracking.md) instead.

## Security Considerations

> **Warning:** Only run this against networks you are explicitly authorized to test — capturing handshakes and cracking PSKs of third-party networks is illegal in most jurisdictions.

- **Defense:** use a long, high-entropy passphrase. WPA2-PSK's PBKDF2 (4096 iterations) slows CPU cracking, but a weak or dictionary passphrase falls in seconds regardless of tool.
- **Defense:** avoid default and predictable ESSIDs — a common ESSID makes precomputed hash tables trivially applicable. A unique SSID forces the attacker to compute PMKs from scratch.
- Prefer WPA3-SAE or WPA-Enterprise (802.1X) where possible; both remove the offline-crackable shared-PSK primitive that cowpatty depends on.

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| `End of pcap capture file, incomplete TKIP or CCMP handshake` | The capture lacks a full 4-way handshake — recapture, or retry with `-2` for a partial handshake |
| Runs to end of wordlist with no result | Passphrase not in the wordlist; try a larger list or rule-mangled candidates, or move to [hashcat](Hashcat-WPA-WPA2-Cracking.md) with rules/masks |
| Cracks nothing even though key seems present | ESSID (`-s`) does not match the capture exactly — check spelling, case, and trailing spaces |
| genpmk table produces no hits | The table was generated for a different ESSID than the capture — the salt must match |
| Extremely slow | Expected: cowpatty is CPU-only and single-threaded. Precompute with `genpmk`, or use GPU cracking |

## References

- cowpatty (Joshua Wright): <https://github.com/joswr1ght/cowpatty>
- aircrack-ng airolib-ng (PMK database): <https://www.aircrack-ng.org/doku.php?id=airolib-ng>
- IEEE 802.11i — WPA/WPA2 PMK/PBKDF2 key derivation

## Related
- [Rainbow-Tables-and-PMK-Precomputation](Rainbow-Tables-and-PMK-Precomputation.md) — why the PMK is ESSID-salted and how genpmk/airolib-ng exploit it
- [Hashcat-WPA-WPA2-Cracking](Hashcat-WPA-WPA2-Cracking.md) — faster GPU-based alternative for fresh handshake cracking
- [hcxpcapngtool](../Advanced-WPA-TKIP-and-WPA3-Attacks/hcxpcapngtool.md) — inspect and convert captures between formats
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — the end-to-end capture-and-crack workflow cowpatty slots into
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — sibling suite that captures handshakes and offers airolib-ng precomputation
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — captures the 4-way handshake cowpatty needs
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — where WPA/WPA2-PSK sits in the encryption landscape
