# WPA Encryption (TKIP)

Part of the [Wireless Encryption & Authentication](Readme.md) module. Wi-Fi Protected Access (WPA) with the Temporal Key Integrity Protocol (TKIP) was an interim 2003 upgrade designed to fix WEP's worst flaws while running on existing WEP-era hardware.

## Overview

When WEP collapsed, the Wi-Fi Alliance could not wait for new silicon, so WPA/TKIP was engineered as a **firmware-upgradable bridge**: it still uses the RC4 cipher (so old radios could run it) but wraps RC4 in defenses that neutralize WEP's specific attacks. TKIP was standardized inside IEEE 802.11i as a transitional option and is now **deprecated**.

- TKIP reuses RC4 but adds **per-packet key mixing**, a **48-bit sequence counter (TSC)**, and a real **message integrity code (Michael MIC)**.
- It was always meant to be temporary — the same 802.11i work delivered the permanent solution, CCMP/AES.
- Modern devices should run WPA2/WPA3 with AES-CCMP; TKIP is disabled by default on current hardware and its presence caps the link to legacy 802.11g speeds.

> Warning: TKIP is deprecated and vulnerable (Beck-Tews / Michael reset attacks). Do not deploy it. Enabling TKIP also disables 802.11n/ac high-throughput rates.

## Theory

TKIP keeps RC4 but eliminates every design decision that made WEP breakable: the tiny reused IV, the linear ICV, and the direct exposure of key bytes.

### Per-packet key mixing

WEP fed RC4 the raw `IV || key`, which leaked key bytes. TKIP instead runs a **two-phase key-mixing function** that combines the Temporal Key, the transmitter's MAC address, and the sequence counter to derive a unique **per-packet RC4 key**:

```text
Phase 1: TTAK = Mix1(Temporal_Key, Transmitter_MAC, TSC[47..16])
Phase 2: RC4_key = Mix2(TTAK, Temporal_Key, TSC[15..0])
```

Because the MAC address is mixed in, two stations sharing the same temporal key still produce different keystreams, and the output no longer correlates with the base key — defeating the FMS/PTW class of attacks.

### 48-bit TKIP Sequence Counter (TSC)

WEP's 24-bit IV wrapped in hours and had no replay protection. TKIP replaces it with a **48-bit TSC** that increments on every packet and is used both as replay protection and as input to the key mixer:

- The receiver tracks the expected TSC and **drops any frame whose TSC is out of order or reused**, stopping replay attacks.
- At 48 bits the counter effectively never wraps within a key's lifetime.

### Michael MIC

WEP's CRC-32 ICV was linear and forgeable. TKIP adds a keyed **Message Integrity Code called Michael**, computed over the source/destination addresses and payload, to detect tampering. Michael is deliberately lightweight so it could run on weak legacy CPUs, which is also its weakness — it provides only ~20 bits of effective security. To compensate, TKIP includes **MIC countermeasures**: if two Michael failures occur within 60 seconds, the AP shuts the link down, rekeys, and pauses for 60 seconds.

### Key rotation

TKIP derives fresh Temporal Keys from the [4-Way Handshake](Four-Way-Handshake-Process.md) and rotates group/temporal keys periodically, so no single key protects an unlimited amount of traffic — unlike WEP's static key.

## How It Works

Sending a TKIP-protected frame combines all four mechanisms in sequence.

1. **Derive keys.** The 4-Way Handshake produces the Pairwise Transient Key (PTK); the Temporal Key portion feeds TKIP.
2. **Compute the MIC.** `MIC = Michael(MIC_key, SA || DA || priority || payload)` is appended to the plaintext.
3. **Advance the TSC.** The 48-bit sequence counter increments for this frame.
4. **Mix the per-packet key.** Phase 1 + Phase 2 mixing produce a unique RC4 key from the Temporal Key, transmitter MAC, and TSC.
5. **Encrypt.** RC4 encrypts `payload || MIC || ICV` (a WEP-style CRC-32 ICV is retained underneath for backward compatibility with the hardware).
6. **Transmit.** The TSC travels in a WEP-compatible IV/extended-IV field so legacy radios accept the frame format.

On receipt the station checks the TSC for replay, decrypts, verifies the ICV, then verifies the Michael MIC — invoking countermeasures if MIC checks fail.

### Why it was a bridge fix, and its weaknesses

- **Bridge, by design:** Retaining RC4 let vendors ship TKIP as a firmware update to WEP hardware, buying time until AES-capable chips shipped.
- **Beck-Tews attack (2008):** Building on WEP's chop-chop, an attacker against a QoS-enabled network can recover the Michael MIC key and the keystream for short packets (like ARP), allowing injection of a handful of forged frames — without recovering the full session key.
- **Michael is weak:** The MIC's low security margin is only patched over by the 60-second countermeasure lockout, which itself becomes a denial-of-service vector (two forged bad-MIC frames take the network down for a minute).
- **Still RC4:** TKIP inherits RC4's underlying statistical biases; it fixed WEP's key exposure but did not modernize the cipher.
- **Performance cap:** 802.11n/ac forbid high-throughput rates over TKIP, so a TKIP network is stuck at ~54 Mbps.

## Commands

TKIP shares the same capture-and-crack workflow as WPA2-PSK because both authenticate via the 4-Way Handshake.

```bash
# Enable monitor mode
sudo airmon-ng start wlan0

# Identify the cipher in use (look for TKIP vs CCMP in the ENC/CIPHER columns)
sudo airodump-ng wlan0mon

# Capture the 4-Way Handshake for the target network
sudo airodump-ng -c 6 --bssid AA:BB:CC:DD:EE:FF -w wpa_tkip wlan0mon

# Force a client to reconnect so the handshake is captured
sudo aireplay-ng -0 3 -a AA:BB:CC:DD:EE:FF -c 11:22:33:44:55:66 wlan0mon

# Crack the PSK offline with a wordlist
aircrack-ng -w rockyou.txt -b AA:BB:CC:DD:EE:FF wpa_tkip-01.cap
```

> Note: TKIP's own protocol weaknesses (Beck-Tews) let you inject a few forged packets, but they do **not** recover the passphrase. Recovering the PSK still relies on capturing the handshake and cracking it offline, exactly as with WPA2.

## Example / Lab Walkthrough

Fingerprinting and cracking a WPA/TKIP-PSK network you own.

1. **Confirm the cipher.** In `airodump-ng`, a WPA/TKIP AP shows `WPA` under ENC and `TKIP` under CIPHER (WPA2-AES shows `WPA2`/`CCMP`). Seeing TKIP is itself an audit finding.
2. **Capture the handshake.** Lock onto the channel/BSSID and write to disk: `sudo airodump-ng -c <ch> --bssid <bssid> -w wpa_tkip wlan0mon`.
3. **Trigger a reconnect.** A brief targeted deauth (`aireplay-ng -0 3 -a <bssid> -c <client>`) makes a client redo the 4-Way Handshake. Watch for `WPA handshake:` in the airodump header.
4. **Crack offline.** `aircrack-ng -w rockyou.txt -b <bssid> wpa_tkip-01.cap`. A weak PSK falls quickly; a strong one resists.
5. **Report.** Recommend switching the AP from WPA/TKIP to WPA2-CCMP or WPA3, both for security and to restore 802.11n/ac throughput.

## Best Practices

- **Set the cipher to AES-CCMP only.** Avoid mixed "WPA/WPA2 TKIP+AES" modes, which keep TKIP alive and can drag the whole BSS to legacy rates.
- **Prefer WPA2 or WPA3** over WPA for all new deployments.
- **Use a long, high-entropy passphrase** (a random 20+ character phrase) — TKIP's fixes do nothing against a guessable PSK.
- **Flag TKIP in audits** as a moderate finding: it signals legacy hardware, weak integrity, and throughput limits.
- **Enable Protected Management Frames (802.11w)** where supported to blunt deauth-driven handshake capture.

## Security Considerations

- TKIP raised the bar over WEP but is **not a modern control**; treat any TKIP network as legacy and prioritize migration.
- The MIC countermeasure lockout is a built-in **denial-of-service surface** — an attacker can knock a TKIP network offline in 60-second windows with two forged frames.
- The **PSK is the weakest link**: capture-and-offline-crack applies identically to WPA/TKIP and WPA2/CCMP, so passphrase strength dominates real-world risk.
- Only test networks you own or are authorized to assess.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| No `WPA handshake` line appears | No client reconnected during capture | Send a short targeted deauth; wait for a natural reconnect |
| CIPHER shows CCMP not TKIP | AP is actually WPA2-AES | Confirm target; TKIP-specific attacks don't apply |
| `aircrack-ng` exhausts wordlist with no key | PSK not in list / strong passphrase | Use a larger or targeted wordlist; consider hashcat with rules |
| Repeated MIC-failure disconnects on a real net | Countermeasure lockout triggered | Expected TKIP behavior; indicates tampering or a DoS attempt |
| Link stuck at 54 Mbps | TKIP disables 802.11n/ac rates | Switch AP to AES-CCMP to unlock high throughput |

## References

- IEEE 802.11i-2004 — defines TKIP and CCMP.
- Beck, Tews (2008) — "Practical Attacks Against WEP and WPA."
- Wi-Fi Alliance — WPA transitional certification notes.
- Aircrack-ng documentation — https://www.aircrack-ng.org/

## Related

- [Wireless Encryption & Authentication](Readme.md) — module index for this topic
- [WiFi Encryption Protocols](WiFi-Encryption-Protocols.md) — WPA/TKIP in the WEP→WPA3 timeline
- [WEP Encryption Mechanism](WEP-Encryption-Mechanism.md) — the broken scheme TKIP was built to replace
- [WPA2 Encryption (AES-CCMP)](WPA2-Encryption-AES-CCMP.md) — the permanent successor to TKIP
- [Four-Way Handshake Process](Four-Way-Handshake-Process.md) — how TKIP's temporal keys are derived
- [WPA and WPA2 Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — capturing and cracking the PSK
