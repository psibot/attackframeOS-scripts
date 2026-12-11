# Install

Everything is already installed on this box. Always use **`/usr/bin/python3`**
(the `/usr/local/bin/python3` shadow lacks the modules).

## Local requirements

- SoapySDR + the per-card module (`soapysdr0.8-module-{plutosdr,bladerf,uhd}`,
  plus `hackrf` and `rtlsdr` modules for those cards)
- numpy, matplotlib, tkinter
  (`python3-numpy python3-matplotlib python3-tk`)

## Remote endpoints

Each endpoint you drive over SSH needs the **hardware** stack installed
(SoapySDR + card drivers + numpy + a `python3` that imports them). The
`sdrcal` package itself is rsynced over on demand into `~/.cache/sdrcal`, so
you never hand-copy it. See [Remote control](remote.md).

## This documentation site

The docs are built with [MkDocs](https://www.mkdocs.org/) +
[Material](https://squidfunk.github.io/mkdocs-material/), both already present
system-wide on this box.

```bash
cd attackframe-sdr-testing
/usr/bin/python3 -m mkdocs serve      # live preview at http://127.0.0.1:8000
/usr/bin/python3 -m mkdocs build      # render static HTML into site/
```

To publish to GitHub Pages:

```bash
/usr/bin/python3 -m mkdocs gh-deploy
```
