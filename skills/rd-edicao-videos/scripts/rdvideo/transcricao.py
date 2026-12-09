"""Transcrição com minutagem por palavra (faster-whisper, local).

Alternativas quando não há modelo local (ex.: rede sem acesso ao Hugging Face):
- importar um .srt/.vtt/.json enviado pela pessoa (rdv.py transcrever --importar arquivo.srt);
- usar a transcrição do próprio Google Drive (read_file_content em vídeo) e salvar como .srt.
"""
import json
import re
import subprocess
from pathlib import Path

import numpy as np

from .comum import mmss_curto, salvar_json


def _audio_16k(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1",
                          "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def transcrever(path, saida_dir, modelo="small", idioma="pt", prompt=None):
    from faster_whisper import WhisperModel
    audio = _audio_16k(path)
    m = WhisperModel(modelo, device="cpu", compute_type="int8")
    # O prompt ajuda o modelo a grafar nomes da marca corretamente.
    prompt = prompt or ("RD Station, RD Marketing, RD Vendas, RD Atendimento, TOTVS, MCP, "
                        "agentes de IA, CRM, WhatsApp.")
    segs, info = m.transcribe(audio, language=idioma, word_timestamps=True,
                              initial_prompt=prompt, vad_filter=False,
                              condition_on_previous_text=False)
    segmentos = []
    for i, s in enumerate(segs):
        palavras = [{"p": w.word.strip(), "i": round(w.start, 3), "f": round(w.end, 3),
                     "conf": round(w.probability, 3)} for w in (s.words or []) if w.word.strip()]
        segmentos.append({"id": i, "inicio": round(s.start, 3), "fim": round(s.end, 3),
                          "texto": s.text.strip(), "palavras": palavras})
    return _salvar(segmentos, saida_dir, {"modelo": modelo, "idioma": info.language,
                                          "duracao": round(info.duration, 2)})


def _ts(t):
    t = t.replace(",", ".")
    h, m, s = t.split(":") if t.count(":") == 2 else ("0", *t.split(":"))
    return int(h) * 3600 + int(m) * 60 + float(s)


def importar(arquivo, saida_dir):
    """Importa .srt/.vtt (minutagem por bloco; palavras interpoladas) ou .json no formato interno."""
    p = Path(arquivo)
    if p.suffix == ".json":
        dados = json.loads(p.read_text(encoding="utf-8"))
        return _salvar(dados["segmentos"], saida_dir, {"modelo": "importado"})
    txt = p.read_text(encoding="utf-8", errors="ignore")
    blocos = re.findall(r"(\d[\d:.,]+)\s*-->\s*(\d[\d:.,]+)[^\n]*\n(.*?)(?:\n\s*\n|\Z)", txt, re.S)
    segmentos = []
    for i, (a, b, texto) in enumerate(blocos):
        ini, fim = _ts(a), _ts(b)
        texto = re.sub(r"<[^>]+>", "", " ".join(texto.split()))
        toks = texto.split()
        passo = (fim - ini) / max(1, len(toks))
        palavras = [{"p": t, "i": round(ini + k * passo, 3), "f": round(ini + (k + 1) * passo, 3),
                     "conf": None} for k, t in enumerate(toks)]
        segmentos.append({"id": i, "inicio": ini, "fim": fim, "texto": texto, "palavras": palavras})
    return _salvar(segmentos, saida_dir, {"modelo": "importado-" + p.suffix[1:],
                                          "aviso": "minutagem por palavra interpolada"})


def _salvar(segmentos, saida_dir, meta):
    saida = Path(saida_dir)
    dados = {"meta": meta, "segmentos": segmentos}
    salvar_json(dados, saida / "transcricao.json")
    linhas = [f"[{mmss_curto(s['inicio'])}–{mmss_curto(s['fim'])}] (#{s['id']}) {s['texto']}"
              for s in segmentos]
    (saida / "transcricao.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return dados


def palavras(dados):
    return [w for s in dados["segmentos"] for w in s["palavras"]]
