# KoreK Attack

Part of the [Chop-Chop & Packet Replay Attacks](Readme.md) module, the KoreK attack is a combined family of FMS-style statistical WEP key-recovery correlations, published anonymously in 2004, that improved on the original FMS attack and remains aircrack-ng's fallback method (`-K`) when the modern PTW attack cannot run.

## Overview

"KoreK" is the handle of an anonymous researcher who, in 2004, published a set of **17 distinct statistical correlations** between WEP keystream bytes and key bytes. Individually each resembles the Fluhrer-Mantin-Shamir (FMS) attack; collectively they extract far more key information per IV than FMS alone, cutting the IVs needed to break WEP from roughly a million down to the low hundreds of thousands. KoreK was the state of the art until the 2007 PTW attack superseded it. In aircrack-ng, KoreK is selected with `-K` and is used automatically when the capture lacks the ARP frames that PTW requires.

- Author: "KoreK" (anonymous), 2004
- 17 combined FMS-style correlations
- Superseded by PTW (2007) but still available as `-K`
- Works on any WEP data (not just ARP), unlike PTW

---

## Theory

The FMS attack exploits the RC4 key-scheduling algorithm (KSA): for certain "weak" IVs, the first keystream byte reveals statistical information about a specific key byte. FMS only works with those weak IVs and recovers key bytes **sequentially** — each byte depends on correctly guessing the previous ones.

KoreK's contribution was to catalogue many more such correlations. Instead of FMS's single relationship, KoreK combines 17 different statistical tests (labelled A_s5_1, A_u15, A_s3, etc. in the literature), each casting a vote for a key-byte value. More correlations means:

- More key information extracted from each captured IV.
- Reduced dependence on the narrow set of FMS "weak" IVs.
- Faster convergence and lower total IV requirement than FMS.

KoreK still recovers key bytes largely sequentially and votes per byte, which is why it needs many more IVs than PTW's simultaneous, all-IV voting scheme.

| Attack | Correlations | IVs (104-bit) | Recovery |
|---|---|---|---|
| FMS (2001) | 1 | ~500,000–1,000,000 | Sequential, weak IVs |
| KoreK (2004) | 17 | ~200,000–500,000 | Sequential, more IVs used |
| PTW (2007) | Klein-based | ~40,000–85,000 | Simultaneous, all ARP IVs |

---

## How It Works

1. Capture WEP traffic and accumulate IVs (any data frames, not just ARP).
2. For each IV, aircrack-ng applies all 17 KoreK correlations, each voting for candidate key-byte values.
3. Votes accumulate per key byte; the leading candidate is chosen as aircrack-ng works through the key.
4. A "fudge factor" (`-f`) widens the search, testing lower-voted candidates when the top vote is wrong.
5. Candidate keys are verified against captured traffic; a correct decrypt ends the run.

> KoreK does not need known plaintext, so it works where PTW cannot — but it pays for that flexibility with a much larger IV requirement.

---

## Relationship to PTW

KoreK and PTW are both statistical attacks on the same RC4 KSA weakness, but they occupy different niches:

- **PTW** is faster and needs far fewer IVs, but **requires ARP frames** (known plaintext). It is aircrack-ng's default.
- **KoreK** works on **any** WEP data, so aircrack-ng falls back to it (or you force it with `-K`) when the capture has no usable ARP traffic.
- Historically, KoreK was the bridge between FMS (2001) and PTW (2007), and PTW was designed specifically to overcome KoreK's high IV demand.

In practice you rarely choose KoreK deliberately; aircrack-ng invokes it automatically when PTW is not applicable.

---

## Commands

Force the KoreK/FMS statistical attack:

```bash
aircrack-ng -K <prefix>-01.cap
```

| Flag | Meaning |
|---|---|
| `-K` | Use KoreK attack instead of PTW |
| `-f <n>` | Fudge factor — higher tries more candidates (slower, more thorough) |
| `-n <bits>` | Force key length (64/128/152/256/512) |
| `-b <BSSID>` | Target a specific AP |

Increase the fudge factor when a run fails despite ample IVs:

```bash
aircrack-ng -K -f 4 <prefix>-01.cap
```

Collect IVs first (KoreK needs many, so let injection run longer):

```bash
airodump-ng --channel <CH> --bssid <BSSID> --write <prefix> wlan0mon
aireplay-ng -1 0 -a <BSSID> -h <YOUR_MAC> wlan0mon
aireplay-ng -3 -b <BSSID> -h <YOUR_MAC> wlan0mon
```

---

## Example / Lab Walkthrough

Target `AP 50:D4:F7:47:82:46` on channel 1. Collect a large IV set, then force KoreK:

```bash
airodump-ng --channel 1 --bssid 50:D4:F7:47:82:46 --write /tmp/wep wlan0mon
aireplay-ng -1 0 -a 50:D4:F7:47:82:46 -h 58:A0:23:DD:A3:10 wlan0mon
aireplay-ng -3 -b 50:D4:F7:47:82:46 -h 58:A0:23:DD:A3:10 wlan0mon
```

Once `#Data` is well past 200,000, run:

```bash
aircrack-ng -K /tmp/wep-01.cap
```

Expected output shows Koreth-style per-byte progress:

```text
      [00:01:12] Tested 984213 keys (got 251044 IVs)

   KB    depth   byte(vote)
    0    0/  1   1A(  38400) 2F(  25600) ...
    1    0/  2   2B(  33280) 90(  22016) ...
KEY FOUND! [ 1A:2B:3C:4D:5E ]
```

Note the far larger IV count and longer runtime compared with a PTW run on the same network.

---

## Best Practices

- Prefer PTW (default) whenever ARP frames are available; only use `-K` when they are not.
- Give KoreK a large IV pool — it needs several times more than PTW.
- Raise `-f` gradually (2, 4, 8) if a run fails despite sufficient IVs, at the cost of speed.
- Keep aircrack-ng running against the live capture; it re-reads new IVs and retries.
- Force key length with `-n` if you know it, to narrow the search.

---

## Security Considerations

- KoreK, like FMS and PTW, proves WEP's RC4 key schedule leaks the static key through ordinary traffic — WEP is irreparable.
- The cracking stage is passive; only the traffic injection feeding it is detectable.
- Only run against networks you are explicitly authorised to test.
- Mitigation is protocol replacement: WPA2-AES (CCMP) or WPA3.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Key not found with many IVs | Fudge factor too low | Retry with `-f 4` or `-f 8` |
| Very slow run | High fudge factor | Lower `-f`, collect more IVs instead |
| Wrong key length attempted | Autodetect misjudged | Force with `-n 64` or `-n 128` |
| aircrack-ng insists on PTW | ARP present in capture | That's optimal — let PTW run; use `-K` only to compare |

---

## References

- KoreK correlations, "chopchop" and dwepcrack analysis (NetStumbler forums, 2004)
- Fluhrer, Mantin, Shamir (2001), "Weaknesses in the Key Scheduling Algorithm of RC4"
- Aircrack-ng cracking docs: https://www.aircrack-ng.org/doku.php?id=aircrack-ng

---

## Related
- [Chop-Chop & Packet Replay Attacks](Readme.md) — parent module index
- [WEP-Cracking](../WEP-Cracking-Techniques/WEP-Cracking.md) — parent WEP attack workflow
- [PTW-Attack](PTW-Attack.md) — modern attack that supersedes KoreK
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — implements KoreK as the `-K` fallback
- [Initialization-Vectors-and-IV-Collection](../WEP-Cracking-Techniques/Initialization-Vectors-and-IV-Collection.md) — supplies the many IVs KoreK needs
- [ARP-Request-Replay-Attack](ARP-Request-Replay-Attack.md) — accelerates IV collection
- [Aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — injects traffic to feed the attack
- [WEP-Encryption-Mechanism](../Wireless-Encryption-and-Authentication/WEP-Encryption-Mechanism.md) — the RC4 KSA weakness KoreK exploits
