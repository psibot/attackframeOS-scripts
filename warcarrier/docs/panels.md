# The helm

The screen is one glance at the drive: where you are, what's on the air, and how
it's secured. It's a Textual app, so it adapts to the terminal size.

```
 ◢ WARCARRIER  kismet 12 live / 12 session APs · 1/1 sources   gps 3D FIX   2026-12-03 21:43:42
╭ Position ─────────────╮╭ Access points ──────────────────────────────────────────╮╭ Security ──╮
│ Fix    3D FIX (3/4)   ││ SSID         BSSID              CH  dBm Security   Cli  ││      live  │
│ Lat    33.918861° S   ││ CoffeeShop   00:11:22:33:44:01   1  -47 Open           ││ WPA3    1  │
│ Lon    18.423300° E   ││ HomeNet-2G   00:11:22:33:44:02   6  -52 WPA2-PSK…   3  ││ WPA2    7  │
╰───────────────────────╯╰─────────────────────────────────────────────────────────╯╰────────────╯
╭ 2.4 GHz channels ──────────────────╮╭ 5 / 6 GHz channels ─────────────────────────────────╮
```

## Panels

| Panel | From | What |
|-------|------|------|
| **Position** | gpsd | fix (2D/3D), signed lat/lon with hemisphere, altitude, speed, track, climb, receiver |
| **Satellites** | gpsd | every constellation gpsd reports (GPS, GLONASS, Galileo, BeiDou, …), elevation, azimuth, signal, used |
| **Access points** | Kismet | live APs, strongest first: SSID, BSSID, channel, dBm, security, clients, vendor |
| **Bluetooth** | Kismet | live Classic and Low Energy devices: name, MAC, radio, dBm, kind (watch, audio, …), vendor |
| **Security** | Kismet | WPA3 / WPA2 / WPA / WEP / Open counts, live and for the whole session |
| **Recorder** | WarCarrier | where recordings go, waypoint and snapshot counts, Catchme targets and hits |
| **Channels** | Kismet | APs per channel, 2.4 GHz (1–13) and 5 / 6 GHz (6 GHz numbers in magenta) |
| **Live access points** | Kismet | sparkline of how many APs are live, over time |

## "Live" vs session

A device is **live** if Kismet heard it in the last 120 seconds — change the
window with `--window SECS`. The Security panel shows both the live counts and
the session totals, so you see what's around you *now* against everything seen
on the drive.

## Bluetooth

The Bluetooth panel needs a Bluetooth source in Kismet. `af-wardrive start -b`
adds the built-in adapter (`hci0`); without a Bluetooth source the panel stays
empty.

## Safety of the display

SSIDs and device names are treated as hostile: control characters and markup are
neutralised before they reach the screen, so a crafted network name can't
scramble the helm.
