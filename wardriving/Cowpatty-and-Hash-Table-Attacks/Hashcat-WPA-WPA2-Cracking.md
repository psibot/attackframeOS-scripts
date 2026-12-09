# Hashcat WPA/WPA2 Cracking

**hashcat is the GPU-accelerated password cracker of choice for WPA/WPA2 PSK recovery — you convert a captured PMKID or 4-way handshake into the modern `.hc22000` format and attack it with mode `-m 22000` using wordlists, rules, and masks.**

Part of the [Cowpatty & Hash-Table Attacks](Readme.md) module.

## Overview

hashcat cracks the WPA/WPA2 Pre-Shared Key offline by testing candidate passphrases against material captured from the air — either a full **EAPOL 4-way handshake** or a single **PMKID** offered by the AP. Its GPU acceleration makes it dramatically faster than CPU tools like [cowpatty](Cowpatty.md) for brute-force and rule-based attacks against a fresh capture.

Modern hashcat uses one unified mode for WiFi:

| Mode | Name | Status |
|------|------|--------|
| `-m 22000` | WPA-PBKDF2-PMKID+EAPOL | **Current** — handles both PMKID and handshake in one file/mode |
| `-m 16800` | WPA-PMKID-PBKDF2 | Legacy PMKID-only — folded into 22000 |
| `-m 2500` | WPA-EAPOL-PBKDF2 | Legacy handshake-only (`.hccapx`) — folded into 22000 |

Use `-m 22000` for all new work. The `.hc22000` text format carries both `WPA*01*` (PMKID) and `WPA*02*` (EAPOL) lines, so a single file and mode covers whatever your capture contained.

> The PSK is derived with PBKDF2-HMAC-SHA1 salted by the ESSID over 4096 iterations. That deliberately slow KDF is why WPA cracking is measured in low thousands-to-millions of hashes/sec even on strong GPUs — throughput, and thus a smart wordlist/mask, matters enormously.

## Installation

```bash
sudo apt update
sudo apt install hashcat hcxtools
```

`hcxtools` provides `hcxpcapngtool`, which converts captures into the `.hc22000` format hashcat expects. Verify:

```bash
hashcat --version
hashcat -I          # list OpenCL/CUDA devices (confirm the GPU is seen)
hcxpcapngtool --version
```

## Syntax

Convert a capture, then crack:

```bash
hcxpcapngtool -o hash.hc22000 dump.pcapng
hashcat -m 22000 hash.hc22000 <wordlist> [options]
```

General attack form:

```bash
hashcat -m 22000 -a <attack-mode> hash.hc22000 <wordlist|mask> [-r rules]
```

## Parameters

| Flag | Argument | Description |
|------|----------|-------------|
| `-m` | `22000` | Hash mode for WPA-PBKDF2-PMKID+EAPOL |
| `-a` | `0` | Straight (dictionary) attack — default |
| `-a` | `3` | Mask (brute-force) attack |
| `-a` | `6` / `7` | Hybrid wordlist+mask / mask+wordlist |
| `-r` | `file` | Apply a rule file to mangle wordlist candidates |
| `-w` | `1`-`4` | Workload profile (`3`/`4` = higher GPU utilization) |
| `--show` | | Print already-cracked hash:passphrase pairs from the potfile |
| `--username` | | (n/a for WiFi) — ignore |
| `-o` | `file` | Write cracked results to a file |
| `--force` | | Ignore warnings (use sparingly; can mask real problems) |
| `-O` | | Optimized kernels (faster, limits max password length) |
| `-S` | | Slow-candidate mode (useful for large rule sets on some GPUs) |

## Examples

Straight dictionary attack with rockyou:

```bash
hashcat -m 22000 hash.hc22000 /usr/share/wordlists/rockyou.txt
```

Dictionary attack with a rule set (mangles each word: capitalization, leet, appended digits):

```bash
hashcat -m 22000 hash.hc22000 /usr/share/wordlists/rockyou.txt -r /usr/share/hashcat/rules/best64.rule
```

Mask attack for a known pattern — e.g. an 8-digit all-numeric key (very common on default routers):

```bash
hashcat -m 22000 -a 3 hash.hc22000 ?d?d?d?d?d?d?d?d
```

Mask for a capitalized word + 4 digits (e.g. `Summer2024`):

```bash
hashcat -m 22000 -a 3 hash.hc22000 ?u?l?l?l?l?l?l?d?d?d?d
```

Show what has already been cracked, and monitor status:

```bash
hashcat -m 22000 hash.hc22000 --show
hashcat -m 22000 hash.hc22000 /usr/share/wordlists/rockyou.txt --status --status-timer=10
```

## Practical Usage

- **Capture → convert → crack.** Grab a handshake with [airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) or a PMKID/handshake with [hcxdumptool](../Advanced-WPA-TKIP-and-WPA3-Attacks/hcxdumptool.md), convert with [hcxpcapngtool](../Advanced-WPA-TKIP-and-WPA3-Attacks/hcxpcapngtool.md), then run hashcat `-m 22000`.
- **Filter to one target before converting** so the `.hc22000` file contains only your authorized AP's material (see [hcxpcapngtool](../Advanced-WPA-TKIP-and-WPA3-Attacks/hcxpcapngtool.md) filtering).
- **Start narrow, then widen.** Try common patterns (8-digit numeric, phone numbers, `Word+Year`) via mask attacks first — default-router keys often fall in minutes — before committing hours to a huge wordlist.
- **Layer rules onto wordlists.** `best64.rule`, `rockyou-30000.rule`, or `d3ad0ne.rule` multiply a wordlist's effective coverage with minimal extra I/O.
- **Use `--show` and the potfile** to resume — hashcat records cracked hashes so you never re-crack the same key.

## Tips

- **GPU tuning:** run `-w 3` (or `-w 4` on a dedicated cracking box) for maximum throughput; `-O` enables optimized kernels (faster but caps password length, fine for the ≤ ~20-char WPA range).
- **Benchmark first:** `hashcat -b -m 22000` shows your realistic hashes/sec so you can estimate whether a given keyspace is feasible.
- **Thermals matter:** WPA cracking pegs the GPU; watch temperatures (`nvidia-smi`, `--hwmon-temp-abort=90`) on long runs.
- **Distribute big jobs** by splitting the keyspace with `-s`/`-l` (skip/limit) or `--keyspace` across multiple machines.
- For CPU-only boxes or precomputed SSID hash tables, [cowpatty](Cowpatty.md) with `genpmk` remains a valid fallback — see [Rainbow-Tables-and-PMK-Precomputation](Rainbow-Tables-and-PMK-Precomputation.md).

## Security Considerations

- Crack only handshakes/PMKIDs captured from networks you are authorized to test.
- **Defense:** a long, random passphrase (16+ mixed characters) pushes the keyspace beyond practical GPU brute force; the PBKDF2 KDF only buys time against weak passwords.
- **Defense:** disable PMKID/roaming features that leak clientless material where not needed, and avoid default/guessable SSIDs and keys.
- Prefer WPA3-SAE or WPA-Enterprise — both remove the offline-crackable PSK. Note that a WPA3-Transition network can be downgraded to WPA2 and cracked here; see [WPA3-and-PMKID-Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/WPA3-and-PMKID-Attacks.md).

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| `No hashes loaded` | The `.hc22000` file is empty or malformed — re-run [hcxpcapngtool](../Advanced-WPA-TKIP-and-WPA3-Attacks/hcxpcapngtool.md); the capture may lack a valid PMKID/handshake |
| `No devices found/left` | GPU/driver not visible — check `hashcat -I`, install correct CUDA/OpenCL drivers, or add `--force` (last resort) |
| Cracking is very slow | Expected for WPA; raise `-w`, add `-O`, use targeted masks instead of huge wordlists |
| `Token length exception` | Old/mixed hash format — regenerate with a current `hcxpcapngtool`; don't mix legacy `.hccapx` with `-m 22000` |
| Runs but never cracks | Passphrase outside your wordlist/mask; expand with rules, hybrid attacks, or a longer mask |
| Using `-m 2500`/`-m 16800` fails | Those legacy modes need old formats; convert to `.hc22000` and use `-m 22000` instead |

## References

- hashcat wiki — mode 22000 and attack modes: <https://hashcat.net/wiki/doku.php?id=hashcat>
- hashcat example hashes (22000/16800/2500): <https://hashcat.net/wiki/doku.php?id=example_hashes>
- hcxtools / hcxpcapngtool (ZerBea): <https://github.com/ZerBea/hcxtools>
- hashcat rule-based attack reference: <https://hashcat.net/wiki/doku.php?id=rule_based_attack>

## Related
- [hcxpcapngtool](../Advanced-WPA-TKIP-and-WPA3-Attacks/hcxpcapngtool.md) — converts captures into the `.hc22000` file hashcat consumes
- [hcxdumptool](../Advanced-WPA-TKIP-and-WPA3-Attacks/hcxdumptool.md) — captures PMKID/EAPOL material to feed the conversion
- [Cowpatty](Cowpatty.md) — CPU-based alternative and precomputed hash-table cracking
- [Rainbow-Tables-and-PMK-Precomputation](Rainbow-Tables-and-PMK-Precomputation.md) — precompute vs GPU brute-force tradeoffs
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — the capture-and-crack workflow this note is the cracking step of
- [WPA3-and-PMKID-Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/WPA3-and-PMKID-Attacks.md) — clientless PMKID capture and WPA3 downgrade context
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — sibling suite for monitor mode, capture, and CPU handshake cracking
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — captures the 4-way handshake
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — where WPA/WPA2-PSK sits in the encryption landscape
