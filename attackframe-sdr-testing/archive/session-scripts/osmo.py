import osmosdr
for args in ("bladerf=0", "soapy=0,driver=bladerf", "numchan=1,bladerf=0"):
    try:
        s = osmosdr.source(args=args)
        s.set_sample_rate(2e6); s.set_center_freq(942.5e6); s.set_gain(30)
        print("OK   '%s'  -> rate %.0f" % (args, s.get_sample_rate()))
    except Exception as e:
        print("FAIL '%s'  -> %s" % (args, str(e)[:80]))
