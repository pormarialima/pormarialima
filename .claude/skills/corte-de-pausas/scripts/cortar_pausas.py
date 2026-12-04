"""Junta os melhores takes na ordem do roteiro e encurta as pausas longas, sem tirar a boca do tempo da fala.

Uso: python cortar_pausas.py plano.json SAIDA.mp4 [--pausa 0.45] [--manter 0.26]

plano.json: lista de trechos, na ordem em que vão aparecer:
[
  {"video": "IMG_8341.MOV", "ini": 0.45, "fim": 12.0},
  {"video": "IMG_8342.MOV", "ini": 0.0,  "fim": 8.4}
]
- ini/fim: o pedaço do take que entra (a fala inteira da frase escolhida, com folga).
- Silêncios maiores que --pausa (s) dentro de cada trecho são encurtados para --manter (s).
- O começo e o fim de cada trecho são aparados até a primeira e a última palavra.
Vídeo e áudio são cortados no mesmo comando e o áudio de cada trecho é acertado ao número de quadros,
por isso a fala continua sincronizada com a boca do começo ao fim.
"""
import sys, os, json, subprocess, tempfile, shutil
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ff import ffmpeg

FF = ffmpeg(); PASSO = 0.02
def opt(nome, padrao): return float(sys.argv[sys.argv.index(nome) + 1]) if nome in sys.argv else padrao

def fala(video):
    a = np.frombuffer(subprocess.run([FF, "-v", "error", "-i", video, "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                     capture_output=True).stdout, np.float32)
    hop = int(16000 * PASSO); r = np.sqrt(np.convolve(a ** 2, np.ones(hop * 2) / (hop * 2), "same")[::hop]); db = 20 * np.log10(r + 1e-7)
    p10, p95 = np.percentile(db, 10), np.percentile(db, 95)
    return db > p10 + 0.4 * (p95 - p10)          # True onde tem voz (limite entre o ruído de fundo e a fala)

def pedacos(sp, s, e, pmax, manter):
    i0, i1 = int(s / PASSO), min(int(e / PASSO), len(sp) - 1)
    idx = np.where(sp[i0:i1])[0] + i0
    if len(idx) == 0: return [(s, e)]
    a0, a1 = max(s, idx[0] * PASSO - 0.12), min(e, idx[-1] * PASSO + 0.22)
    segs, cur, run = [], a0, None
    for i in range(int(a0 / PASSO), int(a1 / PASSO)):
        if not sp[i]: run = i if run is None else run
        else:
            if run is not None and (i - run) * PASSO > pmax:
                segs.append((cur, run * PASSO + manter / 2)); cur = i * PASSO - manter / 2
            run = None
    segs.append((cur, a1)); return [(round(x, 3), round(y, 3)) for x, y in segs]

if __name__ == "__main__":
    plano = json.load(open(sys.argv[1], encoding="utf-8")); saida = sys.argv[2]
    pmax, manter = opt("--pausa", 0.45), opt("--manter", 0.26)
    base = os.path.dirname(os.path.abspath(sys.argv[1])); tmp = tempfile.mkdtemp(); partes = []
    for k, t in enumerate(plano):
        v = t["video"] if os.path.isabs(t["video"]) else os.path.join(base, t["video"])
        segs = pedacos(fala(v), t["ini"], t["fim"], pmax, manter)
        print(os.path.basename(v), segs, f"{sum(b - a for a, b in segs):.2f}s")
        fc, lab = "", ""
        for i, (a, b) in enumerate(segs):
            fc += (f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1[v{i}];"
                   f"[0:a:0]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=48000[a{i}];"); lab += f"[v{i}][a{i}]"
        fc += f"{lab}concat=n={len(segs)}:v=1:a=1[v][a]"
        p = os.path.join(tmp, f"p{k}.mov")
        subprocess.run([FF, "-v", "error", "-y", "-i", v, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "15",
                        "-preset", "fast", "-c:a", "pcm_s16le", p], check=True)
        # áudio do trecho com exatamente a duração dos quadros (evita a fala ir adiantando a cada junção)
        md5 = subprocess.run([FF, "-v", "error", "-i", p, "-map", "0:v", "-f", "framemd5", "-"], capture_output=True, text=True).stdout
        dur = sum(1 for l in md5.splitlines() if l and not l.startswith("#")) / 30
        q = os.path.join(tmp, f"q{k}.mov")
        subprocess.run([FF, "-v", "error", "-y", "-i", p, "-c:v", "copy", "-af", f"apad,atrim=0:{dur}", "-c:a", "pcm_s16le", q], check=True)
        partes.append(q)
    lista = os.path.join(tmp, "lista.txt"); open(lista, "w").write("".join(f"file '{q}'\n" for q in partes))
    subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c:v", "libx264", "-crf", "17", "-preset", "medium",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", saida], check=True)
    shutil.rmtree(tmp); print("PRONTO:", saida)
