# CSMA/CA Jamming

A protocol-layer denial-of-service attack from the [Wireless Denial-of-Service Attacks](Readme.md) module that starves a WiFi channel by abusing the 802.11 medium-access rules rather than raw radio noise.

## Overview

**CSMA/CA Jamming** is a **protocol-aware** denial-of-service technique that abuses the 802.11 medium-access rules — Carrier Sense Multiple Access with Collision Avoidance — to make every legitimate device believe the channel is permanently busy, without ever emitting raw radio noise.

Instead of overpowering the spectrum like [RF jamming](RF-Jamming-Attacks.md), it sends *valid, well-formed* control frames that cause well-behaved clients to defer transmission indefinitely.

---

## Theory

Wi-Fi is a **polite, cooperative** protocol. Before transmitting, a station must sense the medium is free using two mechanisms:

- **Physical carrier sense** — the radio's Clear Channel Assessment (CCA) checks for energy on the channel.

- **Virtual carrier sense** — every station tracks a **Network Allocation Vector (NAV)**, a countdown timer set from the **Duration** field of received frames. While the NAV is non-zero, the station must stay silent.

The NAV is the weak point. Frames such as **RTS (Request To Send)** and **CTS (Clear To Send)** carry a Duration value that reserves the medium for an upcoming exchange. Any station that hears them updates its NAV and backs off — even if the exchange is fake.

---

## How It Works

An attacker abuses the virtual carrier sense to force continuous deferral:

- **CTS flooding** — Broadcast a stream of CTS frames, each with a large Duration value (up to 32,767 µs). Every station in range sets its NAV and stays silent for the reserved window; repeat frames just before the timer expires and the channel is effectively locked.

- **RTS flooding / NAV inflation** — Send RTS frames with maximal Duration fields, inflating everyone's NAV without any real data ever following.

- **Duration-field abuse** — Any frame type with an oversized Duration value extends the NAV of listeners; a sustained stream of them monopolises the channel.

- **Quiet-element / power-save abuse** — Advanced variants forge management elements that instruct clients to pause transmission.

The result mimics a fully-loaded channel: throughput drops to near zero, yet a spectrum analyser shows only sparse, valid frames — making this far stealthier than raw jamming and independent of encryption.

---

## Commands

> **Warning:** `mdk4` (successor to `mdk3`) is the standard tool for protocol-layer stress testing. NAV/channel-busy attacks affect **every** device in radio range and are destructive to availability — run them only on a single, scoped channel against networks you have **explicit written authorization** to test.

- Put the adapter into monitor mode

```bash
airmon-ng start wlan0
```

- CTS/RTS-style channel-busy attack (mdk4 test mode `x`)

```bash
mdk4 wlan0mon x -h
```

- Continuously occupy a channel using packet injection with a large Duration

```bash
mdk4 wlan0mon x -n 60
```

- Legacy mdk3 equivalent (channel-busy / stress)

```bash
mdk3 wlan0mon x
```

- Craft a custom CTS-to-self frame with a maximal Duration (Scapy)

```bash
python3 -c "from scapy.all import *; sendp(RadioTap()/Dot11(type=1,subtype=12,addr1='ff:ff:ff:ff:ff:ff',ID=32767), iface='wlan0mon', loop=1, inter=0.001)"
```

---

## Example / Lab Walkthrough

Goal: demonstrate that valid control frames can starve a channel, and measure the impact.

1. Build an isolated lab: one AP on channel 6, one client running a continuous `iperf3` throughput test against the AP.

2. Baseline the throughput (for example 200 Mbps) and confirm stable ping latency.

3. From a third machine with a monitor-mode adapter locked to channel 6, launch the NAV-inflation attack.

```bash
airmon-ng start wlan0
iw dev wlan0mon set channel 6
mdk4 wlan0mon x -n 30
```

4. Observe the client: `iperf3` throughput collapses toward zero and ping latency spikes, even though the client never disassociates.

5. Capture in Wireshark and filter on `wlan.fc.type == 1` — you will see a dense stream of CTS/RTS frames with inflated `wlan.duration` values.

Expected result: near-total loss of usable bandwidth with clients still "connected", and no elevated RF noise floor — distinguishing it from physical jamming.

---

## Best Practices

- Prefer this over RF jamming when a rules-of-engagement item calls for demonstrating **availability impact**: it is targeted to one channel, uses standard hardware, and stops the instant you stop injecting.

- Scope it tightly to a **single channel and test window**; NAV attacks affect *every* device in radio range, including out-of-scope neighbours.

- Pair captured evidence (Wireshark Duration-field screenshots) with throughput graphs to make the finding concrete in the report.

- Coordinate with the [blue team](Wireless-DoS-Mitigation.md) so monitoring is in place to validate detection.

---

## Security Considerations

- CSMA/CA jamming is **not stopped by encryption or 802.11w (PMF)** — control frames like CTS/RTS are unauthenticated by design, so WPA2, WPA3, and PMF offer no protection at the MAC layer.

- It affects all co-channel devices indiscriminately; treat it with the same care as any DoS and only run it with explicit written authorization.

- Because emitted frames are valid, it can evade naive intrusion-detection rules that only look for malformed or deauth traffic.

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| No throughput impact | Attack channel differs from AP channel | Lock the monitor interface with `iw dev wlan0mon set channel <CH>` |
| `mdk4` reports injection failure | Adapter lacks injection support | Test with `aireplay-ng --test wlan0mon`; use a supported chipset |
| Impact stops after seconds | Rate too low, NAV expires between frames | Increase injection rate / lower inter-frame delay |
| Clients disconnect instead of stalling | Wrong test mode (running a deauth) | Confirm you are in CTS/NAV mode, not `d` (deauth) |

---

## References

- IEEE 802.11 — Virtual Carrier Sense, NAV, RTS/CTS, and the Duration/ID field
- mdk4 documentation: https://github.com/aircrack-ng/mdk4
- Aircrack-ng suite: https://www.aircrack-ng.org/

---

## Related
- [Wireless Denial-of-Service Attacks](Readme.md)
- [RF-Jamming-Attacks](RF-Jamming-Attacks.md) — physical-layer jamming; CSMA/CA jamming is its protocol-layer, stealthier cousin
- [Channel-and-Association-Flooding](Channel-and-Association-Flooding.md) — management-frame flooding with mdk4/mdk3
- [Deauthentication-Attacks](Deauthentication-Attacks.md) — another 802.11 management-frame DoS
- [Wireless-DoS-Mitigation](Wireless-DoS-Mitigation.md) — detection and defence for MAC-layer DoS
