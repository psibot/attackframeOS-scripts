---
title: Tools
description: Every AttackFrame tool, what it's for and where to start.
---
# Tools

These ship as separate folders in
[attackframeOS-scripts](https://github.com/psibot/attackframeOS-scripts), so you
can use any of them without the OS.

## Wireless and radio

| Tool | Use it to |
| --- | --- |
| [WarCarrier](../warcarrier/index.md) | Watch GPS, access points, security and channels live while you drive |
| [afwifi](../afwifi/index.md) | Manage adapters and monitor mode, and install or launch Wi-Fi audit tools |
| [SDR bench](../sdr/index.md) | Calibrate SDR cards and health-check the whole set |

## Hardware

| Tool | Use it to |
| --- | --- |
| [Pico toolkit](../picos/index.md) | Back up and restore a Pico W or Pico 2 W, and run AtomDucky on it |

## Recon

| Tool | Use it to |
| --- | --- |
| [recce](recce.md) | Run external recon with a queue, a scope gate and findings ready to report |
| [lanrecce](lanrecce.md) | Assess an internal network from a web console or the CLI |

## Connectivity

| Tool | Use it to |
| --- | --- |
| [qvpn](qvpn.md) | Browse VPN Gate servers and connect to one |

## Where results go

Scan results are saved in `~/Documents/AttackFrame/`, in a folder per tool. The
tools refuse to save them inside a git repo, so client data can't be committed by
accident. Set `AF_OUTPUT` to use a different base folder. recce is the exception:
it keeps results in its own database.

!!! warning "Authorised use only"
    Only use these on networks, devices and signals you own or have written
    permission to test.
