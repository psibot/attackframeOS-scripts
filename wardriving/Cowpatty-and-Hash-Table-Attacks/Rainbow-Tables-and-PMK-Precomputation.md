# Rainbow Tables and PMK Precomputation

**WPA/WPA2 "rainbow tables" are really precomputed PMK hash tables, and the crucial catch is that they are SSID-specific — because the ESSID salts the key derivation, a table computed for one network name cannot be reused against another.**

## Overview

Against classic hashes (LM, unsalted MD5), a rainbow table trades disk space for cracking speed by storing precomputed hash chains. WPA/WPA2 borrows the *idea* — precompute the expensive part once, look it up many times — but with an important limitation that makes true rainbow tables impractical: **the WPA Pairwise Master Key (PMK) is salted with the network's ESSID**. A precomputed table is therefore valid for exactly one SSID, so what the community calls "WPA rainbow tables" are more accurately **per-SSID PMK hash tables** built with tools like `genpmk` (cowpatty) and `airolib-ng` (aircrack-ng).

This note explains why precomputation is SSID-bound, how to build and use these tables, and when precomputation beats a straight GPU brute force with [hashcat](Hashcat-WPA-WPA2-Cracking.md).

## Theory

WPA/WPA2-PSK derives the PMK from the passphrase using a deliberately slow key-derivation function:

```text
PMK = PBKDF2(HMAC-SHA1, passphrase, ESSID, 4096 iterations, 256 bits)
```

The four inputs that matter here:

- **passphrase** — the secret being cracked (8–63 characters).
- **ESSID** — the network name, used as the **salt**.
- **4096 iterations** — the intentional cost factor that makes each PMK expensive to compute.
- The PMK then feeds the 4-way handshake (or the PMKID) that the attacker captured.

Because the ESSID is the salt, the same passphrase produces a **completely different PMK on every differently-named network**. `password123` on `linksys` and `password123` on `HomeNet` yield unrelated PMKs. That single design decision is what defeats a universal rainbow table: you would need a separate table for every possible SSID.

> **Note:** The ESSID is the salt, but it is *not secret* — it is broadcast in the clear. Salting here does not hide anything; it exists purely to force per-network precomputation, which is exactly what breaks the "compute once, crack everywhere" economics of classic rainbow tables.

## How It Works

1. **The cost lives in PBKDF2, not in the handshake comparison.** Deriving one PMK is ~4096 HMAC-SHA1 operations; comparing that PMK against a captured handshake is cheap. Precomputation moves the expensive PBKDF2 work out of the cracking loop.
2. **Precompute once per (wordlist × ESSID).** For a chosen ESSID, you run every candidate passphrase through PBKDF2 *once* and store `passphrase → PMK` pairs in a hash table.
3. **Crack many captures instantly.** Any later handshake for that same ESSID is cracked by a fast table lookup rather than re-running PBKDF2 — near-instant, no matter how many captures you have.
4. **Change the SSID, throw away the table.** A capture for a different ESSID needs a brand-new table, because the salt changed.

This is why precomputation shines against **common default SSIDs** (`linksys`, `dlink`, `NETGEAR`, `default`) — one table serves every network sharing that name — and is worthless against a **unique, custom SSID**, which forces per-target computation and hands the advantage back to raw GPU brute force.

## Commands

Build a PMK hash table for one ESSID with `genpmk`, then crack with [cowpatty](Cowpatty.md):

```bash
genpmk -f /usr/share/wordlists/rockyou.txt -d rockyou_linksys.hash -s "linksys"
cowpatty -r linksys-handshake.cap -d rockyou_linksys.hash -s "linksys"
```

Do the same with the aircrack-ng suite's database-backed `airolib-ng`:

```bash
# Feed one ESSID and one wordlist into a SQLite database
echo "linksys" > essids.txt
airolib-ng db.sqlite --import essid essids.txt
airolib-ng db.sqlite --import passwd /usr/share/wordlists/rockyou.txt

# Precompute all PMKs (the slow, one-time step) and inspect
airolib-ng db.sqlite --batch
airolib-ng db.sqlite --stats

# Crack a handshake straight from the precomputed database
aircrack-ng -r db.sqlite linksys-handshake.cap
```

## Example / Lab Walkthrough

Goal: crack two handshakes captured from two different APs that both use the default ESSID `linksys`, demonstrating the precompute-once / crack-many payoff.

1. **Capture** both handshakes with [airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) (deauth a client on each to force a reconnect). Save `ap1-linksys.cap` and `ap2-linksys.cap`.
2. **Precompute the table once** for the shared ESSID:

```bash
genpmk -f /usr/share/wordlists/rockyou.txt -d rockyou_linksys.hash -s "linksys"
```

   This is the slow step — PBKDF2 over the whole wordlist — and you pay it a single time.

3. **Crack both captures against the same table**, each nearly instant:

```bash
cowpatty -r ap1-linksys.cap -d rockyou_linksys.hash -s "linksys"
cowpatty -r ap2-linksys.cap -d rockyou_linksys.hash -s "linksys"
```

4. **Contrast:** now capture a third handshake from an AP named `Sachin_5G`. The `linksys` table is useless — you must build `rockyou_sachin.hash` from scratch, or just brute force with [hashcat -m 22000](Hashcat-WPA-WPA2-Cracking.md). This is the SSID-salting limitation made concrete.

## Best Practices

- **Reserve precomputation for repeated ESSIDs** — labs, common defaults, or an engagement with many APs sharing one name. For a single unique SSID it is not worth the setup.
- **Match the wordlist to the target.** A precomputed table is only as good as the passphrases inside it; garbage in, garbage table.
- **Precompute against the exact ESSID string** — case, spaces, and trailing characters all change the salt.
- **Keep tables organized** by ESSID and wordlist name so you can reuse them later without regenerating.
- **Prefer GPU brute force for one-off unique SSIDs** — the precompute overhead only pays off across many captures of the same name.

## Security Considerations

- **The single best defense is a non-default, unique SSID** — it makes precomputed tables inapplicable and forces attackers into slow per-target computation. Combine with a long, high-entropy passphrase that no wordlist contains.
- Default-SSID networks are the ideal targets for precomputed tables; changing the SSID is a free, high-value hardening step.
- Precomputation does not weaken WPA's KDF — it only amortizes the cost. A passphrase outside the wordlist is still safe, which is why entropy beats everything.
- WPA3-SAE removes the offline-crackable primitive entirely and cannot be attacked this way; see [WPA3-and-PMKID-Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/WPA3-and-PMKID-Attacks.md).

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| Table produces no hits on a valid handshake | The table's ESSID does not match the capture's — the salt must be identical |
| genpmk / airolib-ng is extremely slow | Expected — this is the one-time PBKDF2 cost; run it once and reuse the table |
| Precomputed table is enormous on disk | Each entry stores a 32-byte PMK per passphrase; trim the wordlist or store per-ESSID tables selectively |
| airolib-ng `--batch` never finishes | Large wordlist × PBKDF2 is CPU-heavy; check `--stats` for progress or reduce the wordlist |
| Reusing a table on a new network fails | Different SSID = different salt = new table required; there is no universal WPA rainbow table |

## References

- cowpatty / genpmk (Joshua Wright): <https://github.com/joswr1ght/cowpatty>
- aircrack-ng airolib-ng: <https://www.aircrack-ng.org/doku.php?id=airolib-ng>
- Church of WiFi WPA-PSK hash tables (precomputed common-SSID tables) — historical reference
- IEEE 802.11i — PMK / PBKDF2-HMAC-SHA1 key derivation

## Related
- [Cowpatty & Hash-Table Attacks](Readme.md) — parent module index
- [Cowpatty](Cowpatty.md) — consumes genpmk tables with `-d` for instant lookups
- [Hashcat-WPA-WPA2-Cracking](Hashcat-WPA-WPA2-Cracking.md) — GPU brute-force alternative, better for unique SSIDs
- [hcxpcapngtool](../Advanced-WPA-TKIP-and-WPA3-Attacks/hcxpcapngtool.md) — converts captures for the cracking step
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — the overall capture-and-crack workflow
- [WPA3-and-PMKID-Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/WPA3-and-PMKID-Attacks.md) — why SAE defeats offline precomputation entirely
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — provides airolib-ng and cracks from precomputed databases
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — captures the handshakes these tables crack
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — where WPA/WPA2-PSK and its KDF fit
