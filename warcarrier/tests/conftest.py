import asyncio
import json
from pathlib import Path

import httpx
import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def kismet_bt():
    """8 Bluetooth devices shaped like Kismet 2026.10 phy-Bluetooth output (names and MACs made up)."""
    return json.loads((FIXTURES / "kismet_bt.json").read_text())


@pytest.fixture
def kismet_aps():
    """12 access points as Kismet 2026.10 returned them for a synthetic capture (gps=virtual, Cape Town)."""
    return json.loads((FIXTURES / "kismet_aps.json").read_text())


def kismet_transport(aps, *, bt=(), status=200, seen=None, drivers=("linuxwifi",), bt_view=True):
    """A fake Kismet: serves the fixtures, records request paths in `seen`."""
    def handler(req: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append((req.method, req.url.path, req.content))
        if status != 200:
            return httpx.Response(status)
        if req.url.path.startswith("/devices/views/phydot11_accesspoints/last-time/"):
            since = int(req.url.path.split("/")[5])
            return httpx.Response(200, json=[a for a in aps if a["kismet.device.base.last_time"] > since])
        if req.url.path.startswith("/devices/views/phy-Bluetooth/last-time/"):
            if not bt_view:
                return httpx.Response(404)
            since = int(req.url.path.split("/")[5])
            return httpx.Response(200, json=[b for b in bt if b["kismet.device.base.last_time"] > since])
        if req.url.path == "/datasource/all_sources.json":
            return httpx.Response(200, json=[
                {"kismet.datasource.name": f"src{i}", "kismet.datasource.running": 1,
                 "kismet.datasource.type_driver": {"kismet.datasource.driver.type": d}}
                for i, d in enumerate(drivers)])
        if req.url.path == "/system/status.json":
            return httpx.Response(200, json={"kismet.system.devices.count": len(aps)})
        return httpx.Response(404)
    return httpx.MockTransport(handler)


TPV = {"class": "TPV", "device": "/dev/ttyACM0", "mode": 3, "lat": -33.918861, "lon": 18.4233,
       "altMSL": 25.0, "speed": 13.9, "track": 271.5, "climb": 0.2, "time": "2026-12-03T10:00:00.000Z"}
SKY = {"class": "SKY", "satellites": [
    {"PRN": 5, "gnssid": 0, "svid": 5, "el": 61.0, "az": 120.0, "ss": 41.0, "used": True},
    {"PRN": 12, "gnssid": 0, "svid": 12, "el": 33.0, "az": 280.0, "ss": 35.0, "used": True},
    {"PRN": 71, "gnssid": 6, "svid": 7, "el": 20.0, "az": 45.0, "ss": 28.0, "used": True},
    {"PRN": 301, "gnssid": 2, "svid": 1, "el": 8.0, "az": 10.0, "ss": 0.0, "used": False},
]}


def fake_gpsd(*msgs):
    async def stream():
        for m in msgs:
            yield m
        await asyncio.sleep(3600)
    return stream


def fake_spectrum(*samples):
    """A spectrum source yielding (freq_MHz, dBm) tuples, then idling like a live radio."""
    async def stream():
        for s in samples:
            yield s
        await asyncio.sleep(3600)
    return stream
