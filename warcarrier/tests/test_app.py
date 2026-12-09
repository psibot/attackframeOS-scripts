from conftest import SKY, TPV, fake_gpsd, fake_spectrum, kismet_transport
from textual.widgets import DataTable, Static

import json

from warcarrier.app import ChannelBars, WarCarrier
from warcarrier.kismet import KismetClient
from warcarrier.session import SessionLog


def text_of(app, wid):
    return str(app.query_one(wid, Static).render())


async def test_helm_shows_kismet_and_gps(kismet_aps):
    k = KismetClient("http://k:2501", "u", "p", transport=kismet_transport(kismet_aps))
    app = WarCarrier(k, fake_gpsd(TPV, SKY), interval=0.05, window=3600)
    async with app.run_test(size=(180, 50)) as pilot:
        await pilot.pause(0.4)
        table = app.query_one("#aps", DataTable)
        assert table.row_count == 12
        first = table.get_row_at(0)
        assert str(first[0]) == "CoffeeShop" and str(first[3]) == "-48"
        assert "33.918861° S" in text_of(app, "#gps") and "3D FIX" in text_of(app, "#gps")
        assert "GLO" in text_of(app, "#sats")
        assert "ttyACM0" in text_of(app, "#gps")
        crypt = text_of(app, "#crypt")
        assert "WPA3" in crypt and "APs       12     12" in crypt
        top = text_of(app, "#topbar")
        assert "12 live / 12 session APs" in top and "1/1 sources" in top
        bars = str(app.query_one("#ch5", ChannelBars).render())
        assert "149" in bars and " 36" in bars
        assert not app.query_one("#status").has_class("shown")
        await pilot.press("g")
        await pilot.press("q")


async def test_helm_survives_kismet_down(kismet_aps):
    k = KismetClient("http://k:2501", transport=kismet_transport(kismet_aps, status=401))
    app = WarCarrier(k, None, interval=0.05)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause(0.3)
        assert app.query_one("#status").has_class("shown")
        assert "refused the login" in text_of(app, "#status")
        assert "kismet DOWN" in text_of(app, "#topbar")
        assert "disabled" in text_of(app, "#gps")


async def test_hostile_ssid_is_inert(kismet_aps):
    evil = dict(kismet_aps[0], ssid="[bold red]x[/]\x1b[2J\x07", **{"kismet.device.base.key": "evil"})
    k = KismetClient("http://k:2501", transport=kismet_transport([evil]))
    app = WarCarrier(k, None, interval=0.05, window=3600)
    async with app.run_test(size=(160, 40)) as pilot:
        await pilot.pause(0.3)
        cell = str(app.query_one("#aps", DataTable).get_row_at(0)[0])
        assert cell == "[bold red]x[/]·[2J·"


def test_short_device():
    from warcarrier.app import short_device
    assert short_device("/dev/ttyUSB0") == "ttyUSB0"
    long = short_device("/dev/serial/by-id/usb-Prolific_Technology_Inc._USB-Serial_Controller_D-if00-port0")
    assert long.startswith("usb-Prolific") and long.endswith("…") and len(long) == 26


async def test_bluetooth_panel_and_recording_keys(tmp_path, kismet_aps, kismet_bt):
    k = KismetClient("http://k:2501", transport=kismet_transport(
        kismet_aps, bt=kismet_bt, drivers=("linuxwifi", "linuxbluetooth")))
    app = WarCarrier(k, fake_gpsd(TPV, SKY), session=SessionLog(tmp_path / "drive"),
                     sound=False, interval=0.2, window=1e10)
    async with app.run_test(size=(180, 55)) as pilot:
        await pilot.pause(0.4)
        bt = app.query_one("#bt", DataTable)
        assert bt.row_count == 8 and str(bt.get_row_at(0)[0]) == "Earbuds LE"
        assert "8 live / 8 session" in str(bt.border_title)
        assert "8 BT" in text_of(app, "#topbar")

        await pilot.press("w")  # waypoint with a note
        await pilot.pause(0.1)
        await pilot.press(*"north gate", "enter")
        await pilot.pause(0.1)
        wp = json.loads((tmp_path / "drive/waypoints.jsonl").read_text())
        assert wp["note"] == "north gate" and wp["lat"] < 0

        await pilot.press("w", "escape")  # cancelled: nothing written
        await pilot.pause(0.1)
        assert len((tmp_path / "drive/waypoints.jsonl").read_text().splitlines()) == 1

        await pilot.press("s")
        await pilot.pause(0.1)
        assert len(list((tmp_path / "drive/snapshots").glob("*.txt"))) == 1

        await pilot.press("c")
        await pilot.pause(0.1)
        await pilot.press(*"earbuds, homenet-5g", "enter")
        await pilot.pause(0.3)
        assert len(app.hits) == 2
        assert "earbuds" in (tmp_path / "drive/catchme.log").read_text()
        rec = text_of(app, "#recorder")
        assert "Waypts  1" in rec and "Snaps   1" in rec and "2 targets" in rec and "Earbuds LE" in rec
        assert "catchme 2 hits" in text_of(app, "#topbar")


async def test_spectrum_screen(kismet_aps):
    from warcarrier.app import SpectrumScreen, SpectrumBars
    src = fake_spectrum((2412, -55), (2412, -80), (2437, -60), (2462, -90))
    k = KismetClient("http://k:2501", transport=kismet_transport(kismet_aps))
    app = WarCarrier(k, None, interval=0.05, window=3600, spectrum_source=src, spectrum_label="hackrf")
    async with app.run_test(size=(160, 45)) as pilot:
        await pilot.pause(0.2)
        await pilot.press("f")                      # open spectrum view
        await pilot.pause(0.4)
        screen = app.screen
        assert isinstance(screen, SpectrumScreen)
        assert screen.spectrum.count == 3           # 2412, 2437, 2462
        assert screen.spectrum.peak[2412] == -55    # peak-hold kept the strongest
        head = str(screen.query_one("#spec_head", Static).render())
        assert "2412" in head and "2462 MHz" in head
        await pilot.press("p")                       # clear peak-hold -> back to current
        await pilot.pause(0.1)
        assert screen.spectrum.peak[2412] == -80
        await pilot.press("escape")                  # close, back to helm
        await pilot.pause(0.1)
        assert not isinstance(app.screen, SpectrumScreen)


async def test_spectrum_absent_warns(kismet_aps):
    k = KismetClient("http://k:2501", transport=kismet_transport(kismet_aps))
    app = WarCarrier(k, None, interval=0.05, window=3600)  # no spectrum source
    async with app.run_test(size=(140, 40)) as pilot:
        await pilot.pause(0.2)
        await pilot.press("f")  # should warn, not open a screen or crash
        await pilot.pause(0.1)
        from warcarrier.app import SpectrumScreen
        assert not isinstance(app.screen, SpectrumScreen)


async def test_bluetooth_absent(kismet_aps):
    k = KismetClient("http://k:2501", transport=kismet_transport(kismet_aps))
    app = WarCarrier(k, None, interval=0.05, window=3600)
    async with app.run_test(size=(160, 50)) as pilot:
        await pilot.pause(0.3)
        assert "no source" in str(app.query_one("#bt", DataTable).border_title)
        assert "recording off" in text_of(app, "#recorder")
        await pilot.press("s")  # no session: warns, doesn't crash

    k = KismetClient("http://k:2501", transport=kismet_transport(kismet_aps, bt_view=False))
    app = WarCarrier(k, None, interval=0.05, window=3600)
    async with app.run_test(size=(160, 50)) as pilot:
        await pilot.pause(0.3)
        assert not app.bt_view and app.kismet_ok
        assert "no Bluetooth support" in str(app.query_one("#bt", DataTable).border_title)
