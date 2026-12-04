"""Recorta a pessoa do fundo e coloca outro vídeo ou imagem ATRÁS dela (gravação de tela, site, produto, cenário).

Uso:
  python por_tras.py PESSOA.mp4 FUNDO.(mp4|png|jpg) SAIDA.mp4 [--escala 0.74] [--preciso] [--subir 0]
  python por_tras.py PESSOA.mp4 FUNDO --previa 1,5,9                 -> previa.jpg para conferir

- O fundo cobre a tela inteira. Se for vídeo, ele é esticado/encolhido no tempo para durar o mesmo que a fala.
- A pessoa fica menor (--escala), ancorada embaixo e centralizada, com contorno branco fino e sombra suave.
- --subir N: sobe a pessoa N pixels (ex.: 120 se a legenda precisar de espaço embaixo).
- Padrão: recorte rápido (MediaPipe). --preciso: recorte de alta qualidade (BiRefNet, licença MIT) que
  também pega o produto na mão; é bem mais lento (~8 s por quadro calculado, calcula 1 a cada 3).
O áudio é o do vídeo da pessoa.
"""
import sys, os, subprocess, urllib.request
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ff import ffmpeg, info

def pip(*p): subprocess.run([sys.executable, "-m", "pip", "install", "-q", *p], check=True)
try:
    import cv2
except ImportError:
    pip("opencv-python-headless"); import cv2
W, H = 1080, 1920; FF = ffmpeg()
def opt(n, d): return float(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d

def ler_quadros(src, filtro=None):
    vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}" + (("," + filtro) if filtro else "")
    p = subprocess.Popen([FF, "-v", "error", "-i", src, "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: return
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)

class Rapido:
    def __init__(self):
        try:
            import mediapipe as mp
        except ImportError:
            pip("mediapipe"); import mediapipe as mp
        self.seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=0); self.prev = None
    def __call__(self, n, fr):
        sm = cv2.resize(fr, (540, 960), interpolation=cv2.INTER_AREA)
        m = self.seg.process(sm).segmentation_mask.astype(np.float32)
        g = cv2.cvtColor(sm, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255; r = 10; e = 2e-3
        mI, mp_ = cv2.boxFilter(g, -1, (r, r)), cv2.boxFilter(m, -1, (r, r))
        a = (cv2.boxFilter(g * m, -1, (r, r)) - mI * mp_) / (cv2.boxFilter(g * g, -1, (r, r)) - mI * mI + e); b = mp_ - a * mI
        m = np.clip(cv2.boxFilter(a, -1, (r, r)) * g + cv2.boxFilter(b, -1, (r, r)), 0, 1)
        if self.prev is not None: m = .7 * m + .3 * self.prev
        self.prev = m
        return np.clip((cv2.resize(m, (W, H)) - .3) / .45, 0, 1)

class Preciso:
    URL = "https://huggingface.co/onnx-community/BiRefNet_lite-ONNX/resolve/main/onnx/model.onnx"
    def __init__(self, video):
        try:
            import onnxruntime as ort
        except ImportError:
            pip("onnxruntime"); import onnxruntime as ort
        cam = os.path.expanduser("~/.cache/birefnet_lite.onnx")
        if not os.path.exists(cam):
            os.makedirs(os.path.dirname(cam), exist_ok=True); print("baixando o modelo de recorte (~220 MB)...", flush=True)
            urllib.request.urlretrieve(self.URL, cam)
        so = ort.SessionOptions(); so.enable_cpu_mem_arena = False; so.enable_mem_pattern = False
        self.s = ort.InferenceSession(cam, so, providers=["CPUExecutionProvider"]); self.i = self.s.get_inputs()[0].name
        self.ultimo = None
    def calc(self, fr):
        x = cv2.resize(fr, (1024, 1024)).astype(np.float32) / 255; x = (x - [.485, .456, .406]) / [.229, .224, .225]
        y = self.s.run(None, {self.i: x.transpose(2, 0, 1)[None].astype(np.float32)})[-1][0, 0]
        return cv2.resize(1 / (1 + np.exp(-y)), (W, H)).astype(np.float32)
    def __call__(self, n, fr):
        # calcula 1 quadro a cada 3 e suaviza a passagem entre eles
        if n % 3 == 0 or self.ultimo is None:
            novo = self.calc(fr); self.ultimo = novo if self.ultimo is None else .75 * novo + .25 * self.ultimo
        return np.clip((self.ultimo - .25) / .5, 0, 1)

def compor(fr, bg, m, k, subir):
    pw, ph = int(W * k), int(H * k); ox, oy = (W - pw) // 2, H - ph - subir
    g = np.linspace(0, 1, H)[:, None, None]; bg = bg.astype(np.float32) * (1 - .3 * np.clip((g - .45) / .55, 0, 1))
    p = cv2.resize(fr, (pw, ph), interpolation=cv2.INTER_AREA).astype(np.float32); mm = cv2.resize(m, (pw, ph))
    full = np.zeros((H, W), np.float32); full[oy:oy + ph, ox:ox + pw] = mm
    sh = cv2.GaussianBlur(full, (0, 0), 18)[..., None] * .45; o = bg * (1 - sh)
    rim = cv2.GaussianBlur(cv2.dilate(full, np.ones((9, 9), np.uint8)), (0, 0), 1.5)[..., None]; o = o * (1 - rim) + 255 * rim
    reg = o[oy:oy + ph, ox:ox + pw]; o[oy:oy + ph, ox:ox + pw] = reg * (1 - mm[..., None]) + p * mm[..., None]
    return np.clip(o, 0, 255).astype(np.uint8)

if __name__ == "__main__":
    pessoa, fundo = sys.argv[1], sys.argv[2]; k = opt("--escala", .74); subir = int(opt("--subir", 0))
    dur, _, _, fps = info(pessoa); fps = round(fps) or 30
    eh_img = fundo.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
    if eh_img:
        im = cv2.cvtColor(cv2.imread(fundo), cv2.COLOR_BGR2RGB); s = max(W / im.shape[1], H / im.shape[0])
        im = cv2.resize(im, (int(im.shape[1] * s) + 1, int(im.shape[0] * s) + 1)); y0 = (im.shape[0] - H) // 2; x0 = (im.shape[1] - W) // 2
        fixo = im[y0:y0 + H, x0:x0 + W]; BG = iter(lambda: fixo, None)
    else:
        dfun = info(fundo)[0]; BG = ler_quadros(fundo, f"setpts=PTS*{dur / dfun:.5f},fps={fps}")
    seg = Preciso(pessoa) if "--preciso" in sys.argv else Rapido()
    if "--previa" in sys.argv:
        quer = {round(float(x) * fps) for x in sys.argv[sys.argv.index("--previa") + 1].split(",")}; ims = []
        for n, (fr, bg) in enumerate(zip(ler_quadros(pessoa, f"fps={fps}"), BG)):
            if n > max(quer): break
            if isinstance(seg, Rapido) or n in quer or n % 3 == 0: m = seg(n, fr)
            if n in quer: ims.append(cv2.resize(compor(fr, bg, m, k, subir), (360, 640)))
        out = os.path.splitext(pessoa)[0] + "_previa.jpg"; cv2.imwrite(out, cv2.cvtColor(np.hstack(ims), cv2.COLOR_RGB2BGR)); print("PREVIA:", out); sys.exit()
    saida = sys.argv[3]
    enc = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", pessoa,
                            "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
    last_bg = None
    for n, fr in enumerate(ler_quadros(pessoa, f"fps={fps}")):
        bg = next(BG, None); bg = last_bg if bg is None else bg; last_bg = bg
        enc.stdin.write(compor(fr, bg, seg(n, fr), k, subir).tobytes())
        if n % (fps * 5) == 0: print(f"{n / fps:.0f}s de {dur:.0f}s", flush=True)
    enc.stdin.close(); enc.wait(); print("PRONTO:", saida)
