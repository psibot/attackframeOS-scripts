import numpy as np, SoapySDR, time
from SoapySDR import SOAPY_SDR_RX, SOAPY_SDR_CF32, errToStr
d = SoapySDR.Device("driver=bladerf")
d.setSampleRate(SOAPY_SDR_RX,0,4e6); d.setFrequency(SOAPY_SDR_RX,0,942.5e6); d.setGain(SOAPY_SDR_RX,0,30)
s = d.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32, [0])
mtu = d.getStreamMTU(s); print("MTU", mtu)
d.activateStream(s)
buf = np.zeros(mtu, np.complex64)
for i in range(12):
    r = d.readStream(s, [buf], mtu, timeoutUs=1000000)
    print("read", i, "ret", r.ret, "" if r.ret>0 else errToStr(r.ret), "flags", r.flags)
d.deactivateStream(s); d.closeStream(s)
