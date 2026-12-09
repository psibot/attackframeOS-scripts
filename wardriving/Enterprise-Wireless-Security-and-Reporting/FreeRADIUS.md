# FreeRADIUS

This note in the [Enterprise Wireless Security & Reporting](Readme.md) module documents FreeRADIUS — the open-source RADIUS server used both to **build** a WPA2/WPA3-Enterprise authentication back end and, in its `hostapd-wpe`/`freeradius-wpe` variant, to **attack** one by impersonating it.

## Overview

RADIUS (Remote Authentication Dial-In User Service) is the authentication server in the 802.1X triangle: the supplicant (client) talks EAP to the authenticator (AP), which relays it to the RADIUS server that makes the accept/reject decision. **FreeRADIUS** is the de-facto open-source implementation. In a wireless assessment it appears in two roles:

- **Defence / lab:** stand up a legitimate RADIUS server to test [EAP methods](EAP-Methods.md), validate client certificate enforcement, and build a realistic WPA2-Enterprise lab.
- **Offence:** run a **rogue** RADIUS (via `hostapd-wpe`, historically the `freeradius-wpe` patch) that accepts any client and logs the inner MSCHAPv2 challenge/response, harvesting credentials from clients that fail to validate the server certificate.

> **Warning:** Running a rogue RADIUS/AP to capture credentials is only lawful with explicit written authorisation covering the target users and RF area. It captures real employee credentials — treat the output as sensitive evidence.

## Installation

```bash
# Legitimate FreeRADIUS server (Debian/Kali/Ubuntu)
sudo apt update
sudo apt install freeradius freeradius-utils

# hostapd-wpe (the modern rogue-AP + RADIUS credential-capture tool, ships in Kali)
sudo apt install hostapd-wpe
```

## Syntax

```bash
# Run FreeRADIUS in the foreground with full debug (the single most useful command)
sudo freeradius -X

# Test an authentication against it locally
radtest <user> <password> 127.0.0.1 0 <shared-secret>

# Launch a rogue enterprise AP + RADIUS that logs credentials
sudo hostapd-wpe /etc/hostapd-wpe/hostapd-wpe.conf
```

## Parameters / Key Files

| File / flag | Purpose |
|-------------|---------|
| `freeradius -X` | Run in foreground, verbose debug — shows every EAP step live |
| `/etc/freeradius/3.0/clients.conf` | Defines authenticators (APs) allowed to talk to the server + shared secret |
| `/etc/freeradius/3.0/users` | Local user/password back end (`bob Cleartext-Password := "pass"`) |
| `/etc/freeradius/3.0/mods-available/eap` | EAP method config: default method, TLS cert paths, PEAP/TTLS settings |
| `/etc/freeradius/3.0/certs/` | Server (and CA/client) certificates; `bootstrap` script generates test certs |
| `hostapd-wpe.conf` | Rogue AP: SSID, channel, EAP user, cert paths for the impersonated RADIUS |
| `hostapd-wpe.log` | Captured usernames + MSCHAPv2 challenge/response and cleartext (PAP) |

## Examples / Practical Usage

### Stand up a legitimate WPA2-Enterprise back end (lab/defence)

```bash
# 1. Add a test AP as a client
sudo tee -a /etc/freeradius/3.0/clients.conf >/dev/null <<'EOF'
client test-ap {
    ipaddr = 192.168.1.1
    secret = radius-shared-secret
}
EOF

# 2. Add a user
echo 'alice Cleartext-Password := "S3cur3Pass"' | sudo tee -a /etc/freeradius/3.0/users

# 3. Generate test certs and run in debug
cd /etc/freeradius/3.0/certs && sudo ./bootstrap
sudo freeradius -X

# 4. From another shell, verify
radtest alice S3cur3Pass 127.0.0.1 0 radius-shared-secret
```

Point the AP's 802.1X/RADIUS settings at this server's IP, secret, and port 1812.

### Rogue RADIUS credential capture (offence, authorised)

```bash
# Edit hostapd-wpe.conf: set ssid= to the target's SSID, interface= to your monitor-capable NIC
sudo hostapd-wpe /etc/hostapd-wpe/hostapd-wpe.conf

# Clients that don't validate the server cert associate and submit credentials.
# Captured hashes land in hostapd-wpe.log; crack MSCHAPv2 with hashcat:
hashcat -m 5500 -a 0 hostapd-wpe.log /usr/share/wordlists/rockyou.txt
```

## Tips

- `freeradius -X` beats reading logs — it prints the exact reason for every reject (bad secret, unknown user, cert mismatch).
- Use the `certs/bootstrap` script for a throwaway CA in labs; never reuse those keys in production.
- For rogue-AP work, match the target **SSID exactly** and use a stronger signal than the real AP to win client association.
- Pair with [Enterprise WPA Attacks (EAP)](Enterprise-WPA-Attacks-EAP.md) for the end-to-end capture-and-crack flow.

## Security Considerations

- A rogue RADIUS only succeeds when clients **skip server-certificate validation** — the finding to report is the missing validation, and the fix is to enforce CA + server-name pinning via GPO/MDM (see [EAP Methods](EAP-Methods.md)).
- Protect the real server's `clients.conf` shared secrets and private keys; a leaked secret lets an attacker impersonate an authenticator.
- Log and monitor RADIUS `Access-Reject` bursts — a spike can indicate an online guessing or rogue-authenticator attempt.

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| `radtest` returns `Access-Reject` | Wrong shared secret, user not in `users`, or EAP method mismatch — read `freeradius -X` output. |
| AP can't reach server | `clients.conf` missing the AP's IP, or firewall blocking UDP 1812/1813. |
| Clients ignore the rogue AP | Server-cert validation enforced (good defence) — no credentials captured. |
| Certs rejected in lab | Regenerate with `certs/bootstrap`; ensure system clock is correct (cert validity). |

## References

- [FreeRADIUS — Official documentation](https://www.freeradius.org/documentation/)
- [hostapd-wpe — GitHub](https://github.com/OpenSecurityResearch/hostapd-wpe)
- [Kali Tools — hostapd-wpe](https://www.kali.org/tools/hostapd-wpe/)

## Related

- [Enterprise Wireless Security & Reporting](Readme.md) — module index.
- [EAP Methods](EAP-Methods.md) — the authentication conversations RADIUS arbitrates.
- [Enterprise WPA Attacks (EAP)](Enterprise-WPA-Attacks-EAP.md) — rogue-RADIUS attack walkthrough.
- [RADIUS Server Assessment](RADIUS-Server-Assessment.md) — testing the production RADIUS server.
