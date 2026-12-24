"""Where WarCarrier writes what you record: waypoints, snapshots and Catchme hits.

By default that is the folder of the running af-wardrive session, next to Kismet's own logs,
so one drive ends up in one place. Without a running session it is
~/Documents/AttackFrame/warcarrier/warcarrier-<time>.

  waypoints.jsonl                one JSON object per waypoint
  catchme.log                    one line per Catchme hit
  snapshots/snapshot-<time>.txt  what was on the helm, readable
  snapshots/snapshot-<time>.json the same, for tools
"""

from __future__ import annotations

import json
import os
import shlex
import time
from dataclasses import asdict
from pathlib import Path

from .model import AccessPoint, BtDevice, GpsState, compact_crypt, fmt_coord


def af_session_dir(env=os.environ, home: Path | None = None) -> Path | None:
    """The folder of the running af-wardrive session, if there is one."""
    home = home or Path.home()
    cfg = Path(env.get("XDG_CONFIG_HOME") or home / ".config")
    state = cfg / "attackframe" / "wardrive.state"
    try:
        lines = state.read_text().splitlines()
    except OSError:
        return None
    values = {}
    for line in lines:
        key, _, raw = line.partition("=")
        try:
            values[key.strip()] = " ".join(shlex.split(raw))  # af-wardrive writes DIR with printf %q
        except ValueError:
            continue
    pid, d = values.get("PID", ""), values.get("DIR", "")
    if not (pid.isdigit() and Path(f"/proc/{pid}").exists() and d and Path(d).is_dir()):
        return None  # stale state file: that session has ended
    return Path(d)


def default_dir(env=os.environ, home: Path | None = None) -> Path:
    home = home or Path.home()
    results = Path(env.get("AF_OUTPUT") or home / "Documents" / "AttackFrame")
    base = Path(env.get("AF_WARDRIVE_DIR") or results / "warcarrier")
    return af_session_dir(env, home) or base / time.strftime("warcarrier-%Y%m%d-%H%M%S")


def _position(gps: GpsState) -> dict:
    return {"lat": gps.lat, "lon": gps.lon, "alt": gps.alt, "fix": gps.fix_text,
            "sats_used": gps.sats_used, "gps_time": gps.time or None}


def _where(gps: GpsState) -> str:
    if gps.lat is None:
        return f"no position ({gps.fix_text})"
    return f"{fmt_coord(gps.lat, 'N', 'S')}  {fmt_coord(gps.lon, 'E', 'W')}  ({gps.fix_text})"


class SessionLog:
    """Writes into `folder`, created on first use so an idle helm leaves nothing behind."""

    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)
        self.waypoints = 0

    def _ensure(self, sub: str = "") -> Path:
        d = self.folder / sub if sub else self.folder
        d.mkdir(parents=True, exist_ok=True)
        return d

    def waypoint(self, gps: GpsState, note: str) -> dict:
        self.waypoints += 1
        wp = {"n": self.waypoints, "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "note": note, **_position(gps)}
        with open(self._ensure() / "waypoints.jsonl", "a") as f:
            f.write(json.dumps(wp, ensure_ascii=False) + "\n")
        return wp

    def catchme(self, target: str, what: str, gps: GpsState) -> Path:
        path = self._ensure() / "catchme.log"
        with open(path, "a") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  match '{target}': {what}  @ {_where(gps)}\n")
        return path

    def snapshot(self, gps: GpsState, aps: list[AccessPoint], bt: list[BtDevice]) -> Path:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        d = self._ensure("snapshots")
        txt, js = d / f"snapshot-{stamp}.txt", d / f"snapshot-{stamp}.json"
        lines = [
            f"WarCarrier snapshot  {time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Position  {_where(gps)}"
            + (f"  alt {gps.alt:.0f} m" if gps.alt is not None else "")
            + f"  sats {gps.sats_used}/{len(gps.satellites)}",
            "",
            f"Wi-Fi access points ({len(aps)} live)",
            f"  {'SSID':<32} {'BSSID':<17} {'CH':>3} {'dBm':>4}  {'Security':<20} Vendor",
        ]
        for ap in aps:
            lines.append(f"  {(ap.ssid or '<hidden>'):<32.32} {ap.mac:<17} {ap.channel or '':>3} "
                         f"{'' if ap.signal is None else ap.signal:>4}  {compact_crypt(ap.crypt):<20.20} {ap.manuf}")
        lines += ["", f"Bluetooth devices ({len(bt)} live)",
                  f"  {'Name':<32} {'MAC':<17} {'Radio':<7} {'dBm':>4}  {'Kind':<14} Vendor"]
        for dev in bt:
            lines.append(f"  {(dev.name or '-'):<32.32} {dev.mac:<17} {dev.radio:<7} "
                         f"{'' if dev.signal is None else dev.signal:>4}  {dev.kind:<14.14} {dev.manuf}")
        lines += ["", "Satellites"]
        for s in gps.satellites:
            lines.append(f"  {'*' if s.used else ' '} {s.gnss:<4} {s.prn:>3}  el {s.el}  az {s.az}  {s.ss} dB")
        txt.write_text("\n".join(lines) + "\n")
        js.write_text(json.dumps({
            "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "position": _position(gps),
            "satellites": [asdict(s) for s in gps.satellites],
            "access_points": [asdict(a) for a in aps],
            "bluetooth": [asdict(b) for b in bt],
        }, indent=1, ensure_ascii=False))
        return txt
