"""Recebimento de brutos grandes: remonta partes, baixa de link compartilhado e comprime
para uma cópia de edição (proxy) leve, sem perder o que importa para o motor.

Fontes aceitas (uma ou várias):
  - arquivo único:          bruto.mov
  - partes fatiadas:        bruto.mov.parte_aa bruto.mov.parte_ab …   (split -b do macOS/Linux)
                            bruto.mov.001 bruto.mov.002 …            (7-Zip/HJSplit "split")
  - zip (inteiro ou fatiado em partes): o vídeo é extraído
  - link https compartilhado pela pessoa (Drive "qualquer pessoa com o link", Dropbox,
    WeTransfer direto…). Só funciona se a rede do ambiente liberar o host.

Saída em --saida:
  bruto.mp4      cópia de edição (H.264 CRF 20, lado maior ≤ 1920, ≤ 30 fps, AAC 48 kHz)
  entrada.json   origem, tamanhos, hash do original, metadados antes/depois
"""
import glob
import hashlib
import os
import re
import shutil
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from .comum import info_midia, run, salvar_json

EXT_VIDEO = {".mov", ".mp4", ".m4v", ".mkv", ".avi", ".webm", ".mts", ".mxf"}
LADO_MAX = 1920
FPS_MAX = 30
CHUNK = 8 * 1024 * 1024


# ---------------------------------------------------------------- utilidades
def _chave_natural(p):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", str(p))]


def _expandir(origens):
    """Expande globs e ordena partes em ordem natural (parte_aa < parte_ab; .001 < .002)."""
    saida = []
    for o in origens:
        if re.match(r"^https?://", o):
            saida.append(o)
            continue
        achados = sorted(glob.glob(o), key=_chave_natural) or [o]
        saida.extend(achados)
    vistos, unicos = set(), []
    for s in saida:
        if s not in vistos:
            vistos.add(s)
            unicos.append(s)
    if len(unicos) > 1 and all(_sufixo(u) is not None for u in unicos):
        unicos.sort(key=_sufixo)
    return unicos


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloco in iter(lambda: f.read(CHUNK), b""):
            h.update(bloco)
    return h.hexdigest()


def _mb(n):
    return round(n / 1e6, 1)


def _nome_base(partes):
    """bruto.mov.parte_aa -> bruto.mov ; bruto.mov.001 -> bruto.mov"""
    nome = re.sub(r"^[0-9a-f]{8}-", "", Path(partes[0]).name)   # prefixo de upload do chat
    nome = re.sub(r"\.(parte_?[a-z]{2,3}|part\d+|\d{3})$", "", nome, flags=re.I)
    return nome


# ---------------------------------------------------------------- download
def _url_direta(url):
    """Converte links de compartilhamento conhecidos em link de download direto."""
    m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:.*&)?id=)([\w-]{20,})", url)
    if m:
        return f"https://drive.usercontent.google.com/download?id={m.group(1)}&export=download&confirm=t"
    if "dropbox.com" in url:
        u = urllib.parse.urlparse(url)
        q = dict(urllib.parse.parse_qsl(u.query))
        q["dl"] = "1"
        return urllib.parse.urlunparse(u._replace(query=urllib.parse.urlencode(q)))
    return url


def baixar(url, destino_dir):
    """Baixa um link compartilhado pela pessoa (streaming, respeita o proxy do ambiente)."""
    direta = _url_direta(url)
    req = urllib.request.Request(direta, headers={"User-Agent": "rd-edicao-videos/1.0"})
    try:
        resp = urllib.request.urlopen(req, timeout=60)
    except Exception as e:  # rede bloqueada, 403, 404…
        raise RuntimeError(
            f"Não consegui baixar o link ({e}). Causas comuns: o host não está liberado na rede "
            "deste ambiente, ou o arquivo não está compartilhado como 'qualquer pessoa com o link'. "
            "Alternativa: fatie o arquivo no seu computador (scripts/preparar-envio.sh) e envie as partes.")
    tipo = resp.headers.get("Content-Type", "")
    if "text/html" in tipo:
        raise RuntimeError(
            "O link devolveu uma página, não o arquivo (provável: exige login ou o compartilhamento "
            "não é público). Use preparar-envio.sh e envie as partes pelo chat.")
    nome = None
    cd = resp.headers.get("Content-Disposition", "")
    m = re.search(r"filename\*?=(?:UTF-8'')?\"?([^\";]+)", cd)
    if m:
        nome = urllib.parse.unquote(m.group(1))
    nome = Path(nome or Path(urllib.parse.urlparse(direta).path).name or "download.bin").name
    destino = Path(destino_dir) / nome
    with open(destino, "wb") as f:
        shutil.copyfileobj(resp, f, CHUNK)
    return destino


# ---------------------------------------------------------------- remontagem
def _sufixo(p):
    m = re.search(r"\.(?:parte_?([a-z]{2,3})|(\d{3}))$", str(p), flags=re.I)
    if not m:
        return None
    if m.group(2):
        return int(m.group(2))
    n = 0
    for ch in m.group(1).lower():
        n = n * 26 + (ord(ch) - 97)
    return n


def validar_partes(partes, tamanho_esperado=None):
    """Antes de remontar: sequência sem buracos, partes do mesmo tamanho e fim do arquivo presente."""
    sufs = [_sufixo(p) for p in partes]
    if all(x is not None for x in sufs):
        esperados = list(range(sufs[0], sufs[0] + len(sufs)))
        if sufs != esperados:
            faltam = sorted(set(range(min(sufs), max(sufs) + 1)) - set(sufs))
            nomes = [Path(partes[0]).name.rsplit(".", 1)[0] + "." + (
                f"{f:03d}" if re.search(r"\.\d{3}$", str(partes[0])) else
                "parte_" + chr(97 + f // 26) + chr(97 + f % 26)) for f in faltam]
            raise RuntimeError(f"Faltam partes na sequência: {', '.join(nomes) or 'parte inicial'}. "
                               "Envie as que faltam e rode de novo.")
    tamanhos = [Path(p).stat().st_size for p in partes]
    if len(set(tamanhos[:-1])) > 1:
        ruins = [Path(p).name for p, t in zip(partes[:-1], tamanhos[:-1]) if t != max(tamanhos[:-1])]
        raise RuntimeError(f"Partes com tamanho diferente do esperado (envio incompleto?): {', '.join(ruins)}.")
    if len(tamanhos) > 1 and tamanhos[-1] > tamanhos[0]:
        raise RuntimeError("A última parte é maior que as outras: a ordem das partes parece errada.")
    total = sum(tamanhos)
    if tamanho_esperado:
        if total < tamanho_esperado:
            n = -(-tamanho_esperado // tamanhos[0])
            raise RuntimeError(f"Chegaram {len(partes)} de {n} partes ({_mb(total)} de {_mb(tamanho_esperado)} MB). "
                               f"Faltam {_mb(tamanho_esperado - total)} MB.")
        if total > tamanho_esperado:
            raise RuntimeError("As partes somam mais que o original: há parte repetida ou de outro vídeo.")
    elif len(set(tamanhos)) == 1 and tamanhos[0] % (1024 * 1024) == 0:
        raise RuntimeError(f"Todas as {len(partes)} partes têm exatamente {tamanhos[0] // (1024 * 1024)} MiB: "
                           "a última parte de um split costuma ser menor, então provavelmente faltam partes "
                           "no fim. Se tiver certeza de que estão todas, use --tamanho-esperado BYTES.")


def _juntar(partes, destino):
    with open(destino, "wb") as out:
        for p in partes:
            with open(p, "rb") as f:
                shutil.copyfileobj(f, out, CHUNK)
    return destino


def _extrair_zip(zip_path, destino_dir):
    with zipfile.ZipFile(zip_path) as z:
        videos = [i for i in z.infolist()
                  if Path(i.filename).suffix.lower() in EXT_VIDEO and not i.filename.startswith("__MACOSX")]
        if not videos:
            raise RuntimeError("O zip não contém vídeo.")
        maior = max(videos, key=lambda i: i.file_size)
        alvo = Path(destino_dir) / Path(maior.filename).name
        with z.open(maior) as src, open(alvo, "wb") as dst:
            shutil.copyfileobj(src, dst, CHUNK)
    return alvo


# ---------------------------------------------------------------- compressão
def comprimir(origem, destino, alvo_mb=None, crf=20, preset="veryfast"):
    """Cópia de edição: mantém orientação (aplica rotação), limita lado maior e fps."""
    info = info_midia(str(origem))
    vf = [f"scale='if(gte(iw,ih),min({LADO_MAX},iw),-2)':'if(gte(iw,ih),-2,min({LADO_MAX},ih))'"]
    if info.get("fps", 30) > FPS_MAX + 0.5:
        vf.append(f"fps={FPS_MAX}")
    vf.append("format=yuv420p")
    cmd = ["ffmpeg", "-i", str(origem), "-map", "0:v:0", "-map", "0:a:0?", "-vf", ",".join(vf),
           "-c:v", "libx264", "-preset", preset, "-profile:v", "high"]
    if alvo_mb:
        dur = max(1.0, info["duracao"])
        kbps = max(400, int(alvo_mb * 8000 / dur) - 160)
        cmd += ["-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.3)}k", "-bufsize", f"{kbps * 2}k"]
    else:
        cmd += ["-crf", str(crf)]
    cmd += ["-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(destino)]
    run(cmd)
    return destino


# ---------------------------------------------------------------- orquestração
def receber(origens, saida_dir, alvo_mb=None, comprimir_sempre=True, manter_original=False,
            tamanho_esperado=None):
    saida = Path(saida_dir)
    saida.mkdir(parents=True, exist_ok=True)
    tmp = saida / "_entrada"
    tmp.mkdir(exist_ok=True)
    itens = _expandir(origens if isinstance(origens, (list, tuple)) else [origens])
    log = {"origens": itens, "etapas": []}

    # 1) obter um único arquivo
    if len(itens) == 1 and re.match(r"^https?://", itens[0]):
        arq = baixar(itens[0], tmp)
        log["etapas"].append(f"baixado do link ({_mb(arq.stat().st_size)} MB)")
    elif len(itens) == 1:
        arq = Path(itens[0])
        if not arq.exists():
            raise FileNotFoundError(arq)
    else:
        faltando = [p for p in itens if not Path(p).exists()]
        if faltando:
            raise FileNotFoundError(f"Partes não encontradas: {faltando}")
        validar_partes(itens, tamanho_esperado)
        arq = _juntar(itens, tmp / _nome_base(itens))
        log["etapas"].append(f"{len(itens)} partes remontadas ({_mb(arq.stat().st_size)} MB)")

    # 2) zip?
    if zipfile.is_zipfile(arq):
        arq = _extrair_zip(arq, tmp)
        log["etapas"].append(f"vídeo extraído do zip: {arq.name}")

    # 3) validar e comprimir
    try:
        antes = info_midia(str(arq))
    except RuntimeError:
        raise RuntimeError("O arquivo remontado não é um vídeo válido. Confira se todas as partes "
                           "foram enviadas e se estão completas (o tamanho de cada parte bate?).")
    if not antes.get("tem_video"):
        raise RuntimeError("O arquivo não tem trilha de vídeo.")
    tam_orig = arq.stat().st_size
    log.update({"arquivo_original": arq.name, "tamanho_original_mb": _mb(tam_orig),
                "sha256_original": _sha256(arq), "original": antes})

    destino = saida / "bruto.mp4"
    if comprimir_sempre or alvo_mb:
        comprimir(arq, destino, alvo_mb=alvo_mb)
        log["etapas"].append("comprimido para cópia de edição" + (f" (alvo {alvo_mb} MB)" if alvo_mb else " (CRF 20)"))
    else:
        shutil.copy2(arq, destino)
    depois = info_midia(str(destino))
    log.update({"bruto": str(destino), "tamanho_bruto_mb": _mb(destino.stat().st_size),
                "reducao_pct": round(100 * (1 - destino.stat().st_size / tam_orig), 1), "edicao": depois})

    # 4) limpeza (o disco do ambiente é limitado)
    if manter_original:
        shutil.move(str(arq), saida / f"original_{arq.name}")
    shutil.rmtree(tmp, ignore_errors=True)
    salvar_json(log, saida / "entrada.json")
    return log
