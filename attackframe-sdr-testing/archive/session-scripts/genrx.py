import sys
import numpy as np
import SoapySDR
from SoapySDR import SOAPY_SDR_RX, SOAPY_SDR_CF32

dev, fc, rate, gain = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
N = 65536
d = SoapySDR.Device(dev)
if gain == "agc":
    try:
        d.setGainMode(SOAPY_SDR_RX, 0, True)
    except Exception:
        d.setGain(SOAPY_SDR_RX, 0, 40)
else:
    d.setGainMode(SOAPY_SDR_RX, 0, False)
    d.setGain(SOAPY_SDR_RX, 0, float(gain))
d.setSampleRate(SOAPY_SDR_RX, 0, rate)
d.setFrequency(SOAPY_SDR_RX, 0, fc)
s = d.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32, [0])
mtu = d.getStreamMTU(s)                     # bladeRF=4096, Pluto=65536
d.activateStream(s)
buf = np.zeros(mtu, np.complex64)
got = []
need = N * 25                              # enough for several FFTs after settling
while sum(len(g) for g in got) < need:
    r = d.readStream(s, [buf], mtu, timeoutUs=2000000)
    if r.ret > 0:
        got.append(buf[:r.ret].copy())
    elif r.ret == -4:                      # OVERFLOW: harmless, keep going
        continue
    else:                                  # timeout/error
        break
d.deactivateStream(s)
d.closeStream(s)
x = np.concatenate(got)[N * 5:]            # drop settling
P = np.zeros(N)
for k in range(len(x) // N):
    P += np.abs(np.fft.fftshift(np.fft.fft(x[k * N:(k + 1) * N] * np.hanning(N)))) ** 2
db = 10 * np.log10(P + 1e-20)
db[N // 2 - 30:N // 2 + 30] = np.median(db)   # hide DC spike
f = (np.linspace(-rate / 2, rate / 2, N) + fc) / 1e6
nf = np.median(db)
rms = 10 * np.log10(np.mean(np.abs(x) ** 2) + 1e-20)
peaks = []
for i in np.argsort(db)[::-1]:
    if all(abs(f[i] - p) > 0.15 for p in peaks):
        peaks.append(f[i])
    if len(peaks) == 5:
        break
print("samples %d  rms %.1f dBFS  noise floor %.1f dB" % (len(x), rms, nf))
for p in sorted(peaks):
    print("  peak %.3f MHz  +%.1f dB" % (p, db[np.argmin(abs(f - p))] - nf))
