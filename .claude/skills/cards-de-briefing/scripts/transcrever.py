"""Transcreve a fala com o tempo de cada palavra.
Uso: python transcrever.py VIDEO [saida.json] [--modelo small|medium]
Gera uma lista [[palavra, inicio, fim], ...] e imprime as frases com tempos."""
import sys, json, subprocess, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ff import ffmpeg
try:
    from faster_whisper import WhisperModel
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faster-whisper"], check=True)
    from faster_whisper import WhisperModel
import numpy as np
args = [a for a in sys.argv[1:] if not a.startswith("--")]
modelo = sys.argv[sys.argv.index("--modelo") + 1] if "--modelo" in sys.argv else "small"
if "--modelo" in sys.argv: args.remove(modelo)
video = args[0]; saida = args[1] if len(args) > 1 else os.path.splitext(video)[0] + "_palavras.json"
a = subprocess.run([ffmpeg(), "-v", "error", "-i", video, "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
m = WhisperModel(modelo, device="cpu", compute_type="int8")
segs, _ = m.transcribe(np.frombuffer(a, np.float32), language="pt", word_timestamps=True)
W = []
for s in segs:
    print(f"[{s.start:.2f}-{s.end:.2f}] {s.text.strip()}")
    W += [[w.word.strip(), round(w.start, 2), round(w.end, 2)] for w in s.words]
json.dump(W, open(saida, "w"), ensure_ascii=False)
print("PALAVRAS:", saida)
