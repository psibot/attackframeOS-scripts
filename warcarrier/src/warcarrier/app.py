"""The helm screen: GPS, Wi-Fi, Bluetooth, security mix, channel use and activity on one page.

Keys: w waypoint, s snapshot, c Catchme targets, f spectrum, g clear graph, q quit.
"""

from __future__ import annotations

import asyncio
import math
import shutil
import time
from collections import deque
from collections.abc import AsyncIterator, Callable
from pathlib import Path

from rich.text import Text
from textual import work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.css.query import NoMatches
from textual.screen import ModalScreen
from textual.widget import Widget
from textual.widgets import DataTable, Footer, Input, Sparkline, Static

from .catchme import Catchme, Hit
from .config import af_web_file
from .kismet import KismetAuthError, KismetClient, KismetError
from .model import CRYPT_CLASSES, AccessPoint, BtDevice, GpsState, Survey, compact_crypt, fmt_coord
from .session import SessionLog
from .spectrum import Spectrum

# attackframeOS palette (same as the af-* scripts)
CYAN, MAGENTA, YELLOW, GREEN, DIM = "#00f0ff", "#ff2bd6", "#f5ff3b", "#00ffb3", "#5a6e8c"
CRYPT_STYLE = {
    "WPA3": GREEN, "WPA2": CYAN, "WPA": YELLOW, "WEP": f"bold {MAGENTA}", "OPEN": f"bold {MAGENTA}", "OTHER": DIM,
}
ALERT_SOUND = Path("/usr/share/sounds/freedesktop/stereo/complete.oga")
BT_DRIVERS = ("bluetooth", "ubertooth", "btle", "nrf")


def clean(text: str) -> str:
    """SSIDs and device names are attacker-controlled: drop control characters before display."""
    return "".join(ch if ch.isprintable() else "·" for ch in text)


def short_device(path: str, width: int = 26) -> str:
    """'/dev/serial/by-id/usb-Prolific_..._port0' is too long for the panel: keep the name, trimmed."""
    name = path.rsplit("/", 1)[-1]
    return name if len(name) <= width else name[: width - 1] + "…"


def fit(text: str, width: int) -> str:
    """Trim to `width` characters with an ellipsis (Static wraps long lines instead of cropping)."""
    return text if len(text) <= width else text[: width - 1] + "…"


def fmt_num(value: float | None, unit: str, scale: float = 1.0, digits: int = 0) -> str:
    return "—" if value is None else f"{value * scale:.{digits}f} {unit}"


def dbm_text(signal: int | None) -> Text:
    s = signal if signal is not None else -100
    return Text("—" if signal is None else str(signal), justify="right",
                style=GREEN if s > -60 else YELLOW if s > -75 else DIM)


class ChannelBars(Widget):
    """Vertical bars: how many live access points sit on each channel."""

    def __init__(self, bands: tuple[str, ...], fixed: list[int], **kw) -> None:
        super().__init__(**kw)
        self.bands = bands
        self.fixed = fixed
        self.counts: dict[tuple[str, int], int] = {}

    def set_counts(self, counts: dict[tuple[str, int], int]) -> None:
        self.counts = {k: n for k, n in counts.items() if k[0] in self.bands}
        self.refresh()

    def render(self) -> Text:
        keys = sorted({(self.bands[0], c) for c in self.fixed} | set(self.counts),
                      key=lambda k: (k[0], k[1]))
        if not keys:
            return Text("no access points on these bands", style=DIM)
        rows = max(self.size.height - 1, 1)  # last line holds the channel numbers
        peak = max(self.counts.values(), default=0)
        out = Text(no_wrap=True, overflow="crop")
        for row in range(rows, 0, -1):
            for k in keys:
                n = self.counts.get(k, 0)
                h = math.ceil(n / peak * (rows - 1)) if peak and n else 0  # leave room for the count
                if n and row == h + 1:
                    out.append(f"{n:^3} ", style="bold")
                elif row <= h:
                    out.append("███ ", style=GREEN if n < 3 else YELLOW if n < 6 else MAGENTA)
                else:
                    out.append("    ")
            out.append("\n")
        for band, ch in keys:
            out.append(f"{ch:>3} ", style=MAGENTA if band == "6" else CYAN)
        return out


class SpectrumBars(Widget):
    """A terminal spectrum analyser: one column per frequency, bar height is signal, peak-hold on top."""

    def __init__(self, **kw) -> None:
        super().__init__(**kw)
        self.spectrum = Spectrum()

    def set_spectrum(self, spectrum: Spectrum) -> None:
        self.spectrum = spectrum
        self.refresh()

    def render(self) -> Text:
        rows = self.spectrum.rows()
        frange, drange = self.spectrum.freq_range(), self.spectrum.dbm_range()
        if not rows or frange is None or drange is None:
            return Text("waiting for samples…", style=DIM)
        width = max(self.size.width, 10)
        height = max(self.size.height - 1, 1)  # last line holds the frequency axis
        fmin, fmax = frange
        lo, hi = drange
        if hi - lo < 10:
            lo = hi - 10  # keep a sensible vertical scale when everything is flat
        span = max(fmax - fmin, 1)
        cur: list[float | None] = [None] * width
        peak: list[float | None] = [None] * width
        for freq, c, p in rows:
            x = min(max(int((freq - fmin) / span * (width - 1)), 0), width - 1)
            cur[x] = c if cur[x] is None else max(cur[x], c)
            peak[x] = p if peak[x] is None else max(peak[x], p)

        def bar_h(value: float | None) -> int:
            return 0 if value is None else max(0, min(height, round((value - lo) / (hi - lo) * height)))

        out = Text(no_wrap=True, overflow="crop")
        for row in range(height, 0, -1):
            for x in range(width):
                ch, ph = bar_h(cur[x]), bar_h(peak[x])
                if cur[x] is not None and ch >= row:
                    v = cur[x]
                    out.append("█", style=GREEN if v > -60 else YELLOW if v > -80 else CYAN)
                elif peak[x] is not None and ph >= row:
                    out.append("·", style=DIM)
                else:
                    out.append(" ")
            out.append("\n")
        axis = [" "] * width

        def place(label: str, start: int) -> None:
            start = min(max(start, 0), width - len(label))
            for i, chr_ in enumerate(label):
                if 0 <= start + i < width:
                    axis[start + i] = chr_
        place(str(fmin), 0)
        mid = str((fmin + fmax) // 2)
        place(mid, width // 2 - len(mid) // 2)
        place(str(fmax), width - len(str(fmax)))
        out.append("".join(axis) + " MHz", style=DIM)
        return out


class SpectrumScreen(ModalScreen[None]):
    """Full-screen RF spectrum from an SDR (hackrf_sweep or ubertooth-specan). Opened with `f`."""

    DEFAULT_CSS = f"""
    SpectrumScreen {{ background: #0a0e14; }}
    #spec_head {{ height: 1; background: #101824; color: {CYAN}; }}
    #spec {{ height: 1fr; border: round {DIM}; border-title-color: {CYAN}; border-title-style: bold; padding: 0 1; }}
    #spec_foot {{ height: 1; color: {DIM}; padding: 0 1; }}
    """
    BINDINGS = [
        ("escape", "close", "Close"), ("f", "close", "Close"), ("q", "close", "Close"),
        ("p", "clear_peak", "Clear peak"),
    ]

    def __init__(self, source: Callable[[], AsyncIterator[tuple[float, float]]], label: str = "") -> None:
        super().__init__()
        self.source = source
        self.label = label
        self.spectrum = Spectrum()
        self.error = ""

    def compose(self) -> ComposeResult:
        yield Static(id="spec_head")
        yield SpectrumBars(id="spec")
        yield Static(id="spec_foot")

    def on_mount(self) -> None:
        self.query_one("#spec").border_title = f"Spectrum — {self.label}" if self.label else "Spectrum"
        self.query_one("#spec_foot", Static).update(Text("p clear peak-hold · Esc / f / q close"))
        self.update_head()
        self.read_spectrum()
        self.set_interval(0.25, self.refresh_plot)

    @work(exclusive=True, group="spectrum")
    async def read_spectrum(self) -> None:
        try:
            async for freq, dbm in self.source():
                self.spectrum.add(freq, dbm)
        except FileNotFoundError:
            self.error = "tool not installed — see warcarrier doctor"
        except NoMatches:
            return  # screen closed
        except Exception as e:  # keep the view up; show what the tool did
            self.error = f"{e.__class__.__name__}: {e}"

    def refresh_plot(self) -> None:
        try:
            self.query_one("#spec", SpectrumBars).set_spectrum(self.spectrum)
            self.update_head()
        except NoMatches:
            return

    def update_head(self) -> None:
        s = self.spectrum
        t = Text(" ◢ SPECTRUM ", style=f"bold {MAGENTA}")
        frange = s.freq_range()
        if frange:
            t.append(f" {frange[0]}–{frange[1]} MHz", style=CYAN)
        t.append(f"   {s.count} bins · {s.samples} samples", style=DIM)
        if s.peak:
            t.append(f"   peak {max(s.peak.values()):.0f} dBm", style=YELLOW)
        if self.error:
            t.append(f"   {self.error}", style=f"bold {MAGENTA}")
        self.query_one("#spec_head", Static).update(t)

    def action_close(self) -> None:
        self.dismiss(None)

    def action_clear_peak(self) -> None:
        self.spectrum.clear_peak()
        self.refresh_plot()


class Prompt(ModalScreen[str | None]):
    """One-line question. Enter answers, Esc cancels (returns None)."""

    DEFAULT_CSS = f"""
    Prompt {{ align: center middle; background: #0a0e14 60%; }}
    #dialog {{ width: 72; height: auto; border: round {CYAN}; background: #101824; padding: 1 2; }}
    #question {{ color: {CYAN}; text-style: bold; margin-bottom: 1; }}
    #hint {{ color: {DIM}; margin-top: 1; }}
    """
    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, question: str, hint: str = "", value: str = "") -> None:
        super().__init__()
        self.question, self.hint, self.value = question, hint, value

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Static(Text(self.question), id="question")
            yield Input(value=self.value, placeholder=self.hint, id="answer")
            yield Static(Text("Enter to save · Esc to cancel"), id="hint")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.dismiss(event.value)

    def action_cancel(self) -> None:
        self.dismiss(None)


class WarCarrier(App):
    TITLE = "WARCARRIER"
    CSS = f"""
    Screen {{ background: #0a0e14; }}
    #topbar {{ height: 1; background: #101824; color: {CYAN}; }}
    #status {{ height: auto; color: {YELLOW}; background: #1a1410; padding: 0 1; display: none; }}
    #status.shown {{ display: block; }}
    .panel {{ border: round {DIM}; border-title-color: {CYAN}; border-title-style: bold; padding: 0 1; }}
    #main {{ height: 1fr; }}
    #left {{ width: 40; }}
    #gps {{ height: 10; }}
    #sats {{ height: 1fr; }}
    #center {{ width: 1fr; }}
    #aps {{ height: 1fr; padding: 0; }}
    #bt {{ height: 12; padding: 0; }}
    #right {{ width: 26; }}
    #crypt {{ height: 10; }}
    #recorder {{ height: 1fr; }}
    #bottom {{ height: 11; }}
    #ch24 {{ width: 58; }}
    #ch5 {{ width: 1fr; }}
    #activity {{ height: 5; border: round {DIM}; border-title-color: {CYAN}; }}
    #activity > .sparkline--max-color {{ color: {MAGENTA}; }}
    #activity > .sparkline--min-color {{ color: {CYAN}; }}
    DataTable > .datatable--header {{ color: {CYAN}; text-style: bold; }}
    """
    BINDINGS = [
        ("w", "waypoint", "Waypoint"),
        ("s", "snapshot", "Snapshot"),
        ("c", "catchme", "Catchme"),
        ("f", "spectrum", "Spectrum"),
        ("g", "clear_graph", "Clear graph"),
        ("q", "quit", "Quit"),
    ]

    def __init__(
        self,
        kismet: KismetClient,
        gps_source: Callable[[], AsyncIterator[dict]] | None = None,
        *,
        session: SessionLog | None = None,
        catch: list[str] | None = None,
        sound: bool = True,
        window: float = 120.0,
        interval: float = 1.0,
        spectrum_source: Callable[[], AsyncIterator[tuple[float, float]]] | None = None,
        spectrum_label: str = "",
    ) -> None:
        super().__init__()
        self.kismet = kismet
        self.gps_source = gps_source
        self.spectrum_source = spectrum_source
        self.spectrum_label = spectrum_label
        self.session = session
        self.catch = Catchme(catch)
        self.sound = sound
        self.window = window
        self.interval = interval
        self.survey = Survey()
        self.gps = GpsState()
        self.history: deque[float] = deque(maxlen=240)
        self.kismet_ok = False
        self.kismet_error = ""
        self.sources = (0, 0)  # running, total
        self.bt_source = False  # Kismet has a Bluetooth capture source
        self.bt_view = True  # Kismet offers the Bluetooth device view
        self.snapshots = 0
        self.hits: list[Hit] = []

    # ---- layout -------------------------------------------------------------------------
    def compose(self) -> ComposeResult:
        yield Static(id="topbar")
        yield Static(id="status")
        with Horizontal(id="main"):
            with Vertical(id="left"):
                yield Static(id="gps", classes="panel")
                yield Static(id="sats", classes="panel")
            with Vertical(id="center"):
                yield DataTable(id="aps", classes="panel", cursor_type="row", zebra_stripes=True)
                yield DataTable(id="bt", classes="panel", cursor_type="row", zebra_stripes=True)
            with Vertical(id="right"):
                yield Static(id="crypt", classes="panel")
                yield Static(id="recorder", classes="panel")
        with Horizontal(id="bottom"):
            yield ChannelBars(("2.4",), list(range(1, 14)), id="ch24", classes="panel")
            yield ChannelBars(("5", "6"), [], id="ch5", classes="panel")
        yield Sparkline([0], id="activity", summary_function=max)
        yield Footer()

    def on_mount(self) -> None:
        titles = {"gps": "Position", "sats": "Satellites", "aps": "Access points", "bt": "Bluetooth",
                  "crypt": "Security", "recorder": "Recorder", "ch24": "2.4 GHz channels",
                  "ch5": "5 / 6 GHz channels", "activity": "Live access points"}
        for wid, title in titles.items():
            self.query_one(f"#{wid}").border_title = title
        aps = self.query_one("#aps", DataTable)
        aps.add_column("SSID", key="ssid", width=22)
        aps.add_column("BSSID", key="bssid", width=17)
        aps.add_column("CH", key="ch", width=3)
        aps.add_column("dBm", key="dbm", width=4)
        aps.add_column("Security", key="sec", width=18)
        aps.add_column("Cli", key="cli", width=3)
        aps.add_column("Vendor", key="vendor")
        bt = self.query_one("#bt", DataTable)
        bt.add_column("Name", key="name", width=22)
        bt.add_column("MAC", key="mac", width=17)
        bt.add_column("Radio", key="radio", width=7)
        bt.add_column("dBm", key="dbm", width=4)
        bt.add_column("Kind", key="kind", width=14)
        bt.add_column("Vendor", key="vendor")
        self.update_gps_views()
        self.update_device_views()
        self.update_recorder()
        self.update_topbar()
        self.set_interval(1.0, self.update_topbar)
        self.poll_kismet()
        if self.gps_source is not None:
            self.watch_gpsd()

    # ---- data loops ---------------------------------------------------------------------
    @work(exclusive=True, group="kismet")
    async def poll_kismet(self) -> None:
        since = since_bt = 0.0
        tick = 0
        while True:
            try:
                if tick % 5 == 0:
                    srcs = await self.kismet.datasources()
                    self.sources = (sum(1 for s in srcs if s.get("kismet.datasource.running")), len(srcs))
                    self.bt_source = any(
                        any(b in str((s.get("kismet.datasource.type_driver") or {})
                                     .get("kismet.datasource.driver.type", "")).lower() for b in BT_DRIVERS)
                        for s in srcs)
                self.survey.update(await self.kismet.access_points(since))
                if self.survey.newest:
                    # Kismet compares against device time; overlap a little so nothing slips
                    since = self.survey.newest - 2
                if self.bt_view:
                    try:
                        self.survey.update_bt(await self.kismet.bt_devices(since_bt))
                        if self.survey.newest_bt:
                            since_bt = self.survey.newest_bt - 2
                    except KismetAuthError:
                        raise
                    except KismetError as e:
                        if "HTTP 404" in str(e):  # Kismet built without Bluetooth support
                            self.bt_view = False
                        else:
                            raise
                self.kismet_ok, self.kismet_error = True, ""
                self.history.append(len(self.survey.live(self.window)))
            except KismetAuthError as e:
                self.kismet_ok = False
                self.kismet_error = (f"{e}. WarCarrier reads the login from {af_web_file()} "
                                     "(af-wardrive writes it) or WARCARRIER_KISMET_USER/_PASSWORD.")
            except KismetError as e:
                self.kismet_ok = False
                self.kismet_error = f"{e}. Start a session with: af-wardrive start"
            except Exception as e:  # keep the helm up mid-drive; show what went wrong
                self.kismet_ok = False
                self.kismet_error = f"Kismet poll failed: {e.__class__.__name__}: {e}"
            tick += 1
            try:
                self.check_catchme()
                self.update_device_views()
                self.update_topbar()
            except NoMatches:
                return  # the app is closing and its widgets are gone
            await asyncio.sleep(self.interval)

    @work(exclusive=True, group="gpsd")
    async def watch_gpsd(self) -> None:
        while True:
            try:
                async for msg in self.gps_source():
                    if not self.gps.connected:
                        self.gps.connected = True
                    self.gps.apply(msg)
                    if msg.get("class") in ("TPV", "SKY", "DEVICES"):
                        self.update_gps_views()
            except NoMatches:
                return  # the app is closing
            except (OSError, asyncio.TimeoutError):
                pass
            except Exception as e:
                self.notify(f"gpsd: {e.__class__.__name__}: {e}", severity="warning", markup=False)
            self.gps.connected = False
            try:
                self.update_gps_views()
            except NoMatches:
                return
            await asyncio.sleep(3)

    # ---- recording ----------------------------------------------------------------------
    def _no_session(self) -> bool:
        if self.session is None:
            self.notify("Recording is off for this run.", severity="warning")
            return True
        return False

    def action_waypoint(self) -> None:
        if self._no_session():
            return
        where = "no GPS fix: it will be saved without a position" if self.gps.lat is None else \
            f"{fmt_coord(self.gps.lat, 'N', 'S')}  {fmt_coord(self.gps.lon, 'E', 'W')}"
        self.push_screen(Prompt(f"Waypoint {self.session.waypoints + 1} at {where}",
                                "note, e.g. 'parking lot, north side'"), self._save_waypoint)

    def _save_waypoint(self, note: str | None) -> None:
        if note is None:
            return
        try:
            wp = self.session.waypoint(self.gps, note.strip())
        except OSError as e:
            self.notify(f"Could not save the waypoint: {e}", severity="error", markup=False)
            return
        extra = "" if wp["lat"] is not None else " (no GPS fix)"
        self.notify(f"Waypoint {wp['n']} saved{extra}", severity="warning" if extra else "information")
        self.update_recorder()

    def action_snapshot(self) -> None:
        if self._no_session():
            return
        try:
            path = self.session.snapshot(self.gps, self.survey.live(self.window), self.survey.live_bt(self.window))
        except OSError as e:
            self.notify(f"Could not save the snapshot: {e}", severity="error", markup=False)
            return
        self.snapshots += 1
        self.notify(f"Snapshot saved: {path.name}", markup=False)
        self.update_recorder()

    def action_catchme(self) -> None:
        self.push_screen(Prompt("Catchme: alert when any of these shows up (SSID, BSSID, Bluetooth name or MAC)",
                                "comma-separated, e.g. HomeNet, aa:bb:cc  (empty = off)",
                                ", ".join(self.catch.targets)), self._set_catchme)

    def _set_catchme(self, text: str | None) -> None:
        if text is None:
            return
        self.catch.set_targets(text)
        self.notify(f"Catchme watching: {', '.join(self.catch.targets)}" if self.catch.targets else "Catchme off",
                    markup=False)
        self.check_catchme()
        self.update_recorder()

    def check_catchme(self) -> None:
        hits = self.catch.check(list(self.survey.aps.values()), list(self.survey.bt.values()))
        if not hits:
            return
        self.hits += hits
        for hit in hits:
            self.notify(clean(hit.describe()), title=f"Catchme: '{clean(hit.target)}' found",
                        severity="warning", timeout=20, markup=False)
            if self.session is not None:
                try:
                    self.session.catchme(hit.target, clean(hit.describe()), self.gps)
                except OSError as e:
                    self.notify(f"Could not write catchme.log: {e}", severity="error", markup=False)
        self.bell()
        if self.sound:
            self.play_alert()
        self.update_recorder()

    @work(exclusive=False, group="sound")
    async def play_alert(self) -> None:
        player = shutil.which("paplay") or shutil.which("pw-play")
        if not player or not ALERT_SOUND.exists():
            return
        try:
            proc = await asyncio.create_subprocess_exec(
                player, str(ALERT_SOUND),
                stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
            await proc.wait()
        except OSError:
            pass

    # ---- views --------------------------------------------------------------------------
    def update_topbar(self) -> None:
        live = self.survey.live(self.window)
        t = Text(" ◢ WARCARRIER ", style=f"bold {MAGENTA}")
        if self.kismet_ok:
            t.append(" kismet ", style=f"bold {GREEN}")
            t.append(f"{len(live)} live / {len(self.survey.aps)} session APs  ·  "
                     f"{len(self.survey.live_bt(self.window))} BT  ·  "
                     f"{self.sources[0]}/{self.sources[1]} sources")
        else:
            t.append(" kismet DOWN ", style=f"bold {MAGENTA}")
        t.append("   gps ", style=DIM)
        fix = self.gps.fix_text if self.gps_source else "OFF"
        t.append(fix, style=f"bold {GREEN if self.gps.mode >= 2 and self.gps.connected else YELLOW}")
        if self.catch.targets:
            t.append("   catchme ", style=DIM)
            t.append(f"{len(self.hits)} hits" if self.hits else "armed",
                     style=f"bold {MAGENTA if self.hits else YELLOW}")
        t.append("   " + time.strftime("%Y-%m-%d %H:%M:%S"), style=DIM)
        self.query_one("#topbar", Static).update(t)
        status = self.query_one("#status", Static)
        status.update(Text(self.kismet_error))
        status.set_class(bool(self.kismet_error), "shown")

    def update_gps_views(self) -> None:
        g = self.gps
        if self.gps_source is None:
            self.query_one("#gps", Static).update(Text("GPS disabled (--no-gps)", style=DIM))
            self.query_one("#sats", Static).update("")
            return
        rows = [
            ("Fix", f"{g.fix_text}  ({g.sats_used}/{len(g.satellites)} sats)"),
            ("Lat", fmt_coord(g.lat, "N", "S")),
            ("Lon", fmt_coord(g.lon, "E", "W")),
            ("Alt", fmt_num(g.alt, "m")),
            ("Speed", fmt_num(g.speed, "km/h", 3.6)),
            ("Track", fmt_num(g.track, "°")),
            ("Climb", fmt_num(g.climb, "m/s", digits=1)),
            ("Device", short_device(g.device) or ("no receiver" if g.connected else "gpsd not reachable")),
        ]
        t = Text(no_wrap=True, overflow="ellipsis")
        for label, value in rows:
            t.append(f"{label:<7}", style=DIM)
            style = f"bold {GREEN}" if label == "Fix" and g.mode >= 2 else ""
            t.append(f"{value}\n", style=style)
        self.query_one("#gps", Static).update(t)

        s = Text(no_wrap=True, overflow="crop")
        sats = sorted(g.satellites, key=lambda x: (not x.used, -(x.ss or 0)))
        if not sats:
            s.append("none in view", style=DIM)
        for sat in sats:
            s.append("● " if sat.used else "○ ", style=GREEN if sat.used else DIM)
            s.append(f"{sat.gnss:<4}{sat.prn:>3}  ")
            s.append(f"el {fmt_num(sat.el, '', digits=0):>4} az {fmt_num(sat.az, '', digits=0):>4}  ", style=DIM)
            s.append(f"{fmt_num(sat.ss, 'dB'):>6}\n")
        self.query_one("#sats", Static).update(s)

    def update_device_views(self) -> None:
        live = self.survey.live(self.window)
        self._fill_aps(live)
        live_bt = self.survey.live_bt(self.window)
        self._fill_bt(live_bt)

        session = Survey.crypt_counts(self.survey.aps.values())
        now = Survey.crypt_counts(live)
        c = Text(no_wrap=True)
        c.append(f"{'':<6}{'live':>6}{'total':>7}\n", style=DIM)
        for cls in CRYPT_CLASSES:
            c.append(f"{cls:<6}", style=CRYPT_STYLE[cls])
            c.append(f"{now[cls]:>6}{session[cls]:>7}\n")
        c.append(f"{'APs':<6}", style="bold")
        c.append(f"{len(live):>6}{len(self.survey.aps):>7}\n", style="bold")
        self.query_one("#crypt", Static).update(c)

        counts = Survey.channel_counts(live)
        self.query_one("#ch24", ChannelBars).set_counts(counts)
        self.query_one("#ch5", ChannelBars).set_counts(counts)
        self.query_one("#activity", Sparkline).data = list(self.history) or [0]

    def update_recorder(self) -> None:
        r = Text(no_wrap=True, overflow="ellipsis")
        if self.session is None:
            r.append("recording off", style=DIM)
        else:
            r.append(f"{'Folder':<8}", style=DIM)
            r.append(f"{fit(clean(self.session.folder.name), 14)}\n")
            r.append(f"{'Waypts':<8}", style=DIM)
            r.append(f"{self.session.waypoints}\n")
            r.append(f"{'Snaps':<8}", style=DIM)
            r.append(f"{self.snapshots}\n")
        r.append(f"{'Catchme':<8}", style=DIM)
        r.append(f"{len(self.catch.targets)} targets\n" if self.catch.targets else "off  (c)\n")
        for t in self.catch.targets[:4]:
            r.append(f"  {fit(clean(t), 20)}\n", style=YELLOW)
        if self.hits:
            r.append(f"{'Hits':<8}", style=DIM)
            r.append(f"{len(self.hits)}\n", style=f"bold {MAGENTA}")
            for h in self.hits[-3:]:
                r.append(f"  {fit(clean(h.name or h.mac), 20)}\n", style=MAGENTA)
        self.query_one("#recorder", Static).update(r)

    @staticmethod
    def _keep_cursor(table: DataTable) -> str | None:
        if table.row_count and table.cursor_row >= 0:
            try:
                return table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value
            except Exception:
                return None
        return None

    @staticmethod
    def _restore_cursor(table: DataTable, key: str | None) -> None:
        if key is not None:
            try:
                table.move_cursor(row=table.get_row_index(key), animate=False)
            except Exception:
                pass

    def _fill_aps(self, aps: list[AccessPoint]) -> None:
        table = self.query_one("#aps", DataTable)
        keep = self._keep_cursor(table)
        table.clear()
        for ap in aps:
            ssid = Text(clean(ap.ssid)) if ap.ssid else Text("<hidden>", style=f"italic {DIM}")
            ch = Text("" if ap.channel is None else str(ap.channel), justify="right",
                      style=MAGENTA if ap.band == "6" else "")
            table.add_row(
                ssid, Text(ap.mac), ch, dbm_text(ap.signal),
                Text(clean(compact_crypt(ap.crypt)), style=CRYPT_STYLE[ap.crypt_class]),
                Text(str(ap.clients) if ap.clients else "", justify="right"),
                Text(clean(ap.manuf), style=DIM),
                key=ap.key,
            )
        self._restore_cursor(table, keep)

    def _fill_bt(self, devs: list[BtDevice]) -> None:
        table = self.query_one("#bt", DataTable)
        if not self.bt_view:
            table.border_title = "Bluetooth: this Kismet has no Bluetooth support"
        elif not self.bt_source and not devs:
            table.border_title = "Bluetooth: no source (af-wardrive start -b)"
        else:
            table.border_title = f"Bluetooth  {len(devs)} live / {len(self.survey.bt)} session"
        keep = self._keep_cursor(table)
        table.clear()
        for d in devs:
            name = Text(clean(d.name)) if d.name else Text("—", style=DIM)
            table.add_row(
                name, Text(d.mac), Text(d.radio, style=CYAN if d.radio == "LE" else YELLOW),
                dbm_text(d.signal), Text(clean(d.kind)), Text(clean(d.manuf), style=DIM),
                key=d.key,
            )
        self._restore_cursor(table, keep)

    def action_spectrum(self) -> None:
        if self.spectrum_source is None:
            self.notify("No spectrum source. Start with --spectrum ubertooth or --spectrum hackrf.",
                        severity="warning")
            return
        self.push_screen(SpectrumScreen(self.spectrum_source, self.spectrum_label))

    def action_clear_graph(self) -> None:
        self.history.clear()
        self.query_one("#activity", Sparkline).data = [0]
