# Adapters & monitor mode

`afwifi/adapters.py` is the adapter-side analog of the SDR tool's
`devices.py`: it enumerates each Wi-Fi interface, works out its driver /
chipset / supported modes, and flips it between managed and monitor mode.

Everything is driven through `iw` and `ip`, with an `airmon-ng` fallback — no
hard Python dependencies.

## Listing

```bash
./afwifi.sh --cli --adapters
```

```
  wlan1      phy2  mode=managed   driver=rtw88_8812au MONITOR-OK
        mac=e0:3f:49:92:b2:68  modes=[IBSS,managed,AP,AP/VLAN,monitor]
        Realtek RTL8812AU (Alfa AWUS036ACH) - aircrack-ng/rtl8812au
  wlan0      phy0  mode=managed   driver=iwlwifi      MONITOR-OK
        mac=78:2b:46:9e:ca:55  modes=[IBSS,managed,AP,...,monitor]
        Intel - monitor often works, injection patchy
```

Each line reports the interface, its `phy`, current mode, kernel driver and
whether the radio advertises a `monitor` mode. The second line adds the MAC and
the full supported-mode list; the third is the chipset note, if known.

## Monitor / managed

```bash
sudo ./afwifi.sh --cli --monitor wlan0       # iw path (keeps the name)
sudo ./afwifi.sh --cli --monitor wlan0 --airmon   # airmon-ng (often -> wlan0mon)
sudo ./afwifi.sh --cli --managed wlan0mon    # back to managed + restart NM/wpa_supplicant
```

- The **iw path** does `ip link down` → `iw set monitor none` → `ip link up`
  and keeps the interface name.
- The **airmon-ng path** (`--airmon`) runs `airmon-ng check kill` first and
  usually produces a new `…mon` interface; the new name is reported back.
- `--managed` returns the card to managed mode and restarts `NetworkManager`
  and `wpa_supplicant` so normal Wi-Fi comes back.

Add `--txpower <mBm>` to a `--monitor` call to also set TX power (e.g. `3000`
for 30 dBm), regulatory domain permitting — you may need `iw reg set <CC>`
first.

All of this needs **root**; without it afwifi tells you to re-run under `sudo`.

## Chipset knowledge

`KNOWN_CHIPSETS` in `adapters.py` maps a driver module to a human note, carrying
forward the adapter lore from the old scripts — the Alfa AWUS1900 (`8814au`),
the Alfa AWUS036ACH (`8812au` / `88XXau`), the MediaTek `mt7612u`/`mt7921u`
cards, the Atheros `ath9k_htc` reference card, and the out-of-tree
[morrownr](https://github.com/morrownr) drivers.

Add entries as you qualify new cards:

```python
KNOWN_CHIPSETS = {
    "mt7925u": "MediaTek MT7925U - Wi-Fi 7, in-kernel",
    # ...
}
```

The matching driver install for a card lives in the [registry](tools.md) under
the **drivers** category (`rtl8814au`, `rtl8812au`, `rtl88x2bu`).
