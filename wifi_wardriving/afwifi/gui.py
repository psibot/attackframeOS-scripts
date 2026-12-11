"""Tkinter GUI front-end for afwifi.

Runs the SAME runner.install / runner.launch / adapters.* calls as the CLI,
with a Reporter that fans output to both the GUI log panel and the terminal
(stdout). Work runs in a worker thread; the GUI is updated only from the main
thread via a queue + after(). This is the same structure as sdrcal's gui.py.

Left:  adapters panel (monitor / managed) + endpoint selector.
Right: the tool registry as a table, with Install / Launch.
Bottom: the shared log.
"""
from __future__ import annotations

import queue
import threading

import tkinter as tk
from tkinter import ttk

from . import adapters, remote, runner, tools
from .reporter import Reporter

_DONE = "\x00DONE\x00"
_REFRESH = "\x00REFRESH\x00"


class AfWifiGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("AttackFrame Wi-Fi Toolkit")
        self.q: queue.Queue = queue.Queue()
        self.worker = None
        self._build()
        self.refresh_adapters()
        self.refresh_tools()
        self.root.after(100, self._drain)

    # ---------------- layout ----------------
    def _build(self):
        top = ttk.Frame(self.root, padding=8)
        top.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        top.columnconfigure(1, weight=1)
        top.rowconfigure(0, weight=1)

        # ---- left: adapters + endpoint ----
        left = ttk.Frame(top)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        adf = ttk.LabelFrame(left, text="Wi-Fi adapters", padding=6)
        adf.grid(row=0, column=0, sticky="new")
        adf.columnconfigure(0, weight=1)
        self.adap_tv = ttk.Treeview(adf, columns=("mode", "drv", "mon"),
                                    show="tree headings", height=5)
        self.adap_tv.heading("#0", text="iface")
        self.adap_tv.heading("mode", text="mode")
        self.adap_tv.heading("drv", text="driver")
        self.adap_tv.heading("mon", text="mon?")
        self.adap_tv.column("#0", width=90)
        self.adap_tv.column("mode", width=80)
        self.adap_tv.column("drv", width=90)
        self.adap_tv.column("mon", width=44, anchor="center")
        self.adap_tv.grid(row=0, column=0, columnspan=3, sticky="ew")
        ttk.Button(adf, text="Refresh", command=self.refresh_adapters)\
            .grid(row=1, column=0, sticky="ew", pady=(4, 0))
        ttk.Button(adf, text="Monitor mode", command=self.on_monitor)\
            .grid(row=1, column=1, sticky="ew", pady=(4, 0))
        ttk.Button(adf, text="Managed mode", command=self.on_managed)\
            .grid(row=1, column=2, sticky="ew", pady=(4, 0))
        self.airmon_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(adf, text="use airmon-ng", variable=self.airmon_var)\
            .grid(row=2, column=0, columnspan=2, sticky="w")
        self.adap_note = ttk.Label(adf, text="", foreground="#a60", wraplength=240)
        self.adap_note.grid(row=3, column=0, columnspan=3, sticky="w")

        epf = ttk.LabelFrame(left, text="Endpoint", padding=6)
        epf.grid(row=1, column=0, sticky="new", pady=(8, 0))
        self.host_var = tk.StringVar(value="local")
        ttk.Combobox(epf, textvariable=self.host_var, width=24,
                     values=["local"] + list(remote.load_hosts()))\
            .grid(row=0, column=0, sticky="ew")
        ttk.Label(epf, text="local / name / user@host (install & status only)",
                  foreground="#888", wraplength=240).grid(row=1, column=0, sticky="w")

        # ---- right: tool table ----
        right = ttk.Frame(top)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)

        tf = ttk.LabelFrame(right, text="Tools", padding=6)
        tf.grid(row=0, column=0, sticky="nsew")
        tf.columnconfigure(0, weight=1)
        tf.rowconfigure(0, weight=1)
        self.tool_tv = ttk.Treeview(tf, columns=("status", "flags", "desc"),
                                    show="tree headings", height=16)
        self.tool_tv.heading("#0", text="tool")
        self.tool_tv.heading("status", text="status")
        self.tool_tv.heading("flags", text="needs")
        self.tool_tv.heading("desc", text="what it does")
        self.tool_tv.column("#0", width=200)
        self.tool_tv.column("status", width=80, anchor="center")
        self.tool_tv.column("flags", width=120)
        self.tool_tv.column("desc", width=380)
        self.tool_tv.grid(row=0, column=0, sticky="nsew")
        tsb = ttk.Scrollbar(tf, command=self.tool_tv.yview)
        tsb.grid(row=0, column=1, sticky="ns")
        self.tool_tv["yscrollcommand"] = tsb.set
        self.tool_tv.tag_configure("installed", foreground="#2a6")
        self.tool_tv.tag_configure("missing", foreground="#999")
        self.tool_tv.tag_configure("stale", foreground="#c62")
        self.tool_tv.tag_configure("cat", font=("TkDefaultFont", 10, "bold"))

        btns = ttk.Frame(right)
        btns.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.install_btn = ttk.Button(btns, text="Install", command=self.on_install)
        self.install_btn.grid(row=0, column=0, sticky="ew")
        self.launch_btn = ttk.Button(btns, text="Launch (new terminal)",
                                     command=self.on_launch)
        self.launch_btn.grid(row=0, column=1, sticky="ew", padx=4)
        ttk.Button(btns, text="Refresh", command=self.refresh_tools)\
            .grid(row=0, column=2, sticky="ew")
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)

        # ---- bottom: log ----
        logf = ttk.LabelFrame(self.root, text="Output (also printed to terminal)",
                              padding=4)
        logf.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.root.rowconfigure(1, weight=1)
        logf.rowconfigure(0, weight=1)
        logf.columnconfigure(0, weight=1)
        self.log = tk.Text(logf, height=12, wrap="none", font=("monospace", 9),
                           background="#111", foreground="#ddd")
        self.log.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(logf, command=self.log.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.log["yscrollcommand"] = sb.set

        warn = ("Only use these tools against networks and devices you are "
                "authorised to test.")
        self._append(warn + "\n")

    # ---------------- data refresh ----------------
    def refresh_adapters(self):
        for i in self.adap_tv.get_children():
            self.adap_tv.delete(i)
        note = ""
        try:
            adaps = adapters.list_adapters()
        except Exception as e:
            adaps = []
            note = "adapter scan error: %s" % e
        for a in adaps:
            self.adap_tv.insert("", "end", iid=a.name, text=a.name,
                                values=(a.mode, a.driver or "?",
                                        "yes" if a.monitor_capable else "no"))
        if adaps and not self.adap_tv.selection():
            self.adap_tv.selection_set(adaps[0].name)
        if not adaps and not note:
            note = "No Wi-Fi interfaces found."
        if not adapters.is_root():
            note = (note + "  " if note else "") + "Not root: mode changes will need sudo."
        self.adap_note.config(text=note)

    def refresh_tools(self):
        sel = self._selected_tool_key()
        for i in self.tool_tv.get_children():
            self.tool_tv.delete(i)
        for cat_key, title, items in tools.by_category():
            if not items:
                continue
            self.tool_tv.insert("", "end", iid="cat:" + cat_key, text=title,
                                values=("", "", ""), tags=("cat",), open=True)
            for t in items:
                inst = t.installed()
                flags = []
                if t.needs_root:
                    flags.append("root")
                if t.needs_monitor:
                    flags.append("monitor")
                if t.gui:
                    flags.append("gui")
                tag = "stale" if t.stale else ("installed" if inst else "missing")
                status = "installed" if inst else ("STALE" if t.stale else "-")
                self.tool_tv.insert("cat:" + cat_key, "end", iid=t.key,
                                    text="  " + t.name,
                                    values=(status, ",".join(flags), t.desc),
                                    tags=(tag,))
        if sel and self.tool_tv.exists(sel):
            self.tool_tv.selection_set(sel)

    # ---------------- selection helpers ----------------
    def _selected_adapter(self):
        s = self.adap_tv.selection()
        return s[0] if s else None

    def _selected_tool_key(self):
        s = self.tool_tv.selection()
        if not s:
            return None
        key = s[0]
        return None if key.startswith("cat:") else key

    def _host(self):
        return (self.host_var.get() or "local").strip()

    # ---------------- actions ----------------
    def on_monitor(self):
        iface = self._selected_adapter()
        if not iface:
            self._append("Pick an adapter first.\n")
            return
        use_airmon = self.airmon_var.get()
        self._spawn(lambda rep: adapters.set_monitor(iface, rep, use_airmon=use_airmon),
                    refresh=True)

    def on_managed(self):
        iface = self._selected_adapter()
        if not iface:
            self._append("Pick an adapter first.\n")
            return
        self._spawn(lambda rep: adapters.set_managed(iface, rep), refresh=True)

    def on_install(self):
        key = self._selected_tool_key()
        if not key:
            self._append("Pick a tool first.\n")
            return
        t = tools.TOOLS[key]
        host = self._host()
        if host != "local":
            self._spawn(lambda rep: remote.run_remote(
                remote.resolve(host), rep, ["--install", key]))
            return
        self._spawn(lambda rep: runner.install(t, rep), refresh=True)

    def on_launch(self):
        key = self._selected_tool_key()
        if not key:
            self._append("Pick a tool first.\n")
            return
        if self._host() != "local":
            self._append("Launch is local-only; switch Endpoint back to 'local'.\n")
            return
        t = tools.TOOLS[key]
        # GUI always launches interactive tools in their own terminal window
        self._spawn(lambda rep: runner.launch(t, rep, in_terminal=True))

    # ---------------- worker plumbing ----------------
    def _spawn(self, fn, refresh: bool = False):
        if self.worker and self.worker.is_alive():
            self._append("Busy - wait for the current action to finish.\n")
            return
        self._disable()

        def work():
            rep = Reporter(to_stdout=True)
            rep.add_sink(lambda m: self.q.put(m + "\n"))
            try:
                fn(rep)
            except Exception as e:
                self.q.put("Error: %s\n" % e)
            if refresh:
                self.q.put(_REFRESH)
            self.q.put(_DONE)

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def _disable(self):
        for b in (self.install_btn, self.launch_btn):
            b.config(state="disabled")

    def _enable(self):
        for b in (self.install_btn, self.launch_btn):
            b.config(state="normal")

    def _drain(self):
        try:
            while True:
                item = self.q.get_nowait()
                if item == _DONE:
                    self._enable()
                elif item == _REFRESH:
                    self.refresh_adapters()
                    self.refresh_tools()
                else:
                    self._append(item)
        except queue.Empty:
            pass
        self.root.after(100, self._drain)

    def _append(self, msg):
        self.log.insert("end", msg)
        self.log.see("end")


def launch():
    root = tk.Tk()
    AfWifiGUI(root)
    root.mainloop()
    return 0
