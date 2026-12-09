# Client-Side Wireless Attacks

Part of the [Caffe-Latte Attack](Readme.md) module — an overview of wireless attacks that target the client device (its saved networks, probing behaviour, and trust decisions) rather than the access point, exposing users even when their real network is nowhere in range.

## Overview

Most wireless attacks people picture (WEP IV farming, WPA handshake cracking) attack the **access point**. Client-side attacks flip the target: they exploit the laptop, phone, or IoT device itself. Because clients are mobile and remember networks they have used, a client is exposed anywhere it roams — in a coffee shop, an airport, or an attacker's parking lot — long after it leaves the office. The AP need not be present, powered on, or even exist.

- Targets the **station (client)**, not the AP
- Exploits the Preferred Network List (PNL) and probe-request behaviour
- Includes Caffe-Latte, Hirte, Evil Twin, and KARMA/probe-response attacks
- Effective against roaming, disconnected, and auto-join-enabled devices

---

## Theory

A Wi-Fi client keeps a **Preferred Network List** — every SSID it has connected to and chosen to remember. To reconnect quickly it either passively waits for beacons or, more commonly, **actively probes**: it broadcasts "Is `HomeNet` here? Is `CorpWifi` here?" for the networks it knows. Two design decisions make this dangerous:

1. **Clients advertise what they trust.** Probe requests leak the SSIDs a device wants, handing an attacker a ready-made list of names to impersonate.
2. **Clients auto-join on weak proof of identity.** For open and WEP networks there is no AP authentication at all; for WPA-PSK the client will still complete enough of a handshake against a fake AP to be attacked offline. Auto-join means the user is not even asked.

Together these let an attacker impersonate a trusted network and pull the client into associating — the precondition for every attack below.

> The client carries its trust with it. Anywhere it goes, it announces the networks an attacker can pretend to be.

---

## How It Works

The attacks differ in what they do *after* the client associates, but share the same setup: sniff probes, impersonate a wanted SSID, get the client to connect.

### Caffe-Latte

Targets a **WEP** client. After the client associates to a fake WEP AP, the attacker solicits the client's gratuitous ARP, bit-flips it, and replays it to farm IVs and crack the stored WEP key — with no real AP present. See [Caffe-Latte-Attack](Caffe-Latte-Attack.md) and [Gratuitous-ARP-Generation](Gratuitous-ARP-Generation.md).

### Hirte

An extension of Caffe-Latte that also flips and routes fragmented IP packets, working against more client TCP/IP stacks. Enabled with `airbase-ng -N`.

### Evil Twin

Impersonates a **live** network (matching SSID, often stronger signal, sometimes after deauthing the real AP). The client connects to the attacker, who then runs MITM, captive-portal phishing, or credential capture. See [Fake-Access-Point(Evil-Twin-Attack)](../Wireless-MITM-and-Rogue-Access-Points/Fake-Access-Point(Evil-Twin-Attack).md).

### KARMA / probe-response

Instead of choosing one SSID, the attacker answers **every** probe request with "yes, that's me." A client probing for any saved SSID gets an affirmative and associates. Modern OSes mitigate this by probing less, but many IoT and legacy devices remain vulnerable. Enabled with `airbase-ng -P`.

---

## Commands

Sniff which clients are probing and for what:

```bash
airmon-ng start wlan0
airodump-ng wlan0mon
```

Impersonate one specific SSID (Evil Twin base / Caffe-Latte base):

```bash
airbase-ng -c <CH> -e "<TARGET_SSID>" wlan0mon
```

Answer all probe requests (KARMA-style):

```bash
airbase-ng -c <CH> -P -C 30 wlan0mon
```

| Flag | Meaning |
|---|---|
| `-e` | Impersonate one named SSID |
| `-P` | Respond to all probed SSIDs (KARMA) |
| `-C <sec>` | Re-beacon probed SSIDs every N seconds |
| `-L` | Caffe-Latte WEP client attack |
| `-N` | Hirte (cfrag) WEP client attack |

---

## Example / Lab Walkthrough

Two laptops sit in a lab, each with saved networks, both out of range of their home APs.

```bash
airmon-ng start wlan0
airodump-ng wlan0mon
```

```text
STATION            PROBES
5E:99:CF:4B:85:5C  CorpWifi          <- WEP, target for Caffe-Latte
A2:14:7B:03:9D:11  Home,Guest,Cafe   <- WPA, target for KARMA/Evil-Twin
```

For the WEP client, run Caffe-Latte:

```bash
airbase-ng -c 6 -e "CorpWifi" -L -W 1 wlan0mon
```

For the many-SSID WPA client, answer everything with KARMA:

```bash
airbase-ng -c 6 -P -C 30 wlan0mon
```

```text
Client A2:14:7B:03:9D:11 associated to ESSID: "Cafe"
```

The second client associated to an SSID it merely *probed for* — no real "Cafe" network was ever present.

---

## Best Practices

- Always enumerate probe requests before choosing an attack — the PNL tells you what will work.
- Match the attack to the client's encryption: Caffe-Latte/Hirte for WEP, Evil-Twin/KARMA for open and WPA-PSK.
- Use deauth against a live AP to accelerate roaming and probing (see [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md)).
- For WPA-PSK clients, a fake AP still lets you capture a crackable handshake for offline attack.
- Prefer a strong antenna so the fake AP wins the client's signal-strength decision.

---

## Security Considerations

- Client-side attacks show that endpoint hygiene, not just AP configuration, determines wireless safety.
- Users should delete stale/legacy PNL entries and disable auto-join for open networks.
- WPA2/WPA3-Enterprise with strict server-certificate validation defeats impersonation.
- MAC randomisation and reduced active probing (modern iOS/Android/Windows) shrink the KARMA attack surface.
- Only test clients you are authorised to assess — impersonating third-party SSIDs affects bystanders.

> **Note (blue team — detection):** A Wireless IDS (see [Wireless-Intrusion-Detection-Systems](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md)) flags rogue-AP indicators: a known SSID broadcast from an unexpected BSSID, a duplicate SSID with a mismatched signal profile, a burst of probe-response frames answering many distinct SSIDs (KARMA), or deauth floods used to drive re-probing. Alert on any corporate SSID seen from an off-inventory BSSID.
>
> **Mitigation:** Enforce WPA2/WPA3-Enterprise with mandatory server-certificate validation, disable auto-join for open networks in device policy, purge stale PNL entries, and retire WEP entirely — Caffe-Latte and Hirte have no target once WEP profiles are gone.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| No probe requests seen | Modern OS probes passively | Deauth to force active reconnection |
| KARMA gets no clients | Devices ignore unknown BSSIDs | Target a specific probed SSID instead |
| Client associates then drops | No DHCP/IP offered | Bring up tap interface with a DHCP server |
| Caffe-Latte yields no IVs | Client sent no ARP | Try Hirte (`-N`) or wait for DHCP ARP |
| Wrong encryption advertised | Client expected WEP/WPA | Set `-W 1` or a WPA config to match |

---

## References

- Ramachandran & Ahmad — "Caffe Latte with a Free Topping of Cracked WEP" (Toorcon 2007)
- Dino Dai Zovi & Shane Macaulay — KARMA attacks
- Aircrack-ng airbase-ng: https://www.aircrack-ng.org/doku.php?id=airbase-ng

---

## Related
- [Caffe-Latte-Attack](Caffe-Latte-Attack.md) — client-side WEP key recovery
- [Attacking-Disconnected-Clients](Attacking-Disconnected-Clients.md) — exploiting a client with no AP nearby
- [Fake-Access-Point-Creation](Fake-Access-Point-Creation.md) — the soft AP that enables these attacks
- [Fake-Access-Point(Evil-Twin-Attack)](../Wireless-MITM-and-Rogue-Access-Points/Fake-Access-Point(Evil-Twin-Attack).md) — impersonating a live network
- [Gratuitous-ARP-Generation](Gratuitous-ARP-Generation.md) — the traffic source for Caffe-Latte
- [Airbase-ng](../Wireless-MITM-and-Rogue-Access-Points/Airbase-ng.md) — provides `-L`, `-N`, and `-P` modes
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — forces clients to reconnect and probe
- [Hidden-SSID-Discovery](../Wireless-Reconnaissance-and-Traffic-Analysis/Hidden-SSID-Discovery.md) — clients leaking saved SSIDs
- [Wireless-Intrusion-Detection-Systems](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) — blue-team detection of rogue APs and KARMA
- [Caffe-Latte Attack](Readme.md) — module index
