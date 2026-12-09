# Monitor Mode Activation

Part of the [Wireless Network Cards & Adapters](Readme.md) module. Monitor mode puts a wireless adapter into a passive listening state where it captures every 802.11 frame in the air instead of only frames addressed to it, and enabling it correctly is the first step of any WiFi assessment.

## Overview

In its default **managed** mode a wireless card behaves like an ordinary client: it associates with one access point and only accepts frames destined for its own MAC address. **Monitor mode** (RFMON) removes that filter — the radio hands the driver *all* frames it can decode on the current channel, regardless of source or destination. This is what lets tools like [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md), Kismet, and Wireshark see beacons, probe requests, and the WPA 4-way handshake. Monitor mode is read-only capture; it is separate from packet injection, though most attacks need both.

> Note: Not every chipset/driver supports monitor mode. Confirm your adapter is capable before troubleshooting the software — see [External-WiFi-Adapters-for-Penetration-Testing](External-WiFi-Adapters-for-Penetration-Testing.md).

## Theory

An 802.11 radio can operate in several modes, but two matter for capture:

| Mode | Behaviour | Use |
|---|---|---|
| Managed (station) | Associates with one AP, hardware-filters to own MAC | Normal WiFi client |
| Monitor (RFMON) | No association, delivers all decodable frames on the channel | Sniffing, handshake capture, recon |

A monitor interface is **not associated** with any network and cannot browse the internet while in that mode. It listens on a single channel at a time; to observe multiple channels it must hop between them (see [Channel-Hopping](../Wireless-Reconnaissance-and-Traffic-Analysis/Channel-Hopping.md)). Two mechanisms exist to switch modes on Linux: the legacy Aircrack-ng helper (`airmon-ng`) and the native kernel `iw`/`ip` tools.

## How It Works

1. Any background process holding the interface (NetworkManager, `wpa_supplicant`) is stopped so it cannot force the card back to managed mode.
2. The interface is brought administratively down.
3. The `nl80211`/`cfg80211` stack switches the interface type to `monitor`.
4. The interface is brought back up, now delivering raw frames to userspace via a monitor virtual interface.

`airmon-ng` automates all four steps and — on many drivers — creates a *new* virtual interface (e.g. `wlan0mon`) rather than reconfiguring `wlan0` in place. The `iw` method reconfigures the existing interface directly.

## Commands

### Step 1 — Kill interfering processes

```bash
sudo airmon-ng check
sudo airmon-ng check kill
```

`check` lists processes that could interfere; `check kill` terminates them (NetworkManager, `wpa_supplicant`, `dhclient`). Skipping this is the single most common cause of a `fixed channel -1` failure.

### Step 2a — Enable with airmon-ng (recommended)

```bash
sudo airmon-ng start wlan0
```

This typically produces a monitor interface named `wlan0mon`. Stop it with:

```bash
sudo airmon-ng stop wlan0mon
```

### Step 2b — Enable with iw + ip (native method)

```bash
sudo ip link set wlan0 down
sudo iw dev wlan0 set type monitor
sudo ip link set wlan0 up
```

Revert to managed mode the same way:

```bash
sudo ip link set wlan0 down
sudo iw dev wlan0 set type managed
sudo ip link set wlan0 up
```

### Step 3 — Verify

```bash
iw dev wlan0
```

Look for `type monitor` in the output. The older equivalent is:

```bash
iwconfig wlan0
```

which should report `Mode:Monitor`.

## Example / Lab Walkthrough

Bring `wlan0` into monitor mode and confirm airodump-ng can see traffic:

```bash
# 1. Clear the field
sudo airmon-ng check kill

# 2. Activate monitor mode
sudo airmon-ng start wlan0

# 3. Confirm the new interface and its type
iw dev
# phy#0
#   Interface wlan0mon
#     type monitor

# 4. Prove frames are flowing
sudo airodump-ng wlan0mon
```

If the airodump-ng AP table populates within a few seconds, monitor mode is working. When finished:

```bash
sudo airmon-ng stop wlan0mon
sudo systemctl start NetworkManager
```

## Best Practices

- Always run `airmon-ng check kill` first — it prevents the driver being yanked back to managed mode mid-capture.
- Note the interface name after `airmon-ng start`; it may be `wlan0mon`, `mon0`, or unchanged depending on the driver.
- Restart NetworkManager when you are done so normal connectivity returns.
- Randomize the MAC before going into monitor mode if you want to avoid tying capture activity to your hardware (see [Wireless-Network-Interface-Cards(WNICs)](Wireless-Network-Interface-Cards(WNICs).md)).
- Prefer the native `iw` method on modern kernels when scripting; it avoids `airmon-ng`'s extra virtual interface.

## Security Considerations

- Monitor mode is passive — it transmits nothing — but capturing traffic from networks you are not authorized to test is illegal in most jurisdictions. Stay within a signed scope or a lab.
- Captured frames can include handshakes and management data that enable offline cracking; treat capture files as sensitive.
- A monitor interface cannot maintain normal connectivity, so plan out-of-band access if you need internet during an engagement.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| `fixed channel -1` warnings | NetworkManager/wpa_supplicant still running — `sudo airmon-ng check kill` |
| `iw ... set type monitor` returns `Operation not supported` | Chipset/driver has no monitor support — use a known-good adapter |
| Interface name changes after `airmon-ng start` | Normal — a new `wlan0mon` virtual interface was created; use that name |
| Monitor mode drops back to managed | A background service reclaimed it — kill it and retry |
| `iw dev` shows no wireless PHY | Adapter not detected — check `lsusb`/`dmesg` and driver install |

## References

- Aircrack-ng airmon-ng documentation: https://www.aircrack-ng.org/doku.php?id=airmon-ng
- Linux wireless `iw` documentation: https://wireless.wiki.kernel.org/en/users/documentation/iw
- Linux wireless — monitor mode and cfg80211/nl80211 interface types: https://wireless.wiki.kernel.org/en/users/documentation/modes
- Kali Linux — wireless drivers and adapter support: https://www.kali.org/docs/general-use/

## Related

- [Wireless-Network-Interface-Cards(WNICs)](Wireless-Network-Interface-Cards(WNICs).md) — operating modes and adapter capabilities
- [External-WiFi-Adapters-for-Penetration-Testing](External-WiFi-Adapters-for-Penetration-Testing.md) — choosing a monitor-capable adapter
- [Packet-Injection-Capabilities](Packet-Injection-Capabilities.md) — the active counterpart to monitor-mode capture
- [iw-and-iwconfig](../Wireless-Reconnaissance-and-Traffic-Analysis/iw-and-iwconfig.md) — the native tools used to switch modes
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — consumes the monitor interface to enumerate APs and clients
- [Channel-Hopping](../Wireless-Reconnaissance-and-Traffic-Analysis/Channel-Hopping.md) — how a monitor interface scans across channels
- [Wireless-Reconnaissance-Methodology](../Wireless-Reconnaissance-and-Traffic-Analysis/Wireless-Reconnaissance-Methodology.md) — where monitor mode fits in the workflow
- [Wireless Network Cards & Adapters](Readme.md) — parent module index
