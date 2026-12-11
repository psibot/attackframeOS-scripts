# Catchme

Catchme watches the air for specific things and alerts you the moment one shows
up — a known SSID, a BSSID, a Bluetooth device name or MAC.

## Setting targets

Press `c` on the helm (or start with `--catch`) and give a comma-separated list:

```bash
warcarrier --catch "CoffeeShop, 00:11:22:33:44:01, John's AirPods, AABBCCDDEEFF"
```

Targets can be network names, BSSIDs, Bluetooth device names or MACs, mixed
freely.

## Matching

- **Plain text, not case sensitive** — `coffeeshop` matches `CoffeeShop`. It's a
  substring match, not a regular expression.
- **MACs match with or without separators** — `aa:bb:cc`, `AABBCC` and
  `aa-bb-cc` are all the same.

## When one hits

WarCarrier beeps, plays a sound (`--no-sound` to skip it), shows an alert on the
helm, and writes a line to `catchme.log`:

```
time, target, device, position
```

Each device alerts **once per target**. Devices already seen this session count
too, so adding a target can alert straight away if it's already around you.

See [Recordings](recordings.md) for where `catchme.log` lives.
