import numpy as np
raw = np.fromfile("blade.sc16q11", dtype=np.int16)
x = (raw[0::2] + 1j*raw[1::2]).astype(np.complex64) / 2048.0
fc, rate, N = 942.5e6, 4e6, 65536
P = np.zeros(N)
for k in range(len(x)//N):
    P += np.abs(np.fft.fftshift(np.fft.fft(x[k*N:(k+1)*N]*np.hanning(N))))**2
db = 10*np.log10(P+1e-20); db[N//2-30:N//2+30] = np.median(db)
f = (np.linspace(-rate/2, rate/2, N)+fc)/1e6
nf = np.median(db); rms = 10*np.log10(np.mean(np.abs(x)**2)+1e-20)
# occupied bandwidth: fraction of bins within 10 dB of the strongest
occ = np.sum(db > db.max()-10) / N * rate/1e6
print("bladeRF: %d samples  rms %.1f dBFS  noise floor relative, strongest +%.1f dB  ~%.1f MHz occupied" % (len(x), rms, db.max()-nf, occ))
