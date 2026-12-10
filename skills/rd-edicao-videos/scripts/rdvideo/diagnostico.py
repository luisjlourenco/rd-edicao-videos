"""Diagnóstico técnico do vídeo bruto: formato, áudio, enquadramento e folha de contato."""
import re
import subprocess

import numpy as np

from .comum import info_midia, run, salvar_json


def medir_loudness(path, inicio=None, dur=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostats"]
    if inicio is not None:
        cmd += ["-ss", str(inicio)]
    cmd += ["-i", str(path)]
    if dur is not None:
        cmd += ["-t", str(dur)]
    cmd += ["-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    txt = r.stderr
    resumo = txt[txt.rfind("Summary:"):] if "Summary:" in txt else txt

    def pega(rotulo):
        m = re.search(rotulo + r":\s+(-?[\d.]+|-inf)", resumo)
        if not m or m.group(1) == "-inf":
            return None
        return float(m.group(1))
    return {"lufs_integrado": pega("I"), "lra": pega("LRA"), "true_peak_db": pega("Peak")}


def medir_silencio(path, limiar_db=-35, min_s=0.5):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
                        f"silencedetect=noise={limiar_db}dB:d={min_s}", "-f", "null", "-"],
                       capture_output=True, text=True)
    inicios = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    fins = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return [(max(0.0, a), b) for a, b in zip(inicios, fins)]


def centro_movimento(path, info, amostras_fps=4):
    """Estima o centro horizontal (0..1) de onde há movimento (geralmente quem fala).
    Usado para reenquadrar 16:9 -> 9:16 sem cortar a pessoa."""
    W = 320
    H = int(round(W * info["altura"] / info["largura"] / 2) * 2)
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf",
           f"fps={amostras_fps},scale={W}:{H},format=gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (W * H)
    if n < 3:
        return 0.5, 0.0
    frames = np.frombuffer(raw[: n * W * H], np.uint8).reshape(n, H, W).astype(np.int16)
    diff = np.abs(np.diff(frames, axis=0)).astype(np.float32)
    diff[diff < 12] = 0
    # ignora faixas de cima/baixo (letreiros, relógios, tickers de transmissão)
    faixa = int(H * 0.15)
    diff[:, :faixa, :] = 0
    diff[:, H - faixa:, :] = 0
    col = diff.sum(axis=(0, 1))
    total = col.sum()
    if total < 1e3:
        return 0.5, 0.0
    cdf = np.cumsum(col) / total
    x = float(np.searchsorted(cdf, 0.5) / W)
    confianca = float(min(1.0, total / (n * W * H * 4)))
    return round(min(0.8, max(0.2, x)), 3), round(confianca, 3)


def _deslocamento(a, b):
    """Deslocamento global (px) entre dois quadros, por correlação de fase: mede movimento de câmera."""
    A, B = np.fft.fft2(a), np.fft.fft2(b)
    R = A * np.conj(B)
    R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    y, x = np.unravel_index(r.argmax(), r.shape)
    h, w = a.shape
    y = y - h if y > h // 2 else y
    x = x - w if x > w // 2 else x
    return float(np.hypot(x, y))


def dinamismo(path, info, fps=2):
    """Classifica o bruto em "parado" (câmera fixa, um plano, fundo estático: típico de apresentador
    sentado) ou "dinamico" (câmera em movimento, vários planos, B-roll já gravado).
    Vídeo parado pede GANCHO VISUAL nos primeiros segundos e inserções/B-roll nos trechos-chave."""
    W = 160
    H = int(round(W * info["altura"] / info["largura"] / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf",
                          f"fps={fps},scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    n = len(raw) // (W * H)
    if n < 4:
        return {"perfil": "indefinido"}
    fr = np.frombuffer(raw[: n * W * H], np.uint8).reshape(n, H, W).astype(np.float32)
    desl = [_deslocamento(fr[i], fr[i + 1]) for i in range(n - 1)]
    hist = [np.histogram(f, bins=32, range=(0, 255))[0].astype(np.float32) for f in fr]
    cortes = 0
    for a, b in zip(hist, hist[1:]):
        c = np.corrcoef(a, b)[0, 1]
        if c < 0.6:
            cortes += 1
    mov = float(np.median((np.abs(np.diff(fr, axis=0)) > 30).mean(axis=(1, 2))))
    camera = float(np.percentile(desl, 90))
    cortes_min = cortes / max(info["duracao"] / 60, 0.1)
    parado = camera <= 1.5 and cortes_min < 3
    return {"perfil": "parado" if parado else "dinamico",
            "camera_desloc_p90_px": round(camera, 2), "trocas_de_plano_por_min": round(cortes_min, 1),
            "area_em_movimento": round(mov, 3)}


def folha_contato(path, destino, info, colunas=6, linhas=3):
    dur = max(info["duracao"], 0.1)
    n = colunas * linhas
    intervalo = dur / n
    larg = 320 if info["orientacao"] == "horizontal" else 180
    vf = (f"fps=1/{intervalo:.4f},scale={larg}:-2,"
          f"drawtext=text='%{{pts\\:hms}}':x=6:y=6:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.6,"
          f"tile={colunas}x{linhas}:padding=4:color=black")
    run(["ffmpeg", "-i", path, "-vf", vf, "-frames:v", "1", "-q:v", "3", destino])
    return destino


def diagnosticar(path, saida_dir):
    from pathlib import Path
    saida = Path(saida_dir)
    saida.mkdir(parents=True, exist_ok=True)
    info = info_midia(path)
    resultado = {"arquivo": str(path), **info}
    if info.get("tem_audio"):
        resultado["audio"] = medir_loudness(path)
        sil = medir_silencio(path)
        resultado["audio"]["silencios"] = [{"inicio": round(a, 2), "fim": round(b, 2)} for a, b in sil]
        resultado["audio"]["silencio_total_s"] = round(sum(b - a for a, b in sil), 2)
    if info.get("tem_video"):
        x, conf = centro_movimento(path, info)
        resultado["enquadramento"] = {"x_centro_movimento": x, "confianca": conf}
        resultado["dinamismo"] = dinamismo(path, info)
        resultado["folha_contato"] = folha_contato(path, str(saida / "contato_bruto.jpg"), info)
    # Sugestão de formato pela proporção do bruto (a decisão final é do agente de triagem)
    resultado["formato_sugerido"] = "vertical" if info.get("orientacao") == "vertical" else "horizontal"
    alertas = []
    a = resultado.get("audio") or {}
    if a.get("lufs_integrado") is not None and a["lufs_integrado"] < -30:
        alertas.append("Voz muito baixa no bruto (Seção 05 · Áudio): será normalizada, confira ruído.")
    if a.get("true_peak_db") is not None and a["true_peak_db"] > -0.1:
        alertas.append("Áudio do bruto chega a 0 dBTP: possível estouro/clipping (Seção 05 · Áudio).")
    if info.get("fps") and info["fps"] < 23:
        alertas.append(f"Bruto com {info['fps']} fps: movimento pode ficar travado.")
    if info.get("largura") and max(info["largura"], info["altura"]) < 1280:
        alertas.append("Resolução baixa no bruto: a saída 1080p vai ampliar a imagem.")
    if (resultado.get("dinamismo") or {}).get("perfil") == "parado":
        alertas.append("Vídeo PARADO (câmera fixa, um plano): planeje gancho visual nos 3 primeiros segundos "
                       "e inserções/B-roll nos trechos-chave (aprendizados do cliente, item 4b).")
    resultado["alertas"] = alertas
    salvar_json(resultado, saida / "diagnostico.json")
    return resultado
