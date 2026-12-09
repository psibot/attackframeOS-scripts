# PTW Attack

Part of the [Chop-Chop & Packet Replay Attacks](Readme.md) module. The PTW attack (Pyshkin, Tews, Weinmann) is the modern statistical WEP key-recovery method — the default engine in aircrack-ng — that recovers a WEP key from far fewer IVs than the older FMS and KoreK attacks by extracting information from every captured ARP packet.

## Overview

Published in 2007 by Erik Tews, Ralf-Philipp Weinmann, and Andrei Pyshkin, PTW dramatically lowered the number of IVs needed to break WEP. Where FMS and KoreK depend on a limited set of "weak" IVs, PTW draws a small amount of key-byte information from **almost every** intercepted packet. It relies on ARP request/response frames because their plaintext first bytes are known (the fixed LLC/SNAP and ARP headers), giving the algorithm reliable known-plaintext to work from. In aircrack-ng, PTW is the default (`-z`) and typically recovers a 104-bit key from roughly 40,000–85,000 IVs.

- Authors: Pyshkin, Tews, Weinmann (2007)
- Default aircrack-ng attack (enabled with `-z`, on by default)
- Uses ARP packets; needs their known plaintext prefix
- Needs far fewer IVs than FMS/KoreK

---

## Theory

WEP keystreams come from `RC4(IV || K)` where `K` is the static secret key. Statistical attacks exploit the RC4 key-scheduling algorithm (KSA): given the IV (which is public) and a guess at the first keystream byte, you can bias-estimate key bytes.

PTW's advance, building on Andreas Klein's 2005 analysis of RC4, is that the correlation between keystream bytes and key bytes exists for **all** IVs, not just the FMS "weak" ones. PTW:

- Recovers key bytes **simultaneously** rather than sequentially, using a voting scheme where each captured packet casts a weighted vote for each key-byte value.
- Requires the first few plaintext bytes of each packet — satisfied by ARP frames, whose LLC/SNAP header (`AA AA 03 00 00 00 08 06`) is constant and therefore known.
- Converges once the correct key-byte values accumulate enough votes.

Because every ARP packet contributes, the IV count needed collapses by roughly an order of magnitude compared with KoreK.

| Attack | Year | IVs for 104-bit key | Basis |
|---|---|---|---|
| FMS | 2001 | ~500,000+ | Weak IVs only |
| KoreK | 2004 | ~200,000–500,000 | 17 combined correlations |
| PTW | 2007 | ~40,000–85,000 | Klein correlation, all IVs |

---

## How It Works

1. Capture WEP traffic, focusing on ARP frames (short, known-plaintext, frequently replayed).
2. aircrack-ng feeds each ARP packet's IV and ciphertext into the PTW voting scheme.
3. Each packet contributes a weighted vote toward each of the key's bytes using the Klein/PTW correlation.
4. As votes accumulate, the most-voted value for each key byte emerges as the likely key.
5. aircrack-ng verifies candidate keys against captured traffic; a correct decrypt ends the run.

> PTW needs the packets to be ARP because it requires known plaintext. If the capture lacks ARP frames, PTW cannot run and aircrack-ng falls back to KoreK/FMS.

---

## Commands

Collect IVs (ARP replay maximises ARP frames, which PTW loves):

```bash
airodump-ng --channel <CH> --bssid <BSSID> --write <prefix> wlan0mon
aireplay-ng -1 0 -a <BSSID> -h <YOUR_MAC> wlan0mon
aireplay-ng -3 -b <BSSID> -h <YOUR_MAC> wlan0mon
```

Crack with PTW (default; `-z` makes it explicit):

```bash
aircrack-ng -z <prefix>-01.cap
```

| Flag | Meaning |
|---|---|
| `-z` | Use the PTW attack (default) |
| `-b <BSSID>` | Target a specific AP in a multi-AP capture |
| (none) | PTW runs automatically when ARP IVs are present |

Force the older statistical attack instead (for comparison):

```bash
aircrack-ng -K <prefix>-01.cap
```

---

## Example / Lab Walkthrough

Target `AP 50:D4:F7:47:82:46` on channel 1, attacker MAC `58:A0:23:DD:A3:10`.

```bash
airodump-ng --channel 1 --bssid 50:D4:F7:47:82:46 --write /tmp/wep wlan0mon
aireplay-ng -1 0 -a 50:D4:F7:47:82:46 -h 58:A0:23:DD:A3:10 wlan0mon
aireplay-ng -3 -b 50:D4:F7:47:82:46 -h 58:A0:23:DD:A3:10 wlan0mon
```

Once `#Data` passes ~40,000, crack with PTW:

```bash
aircrack-ng -z /tmp/wep-01.cap
```

Expected output:

```text
                 Aircrack-ng 1.7
      [00:00:03] Tested 1514 keys (got 42391 IVs)
KEY FOUND! [ 1A:2B:3C:4D:5E ]
      Decrypted correctly: 100%
```

Note the low IV count and few-second runtime — the hallmark of PTW.

---

## Best Practices

- Maximise ARP frames via ARP replay ([ARP-Request-Replay-Attack](ARP-Request-Replay-Attack.md)); PTW efficiency scales with ARP volume.
- Let aircrack-ng run against the live `.cap` while collection continues — it re-reads new IVs and retries automatically.
- If PTW stalls, keep collecting rather than switching attacks; it converges once the threshold is met.
- Use `-z` explicitly in scripts/documentation to make the attack choice unambiguous.
- Fall back to `-K` (KoreK) only when the capture has non-ARP data and PTW refuses to run.

---

## Security Considerations

- PTW made WEP breakable in minutes on any active network — it is the definitive proof WEP must never be used.
- The attack is passive at the cracking stage; only the ARP replay that feeds it is visible to a WIDS.
- Run only against networks you are explicitly authorised to test.
- Mitigation is protocol replacement: WPA2-AES (CCMP) or WPA3. There is no WEP configuration that resists PTW.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `An ARP packet is required` / PTW won't run | No ARP frames in capture | Run ARP replay, or crack with `-K` |
| Key not found at expected IV count | Unlucky sample | Collect more IVs and retry |
| aircrack-ng picks KoreK automatically | Capture lacks ARP | Generate ARP via replay or forged packet |
| Slow convergence | Too few packets per second | Increase injection rate with `-3` |

---

## References

- Tews, Weinmann, Pyshkin (2007), "Breaking 104 bit WEP in less than 60 seconds"
- Klein (2005), "Attacks on the RC4 stream cipher"
- Aircrack-ng cracking docs: https://www.aircrack-ng.org/doku.php?id=aircrack-ng

---

## Related
- [Chop-Chop & Packet Replay Attacks](Readme.md) — parent module index
- [WEP-Cracking](../WEP-Cracking-Techniques/WEP-Cracking.md) — parent WEP attack workflow
- [KoreK-Attack](KoreK-Attack.md) — older statistical attack PTW supersedes
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — implements PTW as its default engine
- [Initialization-Vectors-and-IV-Collection](../WEP-Cracking-Techniques/Initialization-Vectors-and-IV-Collection.md) — supplies the IVs PTW consumes
- [ARP-Request-Replay-Attack](ARP-Request-Replay-Attack.md) — generates the ARP frames PTW needs
- [Aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — injects traffic to feed the attack
- [WEP-Encryption-Mechanism](../Wireless-Encryption-and-Authentication/WEP-Encryption-Mechanism.md) — the RC4 KSA weakness PTW exploits
