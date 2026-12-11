"""afwifi: Wi-Fi audit toolkit manager for attackframeOS.

A shared backend (an adapter manager + a registry of external Wi-Fi tools)
with CLI and GUI front-ends that both drive the same runner and write to the
same reporter. It is the modern remake of the old War_deamon.sh / Wardriver2.sh
menus: detect your Wi-Fi adapters, flip them to monitor mode, and install or
launch the current upstream of each tool.

The actual driving/mapping (GPS, live AP table, WiGLE/KML) lives in the sibling
`warcarrier` app; afwifi is the toolkit that sits beside it.

Add or update tools in tools.py; add adapter/chipset knowledge in adapters.py.

Only use these tools against networks and devices you are authorised to test.
"""
__version__ = "0.1.0"
