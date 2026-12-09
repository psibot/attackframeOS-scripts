# Wireless Reconnaissance Methodology

Wireless reconnaissance is the structured passive→active workflow of discovering access points and clients, mapping channels and bands, identifying encryption and authentication, fingerprinting targets, and choosing an attack — the essential first phase of any WiFi engagement.

## Overview

Before any attack against a wireless network, you must build a picture of the RF environment: what networks exist, who is connected, on which channels and bands, and how each is protected. Reconnaissance moves from **passive** listening (undetectable, gathers most of the intelligence) to **active** probing (scans, deauths — faster but observable). Getting this phase right means every later step targets the correct BSSID, channel, and encryption, avoiding wasted effort and needless disruption.

> Note: Spend most of your time passive. Active steps like deauthentication are surgical tools used only when passive capture cannot get what you need (e.g. a WPA handshake).

## Theory

Wireless recon rests on how 802.11 broadcasts information:

- **Beacons** are transmitted continuously by APs, advertising BSSID, channel, supported rates, and an RSN information element describing encryption — so most AP intelligence is free to a passive listener.
- **Probe requests/responses** reveal clients and the networks they seek, including preferred-network lists useful for evil-twin selection.
- **Bands and channels**: 2.4 GHz (channels 1–14) and 5 GHz (many more channels) mean a single-radio adapter must **channel hop**, and you can miss frames on channels you are not currently listening to.
- **Encryption/auth** (Open, WEP, WPA/WPA2-PSK, WPA2-Enterprise, WPA3) dictates which attack is even applicable.

## How It Works

The methodology is a repeatable pipeline:

1. **Prepare the adapter** — enable monitor mode and confirm the regulatory domain so all legal channels/bands are available.
2. **Passive discovery** — channel-hop across all channels, cataloguing every AP and client.
3. **Map channels and bands** — note which BSSIDs live on which channels so you can lock on later; sweep both 2.4 and 5 GHz.
4. **Identify encryption/auth** — read ENC/CIPHER/AUTH per network to classify targets (WEP, WPA2-PSK, Enterprise, WPA3, Open).
5. **Fingerprint targets** — resolve vendor OUIs, check WPS state, map client-to-AP relationships and probe lists.
6. **Choose the attack** — select the technique that matches the target's protection and your goal.

## Commands

Prepare the interface with [iw](iw-and-iwconfig.md) (or airmon-ng):

```bash
sudo airmon-ng check kill
sudo airmon-ng start wlan0
```

Passive discovery across all channels with [airodump-ng](Airodump-ng.md):

```bash
sudo airodump-ng --manufacturer --wps wlan0mon
```

Sweep each band explicitly if the adapter supports 5 GHz:

```bash
sudo airodump-ng --band a wlan0mon      # 5 GHz
sudo airodump-ng --band bg wlan0mon     # 2.4 GHz
```

Passive detection and logging with [Kismet](Kismet.md):

```bash
sudo kismet -c wlan1
```

Visualize the client/AP map with [Airgraph-ng](Airgraph-ng.md):

```bash
airgraph-ng -i dump-01.csv -g CAPR -o capr.png
airgraph-ng -i dump-01.csv -g CPG  -o cpg.png
```

Lock onto a chosen target and capture:

```bash
sudo airodump-ng -c 6 --bssid AA:BB:CC:DD:EE:FF -w target wlan0mon
```

## Example / Lab Walkthrough

Assessing a lab office network end-to-end:

1. **Prepare**: `airmon-ng check kill`, then `airmon-ng start wlan0` → `wlan0mon`.
2. **Discover**: run `airodump-ng --manufacturer --wps wlan0mon` for several minutes. Note two APs — `Corp-WiFi` (WPA2 CCMP PSK, ch 6) and a hidden network (`<length: 8>`, WPA2, ch 36).
3. **Map**: `Corp-WiFi` is 2.4 GHz ch 6 with four clients; the hidden one is 5 GHz ch 36 with one client.
4. **Classify**: both WPA2-PSK — handshake capture is the route; WPS shows "locked", so skip the PIN attack.
5. **Fingerprint**: export the CSV, run `airgraph-ng` CAPR to see `Corp-WiFi` has the most clients (easiest handshake) and CPG to read probe lists.
6. **Reveal the hidden SSID**: catch an [association request](Hidden-SSID-Discovery.md) or send a targeted deauth to force reconnection, reading the SSID from the association frame.
7. **Choose attack**: lock ch 6 on `Corp-WiFi`, deauth one client, capture the 4-way handshake, and crack offline per [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md).

## Best Practices

- Capture long enough during passive discovery — busy networks reveal more clients and probes over time.
- Always sweep both bands; a single-radio adapter defaults to 2.4 GHz and will silently miss 5 GHz networks.
- Record BSSID, channel, band, encryption, and client counts before touching anything active.
- Dedicate one adapter per band when possible to avoid channel-hop blind spots.
- Keep meticulous notes/CSVs — recon output drives the entire rest of the engagement.

## Security Considerations

- Passive discovery is undetectable, but active scans and deauths are logged by wireless IDS/IPS — stay within scope and document active steps.
- Recon captures client MAC addresses and preferred networks (PII); scope, protect, and purge this data per policy.
- Never test networks outside your written authorization; proximity alone is not permission.

> **Warning:** Deauthentication and forced-reconnection steps disrupt live clients and can capture credential material. Perform them only against in-scope BSSIDs under written authorization.

**Detection (blue team):** A [WIDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) flags the active side of recon — bursts of deauthentication/disassociation frames, sudden association-request floods, and rogue monitor-mode adapters probing multiple channels. Passive listening leaves no over-the-air trace, so defenders should assume RF beacon/probe metadata is always harvestable and focus on the observable active phase.

**Mitigation (blue team):** Enable Management Frame Protection (802.11w) to blunt deauth-driven handshake capture, deploy a WIDS/WIPS to alert on injection and rogue APs, and minimize broadcast intelligence (avoid meaningful SSIDs, disable unneeded WPS). See [Wireless-Hardening-Best-Practices](../Enterprise-Wireless-Security-and-Reporting/Wireless-Hardening-Best-Practices.md) and [Wireless-DoS-Mitigation](../Wireless-Denial-of-Service-Attacks/Wireless-DoS-Mitigation.md).

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| Only 2.4 GHz networks seen | Adapter/driver limited to 2.4 GHz, or band not swept — use `--band a` and a dual-band adapter |
| Interface won't enter monitor mode | NetworkManager interference — `sudo airmon-ng check kill` |
| Missing clients in the table | Channel-hopping too fast — lock the channel with `-c` to dwell |
| Fewer channels than expected | Wrong regulatory domain — set it with [iw reg set](iw-and-iwconfig.md) |
| Hidden SSID never resolves | No client activity — force reconnection with a targeted deauth |

## References

- Aircrack-ng documentation: https://www.aircrack-ng.org/
- Kismet documentation: https://www.kismetwireless.net/docs/
- IEEE 802.11 overview: https://en.wikipedia.org/wiki/IEEE_802.11

## Related

- [Wireless Reconnaissance & Traffic Analysis](Readme.md) — module index for this topic
- [Airodump-ng](Airodump-ng.md) — primary passive-discovery capture tool
- [Kismet](Kismet.md) — passive detector for stealthy long-term recon
- [Airgraph-ng](Airgraph-ng.md) — visualizes client/AP relationships from recon CSVs
- [iw-and-iwconfig](iw-and-iwconfig.md) — prepares the adapter (monitor mode, channel, regdomain)
- [Hidden-SSID-Discovery](Hidden-SSID-Discovery.md) — technique to resolve cloaked networks during recon
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — the attack recon typically feeds into
