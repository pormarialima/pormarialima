"""Acha o ffmpeg (do sistema ou do pacote imageio-ffmpeg) e lê duração, tamanho e fps de um vídeo."""
import shutil, subprocess, re, sys

def ffmpeg():
    p = shutil.which("ffmpeg")
    if p: return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "imageio-ffmpeg"], check=True)
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()

def info(video):
    """Devolve (duracao_s, largura, altura, fps) lendo a saída do ffmpeg (não precisa de ffprobe)."""
    err = subprocess.run([ffmpeg(), "-hide_banner", "-i", video], capture_output=True, text=True).stderr
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    dur = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))
    v = re.search(r"Video:.*?(\d{2,5})x(\d{2,5}).*?([\d.]+) fps", err)
    w, h, fps = int(v.group(1)), int(v.group(2)), float(v.group(3))
    rot = re.search(r"rotation of (-?[\d.]+)|displaymatrix: rotation of (-?[\d.]+)", err)
    if rot and abs(abs(float(rot.group(1) or rot.group(2))) - 90) < 1: w, h = h, w
    return dur, w, h, fps
