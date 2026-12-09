# Wireless Security Measures and Bypass

Part of the [Wireless Security Measures & Bypass](Readme.md) module, this note surveys the "security" measures commonly deployed on Wi-Fi networks — MAC filtering, hidden SSIDs, WPS, client isolation, weak pre-shared keys, and WEP — and explains why most of them are obscurity rather than security, with pointers to the specific bypass techniques.

## Overview

Many wireless networks layer on controls that *feel* protective but do little against a determined attacker with a monitor-mode adapter. Because 802.11 broadcasts frames over the air, anything transmitted — MAC addresses, SSIDs in probe/association exchanges, WPS handshakes — is observable, and most of these "measures" only raise the effort marginally. This note maps each measure to its weakness and the note that covers the bypass in depth. The genuine controls are strong encryption (WPA2-AES / WPA3), a high-entropy passphrase, and Protected Management Frames.

---

## Theory

Security measures fall into two buckets:

- **Obscurity controls** hide information but do not prevent access once the information is observed (hidden SSID, MAC filtering). They fail because the information is transmitted in the clear.
- **Weak or broken cryptographic controls** attempt real protection but use flawed algorithms or weak inputs (WEP, WPS PIN, short PSKs). They fail to cryptanalysis, brute force, or protocol design bugs.

Defence-in-depth is valid, but stacking obscurity on top of a broken cipher does not add meaningful strength. The security of a modern Wi-Fi network rests almost entirely on the strength of its encryption and passphrase.

---

## How It Works

The table summarises each measure, its intended purpose, why it fails, and the bypass note.

| Measure | Intended purpose | Why it fails | Bypass technique |
|---|---|---|---|
| MAC address filtering | Allow only known devices | MACs are sent in cleartext and easily spoofed | [MAC-Address-Filtering-and-Spoofing](MAC-Address-Filtering-and-Spoofing.md) |
| Hidden SSID (cloaking) | Hide the network name | SSID leaks in probe/association frames | [Hidden-SSID-and-Network-Cloaking](Hidden-SSID-and-Network-Cloaking.md) |
| WPS (PIN / push-button) | Easy secure onboarding | 8-digit PIN brute forces in hours; Pixie-Dust offline | [Wi-Fi-Protected-Setup(WPS)](../WPA-WPA2-Cracking/Wi-Fi-Protected-Setup(WPS).md) |
| Client isolation (AP isolation) | Stop client-to-client traffic | Attacker can still reach the AP/gateway and target the client via the AP | Rogue AP / Caffe-Latte style client attacks |
| Weak PSK | Encrypt traffic | Short/dictionary passphrases fall to offline cracking | [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) |
| WEP encryption | Encrypt traffic | RC4 + CRC-32 broken; key recovered from IVs | [WEP-Cracking](../WEP-Cracking-Techniques/WEP-Cracking.md) |

---

## Commands

Baseline reconnaissance that exposes most of these measures at once:

```bash
airmon-ng start wlan0
airodump-ng wlan0mon
```

From the airodump-ng output you can already read:

- Connected client MACs (defeats MAC filtering) — see the `STATION` column
- Cloaked networks shown as `<length: N>` until the SSID leaks
- Encryption type (`OPN` / `WEP` / `WPA2` / `WPA3`) in the `ENC` column
- WPS status via a dedicated scanner:

```bash
wash -i wlan0mon
```

Each specific bypass is covered in its linked note; this note is the map, not the manual.

---

## Example / Lab Walkthrough

A single airodump-ng sweep against a small office reveals how thin these measures are:

```bash
airodump-ng --band abg wlan0mon
```

```text
BSSID              PWR  ENC   ESSID
50:D4:F7:47:82:46  -42  WEP   OfficeNet          # broken cipher
AA:BB:CC:11:22:33  -55  WPA2  <length:  0>       # hidden SSID
DE:AD:BE:EF:00:01  -60  WPA2  GuestWiFi          # WPS enabled (via wash)

BSSID              STATION            # MAC-filter allowlist candidates
50:D4:F7:47:82:46  5E:99:CF:4B:85:5C
```

In minutes an attacker has: the "allowed" client MAC to spoof, a cloaked SSID to unmask with a deauth, a WEP AP to crack, and a WPS AP to brute force — none of which required breaking the passphrase directly.

---

## Best Practices

For defenders, prioritise the controls that actually work:

- Use **WPA3-SAE**, or WPA2-AES (CCMP) at minimum; never WEP or WPA-TKIP.
- Choose a **long, random passphrase** (15+ chars) that resists dictionary and offline attacks.
- **Disable WPS** entirely.
- Enable **802.11w Protected Management Frames** to blunt deauthentication.
- Treat MAC filtering and SSID hiding as convenience/tidiness, not security — never rely on them.
- Segment guest and IoT networks; monitor with a WIDS.

---

## Security Considerations

- The recurring lesson: **obscurity is not encryption**. Anything broadcast is readable.
- A pentest report should downgrade "we hide our SSID / filter MACs" from a control to an observation and recommend real fixes.
- **Detection (blue team):** a WIDS/WIPS flags the tell-tale signs of these bypasses — bursts of deauthentication frames, duplicate MAC addresses appearing on two radios, and probe requests naming a supposedly hidden SSID. Alert on any MAC that authenticates from an unexpected location or signal profile.
- **Mitigation:** enforce WPA3-SAE / WPA2-AES with a strong PSK or 802.1X, enable 802.11w PMF, disable WPS, and segment untrusted clients — the layered cryptographic controls, not the obscurity ones, are what stop these attacks.

> **Warning:** Test only networks you are explicitly authorised to assess. Passive recon of nearby Wi-Fi can still capture third-party client data (MACs, probed SSIDs, association frames), which may carry legal and privacy obligations even when you never join the network.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| No networks in airodump-ng | Adapter not in monitor mode | `airmon-ng start wlan0`, kill NetworkManager |
| `wash` shows nothing | No WPS APs or wrong interface | Verify monitor interface, scan longer |
| Client MACs never appear | No active clients | Wait for traffic or run during business hours |
| Cloaked SSID stays hidden | No client (re)association | Deauth a client to force probe/association |

---

## References

- Aircrack-ng suite: https://www.aircrack-ng.org/
- IEEE 802.11 standard (management frames, PMF/802.11w)
- Wi-Fi Alliance WPA3 specification: https://www.wi-fi.org/

---

## Related
- [MAC-Address-Filtering-and-Spoofing](MAC-Address-Filtering-and-Spoofing.md) — bypassing MAC allowlists
- [Hidden-SSID-and-Network-Cloaking](Hidden-SSID-and-Network-Cloaking.md) — unmasking cloaked networks
- [Hidden-SSID-Discovery](../Wireless-Reconnaissance-and-Traffic-Analysis/Hidden-SSID-Discovery.md) — recon note for revealing hidden SSIDs
- [Wi-Fi-Protected-Setup(WPS)](../WPA-WPA2-Cracking/Wi-Fi-Protected-Setup(WPS).md) — WPS PIN and Pixie-Dust attacks
- [WEP-Cracking](../WEP-Cracking-Techniques/WEP-Cracking.md) — breaking legacy WEP encryption
- [Caffe-Latte-Attack](../Caffe-Latte-Attack/Caffe-Latte-Attack.md) — attacking isolated WEP clients
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — forcing re-association to leak info
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — the real cryptographic controls
