"""Edição estética e relaxante: cor quente e suave, zoom lento em cada cena, fusão nos cortes e textos discretos com fonte serifada.

Uso:
  python estetico.py VIDEO textos.json SAIDA.mp4 [--trilha trilha.wav]
  python estetico.py VIDEO textos.json --previa 1.5,6,30          -> previa.jpg para conferir
  python estetico.py VIDEO --cortes                                -> lista os tempos dos cortes do vídeo

textos.json:
{
  "abertura": {"ini": 0.35, "fim": 4.3, "titulo": "banho premium", "sub": "com Knut · linha Nutri Glow"},
  "rotulos": [ {"ini": 4.7, "fim": 7.2, "nome": "Shampoo", "sub": "Nutri Glow"} ],
  "final":    {"ini": 39.2, "fim": 99, "titulo": "Knut Nutri Glow", "sub": "cuidado que vira ritual"},
  "zoom": 0.045,          quanto aproxima em cada cena (0 = sem zoom)
  "fusao": 7              quadros de fusão em cada corte (0 = corte seco)
}
Sem --trilha, mantém o áudio original. Use trilha.py para gerar uma trilha própria (sem direitos autorais).
"""
import sys, os, json, subprocess, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ff import ffmpeg, info

AQUI = os.path.dirname(os.path.abspath(__file__)); FON = os.path.join(AQUI, "fontes")
W, H = 1080, 1920; FF = ffmpeg()
def F(n, t): return ImageFont.truetype(os.path.join(FON, n), t)

def cortes(video, limiar=0.2):
    out = subprocess.run([FF, "-v", "error", "-i", video, "-vf", f"scale=270:-2,select='gt(scene,{limiar})',metadata=print:file=-", "-f", "null", "-"],
                         capture_output=True, text=True).stdout
    return [float(x) for x in re.findall(r"pts_time:([\d.]+)", out)]

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

def bloco(titulo, sub, ft, fs, linha=0):
    """Título serifado + linha fina + subtítulo em caixa alta espaçada, com sombra quente suave."""
    sub = " ".join(sub.upper()) if sub else ""
    wt = ft.getbbox(titulo)[2]; ws = fs.getbbox(sub)[2] if sub else 0
    w = max(wt, ws, linha) + 80; at = sum(ft.getmetrics()); as_ = sum(fs.getmetrics())
    h = at + (as_ + 30 if sub else 0) + (24 if linha else 0) + 60
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = 30
    d.text(((w - wt) // 2, y), titulo, font=ft, fill="white"); y += at + 6
    if linha: d.line(((w - linha) // 2, y + 8, (w + linha) // 2, y + 8), fill=(255, 255, 255, 230), width=2); y += 24
    if sub: d.text(((w - ws) // 2, y + 8), sub, font=fs, fill="white")
    a = im.split()[3].filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.55))
    s = Image.new("RGBA", im.size, (50, 25, 15, 0)); s.putalpha(a)
    return Image.alpha_composite(s, im)

def preparar(tx):
    itens = []
    if tx.get("abertura"):
        a = tx["abertura"]; itens.append((a, bloco(a["titulo"], a.get("sub", ""), F("CormorantGaramond_400Regular_Italic.ttf", 118), F("Poppins_400Regular.ttf", 26), 260), 1260))
    for r in tx.get("rotulos", []):
        itens.append((r, bloco(r["nome"], r.get("sub", ""), F("CormorantGaramond_500Medium.ttf", 76), F("Poppins_400Regular.ttf", 23)), 1440))
    if tx.get("final"):
        a = tx["final"]; itens.append((a, bloco(a["titulo"], a.get("sub", ""), F("CormorantGaramond_400Regular_Italic.ttf", 96), F("Poppins_400Regular.ttf", 26), 220), 1300))
    return itens

def grade(f):
    x = f.astype(np.float32) * 0.93 + 12
    x[..., 0] *= 1.035; x[..., 2] *= 0.965                      # mais quente (RGB)
    g = x.mean(2, keepdims=True); x = g + (x - g) * 0.95
    glow = np.asarray(Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).resize((270, 480)).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR), np.float32)
    x = 255 - (255 - x) * (255 - glow * 0.13) / 255             # brilho suave
    return np.clip(x, 0, 255)

def zoom(f, p, z0):
    z = 1 + z0 * (p * p * (3 - 2 * p))
    if z <= 1.001: return f
    h, w = int(H / z), int(W / z); y0, x0 = (H - h) // 2, (W - w) // 2
    return np.asarray(Image.fromarray(f[y0:y0 + h, x0:x0 + w]).resize((W, H), Image.BILINEAR))

def textos(t, itens):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for e, im, y in itens:
        k = min(ease((t - e["ini"]) / 0.7), max(0.0, min(1.0, (e["fim"] - t) / 0.6)))
        if k <= 0: continue
        s = im if k > 0.98 else im.filter(ImageFilter.GaussianBlur((1 - k) * 5))
        a = s.split()[3].point(lambda v: int(v * k)); s = s.copy(); s.putalpha(a)
        c.alpha_composite(s, ((W - im.width) // 2, int(y + (1 - k) * 14)))
    return c

if __name__ == "__main__":
    video = sys.argv[1]
    if "--cortes" in sys.argv: print("CORTES:", ", ".join(f"{c:.2f}" for c in cortes(video))); sys.exit()
    tx = json.load(open(sys.argv[2], encoding="utf-8")); itens = preparar(tx)
    dur, _, _, fps = info(video); fps = round(fps) or 30
    C = [0.0] + cortes(video) + [dur + 1]; Z = tx.get("zoom", 0.045); FD = int(tx.get("fusao", 7))
    def cena(t):
        s = max(i for i in range(len(C) - 1) if C[i] <= t + 1e-6); return s, (t - C[s]) / (C[s + 1] - C[s])
    if "--previa" in sys.argv:
        ims = []
        for t in [float(x) for x in sys.argv[sys.argv.index("--previa") + 1].split(",")]:
            raw = subprocess.run([FF, "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1", "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            f = grade(zoom(np.frombuffer(raw, np.uint8).reshape(H, W, 3), cena(t)[1], Z))
            im = Image.fromarray(f.astype(np.uint8)).convert("RGBA"); im.alpha_composite(textos(t, itens)); ims.append(im.convert("RGB").resize((360, 640)))
        o = Image.new("RGB", (360 * len(ims), 640)); [o.paste(im, (i * 360, 0)) for i, im in enumerate(ims)]
        n = os.path.splitext(video)[0] + "_previa.jpg"; o.save(n, quality=88); print("PREVIA:", n); sys.exit()
    saida = sys.argv[3]; trilha = sys.argv[sys.argv.index("--trilha") + 1] if "--trilha" in sys.argv else None
    dec = subprocess.Popen([FF, "-v", "error", "-i", video, "-vf", f"scale={W}:{H},fps={fps}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    aud = ["-i", trilha, "-map", "1:a"] if trilha else ["-i", video, "-map", "1:a?"]
    enc = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"] + aud +
                           ["-map", "0:v", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-shortest", "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
    n, last, prev, hold, k0 = 0, None, -1, None, 0
    while True:
        b = dec.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        t = n / fps; s, p = cena(t)
        f = grade(zoom(np.frombuffer(b, np.uint8).reshape(H, W, 3), p, Z))
        if s != prev: hold, k0, prev = last, n, s
        if hold is not None and n - k0 < FD:
            a = (n - k0 + 1) / (FD + 1); a = a * a * (3 - 2 * a); f = hold * (1 - a) + f * a
        last = f
        im = Image.fromarray(f.astype(np.uint8)).convert("RGBA"); im.alpha_composite(textos(t, itens))
        enc.stdin.write(im.convert("RGB").tobytes()); n += 1
        if n % (fps * 5) == 0: print(f"{t:.0f}s de {dur:.0f}s", flush=True)
    enc.stdin.close(); enc.wait(); print("PRONTO:", saida)
