# Channel and Association Flooding

Management-frame flooding attacks from the [Wireless Denial-of-Service Attacks](Readme.md) module that exhaust access-point state tables and pollute the airspace with forged authentication, association, and beacon frames.

## Overview

**Channel and Association Flooding** is a family of 802.11 denial-of-service attacks that overwhelm access points and clients by injecting large volumes of forged management frames — **authentication requests**, **association requests**, and **beacons** — exhausting AP resources and polluting the airspace with fake networks.

Unlike [deauthentication](Deauthentication-Attacks.md), which disconnects existing clients, flooding attacks aim to **saturate** the AP's state tables and the channel itself.

---

## Theory

Every 802.11 client goes through a connection state machine:

1. **Probe** — discover networks.
2. **Authentication** — open-system or shared-key handshake.
3. **Association** — the AP allocates a state entry (Association ID) and buffers.
4. **Data** — encrypted traffic flows.

Access points maintain a **finite table** of authenticated/associated stations. Each half-open authentication or association consumes memory and CPU. By forging thousands of these requests from random spoofed MAC addresses, an attacker can:

- Fill the association table so legitimate clients are refused.

- Force the AP to spend CPU processing bogus handshakes.

- On cheaper hardware, crash or reboot the AP entirely.

**Beacon flooding** attacks the *client* side instead: broadcasting hundreds of fake SSIDs so network lists become unusable and some drivers hang or crash.

---

## How It Works

| Attack | Target | Effect |
|---|---|---|
| **Authentication Flood** | AP | Thousands of spoofed auth frames fill the auth table; AP may stop accepting new clients or reboot |
| **Association Flood** | AP | Fake association requests exhaust Association IDs / state memory |
| **Beacon Flood** | Clients / scanners | Hundreds of bogus SSIDs flood scan lists, confuse users, crash weak drivers |
| **Probe / SSID Flood** | AP + clients | Excess probe traffic increases channel load and CPU |

All rely on **spoofed, random source MAC addresses** so the AP cannot simply blocklist one attacker, and on the fact that early 802.11 management frames are **unauthenticated**.

---

## Commands

> **Warning:** `mdk4` is the maintained successor to `mdk3`. Both live in the Aircrack-ng ecosystem. These floods are **destructive** and can crash or reboot the target AP — run only against APs you are explicitly authorised to test.

- Enable monitor mode

```bash
airmon-ng start wlan0
```

- Authentication flood against a specific AP (mdk4 test mode `a`)

```bash
mdk4 wlan0mon a -a <BSSID>
```

- Association / authentication DoS with full/intelligent mode

```bash
mdk4 wlan0mon a -a <BSSID> -m
```

- Beacon flood — broadcast fake SSIDs from a wordlist (mdk4 mode `b`)

```bash
mdk4 wlan0mon b -f ssid-list.txt -s 1000
```

- Beacon flood with random SSIDs and WPA2 encryption flags

```bash
mdk4 wlan0mon b -n FakeNet -w -g -s 500
```

- Legacy mdk3 equivalents

```bash
mdk3 wlan0mon a -a <BSSID>
```

```bash
mdk3 wlan0mon b -f ssid-list.txt
```

---

## Example / Lab Walkthrough

Goal: measure how a consumer AP responds to an authentication flood.

1. Isolated lab: one target AP (BSSID `AA:BB:CC:DD:EE:FF`) on channel 6 and one legitimate client that will attempt to connect *during* the attack.

2. Start monitor mode and lock the channel.

```bash
airmon-ng start wlan0
iw dev wlan0mon set channel 6
```

3. Launch the authentication flood.

```bash
mdk4 wlan0mon a -a AA:BB:CC:DD:EE:FF -m
```

4. From the legitimate client, try to join the SSID. On a resource-limited AP it will time out, be refused, or the AP may reboot.

5. In a second terminal, demonstrate beacon flooding and watch the victim's Wi-Fi list fill with junk SSIDs.

```bash
mdk4 wlan0mon b -f ssid-list.txt -s 800
```

Expected result: legitimate association fails or is severely delayed during the flood; the client scan list is polluted with hundreds of fake networks during the beacon flood.

---

## Best Practices

- **Baseline first**: record normal association success and scan lists before flooding so impact is provable.

- Target a **single BSSID and channel**; broad floods spill onto neighbouring networks.

- Keep test windows short — floods can crash hardware, which is destructive and may fall outside scope.

- Combine with a monitor capture so the report contains frame counts, spoofed-MAC diversity, and AP behaviour.

- Beacon floods are excellent for **user-awareness** demonstrations but low value as a "real" attack; frame it accordingly.

---

## Security Considerations

- Authentication/association floods are only fully mitigated where the AP enforces **client rate-limiting** and stateful management-frame validation; **802.11w (PMF)** protects deauth/disassoc but does **not** stop auth/assoc/beacon floods, which occur *before* a protected session exists.

- Flooding is **noisy and easily detected** by any WIPS — it is a demonstrable availability finding, not a stealthy one.

- Random-MAC spoofing means blocklisting is ineffective; defence relies on detection, rate limits, and resilient AP firmware.

- As with all DoS, obtain explicit written authorization; crashing an AP can disrupt out-of-scope business functions.

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| AP unaffected by auth flood | Enterprise AP with rate limiting | Expected on hardened gear; document as a positive control |
| `mdk4` injection errors | Adapter lacks injection / wrong mode | Verify with `aireplay-ng --test`; use a supported chipset |
| Beacon flood SSIDs not appearing | Client caches scans / wrong channel | Force a rescan; confirm channel with `iw dev wlan0mon info` |
| No impact on client scan | Modern OS deduplicates/rate-limits scan UI | Try an older device or scanner to show effect |

---

## References

- mdk4: https://github.com/aircrack-ng/mdk4
- Aircrack-ng suite: https://www.aircrack-ng.org/
- IEEE 802.11 — authentication and association state machine

---

## Related
- [Wireless Denial-of-Service Attacks](Readme.md)
- [Deauthentication-Attacks](Deauthentication-Attacks.md) — disconnects clients; flooding instead exhausts AP state
- [CSMA-CA-Jamming](CSMA-CA-Jamming.md) — MAC-layer channel-busy DoS
- [RF-Jamming-Attacks](RF-Jamming-Attacks.md) — physical-layer denial of service
- [Wireless-DoS-Mitigation](Wireless-DoS-Mitigation.md) — detecting and rate-limiting management-frame floods
