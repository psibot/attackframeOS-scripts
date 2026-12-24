"""Tkinter GUI front-end for sdrcal.

Runs the SAME runner.run_full as the CLI, with a Reporter that fans output to
both the GUI log panel and the terminal (stdout). Calibration runs in a worker
thread; the GUI is updated only from the main thread via a queue + after().
"""
from __future__ import annotations

import queue
import threading

import tkinter as tk
from tkinter import ttk

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from . import devices, outdir
from . import remote
from .reporter import Reporter
from .runner import CalConfig, run_full

_PLOT = "\x00PLOT\x00"
_DONE = "\x00DONE\x00"


class CalGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("AttackFrame SDR Calibration")
        self.q: queue.Queue = queue.Queue()
        self.worker = None
        self._build()
        self.refresh_devices()
        self.root.after(100, self._drain)

    # ---------------- layout ----------------
    def _build(self):
        top = ttk.Frame(self.root, padding=8)
        top.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        ctrl = ttk.LabelFrame(top, text="Device & settings", padding=8)
        ctrl.grid(row=0, column=0, sticky="new", padx=(0, 8))

        ttk.Label(ctrl, text="Endpoint").grid(row=0, column=0, sticky="w")
        self.host_var = tk.StringVar(value="local")
        self.host_cmb = ttk.Combobox(ctrl, textvariable=self.host_var, width=26,
                                     values=["local"] + list(remote.load_hosts()))
        self.host_cmb.grid(row=0, column=1, sticky="w", pady=2)
        ttk.Label(ctrl, text="local / name / user@host").grid(row=0, column=2, sticky="w", padx=4)

        ttk.Label(ctrl, text="Card").grid(row=1, column=0, sticky="w")
        self.card_var = tk.StringVar()
        self.card_cmb = ttk.Combobox(ctrl, textvariable=self.card_var, width=26,
                                     values=list(devices.KNOWN_CARDS), state="readonly")
        self.card_cmb.grid(row=1, column=1, sticky="w", pady=2)
        self.card_cmb.bind("<<ComboboxSelected>>", self._on_card)
        ttk.Button(ctrl, text="Refresh", command=self.refresh_devices).grid(row=1, column=2, padx=4)

        self.fields = {}
        for i, (key, label, default) in enumerate([
            ("freq", "Frequency (MHz)", "98"),
            ("rate", "Sample rate (Msps)", "2.4"),
            ("gain", "Gain (dB or 'agc')", "40"),
            ("channel", "RX channel", "0"),
            ("ref", "Ref carrier (MHz, optional)", ""),
            ("extra", "Extra Soapy args", ""),
        ], start=2):
            ttk.Label(ctrl, text=label).grid(row=i, column=0, sticky="w")
            v = tk.StringVar(value=default)
            ttk.Entry(ctrl, textvariable=v, width=28).grid(row=i, column=1, columnspan=2,
                                                           sticky="w", pady=2)
            self.fields[key] = v

        self.sweep_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(ctrl, text="Gain sweep", variable=self.sweep_var).grid(
            row=8, column=1, sticky="w")
        self.dc_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(ctrl, text="DC correct", variable=self.dc_var).grid(
            row=8, column=2, sticky="w")

        self.run_btn = ttk.Button(ctrl, text="Run calibration", command=self.on_run)
        self.run_btn.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(8, 2))
        self.all_btn = ttk.Button(ctrl, text="Check all", command=self.on_run_all)
        self.all_btn.grid(row=9, column=2, sticky="ew", pady=(8, 2))
        self.fleet_btn = ttk.Button(ctrl, text="Fleet health (local + all hosts → md/json)",
                                    command=self.on_fleet)
        self.fleet_btn.grid(row=10, column=0, columnspan=3, sticky="ew", pady=(0, 2))
        self.detected = ttk.Label(ctrl, text="", foreground="#2a6", wraplength=260)
        self.detected.grid(row=11, column=0, columnspan=3, sticky="w")

        # right: plot + log
        right = ttk.Frame(top)
        right.grid(row=0, column=1, sticky="nsew")
        top.columnconfigure(1, weight=1)
        top.rowconfigure(0, weight=1)

        self.fig = Figure(figsize=(6, 2.6), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_xlabel("MHz"); self.ax.set_ylabel("dB")
        self.ax.grid(True, alpha=0.3)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        right.rowconfigure(0, weight=1); right.rowconfigure(1, weight=2)
        right.columnconfigure(0, weight=1)

        logf = ttk.LabelFrame(right, text="Output (also printed to terminal)", padding=4)
        logf.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        logf.rowconfigure(0, weight=1); logf.columnconfigure(0, weight=1)
        self.log = tk.Text(logf, height=16, width=80, wrap="none",
                           font=("monospace", 9), background="#111", foreground="#ddd")
        self.log.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(logf, command=self.log.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.log["yscrollcommand"] = sb.set

    # ---------------- device handling ----------------
    def refresh_devices(self):
        try:
            found = devices.match_cards()
        except Exception:
            found = []
        keys = [c.key for c, _ in found]
        self.detected.config(text=("Detected: " + ", ".join(keys)) if keys
                             else "Detected: none (showing all known cards)")
        if keys and self.card_var.get() not in keys:
            self.card_var.set(keys[0])
            self._on_card()

    def _on_card(self, *_):
        c = devices.KNOWN_CARDS.get(self.card_var.get())
        if not c:
            return
        self.fields["freq"].set("%g" % (c.default_freq / 1e6))
        self.fields["rate"].set("%g" % (c.default_rate / 1e6))
        self.fields["gain"].set("%g" % c.default_gain)

    # ---------------- run ----------------
    def _host(self):
        return (self.host_var.get() or "local").strip()

    def on_run(self):
        if self.worker and self.worker.is_alive():
            return
        if self._host() != "local":
            try:
                kw = self._remote_kwargs(do_all=False)
            except ValueError as e:
                self._append("Bad input: %s\n" % e)
                return
            self._start_remote(self._host(), kw)
            return
        try:
            cfg = CalConfig(
                card_key=self.card_var.get(),
                freq=float(self.fields["freq"].get()) * 1e6,
                rate=float(self.fields["rate"].get()) * 1e6,
                gain=(self.fields["gain"].get().strip() or "0"),
                channel=int(self.fields["channel"].get() or 0),
                extra_args=self.fields["extra"].get().strip(),
                ref_freq=(float(self.fields["ref"].get()) * 1e6
                          if self.fields["ref"].get().strip() else None),
                do_gain_sweep=self.sweep_var.get(),
                dc_correct=self.dc_var.get(),
            )
            g = self.fields["gain"].get().strip()
            if g.lower() != "agc":
                cfg.gain = float(g)
        except ValueError as e:
            self._append("Bad input: %s\n" % e)
            return
        self._start_worker([cfg])

    def on_run_all(self):
        if self.worker and self.worker.is_alive():
            return
        if self._host() != "local":
            self._start_remote(self._host(), {"do_all": True})
            return
        found = devices.match_cards()
        seen, cfgs = set(), []
        for card, _ in found:
            if card.key in seen:
                continue
            seen.add(card.key)
            cfgs.append(CalConfig(card_key=card.key, freq=card.default_freq,
                                  rate=card.default_rate, gain=card.default_gain,
                                  nsamples=1 << 18, do_gain_sweep=False))
        if not cfgs:
            self._append("No cards detected.\n")
            return
        self._start_worker(cfgs)

    def _remote_kwargs(self, do_all: bool) -> dict:
        if do_all:
            return {"do_all": True}
        g = self.fields["gain"].get().strip()
        return dict(
            device=self.card_var.get(),
            freq=float(self.fields["freq"].get()) * 1e6,
            rate=float(self.fields["rate"].get()) * 1e6,
            gain=(g if g.lower() == "agc" else float(g or 0)),
            channel=int(self.fields["channel"].get() or 0),
            ref_freq=(float(self.fields["ref"].get()) * 1e6
                      if self.fields["ref"].get().strip() else None),
            extra=self.fields["extra"].get().strip(),
            no_sweep=not self.sweep_var.get(),
            dc_correct=self.dc_var.get(),
        )

    def _start_remote(self, host_spec: str, kw: dict):
        self._disable()

        def work():
            rep = Reporter(to_stdout=True)
            rep.add_sink(lambda m: self.q.put(m + "\n"))
            try:
                host = remote.resolve(host_spec)
                remote.run_remote(host, rep, str(outdir.default_dir("sdrcal")), **kw)
            except Exception as e:
                self.q.put("Remote error: %s\n" % e)
            self.q.put(_DONE)

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def on_fleet(self):
        if self.worker and self.worker.is_alive():
            return
        self._disable()
        full = self.sweep_var.get()

        def work():
            from . import health
            rep = Reporter(to_stdout=True)
            rep.add_sink(lambda m: self.q.put(m + "\n"))
            try:
                health.run_fleet(rep, str(outdir.default_dir("sdrcal")), full=full)
            except Exception as e:
                self.q.put("Fleet health error: %s\n" % e)
            self.q.put(_DONE)

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def _disable(self):
        self.log.delete("1.0", "end")
        for b in (self.run_btn, self.all_btn, self.fleet_btn):
            b.config(state="disabled")

    def _start_worker(self, cfgs):
        self._disable()

        def work():
            for cfg in cfgs:
                rep = Reporter(to_stdout=True)
                rep.add_sink(lambda m: self.q.put(m + "\n"))
                out = run_full(cfg, rep)
                base = rep.save(str(outdir.default_dir("sdrcal")), cfg.card_key)
                self.q.put("\nSaved report: %s.txt / .json\n" % base)
                if out.get("spectrum"):
                    self.q.put((_PLOT, out["spectrum"],
                                devices.KNOWN_CARDS[cfg.card_key].name))
            self.q.put(_DONE)

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    # ---------------- main-thread updates ----------------
    def _drain(self):
        try:
            while True:
                item = self.q.get_nowait()
                if isinstance(item, tuple) and item[0] == _PLOT:
                    self._plot(item[1], item[2])
                elif item == _DONE:
                    for b in (self.run_btn, self.all_btn, self.fleet_btn):
                        b.config(state="normal")
                else:
                    self._append(item)
        except queue.Empty:
            pass
        self.root.after(100, self._drain)

    def _append(self, msg):
        self.log.insert("end", msg)
        self.log.see("end")

    def _plot(self, spectrum, title):
        freqs, db = spectrum
        self.ax.clear()
        self.ax.plot(freqs, db, lw=0.6)
        self.ax.set_title(title)
        self.ax.set_xlabel("MHz"); self.ax.set_ylabel("dB")
        self.ax.grid(True, alpha=0.3)
        self.fig.tight_layout()
        self.canvas.draw()


def launch():
    ok, err = devices.soapy_available()
    root = tk.Tk()
    app = CalGUI(root)
    if not ok:
        app._append("WARNING: " + err + "\n")
    root.mainloop()
    return 0
