"""Output fan-out: every line goes to the terminal, any registered GUI sink,
and (optionally) a saved log file. This is how one action shows up in both the
terminal and the GUI at once. Same shape as sdrcal's reporter."""
from __future__ import annotations

import json
import os
from datetime import datetime

from . import outdir


class Reporter:
    def __init__(self, to_stdout: bool = True):
        self.sinks = []                 # list of callables(str)
        self.to_stdout = to_stdout
        self._buffer = []               # full text, for saving
        self.events = []                # structured records, for the json log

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

    def event(self, kind: str, **fields):
        """Record a structured event (installed, launched, monitor-set, ...)."""
        rec = {"kind": kind, "ts": datetime.now().isoformat(timespec="seconds")}
        rec.update(fields)
        self.events.append(rec)

    def save(self, directory: str, tag: str) -> str:
        directory = str(outdir.prepare(directory))
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        base = os.path.join(directory, "afwifi_%s_%s" % (tag, stamp))
        with open(base + ".txt", "w") as f:
            f.write("\n".join(self._buffer) + "\n")
        payload = {"tool": "afwifi", "tag": tag, "timestamp": stamp,
                   "events": self.events}
        with open(base + ".json", "w") as f:
            json.dump(payload, f, indent=2, default=str)
        return base
