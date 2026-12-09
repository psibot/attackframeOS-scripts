# Gratuitous ARP Generation

Part of the [Caffe-Latte Attack](Readme.md) module — how the attack solicits a WEP client's gratuitous ARP, then bit-flips and replays it to make the client generate a flood of new WEP-encrypted packets and the initialization vectors (IVs) needed to crack its stored key.

## Overview

The Caffe-Latte attack needs the victim client to produce lots of WEP-encrypted traffic so that enough IVs accumulate to run aircrack-ng's PTW attack. The problem: a client freshly associated to a fake AP has nothing to talk to and sends almost nothing. The solution is the **gratuitous ARP** — an unsolicited ARP the client emits when it believes it has (re)joined its network, encrypted under its stored WEP key. By capturing that one encrypted ARP and endlessly bit-flipping and replaying it, the attacker turns a single packet into a self-sustaining IV factory.

- Supplies the WEP traffic Caffe-Latte needs, with no real network present
- Exploits WEP's malleable CRC-32 ICV (no integrity) and lack of replay protection
- Each replay makes the client emit a fresh response with a new IV
- Implemented by `airbase-ng -L` and `aireplay-ng -6`

---

## Theory

A **gratuitous ARP** is an ARP announcement a host sends about itself — typically "who has 10.0.0.5? tell 10.0.0.5" (an ARP request for its own IP) or an unsolicited ARP reply — issued on link-up to detect IP conflicts and refresh neighbours' caches. A WEP client sends it right after associating, encrypted with the stored WEP key. Two WEP flaws let the attacker weaponise it:

1. **The ICV is a linear CRC-32, not a keyed MAC.** Flipping a bit in the ciphertext flips the corresponding plaintext bit, and the checksum can be corrected mechanically without the key. So the attacker can rewrite the ARP's source/destination IP fields inside the encrypted packet and still produce a frame the client accepts as valid.

2. **WEP has no replay protection.** The same (modified) ARP can be injected again and again. Each time the client receives a valid ARP request it did not answer yet, it sends an ARP **response**, encrypted under a *new* IV. Loop the injection and the client emits a new-IV packet on every iteration.

The captured gratuitous ARP is the seed; the bit-flip makes it a legitimate-looking new ARP; the replay loop harvests IVs. After ~50,000+ IVs, PTW recovers the WEP key — all from the client, with no AP in range.

> One gratuitous ARP is all the attack needs. WEP's malleability turns that single packet into an endless supply of fresh IVs.

---

## How It Works

1. The client associates to the fake WEP AP and sends a gratuitous ARP encrypted with its WEP key.
2. airbase-ng/aireplay-ng captures that encrypted ARP.
3. The tool bit-flips the source/target IP fields and fixes the CRC-32 ICV — no key needed.
4. It replays the modified ARP request to the client.
5. The client, seeing a valid ARP request, sends a WEP-encrypted ARP response with a new IV.
6. Steps 3-5 repeat rapidly; `#Data`/IV count climbs.
7. aircrack-ng runs PTW over the collected IVs and recovers the key.

---

## Commands

### airbase-ng Caffe-Latte mode (auto-handles the ARP)

```bash
airmon-ng start wlan0
airbase-ng -c <CH> -e "<TARGET_SSID>" -L -W 1 wlan0mon
```

Capture the IVs the client generates:

```bash
airodump-ng --write /tmp/caffe --channel <CH> --bssid <FAKE_AP_MAC> wlan0mon
```

### aireplay-ng interactive Caffe-Latte (`-6`)

```bash
aireplay-ng -6 -h <FAKE_AP_MAC> -D wlan0mon
```

| Flag | Meaning |
|---|---|
| `-6` | Caffe-Latte client attack (solicit + flip + replay ARP) |
| `-h` | Source MAC (fake AP / attacker) |
| `-D` | Disable AP detection (client-only environment) |
| `-L` (airbase) | Enable the Caffe-Latte ARP-replay attack |
| `-N` (airbase) | Hirte variant — also flips fragmented IP packets |

### Crack the harvested IVs

```bash
aircrack-ng /tmp/caffe-01.cap
```

---

## Example / Lab Walkthrough

Fake `CorpWifi` WEP AP on channel 6; a roaming client associates.

```bash
airbase-ng -c 6 -e "CorpWifi" -L -W 1 wlan0mon
```

```text
Client 5E:99:CF:4B:85:5C associated (WEP) to ESSID: "CorpWifi"
Got 140 bytes keystream: 5E:99:CF:4B:85:5C
Starting Caffe-Latte attack against 5E:99:CF:4B:85:5C
```

That "Got ... keystream" line is the captured gratuitous ARP being turned into the replay seed. Watch IVs climb in a second terminal:

```bash
airodump-ng --write /tmp/caffe --channel 6 --bssid <FAKE_AP_MAC> wlan0mon
```

```text
 BSSID              #Data, #/s
 AA:BB:CC:DD:EE:FF  61240   210
```

Crack once IVs are sufficient:

```bash
aircrack-ng /tmp/caffe-01.cap
```

```text
KEY FOUND! [ AB:CD:EF:12:34 ]
```

---

## Best Practices

- If the client associates but no keystream appears, it has not sent its gratuitous ARP yet — wait for its DHCP/link-up ARP or try the Hirte variant (`-N`).
- Keep a strong, stable link so the client answers each replayed ARP quickly; IV rate scales with signal.
- Confirm the target is a WEP client first — no gratuitous-ARP trick helps against WPA/WPA2.
- Run airodump-ng capture and airbase-ng attack in parallel so no IVs are lost.
- Expect tens of thousands of IVs before PTW succeeds; let the loop run.

---

## Security Considerations

- This is a direct consequence of WEP's unkeyed CRC-32 ICV and missing replay protection — unfixable without replacing WEP.
- WPA/WPA2 defeat the technique with a keyed MIC (Michael/CCMP) and replay counters that reject re-injected frames.
- The only real remediation is to retire WEP entirely and remove stale WEP profiles from client PNLs.
- Perform this only against clients within an authorised engagement.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| No "Got keystream" line | Client sent no gratuitous ARP | Wait for DHCP ARP or use Hirte (`-N`) |
| IV count barely moves | Weak signal / slow replies | Improve antenna position, raise TX power |
| Client associates then leaves | No IP / wrong encryption | Offer DHCP; confirm `-W 1` WEP advertised |
| aircrack-ng: "Not enough IVs" | Too few IVs gathered | Keep the replay running to collect more |
| Works on AP but not client | Wrong attack mode | Use `-6` / `-L`, not standard ARP replay (`-3`) |

---

## References

- Ramachandran & Ahmad — "Caffe Latte with a Free Topping of Cracked WEP" (Toorcon 2007)
- Aircrack-ng Caffe-Latte / Hirte notes: https://www.aircrack-ng.org/doku.php?id=cafe-latte
- Aircrack-ng aireplay-ng: https://www.aircrack-ng.org/doku.php?id=aireplay-ng

---

## Related
- [Caffe-Latte Attack](Readme.md) — parent module index
- [Caffe-Latte-Attack](Caffe-Latte-Attack.md) — the full client-side WEP attack this feeds
- [Client-Side-Wireless-Attacks](Client-Side-Wireless-Attacks.md) — family of client-targeting attacks
- [Attacking-Disconnected-Clients](Attacking-Disconnected-Clients.md) — getting the client to associate first
- [Fake-Access-Point-Creation](Fake-Access-Point-Creation.md) — the soft AP that receives the gratuitous ARP
- [Aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — provides the `-6` Caffe-Latte mode
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — recovers the WEP key from the harvested IVs
- [Airbase-ng](../Wireless-MITM-and-Rogue-Access-Points/Airbase-ng.md) — `-L` runs the ARP-replay attack automatically
