# Four-Way Handshake Capture

Part of the [WPA/WPA2 Cracking](Readme.md) module: capturing the WPA/WPA2 four-way handshake with airodump-ng and a targeted deauthentication, verifying that all four messages were recorded, and saving the pcap for offline password cracking.

> **Warning:** Deauthenticating clients and capturing handshakes disrupts service and harvests crackable credential material. Perform only against networks you own or are explicitly authorised to test.

## Overview

WPA and WPA2-PSK cannot be cracked by collecting data packets — the encryption keys are dynamic. The one exchange that leaks crackable material is the **four-way handshake**, performed each time a client authenticates to the AP. Capturing this handshake gives an attacker the values needed to test password guesses offline. The workflow is: lock onto the target AP's channel and BSSID, capture to disk, force a connected client to re-authenticate (deauth), confirm the handshake landed, then take the pcap away for a dictionary or GPU attack.

- Prerequisite for every WPA/WPA2-PSK dictionary/brute-force attack
- Needs at least one connected client (or a client that will connect)
- Captured with `airodump-ng`; reconnection forced with `aireplay-ng`
- The saved `.cap` is cracked offline (see [Dictionary-Attacks](Dictionary-Attacks.md))

---

## Theory

After a client and AP agree on the Pairwise Master Key (PMK, derived from the passphrase + SSID), they run the four-way handshake to prove both know the PMK and to derive the session key (PTK) without ever sending the passphrase:

| Msg | Direction | Contains |
|---|---|---|
| M1 | AP → client | ANonce (AP's random nonce) |
| M2 | client → AP | SNonce + MIC (client proves it derived the PTK) |
| M3 | AP → client | GTK + MIC (AP confirms) |
| M4 | client → AP | ACK |

The attacker does not need to *break* the handshake live. Messages M1 and M2 expose the two nonces and the client's **MIC** (Message Integrity Code). Offline, a cracker guesses a passphrase, derives a candidate PMK → PTK, computes the MIC over M2, and compares it to the captured MIC. A match reveals the passphrase. Because the MIC is computed from the passphrase, handshake capture converts an online problem into an offline one bounded only by wordlist quality and cracking speed.

> The handshake never transmits the password, but it carries a proof of the password. Capture that proof and the guessing happens offline, invisibly.

---

## How It Works

1. Enable monitor mode.
2. Scan to identify the target's BSSID, channel, and a connected client (STATION).
3. Start a focused airodump-ng capture pinned to that channel and BSSID, writing to disk.
4. Send a targeted deauth to a connected client to force it to reconnect.
5. The client re-runs the four-way handshake; airodump-ng records it.
6. Verify the "WPA handshake" flag appears (and/or check M1-M4 in Wireshark).
7. Stop capture and move the `.cap`/`.pcapng` off-host for offline cracking.

---

## Commands

### Step 1 — Monitor mode

```bash
airmon-ng check kill
airmon-ng start wlan0
```

### Step 2 — Find the target

```bash
airodump-ng wlan0mon
```

Note BSSID, CH, ESSID, and a STATION MAC in the lower client list.

### Step 3 — Focused capture

```bash
airodump-ng --channel <CH> --bssid <AP_MAC> --write /tmp/handshake wlan0mon
```

### Step 4 — Targeted deauth (in a second terminal)

```bash
aireplay-ng --deauth 5 -a <AP_MAC> -c <CLIENT_MAC> wlan0mon
```

| Flag | Meaning |
|---|---|
| `--deauth 5` | Send 5 deauth bursts (small count — targeted, less disruptive) |
| `-a` | AP BSSID |
| `-c` | Specific client to kick (targeted is faster and quieter than broadcast) |

> Prefer a small, targeted deauth over `--deauth 0` broadcast: it forces one client to reconnect without knocking the whole network offline.

### Step 5 — Verify the capture

airodump-ng shows a confirmation in the top-right when a handshake is caught:

```text
CH  6 ][ Elapsed: 12 s ][ WPA handshake: 50:D4:F7:47:82:46
```

Cross-check with tools:

```bash
aircrack-ng /tmp/handshake-01.cap
```

```bash
tshark -r /tmp/handshake-01.cap -Y "eapol"
```

A complete capture shows four EAPOL frames (M1-M4); M1 + M2 is the minimum needed to crack.

---

## Example / Lab Walkthrough

Target `AI-Test`, BSSID `50:D4:F7:47:82:46`, channel 1, with a connected client `A2:14:7B:03:9D:11`.

```bash
airmon-ng check kill
airmon-ng start wlan0
airodump-ng wlan0mon                       # confirm BSSID/CH/client
airodump-ng --channel 1 --bssid 50:D4:F7:47:82:46 --write /tmp/ai wlan0mon
```

In another terminal, nudge the client:

```bash
aireplay-ng --deauth 5 -a 50:D4:F7:47:82:46 -c A2:14:7B:03:9D:11 wlan0mon
```

airodump-ng banner updates:

```text
CH  1 ][ Elapsed: 8 s ][ 2026-07-17 12:04 ][ WPA handshake: 50:D4:F7:47:82:46
```

Confirm and store:

```bash
aircrack-ng /tmp/ai-01.cap
```

```text
   1  50:D4:F7:47:82:46  AI-Test    WPA (1 handshake)
```

The `/tmp/ai-01.cap` is now ready for offline cracking.

---

## Best Practices

- Pin airodump-ng to a single channel and BSSID — channel-hopping often misses the four frames.
- Use a small **targeted** deauth (`-c <client>`) rather than a broadcast flood; it is faster and less disruptive.
- Confirm the handshake before leaving — a partial capture (missing M2) will not crack.
- If no client is connected, wait for one or capture a PMKID instead (clientless; see references).
- Keep the raw `.cap`; convert copies to hashcat/hcxtools formats rather than overwriting the original.

---

## Security Considerations

- Handshake capture is passive except for the deauth — the deauth itself is detectable by a WIDS.
- Defences: 802.11w (Protected Management Frames) blocks the deauth trigger; strong, long passphrases make the captured handshake practically uncrackable.
- WPA3-SAE resists offline dictionary attacks even after capture, unlike WPA2-PSK.
- Deauthenticating clients disrupts service — do it only within an authorised scope and minimise the count.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| No "WPA handshake" banner | Missed M1-M4 | Re-deauth; ensure locked to correct channel |
| Deauth has no effect | 802.11w (PMF) enabled | Wait for a natural (re)connection to capture |
| No clients listed | AP idle / no stations | Wait for a client, or try PMKID capture |
| Handshake won't crack later | Only M1 captured (no M2/MIC) | Recapture; verify EAPOL M2 present in tshark |
| Wrong channel captured | airodump channel-hopping | Add `--channel <CH>` to lock the radio |

---

## References

- Aircrack-ng airodump-ng: https://www.aircrack-ng.org/doku.php?id=airodump-ng
- Aircrack-ng deauthentication: https://www.aircrack-ng.org/doku.php?id=deauthentication
- IEEE 802.11i — WPA/WPA2 four-way handshake

---

## Related
- [WPA/WPA2 Cracking](Readme.md) — module index
- [WPA-and-WPA2-Cracking](WPA-and-WPA2-Cracking.md) — parent WPA/WPA2 attack workflow
- [Four-Way-Handshake-Process](../Wireless-Encryption-and-Authentication/Four-Way-Handshake-Process.md) — the protocol exchange in detail
- [Dictionary-Attacks](Dictionary-Attacks.md) — cracking the captured handshake offline
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — captures and verifies the handshake
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — forces the client reconnect that yields the handshake
- [Hashcat-WPA-WPA2-Cracking](../Cowpatty-and-Hash-Table-Attacks/Hashcat-WPA-WPA2-Cracking.md) — GPU cracking of the converted capture
- [Cowpatty](../Cowpatty-and-Hash-Table-Attacks/Cowpatty.md) — alternative handshake cracker
