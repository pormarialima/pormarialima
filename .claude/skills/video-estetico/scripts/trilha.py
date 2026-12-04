"""Gera uma trilha relaxante ORIGINAL (sem direitos autorais de terceiros): música ambiente suave + água caindo + pássaros.

Uso: python trilha.py DURACAO_s saida.wav [--agua 0.9-22] [--sem-passaros] [--sem-agua] [--semente 7]
  --agua A-B   : trecho (em segundos) em que a água/chuveiro aparece; fora dele some aos poucos. Padrão: o vídeo inteiro.
Tudo é sintetizado aqui: acordes suaves (~68 bpm) com notas de piano leves, ruído filtrado para a água e cantos curtos de pássaro.
"""
import sys, wave, subprocess
import numpy as np
try:
    from scipy.signal import lfilter, butter, sosfilt, fftconvolve
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "scipy"], check=True)
    from scipy.signal import lfilter, butter, sosfilt, fftconvolve

DUR = float(sys.argv[1]); OUT = sys.argv[2]; SR = 48000; N = int(DUR * SR)
semente = int(sys.argv[sys.argv.index("--semente") + 1]) if "--semente" in sys.argv else 7
rng = np.random.default_rng(semente); t = np.arange(N) / SR
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)
def lp(x, fc): return sosfilt(butter(2, fc, fs=SR, output="sos"), x)
def reverb(x, sec, mix):
    n = int(sec * SR); ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 7 / sec); ir = lp(ir, 5000); ir /= np.sqrt((ir ** 2).sum())
    return (1 - mix) * x + mix * fftconvolve(x, ir)[:len(x)]
def nf(m): return 440 * 2 ** ((m - 69) / 12)
fade = np.clip(t / 2.5, 0, 1) * np.clip((DUR - t) / 3.0, 0, 1)
# música
prog = [[53, 60, 64, 69], [48, 55, 64, 67], [57, 60, 64, 67], [55, 59, 62, 67]]; bar = 60 / 68 * 4
pad = np.zeros(N)
for k in range(int(DUR / bar) + 2):
    s = int(k * bar * SR); e = min(N, int((k + 1.15) * bar * SR))
    if s >= N: break
    tt = np.arange(e - s) / SR; env = np.clip(np.minimum(tt / 1.6, 1) * np.clip(((e - s) / SR - tt) / 1.2, 0, 1), 0, 1)
    for m in prog[k % 4]:
        for d in (-0.08, 0.08): pad[s:e] += env * (np.sin(2 * np.pi * nf(m) * (1 + d / 100) * tt) + .25 * np.sin(4 * np.pi * nf(m) * tt + 1)) * .05
pad = lp(pad, 1800); pl = np.zeros(N); beat = 60 / 68; pat = [0, 2, 1, 3, 2, 1]
for i in range(int(DUR / beat)):
    if rng.random() < .25: continue
    m = prog[int(i * beat / bar) % 4][pat[i % 6]] + 12; s = int(i * beat * SR + rng.uniform(0, .03) * SR); e = min(N, s + int(2.8 * SR))
    if s >= N: break
    tt = np.arange(e - s) / SR; f = nf(m)
    pl[s:e] += (np.sin(2 * np.pi * f * tt) + .35 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 3) + .12 * np.sin(6 * np.pi * f * tt) * np.exp(-tt * 5)) * np.exp(-tt * 1.6) * np.minimum(1, tt / .008) * .09
mus = reverb(pad + pl, 3.5, .45) * fade
mL = mus + .4 * np.roll(mus, int(.011 * SR)); mR = mus + .4 * np.roll(mus, int(.017 * SR)); k = .5 / np.abs(np.stack([mL, mR])).max(); mL *= k; mR *= k
# água
aL = np.zeros(N); aR = np.zeros(N)
if "--sem-agua" not in sys.argv:
    a0, a1 = (0, DUR)
    if "--agua" in sys.argv: a0, a1 = map(float, sys.argv[sys.argv.index("--agua") + 1].split("-"))
    g = np.interp(t, [0, max(0, a0 - .6), a0 + .1, max(a0 + .2, a1 - .6), a1 + .6, DUR + 1], [0, 0, 1, 1, 0, 0]) if "--agua" in sys.argv else fade
    for arr in (aL, aR):
        w = lfilter([1], [1, -.97], rng.standard_normal(N)) * .03 + rng.standard_normal(N) * .6
        x = lp(bp(w, 300, 7000), 4200); arr += x / np.abs(x).max() * g * .045 * (1 + .25 * np.sin(2 * np.pi * .23 * t))
# pássaros
av = np.zeros((N, 2))
if "--sem-passaros" not in sys.argv:
    tc = .4
    while tc < DUR - 1.5:
        c = np.zeros(int(1.4 * SR)); p = 0.0; f0 = rng.uniform(2600, 4200)
        for _ in range(rng.integers(2, 6)):
            d = rng.uniform(.05, .14); L = int(d * SR); tt = np.arange(L) / SR
            sw = f0 * (1 + rng.uniform(-.35, .35) * tt / d) + rng.uniform(200, 900) * np.sin(2 * np.pi * rng.uniform(20, 45) * tt)
            ph = 2 * np.pi * np.cumsum(sw) / SR; s = int(p * SR)
            if s + L > len(c): break
            c[s:s + L] += np.sin(np.pi * tt / d) ** 2 * (np.sin(ph) + .15 * np.sin(2 * ph)); p += d + rng.uniform(.03, .12)
        s = int(tc * SR); L = min(len(c), N - s); pan = rng.uniform(.15, .85); v = rng.uniform(.35, 1)
        av[s:s + L, 0] += c[:L] * v * (1 - pan); av[s:s + L, 1] += c[:L] * v * pan; tc += rng.uniform(1.2, 3.6)
    for ch in range(2): av[:, ch] = reverb(av[:, ch], 1.6, .5)
    av = av / max(1e-9, np.abs(av).max()) * .05 * fade[:, None]
mix = np.stack([mL * .8 + aL + av[:, 0], mR * .8 + aR + av[:, 1]], 1); mix = mix / np.abs(mix).max() * .6
with wave.open(OUT, "wb") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((mix * 32767).astype(np.int16).tobytes())
print("PRONTO:", OUT)
