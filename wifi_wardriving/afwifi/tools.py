"""The Wi-Fi tool registry.

This replaces the giant hard-coded menus in War_deamon.sh / Wardriver2.sh. Each
Tool is a single data record: how to detect it, how to install it (prefer the
distro package, fall back to the current upstream git repo), and how to launch
it. The runner reads these records; the CLI and GUI only ever present them.

Updating a tool = editing one record here. Dead upstreams from the old scripts
have been pointed at their current homes, and the few that are genuinely
abandoned are kept for parity but flagged `stale=True` with a modern
alternative in the note.

Only use these against networks and devices you are authorised to test.
"""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field


# Presentation order for categories.
CATEGORIES = [
    ("recon",      "Recon & discovery"),
    ("capture",    "Handshake / PMKID capture"),
    ("wps",        "WPS attacks"),
    ("cracking",   "Offline cracking & wordlists"),
    ("eviltwin",   "Rogue AP / evil twin / phishing"),
    ("framework",  "All-in-one frameworks"),
    ("disruption", "Disruption (deauth / jam) - USE WITH CAUTION"),
    ("drivers",    "Adapter drivers"),
]
CATEGORY_TITLES = dict(CATEGORIES)


@dataclass
class Tool:
    key: str
    name: str
    category: str
    desc: str
    url: str
    # detection: any of these present => installed. Entries are either a bare
    # command name (looked up on PATH) or an absolute path.
    check: tuple = ()
    apt: tuple = ()              # distro packages (Debian/Kali/Parrot)
    pacman: tuple = ()           # Arch / BlackArch packages
    pip: tuple = ()              # pip packages (installed into /opt venv)
    git: str = ""                # upstream for a source install
    build: tuple = ()            # shell steps run inside the clone
    launch: tuple = ()           # command to launch; () = no runnable entry
    needs_root: bool = False
    needs_monitor: bool = False
    gui: bool = False            # opens its own GUI window
    note: str = ""
    stale: bool = False          # upstream unmaintained; flagged, not removed

    def installed(self) -> bool:
        for c in self.check:
            if os.path.isabs(c):
                if os.path.exists(c):
                    return True
            elif shutil.which(c):
                return True
        return False

    def install_dir(self, base: str) -> str:
        return os.path.join(base, self.key)


# --- Registry. Add/update tools here. --------------------------------------
# /opt/afwifi is where source installs land (the old scripts used
# /opt/wifi-wardivn; kept the spirit, modern name).
INSTALL_BASE = "/opt/afwifi"

TOOLS: dict[str, Tool] = {}


def _add(t: Tool):
    TOOLS[t.key] = t


# -- recon & discovery ------------------------------------------------------
_add(Tool(
    key="aircrack", name="aircrack-ng suite", category="recon",
    desc="airodump-ng / airmon-ng / aireplay-ng - the baseline survey & capture suite.",
    url="https://github.com/aircrack-ng/aircrack-ng",
    check=("airodump-ng", "aircrack-ng"), apt=("aircrack-ng",),
    pacman=("aircrack-ng",),
    launch=("airodump-ng",), needs_root=True, needs_monitor=True,
    note="Base tooling almost everything else leans on.",
))
_add(Tool(
    key="kismet", name="Kismet", category="recon",
    desc="Passive 802.11/BT/BLE sniffer & server; the capture engine warcarrier reads.",
    url="https://www.kismetwireless.net/",
    check=("kismet",), apt=("kismet",), pacman=("kismet",),
    launch=("kismet",), needs_root=True,
    note="Pairs with the sibling `warcarrier` helm for live GPS wardriving.",
))
_add(Tool(
    key="iw", name="iw / wireless-tools", category="recon",
    desc="Low-level scan and interface control (`iw dev`, `iw scan`).",
    url="https://git.kernel.org/pub/scm/linux/kernel/git/jberg/iw.git",
    check=("iw",), apt=("iw",), pacman=("iw",),
    launch=("iw", "dev"),
))
_add(Tool(
    key="wifiarsenal", name="wifi-arsenal (reference list)", category="recon",
    desc="A curated index of Wi-Fi tools - reference material, install by hand.",
    url="https://github.com/0x90/wifi-arsenal",
    git="https://github.com/0x90/wifi-arsenal.git",
    note="Reference collection, not a runnable tool. Clone and browse.",
))

# -- handshake / PMKID capture ---------------------------------------------
_add(Tool(
    key="hcxdumptool", name="hcxdumptool", category="capture",
    desc="Modern capture of PMKID / EAPOL from WPA/WPA2/WPA3 for offline cracking.",
    url="https://github.com/ZerBea/hcxdumptool",
    check=("hcxdumptool",), apt=("hcxdumptool",), pacman=("hcxdumptool",),
    git="https://github.com/ZerBea/hcxdumptool.git", build=(("make",), ("make", "install")),
    launch=("hcxdumptool",), needs_root=True, needs_monitor=True,
    note="The current replacement for the old besside-ng/PMKID workflows.",
))
_add(Tool(
    key="hcxtools", name="hcxtools", category="capture",
    desc="Convert captures to hashcat 22000 format (hcxpcapngtool) and friends.",
    url="https://github.com/ZerBea/hcxtools",
    check=("hcxpcapngtool", "hcxtools"), apt=("hcxtools",), pacman=("hcxtools",),
    git="https://github.com/ZerBea/hcxtools.git", build=(("make",), ("make", "install")),
    launch=("hcxpcapngtool",),
))
_add(Tool(
    key="bettercap", name="bettercap", category="capture",
    desc="The Swiss-army knife of networks: wifi recon, handshake capture, MITM.",
    url="https://github.com/bettercap/bettercap",
    check=("bettercap",), apt=("bettercap",), pacman=("bettercap",),
    build=(("go", "install", "github.com/bettercap/bettercap/v2@latest"),),
    launch=("bettercap",), needs_root=True,
    note="Source install is now `go install .../v2@latest` (not the old `go get`). "
         "Needs libpcap-dev + libnetfilter-queue-dev for the source route.",
))

# -- WPS --------------------------------------------------------------------
_add(Tool(
    key="reaver", name="reaver (t6x fork)", category="wps",
    desc="WPS PIN brute force + offline Pixie-Dust attack.",
    url="https://github.com/t6x/reaver-wps-fork-t6x",
    check=("reaver",), apt=("reaver",), pacman=("reaver",),
    git="https://github.com/t6x/reaver-wps-fork-t6x.git",
    build=(("sh", "-c", "cd src && ./configure && make && make install"),),
    launch=("reaver",), needs_root=True, needs_monitor=True,
))
_add(Tool(
    key="bully", name="bully", category="wps",
    desc="Alternative WPS brute-force implementation.",
    url="https://github.com/aanarchyy/bully",
    check=("bully",), apt=("bully",), pacman=("bully",),
    git="https://github.com/aanarchyy/bully.git",
    build=(("sh", "-c", "cd src && make && make install"),),
    launch=("bully",), needs_root=True, needs_monitor=True,
))
_add(Tool(
    key="pixiewps", name="pixiewps", category="wps",
    desc="Offline WPS PIN recovery (Pixie-Dust); used by reaver/bully/airgeddon.",
    url="https://github.com/wiire-a11y/pixiewps",
    check=("pixiewps",), apt=("pixiewps",), pacman=("pixiewps",),
    git="https://github.com/wiire-a11y/pixiewps.git",
    build=(("make",), ("make", "install")),
    launch=("pixiewps",),
))

# -- offline cracking -------------------------------------------------------
_add(Tool(
    key="hashcat", name="hashcat", category="cracking",
    desc="GPU cracking; mode 22000 for the modern WPA PMKID/EAPOL hash format.",
    url="https://github.com/hashcat/hashcat",
    check=("hashcat",), apt=("hashcat",), pacman=("hashcat",),
    launch=("hashcat",),
    note="Crack hcxtools 22000 output: `hashcat -m 22000 capture.22000 wordlist`.",
))
_add(Tool(
    key="wifibroot", name="WiFiBroot", category="cracking",
    desc="WPA/WPA2 cracking framework (PMKID, handshake, EAPOL) in Python.",
    url="https://github.com/hash3liZer/WiFiBroot",
    check=(INSTALL_BASE + "/wifibroot/wifibroot.py",),
    git="https://github.com/hash3liZer/WiFiBroot.git",
    build=(("pip", "install", "-r", "requirements.txt"),),
    launch=("python3", INSTALL_BASE + "/wifibroot/wifibroot.py"),
    needs_root=True,
))
_add(Tool(
    key="pskracker", name="PSKracker", category="cracking",
    desc="Generates default WPA/WPA2/WPS keys/PINs for many router families.",
    url="https://github.com/soxrok2212/PSKracker",
    check=("pskracker",),
    git="https://github.com/soxrok2212/PSKracker.git",
    build=(("make",), ("make", "install")),
    launch=("pskracker",),
))
_add(Tool(
    key="fritzbox-wl", name="FritzBox wordlist generator", category="cracking",
    desc="Generates the default-password wordlist for AVM FritzBox APs.",
    url="https://github.com/rwx-777/WPA2-FritzBox-Pswd-Wordlist-Generator",
    check=(INSTALL_BASE + "/fritzbox-wl/WordlistGenerator.perl",),
    git="https://github.com/rwx-777/WPA2-FritzBox-Pswd-Wordlist-Generator.git",
    launch=("perl", INSTALL_BASE + "/fritzbox-wl/WordlistGenerator.perl"),
))

# -- rogue AP / evil twin / phishing ---------------------------------------
_add(Tool(
    key="eaphammer", name="EAPHammer", category="eviltwin",
    desc="Targeted evil-twin against WPA2-Enterprise (EAP) for full-scope tests.",
    url="https://github.com/s0lst1c3/eaphammer",
    check=(INSTALL_BASE + "/eaphammer/eaphammer",),
    git="https://github.com/s0lst1c3/eaphammer.git",
    build=(("sh", "-c", "./kali-setup || ./ubuntu-unattended-setup || true"),),
    launch=("sh", "-c", INSTALL_BASE + "/eaphammer/eaphammer"),
    needs_root=True, needs_monitor=True,
    note="Modern replacement for the old 3vilTwinAttacker menu entry.",
))
_add(Tool(
    key="wifipumpkin3", name="wifipumpkin3", category="eviltwin",
    desc="Rogue-AP framework (captive portals, MITM modules). Py3 rewrite of WiFi-Pumpkin.",
    url="https://github.com/P0cL4bs/wifipumpkin3",
    check=("wifipumpkin3",), apt=("wifipumpkin3",),
    git="https://github.com/P0cL4bs/wifipumpkin3.git",
    build=(("sh", "-c", "python3 setup.py install || make install"),),
    launch=("wifipumpkin3",), needs_root=True,
    note="Replaces the old python2 WiFi-Pumpkin.",
))
_add(Tool(
    key="wifiphisher", name="Wifiphisher", category="eviltwin",
    desc="Automated phishing against WPA networks (needs two adapters).",
    url="https://github.com/wifiphisher/wifiphisher",
    check=("wifiphisher",), apt=("wifiphisher",), pacman=("wifiphisher",),
    git="https://github.com/wifiphisher/wifiphisher.git",
    build=(("python3", "setup.py", "install"),),
    launch=("wifiphisher",), needs_root=True,
    note="Needs two Wi-Fi cards (one AP-capable).",
))
_add(Tool(
    key="fluxion", name="Fluxion", category="eviltwin",
    desc="Captive-portal handshake capture / evil-twin, guided menu.",
    url="https://github.com/FluxionNetwork/fluxion",
    check=(INSTALL_BASE + "/fluxion/fluxion.sh",),
    git="https://github.com/FluxionNetwork/fluxion.git",
    launch=("sh", "-c", "cd %s/fluxion && ./fluxion.sh" % INSTALL_BASE),
    needs_root=True, needs_monitor=True,
    note="Current home is FluxionNetwork/fluxion (the old wi-fi-analyzer/refluxion repos are dead).",
))
_add(Tool(
    key="fern", name="Fern Wi-Fi Cracker", category="eviltwin",
    desc="Qt GUI auditor (WEP/WPA/WPS, session cracking).",
    url="https://github.com/savio-code/fern-wifi-cracker",
    check=("fern-wifi-cracker",), apt=("fern-wifi-cracker",),
    launch=("fern-wifi-cracker",), needs_root=True, gui=True,
    note="Install from the distro package now; the old svn checkout is gone.",
))
_add(Tool(
    key="ghost-phisher", name="Ghost Phisher", category="eviltwin",
    desc="Wireless/Ethernet auditing: fake AP, DHCP/DNS, phishing.",
    url="https://github.com/savio-code/ghost-phisher",
    check=("ghost-phisher",), apt=("ghost-phisher",),
    launch=("ghost-phisher",), needs_root=True, gui=True,
))

# -- all-in-one frameworks --------------------------------------------------
_add(Tool(
    key="wifite", name="wifite2", category="framework",
    desc="Automated auditor: scan, capture, WPS, PMKID, crack - one command.",
    url="https://github.com/kimocoder/wifite2",
    check=("wifite",), apt=("wifite",), pacman=("wifite",),
    git="https://github.com/kimocoder/wifite2.git",
    build=(("python3", "setup.py", "install"),),
    launch=("wifite",), needs_root=True, needs_monitor=True,
    note="Maintained fork is kimocoder/wifite2; Kali packages it as `wifite`.",
))
_add(Tool(
    key="airgeddon", name="airgeddon", category="framework",
    desc="Big menu-driven multi-use bash framework (recon, DoS, handshake, evil twin, WPS).",
    url="https://github.com/v1s1t0r1sh3r3/airgeddon",
    check=(INSTALL_BASE + "/airgeddon/airgeddon.sh", "airgeddon"),
    apt=("airgeddon",),
    git="https://github.com/v1s1t0r1sh3r3/airgeddon.git",
    launch=("sh", "-c", "cd %s/airgeddon && ./airgeddon.sh" % INSTALL_BASE),
    needs_root=True, needs_monitor=True,
    note="Pulls in hashcat/pixiewps/bettercap/etc. as optional deps.",
))
_add(Tool(
    key="h4rpy", name="h4rpy", category="framework",
    desc="Automated WPA/WPA2 PSK attack front-end over aircrack-ng.",
    url="https://github.com/MS-WEB-BN/h4rpy",
    check=(INSTALL_BASE + "/h4rpy/h4rpy",),
    git="https://github.com/MS-WEB-BN/h4rpy.git",
    build=(("bash", "config.sh"),),
    launch=("sh", "-c", "cd %s/h4rpy && ./h4rpy" % INSTALL_BASE),
    needs_root=True, needs_monitor=True,
))

# -- disruption (deauth / jam) - USE WITH CAUTION ---------------------------
# These are included at the user's request for authorised engagements. Deauth /
# jam traffic is disruptive and in many places illegal to run against networks
# you do not own or have written permission to test. Run only in a lab or an
# authorised scope.
_add(Tool(
    key="mdk4", name="mdk4", category="disruption",
    desc="802.11 stress/attack: deauth, beacon/auth floods, etc. (mdk3 successor).",
    url="https://github.com/aircrack-ng/mdk4",
    check=("mdk4",), apt=("mdk4",), pacman=("mdk4",),
    git="https://github.com/aircrack-ng/mdk4.git",
    build=(("make",), ("make", "install")),
    launch=("mdk4",), needs_root=True, needs_monitor=True,
    note="The maintained modern jammer/flooder; prefer this over the stale scripts below.",
))
_add(Tool(
    key="aireplay-deauth", name="aireplay-ng deauth", category="disruption",
    desc="Targeted deauth (e.g. to force a handshake): `aireplay-ng --deauth`.",
    url="https://github.com/aircrack-ng/aircrack-ng",
    check=("aireplay-ng",), apt=("aircrack-ng",), pacman=("aircrack-ng",),
    launch=("aireplay-ng",), needs_root=True, needs_monitor=True,
    note="Part of aircrack-ng; the standard, scoped deauth for handshake capture.",
))
_add(Tool(
    key="wifijammer", name="wifijammer", category="disruption",
    desc="Continuously deauth all nearby APs/clients on hopping channels.",
    url="https://github.com/DanMcInerney/wifijammer",
    check=(INSTALL_BASE + "/wifijammer/wifijammer.py",),
    git="https://github.com/DanMcInerney/wifijammer.git",
    launch=("python3", INSTALL_BASE + "/wifijammer/wifijammer.py"),
    needs_root=True, needs_monitor=True, stale=True,
    note="Upstream is old (py2-era) and unmaintained. Prefer `mdk4 d`. Kept for parity.",
))
_add(Tool(
    key="wifikill", name="wifikill", category="disruption",
    desc="Knock selected clients off a network you are on.",
    url="https://github.com/roglew/wifikill",
    check=(INSTALL_BASE + "/wifikill/wifikill.py",),
    git="https://github.com/roglew/wifikill.git",
    launch=("python3", INSTALL_BASE + "/wifikill/wifikill.py"),
    needs_root=True, stale=True,
    note="Abandoned upstream. Prefer bettercap's `ticker`/deauth or mdk4. Kept for parity.",
))

# -- adapter drivers --------------------------------------------------------
_add(Tool(
    key="rtl8814au", name="RTL8814AU driver (Alfa AWUS1900)", category="drivers",
    desc="DKMS driver for RTL8814AU cards with monitor/injection support.",
    url="https://github.com/morrownr/8814au",
    check=("/lib/modules/$(uname -r)/updates/dkms/8814au.ko",),
    git="https://github.com/morrownr/8814au.git",
    build=(("sh", "-c", "./install-driver.sh NoPrompt"),),
    needs_root=True,
    note="morrownr/8814au replaces the dead aircrack-ng/rtl8814au path. Reboot after.",
))
_add(Tool(
    key="rtl8812au", name="RTL8812AU driver (Alfa AWUS036ACH)", category="drivers",
    desc="DKMS driver for RTL8812AU/8821AU cards (monitor/injection).",
    url="https://github.com/aircrack-ng/rtl8812au",
    git="https://github.com/aircrack-ng/rtl8812au.git",
    build=(("sh", "-c", "make dkms_install || make && make install"),),
    needs_root=True,
    note="aircrack-ng/rtl8812au is the maintained home. Reboot after.",
))
_add(Tool(
    key="rtl88x2bu", name="RTL8812BU/8822BU driver", category="drivers",
    desc="DKMS driver for RTL8812BU/8822BU USB adapters.",
    url="https://github.com/morrownr/88x2bu-20210702",
    git="https://github.com/morrownr/88x2bu-20210702.git",
    build=(("sh", "-c", "./install-driver.sh NoPrompt"),),
    needs_root=True, note="Reboot after install.",
))


def by_category() -> list[tuple[str, str, list[Tool]]]:
    """[(cat_key, title, [tools...]), ...] in presentation order."""
    out = []
    for key, title in CATEGORIES:
        items = [t for t in TOOLS.values() if t.category == key]
        out.append((key, title, items))
    return out
