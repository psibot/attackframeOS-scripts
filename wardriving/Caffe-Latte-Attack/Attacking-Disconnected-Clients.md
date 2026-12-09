# Attacking Disconnected Clients

Part of the [Caffe-Latte Attack](Readme.md) module. Exploiting a wireless client that is not connected to any access point by abusing the networks it remembers — its Preferred Network List and the probe requests it broadcasts to find them.

## Overview

A "disconnected" client is a device that is powered on and Wi-Fi-enabled but not currently associated to any AP — a laptop waking in a cafe, a phone in a pocket searching for a saved network, an IoT sensor whose home AP is offline. Far from being safe, such a client is often *more* exposed than a connected one: it is actively broadcasting the names of every network it trusts and will auto-join the first AP that answers convincingly. This is the exact condition the [Caffe-Latte-Attack](Caffe-Latte-Attack.md) and KARMA-style attacks were built to exploit.

- Requires no legitimate AP to be present
- Driven entirely by the client's PNL and probe behaviour
- The setup phase for Caffe-Latte, Hirte, Evil-Twin, and KARMA attacks
- Effective in "hostile roaming" locations (cafes, airports, conferences)

---

## Theory

When a client is not associated, its supplicant tries to reconnect. Depending on OS and settings it will:

1. **Passively scan** — listen for beacons from saved SSIDs, or
2. **Actively probe** — broadcast directed probe requests naming each SSID in its PNL.

Active probing is the attacker's gift. Every probe request is an un-encrypted management frame that names a network the client trusts, e.g. `Probe Request: SSID="CorpWifi"`. The **Preferred Network List** behind those probes is a stored, ranked list of remembered networks together with their security type and (for PSK/WEP) the key. Two properties make a disconnected client attackable:

- The PNL **leaks** through probe requests — the attacker learns exactly what to impersonate.
- Auto-join means the client will **associate without user interaction** to any AP matching a PNL entry's SSID and security type.

For WEP entries the stored key rides along in the client and can be recovered via Caffe-Latte. For WPA-PSK entries a fake AP can capture a crackable handshake. For open entries the client simply hands over its traffic.

> **Note:** A disconnected client is not silent — it is calling out the name of every network it has ever trusted, waiting for one to answer.

---

## How It Works

1. Put the adapter in monitor mode and capture management frames.
2. Read the probe requests to enumerate each client's PNL SSIDs.
3. Note the implied security type (WEP vs WPA vs open) per SSID.
4. Stand up a fake AP for a chosen SSID (or answer all SSIDs, KARMA-style).
5. The disconnected client auto-associates.
6. Run the encryption-appropriate follow-on attack: Caffe-Latte (WEP), handshake capture (WPA-PSK), or MITM (open).

---

## Commands

Enumerate probing clients and the SSIDs they seek:

```bash
airmon-ng start wlan0
airodump-ng wlan0mon
```

The `PROBES` column lists each station's requested SSIDs. Capture the frames for later PNL analysis:

```bash
airodump-ng --write /tmp/pnl --output-format pcap wlan0mon
```

Inspect probe requests in the capture:

```bash
tshark -r /tmp/pnl-01.cap -Y "wlan.fc.type_subtype == 0x04" \
  -T fields -e wlan.sa -e wlan_mgt.ssid
```

Impersonate a single probed SSID:

```bash
airbase-ng -c <CH> -e "<PROBED_SSID>" wlan0mon
```

Answer every probed SSID (KARMA):

```bash
airbase-ng -c <CH> -P -C 30 wlan0mon
```

| Tool / flag | Purpose |
|---|---|
| `airodump-ng` | Discover probing clients and their SSIDs |
| `tshark 0x04` | Filter for probe-request frames |
| `airbase-ng -e` | Impersonate one PNL entry |
| `airbase-ng -P` | KARMA — answer all probed SSIDs |

---

## Example / Lab Walkthrough

A laptop is booted with Wi-Fi on but no AP in range. It remembers `CorpWifi` (WEP) and `Guest-Open`.

```bash
airmon-ng start wlan0
airodump-ng wlan0mon
```

```text
STATION            PROBES
5E:99:CF:4B:85:5C  CorpWifi,Guest-Open
```

The client is disconnected yet leaking two SSIDs. Because `CorpWifi` is WEP, launch a Caffe-Latte-capable fake AP:

```bash
airbase-ng -c 6 -e "CorpWifi" -L -W 1 wlan0mon
```

```text
Client 5E:99:CF:4B:85:5C associated (WEP) to ESSID: "CorpWifi"
Starting Caffe-Latte attack against 5E:99:CF:4B:85:5C
```

With no real `CorpWifi` anywhere, the stored WEP key is now being farmed from the client alone.

---

## Best Practices

- Capture probe requests over time — a phone reveals more of its PNL the longer you listen.
- Map each probed SSID to a security type before acting; it dictates which attack applies.
- Use [deauth](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) near a live AP to convert connected clients into disconnected, probing ones.
- If a single-SSID impersonation fails, fall back to KARMA (`-P`) to catch any PNL entry.
- Keep the fake AP's channel clear and signal strong so auto-join favours it.

---

## Security Considerations

- Disconnected does not mean protected — the PNL is a persistent, portable attack surface.
- Users should prune old/legacy PNL entries and disable auto-join for open and WEP networks.
- MAC randomisation and reduced active probing in modern OSes limit PNL leakage — keep clients updated.
- WPA2/WPA3-Enterprise with certificate validation prevents auto-join to impostor APs.

> **Warning:** Sniffing and impersonating third-party clients or SSIDs is only lawful within an explicitly authorised engagement scope. Capturing probe requests from bystanders' devices, or standing up an AP that impersonates a network you do not own, can breach wiretap and computer-misuse law even in a "public" space.

**Blue-team detection:**
- A [WIDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) can flag a BSSID advertising an SSID that also exists on the authorised infrastructure, or an SSID that answers *every* probe request (a KARMA signature).
- Alert on soft-AP fingerprints (Aircrack-ng/hostapd OUIs, default beacon intervals) and on a sudden burst of association requests from previously idle stations.
- Correlate deauthentication floods followed by new associations — a common precursor that converts connected clients into probing ones.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| No probes captured | Client passively scanning | Wait, or deauth to trigger active probing |
| PNL looks empty | Modern OS suppresses directed probes | Rely on KARMA/broadcast probes instead |
| Client won't auto-join | Security-type mismatch | Match WEP (`-W 1`) or WPA config to the entry |
| Associates then disconnects | No IP offered | Add a DHCP server on the tap interface |
| KARMA ineffective | Device ignores unknown BSSIDs | Impersonate a specific probed SSID |

---

## References

- Ramachandran & Ahmad — "Caffe Latte with a Free Topping of Cracked WEP" (Toorcon 2007)
- Dino Dai Zovi & Shane Macaulay — KARMA / PNL attacks
- Aircrack-ng airbase-ng: https://www.aircrack-ng.org/doku.php?id=airbase-ng

---

## Related
- [Caffe-Latte-Attack](Caffe-Latte-Attack.md) — recovers a stored WEP key from a disconnected client
- [Client-Side-Wireless-Attacks](Client-Side-Wireless-Attacks.md) — the broader family of client-targeting attacks
- [Fake-Access-Point-Creation](Fake-Access-Point-Creation.md) — the soft AP that captures the client
- [Gratuitous-ARP-Generation](Gratuitous-ARP-Generation.md) — traffic solicited after the client associates
- [Fake-Access-Point(Evil-Twin-Attack)](../Wireless-MITM-and-Rogue-Access-Points/Fake-Access-Point(Evil-Twin-Attack).md) — impersonating a live network for MITM
- [Airbase-ng](../Wireless-MITM-and-Rogue-Access-Points/Airbase-ng.md) — probe-response and Caffe-Latte modes
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — turns connected clients into probing ones
- [Hidden-SSID-Discovery](../Wireless-Reconnaissance-and-Traffic-Analysis/Hidden-SSID-Discovery.md) — enumerating leaked saved SSIDs
- [Wireless-Intrusion-Detection-Systems](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) — blue-team detection of rogue APs and KARMA behaviour
- [Caffe-Latte Attack](Readme.md) — module index
