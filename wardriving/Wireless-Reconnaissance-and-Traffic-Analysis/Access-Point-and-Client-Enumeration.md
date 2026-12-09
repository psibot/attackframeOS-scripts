# Access Point and Client Enumeration

Access point and client enumeration is the process of reading airodump-ng's two live tables to map which stations are connected to which access points and to build a prioritized target list. It is a core skill of [Wireless Reconnaissance & Traffic Analysis](Readme.md).

## Overview

A wireless survey produces two related pictures: the **access points** in range and the **client stations** talking to them. `airodump-ng` presents these as an upper AP table and a lower STATION table. Learning to read them together — associating each client to its BSSID, spotting devices that are merely probing, and recognizing unassociated stations — is the core reconnaissance skill of WiFi testing. It tells you which networks have active clients (needed to force a WPA handshake), which are idle, and which devices are leaking the names of networks they have connected to before.

## Theory

Every 802.11 device is identified by a MAC address. `airodump-ng` correlates frames to build relationships:

- **AP table** — one row per BSSID (access point), with its channel, encryption, and beacon count.
- **STATION table** — one row per client, showing which BSSID it is associated with (or `(not associated)`), its own MAC, its signal, data frame count, and any ESSIDs it is probing for.

A client with a `BSSID` value pointing at an AP is **associated** — actively using that network. A client showing `(not associated)` is in range but not connected; it may still be broadcasting **probe requests** naming networks it remembers, which leaks the client's network history and enables Evil Twin / Karma attacks.

## How It Works

1. In monitor mode, `airodump-ng` captures management and data frames on the channel(s) it is watching.
2. Beacons and probe responses populate the AP table.
3. Data frames and association frames reveal client-to-AP relationships, filling the STATION table.
4. Probe requests from clients populate the `PROBE` column, exposing remembered network names.
5. The `#Data` and `#/s` columns show traffic volume, indicating which links are active enough to yield a handshake.

## Commands

### Live enumeration of all APs and clients

```bash
sudo airodump-ng wlan0mon
```

### Focus on one AP and its clients, saving output

```bash
sudo airodump-ng -c 6 --bssid 11:22:33:44:55:66 -w capture wlan0mon
```

- `-c 6` — lock to channel 6 (stops hopping so no client is missed)
- `--bssid` — restrict the display to one AP
- `-w capture` — write `capture-01.csv` / `.cap` for offline parsing

### Parse the saved client list offline

```bash
grep -a "Station MAC" -A100 capture-01.csv
```

## Example / Lab Walkthrough

Enumerate clients on a specific target and identify a deauth candidate:

```bash
sudo airmon-ng check kill
sudo airmon-ng start wlan0
sudo airodump-ng -c 6 --bssid 11:22:33:44:55:66 -w capture wlan0mon
```

Sample output:

```text
 BSSID              PWR  Beacons  #Data #/s  CH  ENC   ESSID
 11:22:33:44:55:66  -40      300    412   6   6  WPA2  CorpWiFi

 BSSID              STATION            PWR   Rate    Lost  Frames  Probe
 11:22:33:44:55:66  A0:B1:C2:D3:E4:F5  -48   1e- 6     0     205
 11:22:33:44:55:66  10:20:30:40:50:60  -66   0 - 1     3      42
 (not associated)   66:77:88:99:AA:BB  -70   0 - 1     0      18   HomeNet,CoffeeShop
```

> **Tip:** The strongest-signal, highest-frame client is usually your best handshake target — it is close, active, and most likely to reassociate quickly after a directed deauth.

Reading it:

- Two clients (`A0:B1:...` and `10:20:...`) are **associated** with `CorpWiFi` — both are valid deauth targets to force a handshake.
- `A0:B1:...` has the strongest signal and most frames → best candidate.
- `66:77:88:...` is **not associated** but is probing for `HomeNet` and `CoffeeShop` → an Evil Twin / Karma opportunity and a privacy leak.

Build a target list from this: BSSID `11:22:33:44:55:66` on channel 6, client `A0:B1:C2:D3:E4:F5` for handshake capture.

## Best Practices

- Lock the channel (`-c`) before enumerating clients — while hopping you will miss the brief association frames that reveal relationships (see [Channel-Hopping](Channel-Hopping.md)).
- Let the capture run for a few minutes; clients that are idle only reveal themselves when they transmit.
- Record each associated STATION MAC — you need it to target a directed deauth rather than a broadcast one.
- Note probing clients separately; they feed Evil Twin and rogue-AP planning.
- Save with `-w` so you can parse the CSV client list after moving on.

## Security Considerations

- Enumeration itself is passive, but the deauth attacks it enables are disruptive — only enumerate and target networks you are explicitly authorized to test.
- Probe requests reveal a person's location history (home, workplace, cafe SSIDs); handle this data as sensitive PII.
- MAC randomization on modern phones means a probing client's MAC may change between scans — do not rely on it as a stable identifier.

**Detection (blue team)**

- Passive enumeration emits no frames, so it is effectively undetectable on its own; monitor instead for the follow-on activity (deauth floods, rogue APs) that recon precedes.
- A [WIDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) can flag adapters that briefly transmit while probing or associating, and correlate spikes in management-frame volume around a survey.
- Watch for unexpected clients dwelling on a channel or unknown BSSIDs appearing near sensitive areas.

**Mitigation**

- Disable SSID broadcast only as defense-in-depth — it does not stop enumeration (see [Hidden-SSID-Discovery](Hidden-SSID-Discovery.md)) but reduces casual exposure.
- Enforce management frame protection (802.11w / PMF) so the deauth attacks this recon feeds cannot force clients to reassociate.
- Deploy a WIDS and enterprise authentication (802.1X/EAP) so a captured handshake is not directly crackable.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| STATION table stays empty | Channel hopping — lock with `-c`; or the network is genuinely idle |
| Client shows `(not associated)` only | It is probing, not connected — no handshake available from it |
| No `PROBE` names appear | Clients using randomized MAC / directed probing — normal on modern OSes |
| Client visible but no `#Data` | Idle link — deauth to trigger reconnection traffic |
| Wrong clients shown | `--bssid` filter missing — add it to isolate one AP |

## References

- Aircrack-ng airodump-ng documentation: https://www.aircrack-ng.org/doku.php?id=airodump-ng
- Aircrack-ng airodump-ng output field reference: https://www.aircrack-ng.org/doku.php?id=airodump-ng#usage_tips
- 802.11 frame types overview: https://en.wikipedia.org/wiki/IEEE_802.11
- Wireshark 802.11 (WLAN) capture setup: https://wiki.wireshark.org/CaptureSetup/WLAN

## Related

- [Airodump-ng](Airodump-ng.md) — the tool that produces the AP and STATION tables
- [Access-Point-Identification](../Wireless-Security-Measures-and-Bypass/Access-Point-Identification.md) — fingerprinting the APs listed here
- [Signal-Strength-Analysis](Signal-Strength-Analysis.md) — using PWR to pick the best client target
- [Channel-Hopping](Channel-Hopping.md) — why locking the channel matters for client capture
- [Hidden-SSID-Discovery](Hidden-SSID-Discovery.md) — using probes and associations to reveal names
- [Monitor-Mode-Activation](../Wireless-Network-Cards-and-Adapters/Monitor-Mode-Activation.md) — prerequisite capture mode
- [Wireless-Reconnaissance-Methodology](Wireless-Reconnaissance-Methodology.md) — enumeration's place in the workflow
- [Wireless Reconnaissance & Traffic Analysis](Readme.md) — parent module index
