"""Desenha legendas, cards, listas e textos por cima de um vídeo vertical e exporta o MP4 com o áudio original.

Uso:
  python camadas.py VIDEO roteiro.json SAIDA.mp4            -> vídeo final
  python camadas.py VIDEO roteiro.json --previa 1.5,4,8     -> previa.jpg com esses momentos (para conferir)
  python camadas.py VIDEO roteiro.json --srt legenda.srt    -> só o arquivo de legenda

roteiro.json (todos os tempos em segundos do vídeo):
{
  "cor": "#E0402B",               cor de destaque (pontos da lista, palavras marcadas, pílulas)
  "legenda_y": 1400,              altura da legenda (1920 = base do vídeo)
  "legendas": [
     {"ini": 0.0, "fim": 2.9, "fina": "você passou o ano inteiro",
      "negrito": [["chegar", 1.88], ["ao", 2.32], ["fim", 2.54]]}      cada palavra entra no seu tempo
  ],
  "elementos": [
     {"tipo": "card",    "ini": 12.8, "fim": 18.2, "y": 250, "kicker": "AMALFI SUNSET", "titulo": "Perfume Mist + Body Cream", "sub": "a mesma fragrância"},
     {"tipo": "lista",   "ini": 30.3, "fim": 36.6, "y": 230, "titulo": "E TEM MAIS", "itens": [["25% de desconto fixo", 30.4], ["frete grátis", 31.7]]},
     {"tipo": "texto",   "ini": 0,    "fim": 99,   "y": 1580, "texto": "Leia as instruções do rótulo antes de usar o produto.", "tamanho": 24, "fundo": true},
     {"tipo": "pilula",  "ini": 31.3, "fim": 36.4, "y": 300, "texto": "Manifesto Rexona"},
     {"tipo": "sticker", "ini": 2.4,  "fim": 5.6,  "y": 430, "texto": "mercadinho do bairro"}
  ]
}
Emojis não são desenhados (a fonte não tem): escreva os textos sem emoji.
"""
import sys, os, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ff import ffmpeg, info

AQUI = os.path.dirname(os.path.abspath(__file__))
FONTES = os.path.join(AQUI, "fontes")
W, H = 1080, 1920
_cache = {}
def fonte(peso, tam):
    nome = {300: "Poppins_300Light.ttf", 400: "Poppins_400Regular.ttf", 600: "Poppins_600SemiBold.ttf", 700: "Poppins_700Bold.ttf"}[peso]
    k = (nome, tam)
    if k not in _cache: _cache[k] = ImageFont.truetype(os.path.join(FONTES, nome), tam)
    return _cache[k]

def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

def larg(txt, f):
    return f.getbbox(txt)[2] - f.getbbox(txt)[0] if txt else 0

def quebra(txt, f, maxw):
    linhas, cur = [], ""
    for p in txt.split():
        t = (cur + " " + p).strip()
        if larg(t, f) <= maxw or not cur: cur = t
        else: linhas.append(cur); cur = p
    if cur: linhas.append(cur)
    return linhas

def sombra(img, raio=10, forca=0.6):
    """Sombra suave atrás do texto branco, para ler em qualquer fundo."""
    a = img.split()[3].filter(ImageFilter.GaussianBlur(raio)).point(lambda v: int(v * forca))
    s = Image.new("RGBA", img.size, (0, 0, 0, 0)); s.putalpha(a)
    return Image.alpha_composite(s, img)

def sprite_texto(txt, f, cor=(255, 255, 255), sublinha=False, pad=24):
    w = larg(txt, f) + pad * 2; asc, desc = f.getmetrics(); h = asc + desc + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((pad, pad), txt, font=f, fill=cor + (255,))
    if sublinha: d.line((pad, pad + asc + 8, w - pad, pad + asc + 8), fill=(255, 255, 255, 220), width=2)
    return sombra(im, 8, 0.75)

def caixa(w, h, raio, cor, alpha=240):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), raio, fill=cor + (alpha,))
    return im

# ---------- elementos (cada um vira uma imagem pronta, desenhada uma vez) ----------
def el_card(e, cor):
    fk, ft, fs = fonte(700, 23), fonte(700, 40), fonte(400, 27)
    linhas = []
    if e.get("kicker"): linhas.append((e["kicker"].upper(), fk, cor))
    for l in quebra(e.get("titulo", ""), ft, 820): linhas.append((l, ft, (42, 26, 23)))
    for l in quebra(e.get("sub", ""), fs, 820): linhas.append((l, fs, (42, 26, 23)))
    hs = [sum(f.getmetrics()) + 6 for _, f, _ in linhas]
    w = max(larg(t, f) for t, f, _ in linhas) + 68; h = sum(hs) + 44
    im = caixa(w, h, 30, (255, 247, 242)); d = ImageDraw.Draw(im); y = 22
    for (t, f, c), hh in zip(linhas, hs):
        d.text(((w - larg(t, f)) // 2, y), t, font=f, fill=c); y += hh
    return im

def el_lista(e, cor):
    """Devolve a caixa e a posição de cada item (os itens entram um a um)."""
    fk, fi = fonte(700, 23), fonte(600, 31)
    itens = e["itens"]; linhas_item = [quebra(t, fi, 680) for t, _ in itens]
    lh = sum(fi.getmetrics()) + 4
    alt = [max(44, len(l) * lh) for l in linhas_item]
    topo = 22 + (sum(fk.getmetrics()) + 10 if e.get("titulo") else 0)
    w = 820; h = topo + sum(alt) + 14 * (len(itens) - 1) + 24
    base = caixa(w, h, 28, (255, 255, 255)); d = ImageDraw.Draw(base)
    if e.get("titulo"): d.text((30, 20), e["titulo"].upper(), font=fk, fill=cor)
    partes, y = [], topo
    for ls, a in zip(linhas_item, alt):
        it = Image.new("RGBA", (w, a), (0, 0, 0, 0)); di = ImageDraw.Draw(it)
        di.ellipse((30, (a - 40) // 2, 70, (a - 40) // 2 + 40), fill=cor)
        di.line((40, a // 2, 47, a // 2 + 7), fill="white", width=4); di.line((47, a // 2 + 7, 60, a // 2 - 7), fill="white", width=4)
        for k, l in enumerate(ls): di.text((88, (a - len(ls) * lh) // 2 + k * lh), l, font=fi, fill=(28, 28, 40))
        partes.append((it, y)); y += a + 14
    return base, partes

def el_texto(e, cor):
    f = fonte(500 if False else 400, int(e.get("tamanho", 24)))
    ls = quebra(e["texto"], f, 880); lh = sum(f.getmetrics()) + 2
    w = max(larg(l, f) for l in ls) + 44; h = len(ls) * lh + 22
    if e.get("fundo", True):
        im = caixa(w, h, 16, (30, 28, 28), 195)
    else:
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k, l in enumerate(ls): d.text(((w - larg(l, f)) // 2, 11 + k * lh), l, font=f, fill="white")
    return im if e.get("fundo", True) else sombra(im, 6, 0.8)

def el_pilula(e, cor):
    f = fonte(700, 34); w = larg(e["texto"], f) + 64; h = sum(f.getmetrics()) + 26
    im = caixa(w, h, h // 2, cor, 255); ImageDraw.Draw(im).text((32, 12), e["texto"], font=f, fill="white"); return im

def el_sticker(e, cor):
    f = fonte(700, int(e.get("tamanho", 44))); w = larg(e["texto"], f) + 56; h = sum(f.getmetrics()) + 24
    im = caixa(w, h, 20, (255, 255, 255), 255); ImageDraw.Draw(im).text((28, 10), e["texto"], font=f, fill=(23, 21, 18))
    return im.rotate(3, expand=True, resample=Image.BICUBIC)

# ---------- legenda (linha fina sublinhada + linha em negrito, palavra por palavra) ----------
def prep_legenda(l, y0):
    ff_, fb = fonte(300, 38), fonte(600, 46)
    fina = sprite_texto(l["fina"], ff_, sublinha=True) if l.get("fina") else None
    ws = [(sprite_texto(p, fb, pad=12), t) for p, t in l["negrito"]]
    gap = 10; total = sum(s.width for s, _ in ws) + gap * (len(ws) - 1)
    linhas, cur, cw = [], [], 0
    for s, t in ws:                                  # quebra a linha em negrito se passar de 1000 px
        if cur and cw + gap + s.width > 1000: linhas.append(cur); cur, cw = [], 0
        cur.append((s, t)); cw += (gap if cw else 0) + s.width
    if cur: linhas.append(cur)
    pos, y = [], y0 + ((fina.height - 18) if fina else 0)
    for ln in linhas:
        lw = sum(s.width for s, _ in ln) + gap * (len(ln) - 1); x = (W - lw) // 2
        for s, t in ln: pos.append((s, t, x, y)); x += s.width + gap
        y += ln[0][0].height - 12
    return fina, pos

def colar(canvas, im, x, y, alpha):
    if alpha <= 0.01: return
    if alpha < 0.999:
        im = im.copy(); a = im.split()[3].point(lambda v: int(v * alpha)); im.putalpha(a)
    canvas.alpha_composite(im, (int(x), int(y)))

def montar(rot):
    cor = hexrgb(rot.get("cor", "#E0402B")); y_leg = rot.get("legenda_y", 1400)
    legs = [(l, *prep_legenda(l, y_leg)) for l in rot.get("legendas", [])]
    els = []
    for e in rot.get("elementos", []):
        t = e["tipo"]
        if t == "lista": base, partes = el_lista(e, cor); els.append((e, base, partes))
        else: els.append((e, {"card": el_card, "texto": el_texto, "pilula": el_pilula, "sticker": el_sticker}[t](e, cor), None))
    def quadro(t):
        c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for e, im, partes in els:
            k = min(ease((t - e["ini"]) / 0.3), max(0.0, min(1.0, (e["fim"] - t) / 0.25)))
            if k <= 0: continue
            x = e.get("x", (W - im.width) // 2); y = e.get("y", 250) + (1 - k) * 18
            colar(c, im, x, y, k)
            if partes:
                for (it, py), (_, ti) in zip(partes, e["itens"]):
                    q = ease((t - ti) / 0.3)
                    if q > 0: colar(c, it, x - (1 - q) * 20, y + py, k * q)
        for l, fina, pos in legs:
            if t < l["ini"] or t > l["fim"]: continue
            a = min(1.0, (t - l["ini"]) / 0.08, (l["fim"] - t) / 0.08)
            if fina: colar(c, fina, (W - fina.width) // 2, y_leg, a)
            for s, ti, x, y in pos:
                q = max(0.0, min(1.0, (t - (ti - 0.05)) / 0.12))
                if q > 0: colar(c, s, x, y + (1 - q) * 10, a * q)
        return c
    return quadro

def srt(rot, saida):
    def ts(t):
        h, m = int(t // 3600), int(t % 3600 // 60); s = t % 60
        return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"
    with open(saida, "w", encoding="utf-8") as f:
        for i, l in enumerate(rot.get("legendas", []), 1):
            txt = ((l.get("fina") or "") + " " + " ".join(p for p, _ in l["negrito"])).strip()
            f.write(f"{i}\n{ts(l['ini'])} --> {ts(l['fim'])}\n{txt}\n\n")
    print("SRT:", saida)

if __name__ == "__main__":
    video, rot = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))
    if "--srt" in sys.argv: srt(rot, sys.argv[sys.argv.index("--srt") + 1]); sys.exit()
    quadro = montar(rot); FF = ffmpeg()
    if "--previa" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--previa") + 1].split(",")]; ims = []
        for t in ts:
            raw = subprocess.run([FF, "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1", "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgba", "-"], capture_output=True).stdout
            fr = Image.frombuffer("RGBA", (W, H), raw, "raw", "RGBA", 0, 1).copy(); fr.alpha_composite(quadro(t))
            ims.append(fr.convert("RGB").resize((360, 640)))
        out = Image.new("RGB", (360 * len(ims), 640)); [out.paste(im, (i * 360, 0)) for i, im in enumerate(ims)]
        nome = os.path.splitext(video)[0] + "_previa.jpg"; out.save(nome, quality=88); print("PREVIA:", nome); sys.exit()
    saida = sys.argv[3]; dur, w, h, fps = info(video); fps = round(fps) or 30; n = int(dur * fps)
    p = subprocess.Popen([FF, "-v", "error", "-y", "-i", video, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                          "-filter_complex", f"[0:v]scale={W}:{H},setsar=1[b];[b][1:v]overlay=eof_action=pass,format=yuv420p[v]",
                          "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
                          "-movflags", "+faststart", "-shortest", saida], stdin=subprocess.PIPE)
    vazio = None
    for i in range(n):
        q = quadro(i / fps); p.stdin.write(q.tobytes())
        if i % (fps * 5) == 0: print(f"{i / fps:.0f}s de {dur:.0f}s", flush=True)
    p.stdin.close(); p.wait(); srt(rot, os.path.splitext(saida)[0] + ".srt"); print("PRONTO:", saida)
