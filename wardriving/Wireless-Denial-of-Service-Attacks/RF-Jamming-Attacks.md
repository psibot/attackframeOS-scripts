# RF Jamming Attacks

Part of the [Wireless Denial-of-Service Attacks](Readme.md) module — the physical-layer end of the wireless DoS spectrum, below every protocol-based defense.

## Overview

An **RF (Radio Frequency) Jamming Attack** is a **physical-layer** denial-of-service technique that disrupts wireless communication by flooding the radio spectrum with interfering energy, preventing legitimate devices from transmitting or receiving.

Unlike protocol-based attacks (such as deauthentication), jamming targets the **medium itself** — no knowledge of the target network, its clients, or its encryption is required.

---

## Theory

Wi-Fi relies on a shared, unlicensed radio medium (2.4 GHz, 5 GHz, and 6 GHz bands). Devices assume the channel is usable and back off politely when it is busy. Jamming abuses this by raising the noise floor so high that:

- The **Signal-to-Noise Ratio (SNR)** drops below the level needed to decode frames.

- Receivers cannot distinguish valid signals from interference.

- Transmitters using Clear Channel Assessment (CCA) sense the channel as permanently busy and never transmit.

Jamming is inherently **hardware-driven**. It typically requires a Software-Defined Radio (SDR) or a dedicated jamming device, not a standard Wi-Fi adapter.

---

## How It Works

There are three broad categories of RF jamming:

| Type | Description | Effectiveness | Detectability |
|---|---|---|---|
| **Constant (Noise) Jammer** | Continuously emits random noise or a carrier across the channel | High — total denial | Very high (constant energy) |
| **Constant Carrier / Tone Jammer** | Emits a single unmodulated carrier tone on the target frequency | High | High |
| **Deceptive Jammer** | Continuously transmits valid-looking frames so receivers stay in receive mode | High | Medium |
| **Random Jammer** | Alternates between jamming and sleeping to save power | Medium | Medium |
| **Reactive Jammer** | Listens for a legitimate transmission and only jams when one is detected | Very high per-packet, low energy | Low (hardest to detect) |

**Reactive jamming** is the most sophisticated: it corrupts only in-flight frames, so the channel appears mostly idle while every real packet fails its checksum.

---

## Commands

> **Warning:** RF jamming is not performed with standard Wi-Fi tooling. The commands below illustrate how an SDR *could* be misused and are shown for **detection and awareness** context only. Do not run these against any spectrum you are not licensed to occupy. Intentional jamming is a criminal offense in nearly every jurisdiction — see [Security Considerations](#security-considerations).

- Inspect the spectrum to characterise interference (legitimate use)

```bash
hackrf_sweep -f 2400:2500 -w 1000000
```

- Baseline spectrum capture for a jamming-detection baseline

```bash
rtl_power -f 2400M:2500M:1M -g 30 -i 5 -e 1h baseline.csv
```

- View a live spectrum waterfall to spot a jammer's signature

```bash
gqrx
```

---

## Example / Lab Walkthrough

A safe, legal lab focuses on **detecting** jamming, never producing it:

1. Set up an isolated Wi-Fi AP and client in an **RF-shielded enclosure** (Faraday cage/bag) so no emissions leak.

2. Capture a clean baseline with `rtl_power`, noting the normal noise floor (typically around -90 to -100 dBm).

3. Introduce a controlled, low-power interferer *inside the enclosure* (for example a bench signal generator).

4. Observe in `gqrx` how the noise floor rises and the AP's throughput collapses while association still "succeeds" — clients stay connected but pass no data.

5. Record the spectral signature (flat elevated noise floor for a constant jammer vs. bursty energy for a reactive jammer) for your detection playbook.

Expected result: the client shows full signal bars yet cannot browse — a hallmark of physical-layer jamming versus a management-frame attack.

---

## Best Practices

- **Treat jamming as out of scope** for the vast majority of engagements. It is destructive, indiscriminate, and rarely provides useful findings.

- If jamming resilience must be assessed, do it inside a **shielded/anechoic chamber** with written authorization and radio licensing.

- Prefer protocol-aware alternatives such as [CSMA/CA jamming](CSMA-CA-Jamming.md) or [deauthentication](Deauthentication-Attacks.md) when the goal is to demonstrate availability impact — they are targeted and reversible.

- Document that jamming defeats **all** Wi-Fi security controls (WPA3, PMF, 802.1X) because it operates below the protocol.

---

## Security Considerations

RF jamming is one of the most heavily **regulated and prosecuted** wireless activities:

- In the United States, operating a jammer violates the **Communications Act of 1934** and FCC rules; the FCC prohibits the marketing, sale, or use of jammers, with fines exceeding **$100,000 per device**.

- In the United Kingdom, jamming breaches the **Wireless Telegraphy Act 2006** (Ofcom).

- Most jurisdictions worldwide criminalise both **using** and **possessing** intentional jammers.

- Jamming can knock out safety-critical systems (emergency calls, medical telemetry, alarms), creating serious liability beyond the wireless assessment.

Because of this, jamming should almost never appear in a penetration-test rules-of-engagement.

---

## Troubleshooting

| Symptom | Likely Cause | Note |
|---|---|---|
| Clients stay associated but pass no traffic | Constant/reactive jamming or severe co-channel interference | Distinguish from deauth (which disconnects) |
| Interference disappears when scanning stops | Reactive jammer keyed to your transmissions | Hardest to isolate |
| Noise floor elevated on all channels | Wideband jammer or broken/leaky device | Could also be a faulty microwave/RF source |
| Only one channel affected | Narrowband tone jammer | Channel-hop to confirm |

To differentiate jamming from a management-frame attack: capture with `airodump-ng`. If you see a flood of deauth/disassoc frames it is a protocol attack; if the air is simply full of noise with no decodable frames, suspect physical-layer jamming.

---

## References

- [FCC — Jammer Enforcement](https://www.fcc.gov/general/jammer-enforcement)
- [IEEE 802.11 — Clear Channel Assessment / CCA mechanics](https://standards.ieee.org/ieee/802.11/7028/)
- [Ofcom — Wireless Telegraphy Act 2006](https://www.legislation.gov.uk/ukpga/2006/36/contents)

---

## Related
- [Wireless Denial-of-Service Attacks](Readme.md)
- [CSMA-CA-Jamming](CSMA-CA-Jamming.md) — protocol-aware jamming that abuses the MAC layer instead of raw RF
- [Deauthentication-Attacks](Deauthentication-Attacks.md) — targeted management-frame DoS, a legal alternative
- [Channel-and-Association-Flooding](Channel-and-Association-Flooding.md) — frame-flooding DoS against APs and clients
- [Wireless-DoS-Mitigation](Wireless-DoS-Mitigation.md) — detecting and defending against jamming and flooding
