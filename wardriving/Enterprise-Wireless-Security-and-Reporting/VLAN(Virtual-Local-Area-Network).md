# VLAN (Virtual Local Area Network)

Part of [Enterprise Wireless Security & Reporting](Readme.md) — VLAN segmentation is the control that contains a compromised wireless segment and keeps a cracked guest SSID from reaching internal assets.

## Overview

A **VLAN (Virtual Local Area Network)** is a logical segmentation of a physical network that allows devices to communicate as if they are on the same local network, regardless of their physical location.

VLANs are implemented on network switches (and VLAN-aware access points) to improve performance, security, and manageability. In wireless engagements they matter because an enterprise AP can map each SSID — or each authenticated user — onto a separate VLAN, so a foothold on the guest network is isolated from the corporate LAN.

## Theory

Key concepts:

- VLANs divide a network into **separate broadcast domains**.
- Devices in the same VLAN can communicate directly at Layer 2.
- Devices in different VLANs require **Layer 3 routing** to communicate.
- VLANs are identified using **VLAN IDs (1–4094)**; VLAN 1 is the default, and 4095 is reserved.

Objectives of deploying VLANs:

- Network segmentation and traffic isolation.
- Improved security through broadcast-domain separation.
- Reduced broadcast traffic and better network performance.
- Logical grouping independent of physical location.
- Simplified, centralized network management.

## How It Works

### VLAN Tagging (IEEE 802.1Q)

- VLAN tagging is defined by the **IEEE 802.1Q** standard.
- A 4-byte 802.1Q tag is inserted into the Ethernet frame to identify VLAN membership (12-bit VLAN ID, giving the 1–4094 range).
- Tagging is used on **trunk ports** to carry multiple VLANs over a single link.

### Port Types

| Port type | Behavior | Typical use |
|-----------|----------|-------------|
| **Access port** | Assigned to a single VLAN; carries untagged frames | End devices (PCs, phones, APs) |
| **Trunk port** | Carries multiple VLANs using 802.1Q tags | Switch-to-switch, switch-to-router, switch-to-AP |

### Types of VLANs

| Type | Purpose |
|------|---------|
| **Default VLAN** | Usually VLAN 1; every switch port belongs to it out of the box |
| **Data VLAN** | Carries user-generated traffic |
| **Voice VLAN** | Dedicated to VoIP traffic for QoS |
| **Management VLAN** | Remote management (SSH, SNMP) — should not be VLAN 1 |
| **Native VLAN** | Carries untagged traffic on a trunk link |

### Inter-VLAN Communication

Devices in different VLANs cannot communicate directly. To route between them:

- Use a **Router (Router-on-a-Stick)** with 802.1Q sub-interfaces, or
- Use a **Layer 3 (multilayer) switch** with switched virtual interfaces (SVIs).

> **Note:** The native VLAN is the one weak point of a trunk — its frames travel untagged. Leaving the native VLAN at the default (VLAN 1) is what makes double-tagging VLAN-hopping possible.

## Commands

Cisco IOS — create VLANs and assign ports:

```text
Switch(config)# vlan 10
Switch(config-vlan)# name HR
Switch(config)# interface fa0/1
Switch(config-if)# switchport mode access
Switch(config-if)# switchport access vlan 10

Switch(config)# interface fa0/24
Switch(config-if)# switchport mode trunk
Switch(config-if)# switchport trunk native vlan 999
Switch(config-if)# switchport trunk allowed vlan 10,20,30
```

Linux — create an 802.1Q tagged sub-interface (useful when building a segmented lab or a router-on-a-stick):

```bash
# Load the 802.1Q module and create a tagged interface for VLAN 10
modprobe 8021q
ip link add link eth0 name eth0.10 type vlan id 10
ip addr add 192.168.10.1/24 dev eth0.10
ip link set eth0.10 up
```

Dynamic per-user VLAN assignment from RADIUS on a hostapd-based AP — the enterprise mechanism that puts each authenticated wireless client on the right VLAN:

```ini
# hostapd.conf — accept VLAN IDs pushed by the RADIUS server
ieee8021x=1
dynamic_vlan=1
vlan_file=/etc/hostapd/hostapd.vlan
```

```text
# RADIUS Access-Accept reply attributes that select VLAN 10
Tunnel-Type = VLAN
Tunnel-Medium-Type = IEEE-802
Tunnel-Private-Group-Id = "10"
```

## Example / Lab Walkthrough

Devices within the same VLAN can communicate directly, while communication between VLANs requires routing:

| VLAN ID | Department | Devices  |
|---------|-----------|----------|
| 10      | HR        | PC1, PC2 |
| 20      | Sales     | PC3, PC4 |
| 30      | IT        | PC5, PC6 |

- VLAN 10 → PC1, PC2
- VLAN 20 → PC3, PC4
- VLAN 30 → PC5, PC6

There is **no direct communication between VLANs** — PC1 (VLAN 10) cannot reach PC3 (VLAN 20) without a router or L3 switch. In a wireless lab, map the guest SSID to VLAN 40 and prove from a cracked guest client that the internal VLANs are unreachable.

## Best Practices

- Never use VLAN 1 for user data or management traffic.
- Set the trunk **native VLAN to an unused, dedicated ID** (e.g. 999) and never carry user data on it.
- Explicitly prune trunks with `switchport trunk allowed vlan` — do not allow all VLANs.
- Disable Dynamic Trunking Protocol (DTP) on access ports (`switchport nonegotiate`).
- Shut down unused ports and place them in a dead-end VLAN.
- Use private VLANs or a separate isolated VLAN for guest/wireless traffic.

## Security Considerations

VLANs are a segmentation control, not an isolation guarantee — several Layer 2 attacks defeat weak configurations:

- **VLAN hopping via switch spoofing** — a host negotiates a trunk (DTP) and gains access to all VLANs.
- **Double-tagging** — an attacker on the native VLAN stacks two 802.1Q tags; the first is stripped and the frame leaks into the target VLAN (one-way).
- **Misconfigured trunk ports** — ports left in dynamic/auto mode or trunking to end devices.
- **Native VLAN abuse** — untagged frames on the default native VLAN.

> **Warning:** Only test VLAN-hopping and segmentation-bypass techniques against networks you are explicitly authorized to assess. Crossing VLAN boundaries reaches systems outside the intended scope.

**Detection (blue team):**

- Alert on unexpected DTP/trunk negotiation and on ports flapping between access and trunk.
- Monitor for double-encapsulated (nested 802.1Q) frames at the IDS/switch.
- Log MAC-address changes and port-security violations; watch for CDP/DTP frames from access ports.

**Mitigation:**

- Disable unused ports and use non-default VLAN IDs.
- Properly configure trunk ports and change the default native VLAN.
- Implement port security and hard-set access ports to `switchport mode access`.
- Enforce ACLs / firewall rules between VLANs at the Layer 3 boundary.

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| Two hosts in the same VLAN can't reach each other | Ports assigned to different VLANs, or a trunk isn't allowing the VLAN — check `show vlan brief` / `switchport access vlan` |
| Trunk carries no traffic for a VLAN | VLAN pruned by `switchport trunk allowed vlan` — add the VLAN to the allowed list |
| Client on wrong VLAN after 802.1X auth | RADIUS not returning `Tunnel-Private-Group-Id`, or `dynamic_vlan` not enabled in `hostapd.conf` |
| Untagged frames leaking between segments | Native VLAN mismatch across the trunk — set the same non-default native VLAN on both ends |
| Guest client can reach internal hosts | Inter-VLAN routing/ACL misconfigured; guest VLAN not isolated at Layer 3 |

## References

- [IEEE 802.1Q-2022 — Bridges and Bridged Networks](https://standards.ieee.org/ieee/802.1Q/10323/)
- [Cisco — VLANs and Trunking Configuration Guide](https://www.cisco.com/c/en/us/support/docs/lan-switching/vlan/10023-3.html)
- [NIST SP 800-153 — Guidelines for Securing Wireless LANs](https://csrc.nist.gov/pubs/sp/800/153/final)
- [hostapd — Dynamic VLAN configuration](https://w1.fi/cgit/hostap/tree/hostapd/hostapd.conf)

## Related

- [TP-Link-EAP110-Access-Point](../Wireless-Network-Cards-and-Adapters/TP-Link-EAP110-Access-Point.md) — configures VLANs on this AP
- [Wireless-Authentication](../Wireless-Encryption-and-Authentication/Wireless-Authentication.md) — segmentation complements access control
- [Real-Life-Wi-Fi-Penetration-Testing-Scenario](Real-Life-Wi-Fi-Penetration-Testing-Scenario.md) — segmentation in engagement
- [FreeRADIUS](FreeRADIUS.md) — drives dynamic per-user VLAN assignment
- [Wireless-Hardening-Best-Practices](Wireless-Hardening-Best-Practices.md) — VLAN segmentation as a hardening control
- [Enterprise Wireless Security & Reporting](Readme.md) — module index
