# Hidden SSID Discovery

Part of [Wireless Reconnaissance & Traffic Analysis](Readme.md). Hidden (cloaked) SSIDs omit the network name from their beacons, but the name still travels in probe and association frames — so a listener can recover it passively or force it out with a targeted deauthentication.

## Overview

"Hiding" an SSID means the access point stops broadcasting its network name in beacon frames, showing a blank or `<length: N>` field in tools like [airodump-ng](Airodump-ng.md). This is a weak, obscurity-only control: the name is never actually secret because clients must speak it aloud to connect. Discovering a hidden SSID is a routine reconnaissance task — either wait for a client to reveal it, or nudge one into reconnecting so it does.

> Note: A hidden SSID provides no real security. It is trivially defeated and can even make client devices *more* discoverable, since they constantly probe for the cloaked name wherever they go.

## Theory

An SSID appears in several 802.11 frame types, and cloaking only removes it from one of them:

| Frame | Direction | Carries SSID when hidden? |
|---|---|---|
| Beacon | AP → broadcast | No (blanked when hidden) |
| Probe request | Client → AP | Yes, if the client names the network |
| Probe response | AP → client | Yes (in reply to a directed probe) |
| Association request | Client → AP | Yes — always contains the SSID |
| Reassociation request | Client → AP | Yes |

Because association and directed probe frames must contain the plaintext SSID for the handshake to work, any moment a client joins or rejoins the network leaks the name. Forcing a rejoin (via deauth) simply speeds up an event that happens naturally.

## How It Works

Two paths to the name:

1. **Passive wait** — listen on the AP's channel until any client sends a probe request/response or association request naming the network; read the SSID from that frame.
2. **Active reveal** — if no client reconnects on its own, send a targeted [deauthentication](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) to a connected client. The client drops, then automatically reassociates, and its association request (or directed probe) carries the SSID in cleartext.

Either way you then read the SSID out of the captured frame in airodump-ng (which auto-fills the ESSID) or [Wireshark](Wireshark-for-WiFi-Analysis.md).

## Commands

Lock onto the hidden AP's channel and watch for the SSID to populate:

```bash
sudo airodump-ng -c 36 --bssid AA:BB:CC:DD:EE:FF wlan0mon
```

If no client reconnects, deauth a known client to force reassociation:

```bash
sudo aireplay-ng -0 3 -a AA:BB:CC:DD:EE:FF -c 11:22:33:44:55:66 wlan0mon
```

Read the SSID directly from association/probe frames in a capture with `tshark`:

```bash
tshark -r capture.pcap -Y "wlan.fc.type_subtype == 0x00 || wlan.fc.type_subtype == 0x04" \
  -T fields -e wlan.bssid -e wlan.ssid
```

Do the same interactively in [Bettercap](Bettercap.md):

```text
wifi.recon on
wifi.recon.channel 36
wifi.deauth AA:BB:CC:DD:EE:FF
wifi.show
```

## Example / Lab Walkthrough

Revealing a cloaked lab network:

1. **Spot the hidden AP**: an airodump sweep shows a WPA2 AP on channel 36 with ESSID `<length: 8>` and one associated client `11:22:33:44:55:66`.
2. **Lock and listen**: `airodump-ng -c 36 --bssid AA:BB:CC:DD:EE:FF wlan0mon`. After a minute nothing reveals the name — the client is idle.
3. **Force reassociation**: from a second terminal, `aireplay-ng -0 3 -a AA:BB:CC:DD:EE:FF -c 11:22:33:44:55:66 wlan0mon`.
4. **Read the name**: the client reconnects; airodump's ESSID column now shows `LabGuest8`. As a cross-check, `tshark` on the capture prints `LabGuest8` from the association request.
5. **Proceed**: with the name known, treat it as a normal target and continue per [Wireless-Reconnaissance-Methodology](Wireless-Reconnaissance-Methodology.md).

## Best Practices

- Prefer the passive wait when clients are active — it is silent and non-disruptive.
- Use the smallest deauth burst that works (a few frames); flooding is noisy and unnecessary once the client rejoins.
- Confirm the recovered name from more than one frame type (probe + association) to avoid a spoofed decoy.
- Note that some clients probe for the hidden SSID as they move — capturing those probes elsewhere can reveal the name without touching the target AP.

## Security Considerations

- Deauthentication is an active, disruptive attack that a WIDS can detect and log — only run it inside your authorized scope.
- Hidden-SSID probing collects client MAC addresses and preferred-network data (PII); handle it per your data policy.
- As a defender: do not rely on SSID cloaking for security — it is trivially bypassed and hurts client privacy. Use strong WPA2/WPA3 and 802.11w (PMF) instead.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| SSID never appears | No client activity — send a targeted deauth to force reassociation |
| Deauth has no effect | AP enforces 802.11w (PMF) — deauths are rejected; wait for natural reconnection instead |
| Wrong/garbled name | Captured a decoy probe — confirm with an association request frame |
| Client won't reconnect | Wrong client MAC or client moved off — target a different associated station |
| Not seeing association frames | Wrong channel — lock the AP's exact channel with `-c` |

## References

- Aircrack-ng deauth documentation: https://www.aircrack-ng.org/doku.php?id=deauthentication
- Wireshark 802.11 wiki: https://wiki.wireshark.org/Wi-Fi
- IEEE 802.11 management frames: https://en.wikipedia.org/wiki/802.11_Frame_Types

## Related

- [Wireless Reconnaissance & Traffic Analysis](Readme.md) — module index for this topic
- [Wireless-Reconnaissance-Methodology](Wireless-Reconnaissance-Methodology.md) — where hidden-SSID discovery fits in recon
- [Airodump-ng](Airodump-ng.md) — auto-populates the ESSID once a client reveals it
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — forces the client reconnection that leaks the name
- [Wireshark-for-WiFi-Analysis](Wireshark-for-WiFi-Analysis.md) — read the SSID out of probe/association frames
- [Bettercap](Bettercap.md) — interactive recon and deauth to reveal cloaked networks
