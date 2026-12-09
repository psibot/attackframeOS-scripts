# Caffe Latte Attack

The Caffe Latte attack recovers a WEP key from an isolated client device — with no access point in range — by luring the client into replaying encrypted ARP packets from a network it remembers, then bit-flipping those packets to generate crackable IVs. It belongs to the [Caffe-Latte Attack](Readme.md) module.

> **Warning:** This technique coaxes secret key material out of a victim's device and cracks it. Run it only against clients you own or are explicitly authorised to test.

## Overview

Named for the idea that you could steal a corporate WEP key in the time it takes to drink a latte in a coffee shop, this attack (published by Vivek Ramachandran and MD Sohail Ahmad, 2007) inverts the usual model. Instead of attacking the AP, it attacks a **roaming client** that has a WEP network saved in its Preferred Network List (PNL). When such a client is out of range of its home AP, it will still probe for and try to associate with that SSID. An attacker stands up a fake AP with that SSID, gets the client to associate, coaxes an encrypted ARP out of it, then bit-flips and replays that ARP back at the client to farm IVs — enough to crack the stored WEP key without the real network being anywhere nearby.

- WEP only; targets the **client**, not the AP
- Works with zero access to the real network
- Implemented via `aireplay-ng -6` and `airbase-ng` Caffe-Latte mode
- Closely related to the **Hirte attack**, which extends it to fragmented/routed packets

---

## Theory

Two WEP weaknesses combine here:

1. **Clients hold reusable keystream.** A client configured for a WEP network stores the key and, once it thinks it is connected, will emit gratuitous ARP requests. Those ARPs are encrypted with the stored WEP key.
2. **CRC-32 is malleable and there is no replay protection.** Because the ICV is a linear checksum, an attacker can flip specific bits in a captured encrypted ARP (changing the source/target IP) and mechanically fix the checksum without knowing the key. The client accepts the modified ARP, generates an ARP **response** encrypted under a new IV, and the attacker collects that IV. Repeating the bit-flip/replay loop produces a flood of IVs from the client alone.

Once ~50,000+ IVs are gathered, aircrack-ng's PTW attack recovers the WEP key — all sourced from a single victim laptop.

> **Note:** The victim client is the oracle. It stores the key, it answers forged ARPs, and every answer leaks another IV.

---

## How It Works

1. Identify a client probing for a WEP SSID (from its PNL) using airodump-ng.
2. Launch a fake AP (`airbase-ng`) advertising that SSID in Caffe-Latte mode.
3. The client associates, believing it has found its home network.
4. The client sends a gratuitous/DHCP ARP encrypted with its stored WEP key.
5. The tool captures that ARP, bit-flips it into a valid new ARP, and replays it to the client.
6. The client answers each forged ARP with a fresh, WEP-encrypted response (new IV each time).
7. IVs accumulate in the capture; aircrack-ng recovers the key.

---

## Commands

### Method A — airbase-ng Caffe-Latte mode

```bash
airmon-ng start wlan0
airbase-ng -c <CH> -e "<TARGET_SSID>" -L -W 1 wlan0mon
```

| Flag | Meaning |
|---|---|
| `-c` | Channel to operate the fake AP on |
| `-e` | SSID to advertise (from the client's PNL) |
| `-L` | Enable Caffe-Latte WEP attack |
| `-W 1` | Advertise WEP as the encryption in beacons |

In a second terminal, capture the IVs the client generates and crack them:

```bash
airodump-ng --write /tmp/caffe --channel <CH> wlan0mon
aircrack-ng /tmp/caffe-01.cap
```

### Method B — aireplay-ng interactive Caffe-Latte

```bash
aireplay-ng -6 -h <YOUR_MAC> -D wlan0mon
```

| Flag | Meaning |
|---|---|
| `-6` | Caffe-Latte attack mode |
| `-h` | Source MAC of the fake AP / attacker |
| `-D` | Disable AP detection (client-only environment) |

### Related — Hirte attack

The Hirte attack generalises Caffe-Latte to also flip and route fragmented IP packets, working against more client stacks:

```bash
airbase-ng -c <CH> -e "<TARGET_SSID>" -N -W 1 wlan0mon
```

`-N` enables the Hirte (cfrag) client attack instead of `-L`.

---

## Example / Lab Walkthrough

A laptop with saved WEP SSID `CorpWifi` is roaming with no AP nearby. Attacker MAC `00:11:22:33:44:55`, channel 6.

```bash
airmon-ng start wlan0
airodump-ng wlan0mon          # confirm the client probes for "CorpWifi"
```

Start the fake AP in Caffe-Latte mode and capture:

```bash
airbase-ng -c 6 -e "CorpWifi" -L -W 1 wlan0mon
airodump-ng --write /tmp/caffe --channel 6 --bssid <FAKE_AP_MAC> wlan0mon
```

Expected airbase-ng output:

```text
Created tap interface at0
Trying to broadcast SSID: CorpWifi
Client 5E:99:CF:4B:85:5C associated (WEP) to ESSID: "CorpWifi"
Got 140 bytes keystream: 5E:99:CF:4B:85:5C
Starting Caffe-Latte attack against 5E:99:CF:4B:85:5C
```

Watch `#Data` grow, then crack:

```bash
aircrack-ng /tmp/caffe-01.cap
```

```text
KEY FOUND! [ AB:CD:EF:12:34 ]
```

---

## Best Practices

- Confirm the client is actually probing for a WEP SSID first — Caffe-Latte cannot help against WPA/WPA2 clients.
- Match the advertised SSID exactly (case-sensitive) to what the client seeks.
- If the client associates but sends no ARP, wait for its DHCP/gratuitous ARP or use the Hirte variant (`-N`).
- Combine with a [deauthentication attack](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) near the real AP to push clients into a roaming/probing state.
- Expect to need tens of thousands of IVs; be patient or improve signal to speed the client's replies.

---

## Security Considerations

- Demonstrates that a WEP client is dangerous even far from its network — the key travels with the device.
- **Detection (blue team):** A WIDS should flag a rogue AP beaconing a known-decommissioned WEP SSID, an unexpected BSSID answering to a corporate ESSID, and a burst of same-length WEP-encrypted ARP frames looping between one AP and one client — the tell-tale replay signature of Caffe-Latte / Hirte.
- **Mitigation:** Users should **delete stale WEP profiles** from their PNL and disable auto-join for open/WEP networks; endpoint wireless policy should forbid saving legacy encryption profiles.
- The definitive fix is to abandon WEP entirely; migrate clients to WPA2-Enterprise or WPA3. Authorised testing only.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Client never associates | SSID mismatch or not probing | Verify exact SSID in airodump-ng probe list |
| Associates but no keystream | No ARP emitted by client | Wait for DHCP ARP, or try Hirte (`-N`) |
| `#Data` grows slowly | Weak client signal | Reposition antenna, raise TX power |
| aircrack-ng fails | Too few IVs | Keep the attack running to gather more |
| Client is WPA/WPA2 | Wrong target for this attack | Use WPA handshake capture instead |

---

## References

- Ramachandran & Ahmad — "Caffe Latte with a Free Topping of Cracked WEP" (Toorcon 2007)
- Aircrack-ng airbase-ng: https://www.aircrack-ng.org/doku.php?id=airbase-ng
- Aircrack-ng Caffe-Latte / Hirte notes: https://www.aircrack-ng.org/doku.php?id=cafe-latte

---

## Related
- [Caffe-Latte Attack module](Readme.md) — parent module index
- [WEP-Cracking](../WEP-Cracking-Techniques/WEP-Cracking.md) — AP-side WEP attack workflow
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — recovers the WEP key from client-generated IVs
- [Aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — provides the `-6` Caffe-Latte mode
- [Chop-Chop-Attack](../Chop-Chop-and-Packet-Replay-Attacks/Chop-Chop-Attack.md) — shares the CRC-32 malleability weakness
- [Fragmentation-Attack](../Chop-Chop-and-Packet-Replay-Attacks/Fragmentation-Attack.md) — related keystream-recovery technique
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — pushes clients into a probing state
- [Hidden-SSID-and-Network-Cloaking](../Wireless-Security-Measures-and-Bypass/Hidden-SSID-and-Network-Cloaking.md) — clients leaking saved-network names
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — why stored WEP keys are dangerous
