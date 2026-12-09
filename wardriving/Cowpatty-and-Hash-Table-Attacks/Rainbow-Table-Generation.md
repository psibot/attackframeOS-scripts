# Rainbow Table Generation

**Generating a WPA/WPA2 PMK hash table means running a wordlist through PBKDF2 once for a specific ESSID with `genpmk` or `airolib-ng`, so that any later handshake for that same network name cracks by instant lookup instead of re-hashing.**

## Overview

A WPA "rainbow table" is not a classic hash-chain rainbow table — it is a flat **precomputed PMK hash table** keyed to one ESSID. Because WPA/WPA2-PSK salts the key derivation with the network name, a table you build for `linksys` is useless against `NETGEAR`, so generation is always tied to a single target SSID.

Two tools dominate this workflow:

- **`genpmk`** — the companion utility shipped with [cowpatty](Cowpatty.md); writes a simple flat hash-table file consumed by `cowpatty -d`.
- **`airolib-ng`** — the aircrack-ng suite's database-backed generator; manages many ESSIDs and wordlists in one SQLite store and feeds [aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) directly.

This note covers how to generate those tables, the storage and time trade-offs involved, and how to feed the result into cowpatty. For *why* precomputation is SSID-bound, see [PMK precomputation](Rainbow-Tables-and-PMK-Precomputation.md).

## Theory

WPA/WPA2-PSK derives the Pairwise Master Key from the passphrase with a deliberately slow function:

```text
PMK = PBKDF2(HMAC-SHA1, passphrase, ESSID, 4096 iterations, 256 bits)
```

The ESSID is the **salt**. That single fact shapes everything about table generation:

- One passphrase produces a **different PMK on every differently-named network**, so a table is valid for exactly one ESSID.
- The expensive work (4096 HMAC-SHA1 rounds per candidate) is paid **once** at generation time and reused for every subsequent capture of that ESSID.
- The output is a set of `passphrase → 32-byte PMK` pairs. Cracking later becomes a cheap lookup and comparison against the captured handshake.

Generation therefore makes sense only when you expect to crack the **same ESSID more than once** — labs, default SSIDs (`linksys`, `dlink`, `NETGEAR`, `default`), or an engagement with many APs sharing one name. For a single unique SSID, GPU brute force with [hashcat](Hashcat-WPA-WPA2-Cracking.md) is usually the better spend.

## How It Works

1. **Pick the exact ESSID.** Case, spaces, and trailing characters all change the salt — `HomeNet` and `homenet` produce unrelated tables.
2. **Choose a wordlist.** The table is only as good as the passphrases inside it; a targeted list (see [custom wordlists](Custom-Wordlist-Generation.md)) beats a bloated generic one.
3. **Run the generator.** `genpmk` or `airolib-ng` streams each candidate through PBKDF2 for that ESSID — the slow, one-time step.
4. **Store the table** with a name that records both the ESSID and the wordlist so you can reuse it.
5. **Feed it to the cracker.** `cowpatty -d` reads a `genpmk` file; `aircrack-ng -r` reads an `airolib-ng` database.

## Commands

> **Warning:** The ESSID passed with `-s` (genpmk) or imported into `airolib-ng` is the PBKDF2 salt and must match the captured network **byte-for-byte** — case, spaces, and trailing characters included. A mismatched salt silently produces a table that never yields a hit, after you have paid the full generation cost.

Generate a flat PMK table with `genpmk`, then hand it to cowpatty:

```bash
genpmk -f /usr/share/wordlists/rockyou.txt -d rockyou_linksys.hash -s "linksys"
cowpatty -r linksys-handshake.cap -d rockyou_linksys.hash -s "linksys"
```

Build a database-backed table with `airolib-ng`:

```bash
# 1. Import one ESSID and one wordlist into a SQLite database
echo "linksys" > essids.txt
airolib-ng db.sqlite --import essid essids.txt
airolib-ng db.sqlite --import passwd /usr/share/wordlists/rockyou.txt

# 2. Precompute all PMKs — the slow, one-time step
airolib-ng db.sqlite --batch

# 3. Inspect what was generated
airolib-ng db.sqlite --stats

# 4. Crack a handshake straight from the precomputed database
aircrack-ng -r db.sqlite linksys-handshake.cap
```

### genpmk parameters

| Flag | Argument | Description |
|------|----------|-------------|
| `-f` | `file` | Wordlist to precompute PMKs from (one passphrase per line) |
| `-d` | `file` | Output hash-table file to create |
| `-s` | `ESSID` | Network name used as the PBKDF2 salt (quote if it has spaces) |
| `-h` | | Help / usage |

### airolib-ng operations

| Operation | Description |
|-----------|-------------|
| `--import essid <file>` | Add ESSID(s) to salt against |
| `--import passwd <file>` | Add candidate passphrases |
| `--batch` | Compute PMKs for every ESSID × passphrase pair |
| `--stats` | Show table size and computation progress |
| `--clean` | Prune orphaned / duplicate entries to shrink the database |
| `--verify` | Sanity-check a sample of computed PMKs |

## Example / Lab Walkthrough

Goal: build one table for the default ESSID `linksys` and reuse it across two captures.

1. **Confirm the captures** contain a full handshake and share the ESSID `linksys`:

```bash
cowpatty -c -r ap1-linksys.cap
cowpatty -c -r ap2-linksys.cap
```

2. **Generate the table once** — this is the slow PBKDF2 pass over the whole wordlist:

```bash
genpmk -f /usr/share/wordlists/rockyou.txt -d rockyou_linksys.hash -s "linksys"
```

3. **Crack both captures against the same table**, each nearly instant:

```bash
cowpatty -r ap1-linksys.cap -d rockyou_linksys.hash -s "linksys"
cowpatty -r ap2-linksys.cap -d rockyou_linksys.hash -s "linksys"
```

4. **Observe the payoff:** the PBKDF2 cost was paid once in step 2; every capture of `linksys` after that is a fast lookup. A third capture from an AP named `Sachin_5G` would need a brand-new table — the salt changed.

## Storage and Time Trade-offs

Precomputation trades disk and up-front CPU time for near-instant repeated cracking. Whether it pays off depends on how many times you will reuse the ESSID.

| Factor | genpmk (flat file) | airolib-ng (SQLite) |
|--------|--------------------|---------------------|
| Storage per entry | ~32-byte PMK + passphrase (rockyou ≈ 14M lines → multi-GB file) | Same PMK data plus SQLite overhead and indexing |
| Multiple ESSIDs | One file per ESSID, managed by hand | Many ESSIDs in a single managed database |
| Feeds | `cowpatty -d` | `aircrack-ng -r` |
| Generation speed | CPU-bound, single-process | CPU-bound; `--batch` parallelizes across cores |
| Best for | A single ESSID, quick and dependency-free | Several ESSIDs / wordlists tracked together |

Rules of thumb:

- **Precompute pays off only across many captures of the same ESSID.** For one-off unique SSIDs the generation time exceeds a straight GPU brute force.
- **Disk grows linearly with wordlist size.** A full rockyou table is multi-gigabyte per ESSID; keep only tables you will reuse.
- **Generation is CPU-only.** Neither `genpmk` nor `airolib-ng` uses the GPU, so the up-front cost is real — plan the wordlist accordingly.

## Best Practices

- **Generate against the exact ESSID string** — verify spelling, case, and trailing spaces before committing hours of compute.
- **Match the wordlist to the target** before generating; a targeted [custom wordlist](Custom-Wordlist-Generation.md) produces a smaller, more useful table than a generic dump.
- **Name tables by ESSID and wordlist** (e.g. `rockyou_linksys.hash`) so they are reusable and self-documenting.
- **Reserve precomputation for repeated or default ESSIDs.** For a single unique SSID, brute force with [hashcat -m 22000](Hashcat-WPA-WPA2-Cracking.md) instead.
- **Use `airolib-ng --clean` and `--stats`** to keep the database lean and to monitor a long `--batch` run.

## Security Considerations

- Only generate and use tables against networks you are explicitly authorized to test — capturing and cracking third-party handshakes is illegal in most jurisdictions.
- **Defense — unique SSID:** a non-default network name makes every precomputed table inapplicable and forces attackers into slow per-target computation. This is a free, high-value hardening step.
- **Defense — high-entropy passphrase:** a passphrase absent from any wordlist is safe regardless of precomputation; the table can only contain candidates you thought to include.
- Precomputation does not weaken WPA's KDF — it only amortizes the cost across captures. WPA3-SAE removes the offline-crackable primitive entirely; see [PMK precomputation](Rainbow-Tables-and-PMK-Precomputation.md).

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| Table produces no hits on a valid handshake | The table's ESSID does not match the capture's — the salt must be identical |
| `genpmk` / `airolib-ng --batch` runs for hours | Expected — this is the one-time PBKDF2 cost; run once and reuse the table |
| Table file is enormous on disk | Each entry stores a 32-byte PMK per passphrase; trim the wordlist or keep only reusable tables |
| `airolib-ng --batch` seems stuck | Large wordlist × PBKDF2 is CPU-heavy; check `--stats` for progress, or reduce the wordlist |
| `aircrack-ng -r db.sqlite` finds no key | Confirm the ESSID was imported and `--batch` finished; run `--stats` to verify PMKs exist |
| Reusing a table on a new network fails | Different SSID = different salt = new table required; there is no universal WPA rainbow table |

## References

- cowpatty / genpmk (Joshua Wright): <https://github.com/joswr1ght/cowpatty>
- aircrack-ng airolib-ng: <https://www.aircrack-ng.org/doku.php?id=airolib-ng>
- Church of WiFi WPA-PSK hash tables (precomputed common-SSID tables) — historical reference
- IEEE 802.11i — PMK / PBKDF2-HMAC-SHA1 key derivation

## Related
- [Cowpatty & Hash-Table Attacks](Readme.md) — module index
- [Rainbow-Tables-and-PMK-Precomputation](Rainbow-Tables-and-PMK-Precomputation.md) — why the PMK is ESSID-salted and precomputation is per-SSID
- [Cowpatty](Cowpatty.md) — consumes genpmk tables with `-d` for instant lookups
- [Offline-WPA-Cracking](Offline-WPA-Cracking.md) — where table generation fits in the end-to-end crack workflow
- [Custom-Wordlist-Generation](Custom-Wordlist-Generation.md) — build the targeted list you feed into the table
- [Hashcat-WPA-WPA2-Cracking](Hashcat-WPA-WPA2-Cracking.md) — GPU brute-force alternative, better for unique SSIDs
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — the overall capture-and-crack workflow
- [Dictionary-Attacks](../WPA-WPA2-Cracking/Dictionary-Attacks.md) — the candidate-list attack precomputation accelerates
- [Four-Way-Handshake-Capture](../WPA-WPA2-Cracking/Four-Way-Handshake-Capture.md) — captures the handshake these tables crack
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — provides airolib-ng and cracks from precomputed databases
