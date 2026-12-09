# Packet Injection Capabilities

Part of the [Wireless Network Cards & Adapters](Readme.md) module. Packet injection is the ability of a wireless adapter to *transmit* arbitrary, crafted 802.11 frames into the air, and it is the hardware feature that separates a card that can only listen from one that can actually run active WiFi attacks.

## Overview

Monitor mode lets an adapter *receive* every frame; packet injection lets it *send* frames it constructed itself — spoofed deauthentication frames, fake association requests, forged ARP replays, and more. Injection is a joint property of the **chipset**, its **firmware**, and the **Linux driver**: all three must cooperate. A card can support monitor mode perfectly yet be useless for injection if the driver strips or rejects raw transmit. Because attacks such as [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md), WPA handshake forcing, and WEP replay all depend on sending frames, verifying injection early saves hours of confusion.

## Theory

Normally the driver and firmware only transmit frames that belong to an established association and are formed by the kernel's 802.11 stack. Injection bypasses that: a userspace tool hands a fully-formed frame to a monitor-mode interface and the driver transmits it verbatim. This requires:

- A chipset whose firmware accepts raw transmit requests.
- A driver that exposes injection through the `nl80211`/`mac80211` path without discarding the frame.
- The interface in monitor mode on the correct channel.

Some drivers accept injected frames but silently drop them, or set the wrong retry/sequence fields, which is why an empirical test (below) is more reliable than reading a spec sheet.

> **Tip:** Monitor mode and injection are separate capabilities. A card can support monitor mode perfectly and still fail injection — always confirm both before relying on an adapter in an engagement.

## How It Works

`aireplay-ng --test` (short flag `-9`) sends broadcast probe requests and then directed frames, and measures how many are acknowledged:

1. It broadcasts test frames and counts APs that respond — proving the card can transmit and receive.
2. It sends directed frames to a specific AP and reports an ACK percentage.
3. A healthy adapter reports something like `30/30: 100%`. Low or `0%` percentages indicate weak signal, wrong channel, or an adapter/driver that cannot inject.

## Commands

### Basic injection test

```bash
sudo aireplay-ng -9 wlan0mon
```

### Injection test against a specific AP

```bash
sudo aireplay-ng -9 -e "TargetSSID" -a 11:22:33:44:55:66 wlan0mon
```

- `-9` / `--test` — run the injection self-test
- `-e` — target ESSID
- `-a` — target BSSID (AP MAC)

### Lock the channel first (injection needs a fixed channel)

```bash
sudo airmon-ng start wlan0 6
```

or with native tools:

```bash
sudo iw dev wlan0 set channel 6
```

### Confirm the adapter and driver in use

```bash
sudo airmon-ng
lsusb
sudo ethtool -i wlan0
```

## Example / Lab Walkthrough

Validate that an adapter can inject before attempting a deauth attack:

```bash
# 1. Monitor mode, locked to the target's channel
sudo airmon-ng check kill
sudo airmon-ng start wlan0 6

# 2. Run the injection test
sudo aireplay-ng -9 wlan0mon
```

Expected healthy output:

```text
Trying broadcast probe requests...
Injection is working!
Found 3 APs

11:22:33:44:55:66 - channel: 6 - 'TargetSSID'
Ping (min/avg/max): 1.2ms/3.4ms/9.8ms Power: -41.00
30/30: 100%
```

`Injection is working!` and a high ACK percentage confirm the card is ready for active attacks. A result of `0/30: 0%` means either poor signal or a non-injecting driver.

## Best Practices

- Test injection at the start of every engagement — do not assume a previously-working adapter still injects after a kernel/driver update.
- Lock to the target's channel before testing; injection on the wrong channel reports false failures.
- Get physically closer or use a better antenna if the ACK percentage is low but non-zero.
- Keep a second known-good adapter on hand for cross-checking.

## Security Considerations

> **Warning:** Packet injection is active and disruptive — deauth frames knock real clients offline. Only inject frames against networks you are explicitly authorized to test.

- Injection is inherently active and disruptive (deauth frames knock clients offline); only use it inside an authorized scope.
- Injected management frames are trivially detectable by a Wireless IDS and appear in AP logs — expect to be seen.
- 802.11w (Protected Management Frames) cryptographically protects deauth/disassoc frames, so injection-based deauth fails against PMF-enabled networks.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| `Injection is working!` never prints | Driver does not support injection — switch adapter (Atheros/Ralink/MediaTek recommended) |
| `0/30: 0%` ACK rate | Wrong channel, weak signal, or hidden/idle AP — lock channel, move closer |
| `fixed channel -1` | Background service present — `sudo airmon-ng check kill` |
| Works on broadcast but 0% directed | Signal too weak for the AP to ACK — improve antenna/proximity |
| Intermittent success | Channel hopping still active — lock the channel with `-c`/`set channel` |

Historically reliable injection chipsets include Atheros (`ath9k_htc`, e.g. TP-Link TL-WN722N v1), Ralink/MediaTek (`rt2800usb`, `mt7601u`, `mt7612u` — Alfa AWUS036ACH), and Realtek `rtl8812au` (with the aircrack-ng driver). Note that later hardware revisions of a "known-good" model can silently swap the chipset — verify the revision.

## References

- Aircrack-ng injection test guide: https://www.aircrack-ng.org/doku.php?id=injection_test
- Aircrack-ng compatibility drivers: https://www.aircrack-ng.org/doku.php?id=compatibility_drivers

## Related

- [Monitor-Mode-Activation](Monitor-Mode-Activation.md) — injection requires an interface already in monitor mode
- [Wireless-Network-Interface-Cards(WNICs)](Wireless-Network-Interface-Cards(WNICs).md) — chipset and mode capabilities
- [External-WiFi-Adapters-for-Penetration-Testing](External-WiFi-Adapters-for-Penetration-Testing.md) — adapters proven to inject
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — captures the handshake that injection helps force
- [Channel-Hopping](../Wireless-Reconnaissance-and-Traffic-Analysis/Channel-Hopping.md) — why injection needs a locked channel
- [Wireless-Reconnaissance-Methodology](../Wireless-Reconnaissance-and-Traffic-Analysis/Wireless-Reconnaissance-Methodology.md) — placing injection in the attack workflow
- [Wireless Network Cards & Adapters](Readme.md) — parent module index
