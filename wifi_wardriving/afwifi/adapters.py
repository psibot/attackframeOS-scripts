"""Wi-Fi adapter registry and monitor-mode management.

The adapter-side analog of sdrcal's devices.py: enumerate the Wi-Fi interfaces
on this box, work out driver / chipset / supported modes, and flip an interface
between managed and monitor mode. Everything is driven through `iw` / `ip` with
an `airmon-ng` fallback, so there are no hard Python dependencies.

KNOWN_CHIPSETS maps driver module -> a note about the card, carrying forward the
hard-won adapter knowledge from the old scripts (e.g. the Alfa AWUS1900 / 8814au
and the morrownr out-of-tree drivers). Add entries as you qualify new cards.
"""
from __future__ import annotations

import glob
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from typing import Optional


# --- Driver / chipset knowledge. Add new cards here. -----------------------
KNOWN_CHIPSETS: dict[str, str] = {
    "8814au":   "Realtek RTL8814AU (Alfa AWUS1900) - out-of-tree, morrownr/8814au",
    "8821au":   "Realtek RTL8821AU/CU (Alfa AWUS036ACHM) - morrownr/8821au",
    "88XXau":   "Realtek RTL88x2BU/8812AU (Alfa AWUS036ACH) - aircrack-ng/rtl8812au",
    "8812au":   "Realtek RTL8812AU (Alfa AWUS036ACH) - aircrack-ng/rtl8812au",
    "88x2bu":   "Realtek RTL8812BU/8822BU - morrownr/88x2bu-20210702",
    "rtw_8822be": "Realtek RTL8822BE (internal) - limited monitor/injection",
    "mt7921u":  "MediaTek MT7921AU - in-kernel, good monitor/injection",
    "mt7612u":  "MediaTek MT7612U (Alfa AWUS036ACM) - in-kernel, excellent",
    "ath9k_htc": "Atheros AR9271 (Alfa AWUS036NHA / TL-WN722N v1) - reference card",
    "ath9k":    "Atheros ath9k - solid monitor/injection",
    "rt2800usb": "Ralink RT2800 - classic, reliable",
    "carl9170": "Atheros AR9170 - monitor OK",
    "brcmfmac": "Broadcom FullMAC - usually NO monitor/injection",
    "iwlwifi":  "Intel - monitor often works, injection patchy",
    "rtl8xxxu": "Realtek in-kernel USB - variable",
}


@dataclass
class Adapter:
    """A Wi-Fi interface as seen right now."""
    name: str                      # e.g. wlan0 / wlp82s0
    phy: str = ""                  # e.g. phy0
    mode: str = "unknown"          # managed / monitor / ...
    driver: str = ""               # kernel module
    mac: str = ""
    chipset: str = ""              # from KNOWN_CHIPSETS, best effort
    modes: list = field(default_factory=list)   # supported interface modes
    up: bool = False

    @property
    def monitor_capable(self) -> bool:
        return "monitor" in self.modes

    @property
    def is_monitor(self) -> bool:
        return self.mode == "monitor"


def _run(cmd: list[str], timeout: int = 15) -> tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except FileNotFoundError:
        return 127, "", "%s not found" % cmd[0]
    except Exception as e:
        return 1, "", str(e)


def have(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def is_root() -> bool:
    return os.geteuid() == 0


def _driver_of(iface: str) -> str:
    link = "/sys/class/net/%s/device/driver" % iface
    try:
        return os.path.basename(os.path.realpath(link)) if os.path.exists(link) else ""
    except Exception:
        return ""


def _mac_of(iface: str) -> str:
    try:
        with open("/sys/class/net/%s/address" % iface) as f:
            return f.read().strip()
    except Exception:
        return ""


def _is_up(iface: str) -> bool:
    try:
        with open("/sys/class/net/%s/operstate" % iface) as f:
            return f.read().strip() != "down"
    except Exception:
        return False


def _phy_modes(phy: str) -> list[str]:
    """Supported interface modes reported by `iw phy <phy> info`."""
    if not phy or not have("iw"):
        return []
    rc, out, _ = _run(["iw", "phy", phy, "info"])
    if rc != 0:
        return []
    modes, grab = [], False
    for ln in out.splitlines():
        s = ln.strip()
        if s.startswith("Supported interface modes"):
            grab = True
            continue
        if grab:
            m = re.match(r"\*\s+(\S+)", s)
            if m:
                modes.append(m.group(1))
            elif s and not s.startswith("*"):
                break
    return modes


def chipset_for(driver: str) -> str:
    if not driver:
        return ""
    if driver in KNOWN_CHIPSETS:
        return KNOWN_CHIPSETS[driver]
    for k, v in KNOWN_CHIPSETS.items():
        if k.lower() in driver.lower():
            return v
    return driver


def list_adapters() -> list[Adapter]:
    """Enumerate Wi-Fi interfaces via `iw dev` (the modern path)."""
    if not have("iw"):
        return _list_via_sysfs()
    rc, out, _ = _run(["iw", "dev"])
    if rc != 0:
        return _list_via_sysfs()
    adapters: list[Adapter] = []
    cur: Optional[Adapter] = None
    phy = ""
    for raw in out.splitlines():
        ln = raw.strip()
        mphy = re.match(r"phy#(\d+)", ln)
        if mphy:
            phy = "phy" + mphy.group(1)
            continue
        mif = re.match(r"Interface\s+(\S+)", ln)
        if mif:
            if cur:
                adapters.append(cur)
            cur = Adapter(name=mif.group(1), phy=phy)
            continue
        if cur and ln.startswith("type "):
            cur.mode = ln.split(None, 1)[1].strip()
    if cur:
        adapters.append(cur)

    for a in adapters:
        a.driver = _driver_of(a.name)
        a.chipset = chipset_for(a.driver)
        a.mac = _mac_of(a.name)
        a.up = _is_up(a.name)
        a.modes = _phy_modes(a.phy)
    # drop the P2P-device pseudo interfaces that have no netdev
    return [a for a in adapters if os.path.exists("/sys/class/net/%s" % a.name)]


def _list_via_sysfs() -> list[Adapter]:
    out = []
    for path in glob.glob("/sys/class/net/*/wireless"):
        iface = path.split("/")[-2]
        a = Adapter(name=iface, driver=_driver_of(iface), mac=_mac_of(iface),
                    up=_is_up(iface))
        a.chipset = chipset_for(a.driver)
        out.append(a)
    return out


def get(name: str) -> Optional[Adapter]:
    for a in list_adapters():
        if a.name == name:
            return a
    return None


# --- monitor / managed mode ------------------------------------------------
def set_monitor(iface: str, reporter, use_airmon: bool = False) -> tuple[bool, str]:
    """Flip an interface to monitor mode. Needs root. Returns (ok, new_iface).

    The returned interface name may differ: airmon-ng typically creates
    <iface>mon, while the `iw` path keeps the same name.
    """
    if not is_root():
        reporter.log("Monitor mode needs root. Re-run with sudo.")
        return False, iface

    if use_airmon and have("airmon-ng"):
        _run(["airmon-ng", "check", "kill"])
        rc, out, err = _run(["airmon-ng", "start", iface])
        reporter.log((out + err).strip())
        m = re.search(r"(?:monitor mode .*? on )?\[?\w+\]?(\w+mon)\b", out) or \
            re.search(r"\b(\w+mon)\b", out)
        new = m.group(1) if m else iface
        reporter.event("monitor-set", iface=iface, result=new, via="airmon-ng")
        return True, new

    # pure iw path
    steps = [
        ["ip", "link", "set", iface, "down"],
        ["iw", iface, "set", "monitor", "none"],
        ["ip", "link", "set", iface, "up"],
    ]
    for cmd in steps:
        rc, out, err = _run(cmd)
        if rc != 0:
            reporter.log("  %s -> %s" % (" ".join(cmd), (err or out).strip()))
            return False, iface
    reporter.log("  %s is now in monitor mode (via iw)" % iface)
    reporter.event("monitor-set", iface=iface, result=iface, via="iw")
    return True, iface


def set_managed(iface: str, reporter, restart_nm: bool = True) -> tuple[bool, str]:
    """Return an interface to managed mode and bring networking back."""
    if not is_root():
        reporter.log("Changing mode needs root. Re-run with sudo.")
        return False, iface
    if iface.endswith("mon") and have("airmon-ng"):
        rc, out, err = _run(["airmon-ng", "stop", iface])
        reporter.log((out + err).strip())
    else:
        for cmd in (["ip", "link", "set", iface, "down"],
                    ["iw", iface, "set", "type", "managed"],
                    ["ip", "link", "set", iface, "up"]):
            rc, out, err = _run(cmd)
            if rc != 0:
                reporter.log("  %s -> %s" % (" ".join(cmd), (err or out).strip()))
    if restart_nm:
        for svc in ("NetworkManager", "wpa_supplicant"):
            _run(["systemctl", "restart", svc])
        reporter.log("  restarted NetworkManager / wpa_supplicant")
    reporter.event("managed-set", iface=iface)
    return True, iface


def set_txpower(iface: str, mbm: int, reporter) -> bool:
    """Set TX power (in mBm, e.g. 3000 = 30 dBm). Regulatory domain permitting."""
    if not is_root():
        reporter.log("Setting TX power needs root.")
        return False
    rc, out, err = _run(["iw", iface, "set", "txpower", "fixed", str(mbm)])
    if rc != 0:
        reporter.log("  txpower: %s (try `iw reg set <CC>` first)" % (err or out).strip())
        return False
    reporter.log("  %s TX power set to %d mBm" % (iface, mbm))
    return True
