"""Entry point: `python3 -m afwifi [--gui | --cli] ...`

Default is GUI if a display is available, else CLI. Mirrors sdrcal so the two
tools in this ecosystem feel the same.
"""
import argparse
import os
import sys

from . import cli


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    mode = argparse.ArgumentParser(add_help=False)
    mode.add_argument("--gui", action="store_true", help="launch the graphical interface")
    mode.add_argument("--cli", action="store_true", help="force the terminal interface")
    known, rest = mode.parse_known_args(argv)

    want_gui = known.gui or (not known.cli and not rest and os.environ.get("DISPLAY"))

    if want_gui:
        try:
            from . import gui
            return gui.launch()
        except Exception as e:
            print("GUI unavailable (%s); falling back to CLI." % e, file=sys.stderr)

    p = argparse.ArgumentParser(
        prog="afwifi",
        description="Wi-Fi audit toolkit manager (adapters + tool registry)")
    p.add_argument("--gui", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--cli", action="store_true", help=argparse.SUPPRESS)
    cli.add_args(p)
    args = p.parse_args(argv)
    return cli.run(args)


if __name__ == "__main__":
    sys.exit(main())
