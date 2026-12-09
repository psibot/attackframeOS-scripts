# Wireless Transmission Standards

- Wireless transmission standards define how IEEE 802.11 devices encode digital data onto radio waves at the physical (PHY) layer, covering modulation, spread spectrum, multiplexing, and antenna techniques that together determine the achievable data rate.

## Overview

- Every WiFi frame ultimately travels as an analog radio signal; the PHY layer is responsible for turning bits into that signal and back again.

- The key building blocks are **modulation** (how bits map to signal states), **spread spectrum / multiplexing** (DSSS, OFDM, OFDMA), **MIMO** (multiple antennas and spatial streams), **channel bonding** (wider channels), and **guard intervals** (spacing between symbols).

- The combination of these choices — negotiated per-link and even per-frame — yields the **PHY rate** (also called the data rate or link rate) advertised by tools such as `airodump-ng` and Wireshark.

- Understanding the PHY layer explains *why* a capture succeeds or fails: signal quality, modulation, and channel width all affect what an analyst can actually receive and decode.

---

## Theory

### From bits to radio waves

- A radio transmits by varying a **carrier wave** (a sine wave at the channel center frequency). Data is impressed on the carrier by changing its amplitude, phase, or both.

- The receiver samples the incoming signal, measures those variations, and reconstructs the original bits.

- A single measurable signal state is called a **symbol**. The number of distinct symbols determines how many bits each symbol carries: `bits per symbol = log2(number of states)`.

### Modulation schemes

- **BPSK (Binary Phase Shift Keying)** — 2 phase states, 1 bit per symbol. Very robust, used at low SNR / long range.

- **QPSK (Quadrature Phase Shift Keying)** — 4 phase states, 2 bits per symbol.

- **QAM (Quadrature Amplitude Modulation)** — varies both amplitude and phase to pack many states into one symbol:
    - 16-QAM → 4 bits/symbol
    - 64-QAM → 6 bits/symbol
    - 256-QAM (802.11ac) → 8 bits/symbol
    - 1024-QAM (802.11ax) → 10 bits/symbol
    - 4096-QAM (802.11be) → 12 bits/symbol

> Note: Higher-order QAM squeezes more bits into each symbol but packs the constellation points closer together, so it requires a strong, clean signal (high SNR). Denser modulation is the first thing to fail as distance or interference increases.

### Coding rate

- Not all transmitted bits are data — some are added for **forward error correction (FEC)**. The **coding rate** (e.g. 1/2, 2/3, 3/4, 5/6) expresses the fraction that is real payload.

- A coding rate of 3/4 means 3 of every 4 coded bits carry data; the rest provide redundancy to recover from bit errors.

### Modulation and Coding Scheme (MCS)

- Modern standards (802.11n onward) collapse the modulation type, coding rate, and spatial-stream count into a single **MCS index**. The AP and client pick an MCS dynamically via *rate adaptation* based on link quality.

---

## How It Works

### Spread spectrum: DSSS

- **DSSS (Direct-Sequence Spread Spectrum)** was used by legacy 802.11b. Each data bit is multiplied by a faster spreading code (chip sequence), spreading the signal across a wide ~22 MHz channel.

- Spreading makes the signal resilient to narrowband interference but is spectrally inefficient — 802.11b topped out at 11 Mbps.

### OFDM

- **OFDM (Orthogonal Frequency-Division Multiplexing)**, introduced with 802.11a/g and used through 802.11ac, splits a channel into many closely spaced **subcarriers** (tones). Each subcarrier is independently modulated and the tones are mathematically *orthogonal*, so they do not interfere despite overlapping.

- Parallel transmission across dozens of subcarriers is highly resilient to multipath fading and far more spectrally efficient than DSSS. A 20 MHz OFDM channel carries 52 usable data subcarriers.

### OFDMA

- **OFDMA (Orthogonal Frequency-Division Multiple Access)**, introduced with 802.11ax (Wi-Fi 6), extends OFDM by subdividing a channel into **Resource Units (RUs)** and assigning different RUs to different clients *within the same transmission*.

- Where OFDM serves one client per transmit opportunity, OFDMA serves many clients simultaneously, dramatically improving efficiency in dense environments (many small packets, IoT, etc.).

### MIMO and spatial streams

- **MIMO (Multiple-Input, Multiple-Output)** uses multiple antennas at both ends to transmit independent data streams — **spatial streams** — on the *same* channel at the *same* time, exploiting multipath as an advantage.

- Notation like **3x3:2** means 3 transmit antennas, 3 receive antennas, and 2 spatial streams. Each spatial stream multiplies the PHY rate.

- **MU-MIMO (Multi-User MIMO)** directs distinct spatial streams to *different* clients simultaneously (downlink in 802.11ac Wave 2, uplink and downlink in 802.11ax), rather than to a single client.

### Channel bonding

- **Channel bonding** joins adjacent 20 MHz channels into wider channels (40, 80, 160 MHz). More bandwidth means more subcarriers and proportionally higher rates.

- Wider channels leave fewer non-overlapping channels available and are more prone to interference, so they are practical mostly in the 5 GHz and 6 GHz bands.

### Guard interval

- Between OFDM symbols a **guard interval (GI)** is inserted to prevent inter-symbol interference from delayed multipath echoes.

- A **short GI** (400 ns vs the standard 800 ns) shortens the gap, raising throughput by ~11% when the RF environment is clean. 802.11ax adds longer 1600 ns / 3200 ns GIs for outdoor and OFDMA use.

### Deriving the PHY rate

- The nominal PHY rate can be reconstructed from the PHY parameters:

```text
PHY rate = (data subcarriers x bits-per-symbol x coding-rate x spatial-streams)
           / symbol-duration (including guard interval)
```

- Example — 802.11n, 20 MHz, MCS 7 (64-QAM, 5/6 coding), 1 spatial stream, short GI:
    - 52 data subcarriers x 6 bits x 5/6 = 260 data bits per symbol
    - symbol duration with short GI = 3.6 microseconds
    - 260 / 3.6 microseconds = ~72.2 Mbps

---

## Key Details

### Modulation, coding, and approximate rates

| MCS / Mode | Modulation | Coding | Bits/symbol | Approx. single-stream rate (20 MHz, short GI) |
|-----------|-----------|--------|-------------|-----------------------------------------------|
| MCS 0     | BPSK      | 1/2    | 1           | ~7.2 Mbps    |
| MCS 1     | QPSK      | 1/2    | 2           | ~14.4 Mbps   |
| MCS 2     | QPSK      | 3/4    | 2           | ~21.7 Mbps   |
| MCS 3     | 16-QAM    | 1/2    | 4           | ~28.9 Mbps   |
| MCS 4     | 16-QAM    | 3/4    | 4           | ~43.3 Mbps   |
| MCS 5     | 64-QAM    | 2/3    | 6           | ~57.8 Mbps   |
| MCS 7     | 64-QAM    | 5/6    | 6           | ~72.2 Mbps   |
| MCS 8     | 256-QAM   | 3/4    | 8           | ~86.7 Mbps (802.11ac) |
| MCS 9     | 256-QAM   | 5/6    | 8           | ~96.3 Mbps (802.11ac) |
| MCS 11    | 1024-QAM  | 5/6    | 10          | ~120 Mbps (802.11ax)  |

> Note: Rates scale roughly linearly with the number of spatial streams and with channel width (a 40 MHz channel roughly doubles a 20 MHz rate). Real throughput is 40–60% of the PHY rate after MAC overhead, contention, and retransmissions.

### PHY generations at a glance

| Standard | PHY technique | Modulation ceiling | Multi-antenna |
|----------|--------------|--------------------|---------------|
| 802.11b  | DSSS         | (CCK) ~11 Mbps     | No            |
| 802.11a/g| OFDM         | 64-QAM             | No            |
| 802.11n  | OFDM         | 64-QAM             | MIMO          |
| 802.11ac | OFDM         | 256-QAM            | MU-MIMO (DL)  |
| 802.11ax | OFDMA + OFDM | 1024-QAM           | MU-MIMO (UL+DL)|
| 802.11be | OFDMA + OFDM | 4096-QAM           | MU-MIMO + MLO |

---

## Practical Relevance

- **Monitor mode + radiotap expose the PHY.** When a wireless NIC is placed in monitor mode, each captured frame is prefixed with a **radiotap header** — a metadata block the driver fills in describing exactly how the frame was received: channel/frequency, signal strength (dBm), MCS index, channel width, guard interval, and spatial-stream count. None of this is visible on a normal managed-mode interface.

- In Wireshark, the radiotap fields (`radiotap.datarate`, `radiotap.mcs.index`, `radiotap.channel.freq`, `radiotap.dbm_antsignal`) let an analyst fingerprint a device's capabilities, gauge distance by signal strength, and confirm they are on the right channel.

- **Rate and modulation reveal link quality.** A target seen at MCS 0 / BPSK is far away or in a noisy RF environment; capturing its handshake reliably may require a better antenna or closer position. High-QAM frames imply a strong, close link.

- **Capture completeness depends on PHY match.** A capture adapter that does not support the target's channel width (e.g. 80 MHz VHT) or spatial-stream count may miss or corrupt frames. Matching the adapter's PHY capabilities to the target is essential for reliable handshake and PMKID capture.

- **MU-MIMO / OFDMA complicate sniffing.** Simultaneous multi-user transmissions can be harder to capture cleanly with a single-antenna adapter, which is one reason modern Wi-Fi 6 targets are more troublesome to audit than legacy networks.

---

## Best Practices

- Use an adapter whose chipset supports monitor mode *and* the PHY features (band, channel width, 802.11ac/ax) of your targets — see [Wireless-Network-Interface-Cards(WNICs)](../Wireless-Network-Cards-and-Adapters/Wireless-Network-Interface-Cards(WNICs).md).

- Always inspect the radiotap header (signal, MCS, channel width) when triaging a weak or incomplete capture rather than assuming the tool is at fault.

- Lock the monitor interface to the target's exact channel and width; a mismatched width silently drops frames.

- Prefer a directional or high-gain antenna when a target only appears at low MCS indices — improving SNR raises the modulation the link can sustain and makes captures more reliable.

- Correlate PHY rate with distance and obstacles during a site survey to plan capture positions.

---

## Commands

- Reading the PHY parameters a link is actually using is part of everyday recon and capture triage. The commands below surface modulation, MCS, channel width, and per-frame radiotap metadata.

```bash
# List the PHY capabilities the adapter supports (bands, channel widths, HT/VHT/HE, MCS sets)
iw phy

# Show the interface's current channel, width, and center frequency
iw dev wlan0 info

# Live per-network PHY rate + MCS while scanning (RATE and MCS columns)
sudo airodump-ng wlan0mon

# Capture with a radiotap header so PHY metadata is preserved for offline analysis
sudo airodump-ng --write capture --output-format pcapng wlan0mon
```

```bash
# Extract per-frame PHY details from a capture with Wireshark's CLI
tshark -r capture.pcapng -Y wlan \
  -T fields -e radiotap.channel.freq -e radiotap.mcs.index \
  -e radiotap.datarate -e radiotap.dbm_antsignal
```

> **Tip:** In the Wireshark GUI, add `radiotap.mcs.index`, `radiotap.channel.freq`, and `radiotap.dbm_antsignal` as custom columns to fingerprint a target's PHY capabilities and signal strength at a glance.

## Security Considerations

- **PHY leaks capability and location.** Radiotap metadata (MCS, channel width, spatial streams, dBm) is populated by *your* driver on receive, not sent by the target — but the target's beacons and probe responses advertise supported rates, HT/VHT/HE capabilities, and spatial-stream counts in the clear, letting an attacker fingerprint the AP model and plan an optimal capture position before touching the network.

- **Downgrade and rate manipulation.** An attacker who forces a client onto a lower MCS (via interference, jamming, or a rogue AP that advertises reduced capabilities) degrades throughput and can widen the window for handshake capture. High-order QAM failing under noise is the same physics an [RF jammer](../Wireless-Denial-of-Service-Attacks/RF-Jamming-Attacks.md) exploits.

- **Capture feasibility is a defensive variable too.** Networks that run exclusively on wide 5/6 GHz channels with MU-MIMO/OFDMA are materially harder to sniff with a single-antenna adapter, which incidentally raises the bar for a passive eavesdropper.

> **Note:** Reading PHY parameters is passive and non-intrusive, but any active step it informs — deauth, handshake capture, or rogue-AP staging — must stay within an authorized engagement scope.

**Blue-team detection & mitigation**

- **Detection:** A [WIDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) can flag anomalous PHY behaviour — a legitimate client suddenly transmitting at BPSK/MCS 0 near the AP, or unexpected management frames at rates that do not match the client's advertised capabilities, both suggest interference or spoofing.
- **Mitigation:** Enable Protected Management Frames (802.11w) so capability and management exchanges cannot be trivially forged; monitor for sustained low-MCS operation as a jamming/interference indicator; and prefer 5/6 GHz with WPA3 to shrink the passive-capture surface. See [Wireless Hardening Best Practices](../Enterprise-Wireless-Security-and-Reporting/Wireless-Hardening-Best-Practices.md).

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| `airodump-ng` shows a network but never captures its data frames | Adapter channel width does not match the AP (e.g. AP is 80 MHz VHT, adapter locked to 20 MHz). Set the matching width with `iw dev wlan0 set freq <freq> 80 <center-freq>`. |
| Target only appears at MCS 0 / BPSK, handshakes incomplete | Weak SNR — target is distant or obstructed. Use a directional/high-gain antenna or move closer to raise the modulation the link sustains. |
| Radiotap MCS/width fields are blank in Wireshark | Frames were captured in managed mode or the driver does not export full radiotap. Recapture in monitor mode with a chipset that supports it. |
| Wi-Fi 6 (802.11ax) target frames captured partially or corrupted | OFDMA/MU-MIMO multi-user transmissions are hard to capture cleanly with a single-antenna adapter. Use a multi-antenna adapter and lock to the exact channel/width. |
| PHY rate far lower than expected on a strong link | Short guard interval or channel bonding disabled on the AP, or the adapter negotiated a legacy rate. Confirm the AP's HT/VHT/HE settings and the adapter's supported MCS set with `iw phy`. |

## References

- IEEE 802.11-2020, Physical Layer (PHY) specifications: https://standards.ieee.org/standard/802_11-2020.html
- Radiotap header definition: https://www.radiotap.org/
- MCS rate tables (MCS Index chart): https://en.wikipedia.org/wiki/IEEE_802.11n-2009#Data_rates

## Related
- [Introduction to Wireless Networks](Readme.md) — module index for wireless fundamentals
- [802.11-Network-Types](802.11-Network-Types.md) — the 802.11 amendments and frame types that ride on these PHY techniques
- [Frequency-Bands-and-Channels](Frequency-Bands-and-Channels.md) — the bands and channel widths that PHY rates depend on
- [Wireless-Penetration-Testing](Wireless-Penetration-Testing.md) — how PHY fundamentals fit the overall WiFi testing workflow
- [Wireless-Network-Interface-Cards(WNICs)](../Wireless-Network-Cards-and-Adapters/Wireless-Network-Interface-Cards(WNICs).md) — matching adapter PHY capabilities to targets
- [iw-and-iwconfig](../Wireless-Reconnaissance-and-Traffic-Analysis/iw-and-iwconfig.md) — reading and setting PHY parameters on a wireless interface
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — the tool that surfaces PHY rate, MCS, and signal per network
- [Wireless-Reconnaissance-Methodology](../Wireless-Reconnaissance-and-Traffic-Analysis/Wireless-Reconnaissance-Methodology.md) — using PHY details during recon
