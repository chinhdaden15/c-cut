"""Nhạc cụ tổng hợp dùng chung cho tiếng hiệu ứng Motion Maps 3D (numpy thuần, không file mẫu, không nhạc nền)."""
import wave, numpy as np
SR = 48000
class Mix:
    def __init__(s, dur, seed=4): s.D, s.N = dur, int(SR*dur); s.rng = np.random.default_rng(seed); s.L = np.zeros(s.N+SR*5); s.R = np.zeros(s.N+SR*5)
    def add(s, x, t, g=1., pan=0.):
        i = int(t*SR); x = x[:len(s.L)-i]*g; s.L[i:i+len(x)] += x*np.sqrt((1-pan)/2)*1.2; s.R[i:i+len(x)] += x*np.sqrt((1+pan)/2)*1.2
    def band(s, n, f0, f1):
        X = np.fft.rfft(s.rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1/SR); c, w = np.sqrt(f0*f1), np.log(f1/f0)/2
        x = np.fft.irfft(X*np.exp(-.5*(np.log(np.maximum(f, 1)/c)/w)**2), n); return x/np.abs(x).max()
    def bed(s, x, env, g, sh=4000):
        t = np.arange(s.N)/SR; e = np.interp(t, *zip(*env)); s.L[:s.N] += x[:s.N]*e*g; s.R[:s.N] += np.roll(x, sh)[:s.N]*e*g
    def whoosh(s, d=1.2, lo=180, hi=900, pk=.55):
        n = int(d*SR); u = np.arange(n)/n; e = np.where(u < pk, (u/pk)**2.2, ((1-u)/(1-pk))**1.8); return s.band(n, lo, hi*.7)*e*.8+s.band(n, hi*.8, hi*2.4)*e**2*.35
    def riser(s, d, f0=220, f1=880): t = T(d); u = t/d; ph = 2*np.pi*np.cumsum(f0*(f1/f0)**u)/SR; return (np.sin(ph)*.25+np.sin(ph*1.5)*.12+s.band(len(t), 500, 2600)*.5)*u**2.6*np.minimum(1, (d-t)/.05)
    def flap(s): t = T(.22); return (s.band(len(t), 260, 1500)*np.exp(-t*30)+np.sin(2*np.pi*(150*t+4*np.exp(-t*30)))*np.exp(-t*24)*.8)*np.minimum(1, t/.003)      # tấm bảng lật
    def save(s, path, gain=1.35, peak=.80):
        x = np.stack([s.L[:s.N], s.R[:s.N]], 1)
        for dl, g in ((.071, .20), (.113, .15), (.167, .10), (.241, .06)): k = int(dl*SR); y = np.zeros_like(x); y[k:] = x[:-k][:, ::-1]*g; x = x+y
        f = np.ones(s.N); f[-SR//2:] = np.linspace(1, 0, SR//2)**1.5; x *= f[:, None]; x = np.tanh(x/np.abs(x).max()*gain)*peak
        w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype(np.int16).tobytes()); print("đỉnh", round(float(abs(x).max()), 3), "rms", round(float(np.sqrt((x**2).mean())), 4))
T = lambda d: np.arange(int(d*SR))/SR
def mallet(f, d=1.5): t = T(d); return (np.sin(2*np.pi*f*t+1.6*np.exp(-t*16)*np.sin(2*np.pi*f*3.98*t))*np.exp(-t*4.2)+.3*np.sin(np.pi*f*t)*np.exp(-t*3))*np.minimum(1, t/.004)*.5     # gỗ + chút kim loại, FM
def glass(f, d=2.2): t = T(d); return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*k) for r, a, k in ((1, 1, 2.6), (2.76, .45, 4.5), (5.4, .2, 8), (1.004, .5, 2.2)))*np.minimum(1, t/.002)*.32
def drop(f=900): t = T(.16); return np.sin(2*np.pi*np.cumsum(f*(1+.9*(t/.16)**1.5))/SR)*np.exp(-t*26)*np.minimum(1, t/.004)                                    # giọt nước
def boom(f=52, d=1.6): t = T(d); return np.sin(2*np.pi*(f*t+18*(1-np.exp(-t*9))/9))*np.exp(-t*3.2)*np.minimum(1, t/.004)
def tick(f=1400): t = T(.06); return np.sin(2*np.pi*f*t)*np.exp(-t*85)*np.minimum(1, t/.002)
def shimmer(d=1.4, base=1200): t = T(d); return sum(np.sin(2*np.pi*base*r*t+p)*np.exp(-((t-c)/.22)**2) for r, p, c in ((1, 0, .3), (1.25, 1, .5), (1.5, 2, .7), (2, 3, .95)))*.16
