"""warcarrier: live wardriving helm for attackframeOS, on top of Kismet and gpsd.

  warcarrier                 open the helm (Kismet must be running: af-wardrive start)
  warcarrier doctor          check Kismet, its login, gpsd and the Python bits
  warcarrier report          write GeoJSON, KML, WiGLE CSV and an offline map of the survey

On the helm: w waypoint, s snapshot, c Catchme targets, f spectrum, g clear graph, q quit.
Waypoints, snapshots and Catchme hits go to the running af-wardrive session folder
(else ~/Documents/AttackFrame/warcarrier/warcarrier-<time>), or to --out.

Only collect from networks and areas you are permitted to survey.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__
from .catchme import parse_targets
from .config import load_creds
from .gpsd import gpsd_reports, parse_hostport
from .kismet import KismetAuthError, KismetClient, KismetError
from . import outdir
from .session import SessionLog, af_session_dir, default_dir
from .spectrum import spectrum_command, spectrum_samples

C, M, Y, G, R = "\033[38;2;0;240;255m", "\033[38;2;255;43;214m", "\033[38;2;245;255;59m", "\033[38;2;0;255;179m", "\033[0m"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="warcarrier", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", nargs="?", default="run", choices=["run", "doctor", "report"])
    p.add_argument("--url", help="Kismet web address (default: from af-wardrive, else http://localhost:2501)")
    p.add_argument("--user", help="Kismet login name (password: WARCARRIER_KISMET_PASSWORD)")
    p.add_argument("--gpsd", default="127.0.0.1:2947", metavar="HOST[:PORT]", help="gpsd address (default %(default)s)")
    p.add_argument("--no-gps", action="store_true", help="don't read gpsd")
    p.add_argument("--window", type=float, default=120, metavar="SECS",
                   help="an access point counts as live if heard in the last SECS seconds (default %(default)s)")
    p.add_argument("--interval", type=float, default=1.0, metavar="SECS", help="Kismet poll interval (default %(default)s)")
    p.add_argument("--out", metavar="DIR", help="where waypoints, snapshots and Catchme hits go")
    p.add_argument("--catch", metavar="TARGETS",
                   help="Catchme targets to watch from the start, comma-separated (SSID, BSSID, BT name or MAC)")
    p.add_argument("--no-sound", action="store_true", help="Catchme alerts without the sound")
    p.add_argument("--spectrum", metavar="TOOL", choices=["ubertooth", "hackrf"],
                   help="enable the spectrum view (press f): ubertooth (ubertooth-specan) or hackrf (hackrf_sweep)")
    p.add_argument("--spectrum-range", metavar="LOW:HIGH", help="spectrum range in MHz (default: the tool's own)")
    p.add_argument("--spectrum-bin", type=float, metavar="KHZ", help="hackrf bin width in kHz (default: the tool's own)")
    p.add_argument("--spectrum-device", metavar="ID", help="which SDR to use (ubertooth -U number, hackrf serial)")
    p.add_argument("--format", metavar="LIST", default="geojson,kml,wigle,map",
                   help="report: which files to write, comma-separated (geojson, kml, wigle, map; default all)")
    p.add_argument("--version", action="version", version=f"warcarrier {__version__}")
    return p


def make_client(args) -> tuple[KismetClient, str]:
    creds = load_creds(args.url, args.user)
    return KismetClient(creds.url, creds.user, creds.password, creds.api_key), creds.source


def spectrum_from_args(args):
    """(source, label, command) for the spectrum view, or (None, '', []) when it's off."""
    if not args.spectrum:
        return None, "", []
    low = high = None
    if args.spectrum_range:
        lo, _, hi = args.spectrum_range.partition(":")
        low = float(lo) if lo.strip() else None
        high = float(hi) if hi.strip() else None
    cmd = spectrum_command(args.spectrum, low, high, args.spectrum_bin, args.spectrum_device)
    source = lambda: spectrum_samples(cmd, args.spectrum)  # noqa: E731
    return source, " ".join(cmd), cmd


async def _doctor(args) -> int:
    ok = True

    def good(msg): print(f"{G}ok{R}  {msg}")

    def bad(msg, hint=""):
        nonlocal ok
        ok = False
        print(f"{M}!!{R}  {msg}" + (f"\n    {hint}" if hint else ""))

    def note(msg): print(f"{Y}--{R}  {msg}")

    import httpx
    import textual
    good(f"warcarrier {__version__}, Python {sys.version.split()[0]}, textual {textual.__version__}, httpx {httpx.__version__}")

    kbin = shutil.which("kismet")
    if kbin:
        ver = subprocess.run([kbin, "--version"], capture_output=True, text=True).stdout.strip().splitlines()
        good(f"{ver[0] if ver else 'kismet'} ({kbin})")
    else:
        bad("kismet is not installed", "run ./install.sh, or install the kismet package")

    client, source = make_client(args)
    note(f"Kismet login from: {source}")
    try:
        status = await client.status()
        good(f"Kismet API at {client.url}: {status.get('kismet.system.devices.count', '?')} devices")
        srcs = await client.datasources()
        running = [s for s in srcs if s.get("kismet.datasource.running")]

        def driver(s):
            return str((s.get("kismet.datasource.type_driver") or {}).get("kismet.datasource.driver.type", ""))
        if running:
            good("capture sources running: " + ", ".join(
                f"{s.get('kismet.datasource.name', '?')} ({driver(s) or '?'})" for s in running))
            if not any(b in driver(s).lower() for s in running for b in ("bluetooth", "ubertooth", "btle", "nrf")):
                note("no Bluetooth source: the Bluetooth panel stays empty (af-wardrive start -b adds hci0)")
        else:
            bad("Kismet has no running capture sources", "af-wardrive start -i <monitor-capable wlan>")
    except KismetAuthError as e:
        bad(str(e), "af-wardrive writes the login to ~/.config/attackframe/kismet-web.txt; "
                    "or set WARCARRIER_KISMET_USER and WARCARRIER_KISMET_PASSWORD")
    except KismetError as e:
        bad(str(e), "start a session first: af-wardrive start")
    finally:
        await client.aclose()

    if args.no_gps:
        note("gpsd check skipped (--no-gps)")
    else:
        host, port = parse_hostport(args.gpsd)
        mode, devices, reachable = 0, None, True
        try:
            async with asyncio.timeout(6):
                async for msg in gpsd_reports(host, port):
                    if msg.get("class") == "DEVICES":
                        devices = [d.get("path", "?") for d in msg.get("devices", [])]
                    if msg.get("class") == "TPV":
                        mode = msg.get("mode", 0)
                        break
        except TimeoutError:
            pass  # connected, but no position report within 6 s
        except OSError as e:
            reachable = False
            bad(f"gpsd not reachable at {host}:{port} ({e.strerror or e})", "af-gps setup")
        if reachable:
            if devices == []:
                note("gpsd is running but has no GPS receiver: plug one in, then run af-gps setup")
            elif mode >= 2:
                good(f"gpsd {host}:{port}: {mode}D fix ({', '.join(devices or [])})")
            else:
                note(f"gpsd {host}:{port}: receiver present, no fix yet ({', '.join(devices or ['?'])})")

    if args.spectrum:
        _, label, cmd = spectrum_from_args(args)
        sbin = shutil.which(cmd[0])
        if sbin:
            good(f"spectrum: {cmd[0]} ({sbin}); will run: {label}")
        else:
            bad(f"spectrum tool {cmd[0]} is not installed",
                "install hackrf or ubertooth, or drop --spectrum")

    out = args.out or af_session_dir()
    note(f"recordings go to: {out or default_dir()}" + ("" if out else "  (no af-wardrive session running)"))

    print(f"\n{C}>>{R} " + ("all good" if ok else "fix the items marked !! and run warcarrier doctor again"))
    return 0 if ok else 1


def _read_waypoints(folder: Path) -> list[dict]:
    """Waypoints recorded this session, if waypoints.jsonl is in the report folder."""
    path = folder / "waypoints.jsonl"
    out: list[dict] = []
    try:
        for line in path.read_text().splitlines():
            line = line.strip()
            if line:
                out.append(json.loads(line))
    except (OSError, ValueError):
        pass
    return out


async def _report(args) -> int:
    from .model import Survey
    from .report import write_reports

    folder = args.folder
    fmts = [f.strip() for f in args.format.split(",") if f.strip()]
    client, source = make_client(args)
    survey = Survey()
    try:
        survey.update(await client.access_points())
        try:
            survey.update_bt(await client.bt_devices())
        except KismetError:
            pass  # no Bluetooth view (no BT source this session); Wi-Fi report still stands
    except KismetAuthError as e:
        print(f"{M}!!{R}  {e}", file=sys.stderr)
        return 1
    except KismetError as e:
        print(f"{M}!!{R}  {e}\n    start a session first: af-wardrive start", file=sys.stderr)
        return 1
    finally:
        await client.aclose()

    waypoints = _read_waypoints(folder)
    written, stats = write_reports(folder, survey.aps.values(), survey.bt.values(),
                                   waypoints, formats=fmts)
    print(f"{C}>>{R} survey: {stats.aps} access points, {stats.bt} Bluetooth devices, "
          f"{stats.waypoints} waypoints  (login from {source})")
    if stats.unlocated:
        print(f"{Y}--{R}  {stats.located} located; {stats.unlocated} device(s) had no position and were left off the map/geo files")
    if not written:
        print(f"{M}!!{R}  no formats selected (--format geojson,kml,wigle,map)", file=sys.stderr)
        return 1
    for p in written:
        print(f"{G}ok{R}  {p}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "doctor":
        return asyncio.run(_doctor(args))
    try:
        args.folder = outdir.check(args.out or default_dir())
    except outdir.OutputError as e:
        print(f"{M}!!{R}  {e}", file=sys.stderr)
        return 2
    if args.command == "report":
        return asyncio.run(_report(args))

    from .app import WarCarrier

    client, _ = make_client(args)
    gps_source = None
    if not args.no_gps:
        host, port = parse_hostport(args.gpsd)
        gps_source = lambda: gpsd_reports(host, port)  # noqa: E731
    session = SessionLog(args.folder)
    catch = parse_targets(args.catch) if args.catch else None
    spectrum_source, spectrum_label, _ = spectrum_from_args(args)
    WarCarrier(client, gps_source, session=session, catch=catch, sound=not args.no_sound,
               window=args.window, interval=args.interval,
               spectrum_source=spectrum_source, spectrum_label=spectrum_label).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
