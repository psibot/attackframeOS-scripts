# iw and iwconfig

`iw` is the modern nl80211 command-line tool for configuring Linux wireless devices, superseding the legacy `iwconfig`; together they let you list interfaces, switch to monitor mode, set channels and TX power, scan, and manage the regulatory domain.

## Overview

Every wireless assessment starts by putting the adapter into the right state, and that is what these tools do. `iwconfig` is the old Wireless Extensions (WEXT) utility — still present, still handy for quick monitor-mode toggles — while `iw` speaks the current nl80211 API and exposes everything modern drivers support (multiple virtual interfaces, VHT/HE capabilities, detailed scans). Learn `iw` as the primary tool and keep `iwconfig` for legacy muscle memory.

> Note: `iw` operates on two object types — a **phy** (`phy0`, the physical radio) and a **dev** (`wlan0`, a netdev interface on that phy). Monitor mode is a per-interface type you set with `iw dev`.

## Installation

Both ship in the `iw` and `wireless-tools` packages and are preinstalled on Kali:

```bash
sudo apt update && sudo apt install iw wireless-tools
```

Verify:

```bash
iw --version
iwconfig --version
```

## Syntax

```bash
iw [dev <interface> | phy <phy> | reg] <command> [args]
iwconfig <interface> [mode <mode>] [channel <n>] [txpower <dBm>]
```

## Parameters

| Command | Description |
|---|---|
| `iw dev` | List all wireless interfaces and their current settings |
| `iw list` / `iw phy` | Show hardware capabilities of the phy (bands, modes, channels) |
| `iw dev <if> info` | Show one interface's type, channel, and MAC |
| `iw dev <if> set type monitor` | Switch the interface to monitor mode |
| `iw dev <if> set type managed` | Return the interface to managed (client) mode |
| `iw dev <if> set channel <n>` | Set the operating channel |
| `iw dev <if> set freq <MHz>` | Set the frequency directly (needed for some 5 GHz channels) |
| `iw dev <if> scan` | Active scan for nearby access points |
| `iw dev <if> set txpower fixed <mBm>` | Set transmit power (mBm = dBm × 100) |
| `iw reg get` | Show the current regulatory domain |
| `iw reg set <CC>` | Set the regulatory domain (country code, e.g. `US`) |
| `iwconfig <if> mode monitor` | Legacy: set monitor mode |
| `iwconfig <if> channel <n>` | Legacy: set channel |

## Examples

Enable monitor mode with `iw` (bring the interface down first):

```bash
sudo ip link set wlan0 down
sudo iw dev wlan0 set type monitor
sudo ip link set wlan0 up
```

Lock the monitor interface to channel 6:

```bash
sudo iw dev wlan0 set channel 6
```

Do the same the legacy way with `iwconfig`:

```bash
sudo ifconfig wlan0 down
sudo iwconfig wlan0 mode monitor
sudo ifconfig wlan0 up
sudo iwconfig wlan0 channel 6
```

Scan for access points:

```bash
sudo iw dev wlan0 scan | grep -E "SSID|signal|freq"
```

Inspect adapter capabilities (supported bands, channels, monitor mode):

```bash
iw list | less
```

## Practical Usage

### Regulatory domain and TX power

Your country code caps which channels and power levels are legal. Some 5 GHz channels and higher TX power only unlock after setting the correct domain:

```bash
sudo iw reg set US
iw reg get
sudo iw dev wlan0 set txpower fixed 2000   # 20 dBm
```

### Monitor mode: iw vs airmon-ng

`airmon-ng start wlan0` is a convenience wrapper that ultimately calls the same nl80211 operations. Doing it by hand with `iw` avoids creating a separate `wlan0mon` interface and is more predictable in scripts. Either way, kill interfering processes first:

```bash
sudo airmon-ng check kill
```

## Tips

> Tip: `iw dev` with no arguments is the fastest way to confirm an interface's current mode and channel before capturing.

> Tip: TX power in `iw` is in mBm (millibel-milliwatts), so 20 dBm is `2000`. `iwconfig` uses dBm directly (`txpower 20`).

> Warning: Setting an incorrect regulatory domain to unlock extra power or channels can be illegal and cause interference — stay within your jurisdiction's rules.

## Security Considerations

- Monitor mode and scanning are passive/low-impact, but a full `iw scan` transmits probe requests — mildly active and observable by a WIDS.
- Overriding the regulatory domain to boost power beyond legal limits is unlawful in most countries and may damage the adapter.
- Changing the interface type drops any active client connection — do not run it on your management link.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| `command failed: Device or resource busy` | Bring the interface down first: `ip link set wlan0 down` |
| Monitor mode reverts to managed | NetworkManager is reclaiming it — `sudo airmon-ng check kill` |
| Channel set fails on 5 GHz | Use `set freq <MHz>` instead of `set channel`, and set the correct `iw reg` |
| `txpower` won't increase | Regulatory domain caps it — set the correct country with `iw reg set` |
| `iw dev` shows nothing | Driver not loaded or adapter unplugged — check `dmesg` and `iw list` |

## References

- iw documentation: https://wireless.wiki.kernel.org/en/users/documentation/iw
- Linux wireless regulatory: https://wireless.wiki.kernel.org/en/developers/regulatory
- `iw(8)` man page: https://man7.org/linux/man-pages/man8/iw.8.html
- Arch Wiki — Network configuration (wireless): https://wiki.archlinux.org/title/Network_configuration/Wireless
- nl80211 / cfg80211 overview: https://wireless.wiki.kernel.org/en/developers/documentation/nl80211

## Related

- [Wireless Reconnaissance & Traffic Analysis](Readme.md) — module index for this topic
- [Wireless-Reconnaissance-Methodology](Wireless-Reconnaissance-Methodology.md) — monitor-mode setup as step one of recon
- [Airodump-ng](Airodump-ng.md) — consumes the monitor interface iw prepares
- [Tcpdump-Wireless-Capture](Tcpdump-Wireless-Capture.md) — captures on the interface after iw sets the mode/channel
- [External-WiFi-Adapters-for-Penetration-Testing](../Wireless-Network-Cards-and-Adapters/External-WiFi-Adapters-for-Penetration-Testing.md) — pick an adapter whose driver supports monitor mode
- [Wireless-Network-Interface-Cards(WNICs)](../Wireless-Network-Cards-and-Adapters/Wireless-Network-Interface-Cards(WNICs).md) — the hardware iw configures
