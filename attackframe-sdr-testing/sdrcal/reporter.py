"""Output fan-out: every line goes to the terminal, any registered GUI sink,
and (optionally) a saved report file. This is how one run shows up in both
the terminal and the GUI at once."""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime

from . import outdir


class Reporter:
    def __init__(self, to_stdout: bool = True):
        self.sinks = []                 # list of callables(str)
        self.to_stdout = to_stdout
        self._buffer = []               # full text, for saving
        self.results = []               # list of Result

    def add_sink(self, fn):
        self.sinks.append(fn)

    def log(self, msg: str = ""):
        self._buffer.append(msg)
        if self.to_stdout:
            print(msg, flush=True)
        for fn in self.sinks:
            try:
                fn(msg)
            except Exception:
                pass

    def section(self, title: str):
        self.log("")
        self.log("=" * 60)
        self.log(title)
        self.log("=" * 60)

    def result(self, res):
        self.results.append(res)
        self.log("")
        self.log("[%s]%s" % (res.name, "" if res.ok else "  (!)"))
        for ln in res.lines:
            self.log("  " + ln)

    def save(self, directory: str, device_key: str) -> str:
        directory = str(outdir.prepare(directory))
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        base = os.path.join(directory, "cal_%s_%s" % (device_key, stamp))
        # text
        with open(base + ".txt", "w") as f:
            f.write("\n".join(self._buffer) + "\n")
        # json (drop private plot arrays)
        payload = {"device": device_key, "timestamp": stamp, "results": []}
        for r in self.results:
            vals = {k: v for k, v in r.values.items() if not k.startswith("_")}
            payload["results"].append(
                {"name": r.name, "ok": r.ok, "verdict": r.verdict, "values": vals})
        with open(base + ".json", "w") as f:
            json.dump(payload, f, indent=2, default=str)
        return base
