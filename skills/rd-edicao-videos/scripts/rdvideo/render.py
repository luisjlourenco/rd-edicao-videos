"""Renderização: executa o plano.json e gera o vídeo pronto para cada canal.

Etapas:
 1. Clipes normalizados (cortes do bruto com reenquadramento/zoom/velocidade + inserções
    da marca: abertura, transições, encerramento) -> linha do tempo única.
 2. Mixagem: voz tratada + trilha com ducking + efeitos -> loudness em 2 passadas.
 3. Final: overlay da abertura (modo overlay), legendas/textos (ASS) e exportação.
"""
import json
import os
import re
import shutil
from pathlib import Path

from . import insercoes, marca
from .comum import caminho_asset, dir_fontes, info_midia, mmss_curto, run, salvar_json
from .legendas import blocos_legenda, gerar_ass, gerar_srt

AZUL_MARINHO = marca.CORES["azul_marinho"].replace("#", "0x")


class Linha:
    """Mapa entre tempo do bruto e tempo do vídeo final."""

    def __init__(self):
        self.itens = []
        self.t = 0.0

    def add(self, **kw):
        kw["saida_ini"] = self.t
        self.itens.append(kw)
        self.t += kw["dur"]

    def para_saida(self, t_src, modo="exato"):
        segs = [i for i in self.itens if i["tipo"] == "seg"]
        for s in segs:
            if s["src_ini"] - 1e-3 <= t_src <= s["src_fim"] + 1e-3:
                return s["saida_ini"] + (min(max(t_src, s["src_ini"]), s["src_fim"]) - s["src_ini"]) / s["vel"]
        if modo == "proximo":      # trecho cortado: encosta no próximo segmento mantido
            for s in segs:
                if s["src_ini"] > t_src:
                    return s["saida_ini"]
        if modo == "anterior":
            ant = [s for s in segs if s["src_fim"] < t_src]
            if ant:
                return ant[-1]["saida_ini"] + ant[-1]["dur"]
        return None

    def inicio_encerramento(self):
        enc = [i for i in self.itens if i.get("papel") == "encerramento"]
        return enc[0]["saida_ini"] if enc else self.t


# Marcação de cor do bruto (ex.: iPhone grava HDR HLG/BT.2020). Todo trecho do vídeo é gravado com a MESMA
# marcação do bruto: se um trecho sair sem ela (zoompan, overlays), o concat herda a falta e o player
# mostra a imagem lavada/amarelada (problema visto na prévia v9).
_COR = []


def _flags_cor(cor):
    m = {"color_primaries": "-color_primaries", "color_transfer": "-color_trc",
         "color_space": "-colorspace", "color_range": "-color_range"}
    out = []
    for k, flag in m.items():
        if cor.get(k):
            out += [flag, cor[k]]
    return out


def _enc_video(previa, cor=True):
    return (["-c:v", "libx264", "-preset", "veryfast" if previa else "medium",
             "-crf", "23" if previa else "18", "-pix_fmt", "yuv420p", "-r", str(marca.FPS_SAIDA)]
            + (_COR if cor else []))


ENC_AUDIO_PCM = ["-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]


def _filtro_recorte(info, W, H, reenq, zoom):
    """Recorta o bruto para a proporção de saída, centralizado em x_centro/y_centro, com zoom."""
    iw, ih = info["largura"], info["altura"]
    alvo = W / H
    if iw / ih > alvo:
        ch, cw = ih, ih * alvo
    else:
        cw, ch = iw, iw / alvo
    cw, ch = cw / zoom, ch / zoom
    xc = (reenq.get("x_centro") or 0.5) * iw
    yc = (reenq.get("y_centro") or 0.5) * ih
    if zoom > 1 and reenq.get("y_centro") is None:
        yc = 0.45 * ih          # zoom puxa levemente para o rosto (terço superior)
    x = min(max(0, xc - cw / 2), iw - cw)
    y = min(max(0, yc - ch / 2), ih - ch)
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
    return f"crop={cw}:{ch}:{int(x)}:{int(y)},scale={W}:{H}:flags=lanczos,setsar=1"


def _atempo(v):
    filtros = []
    while v > 2.0:
        filtros.append("atempo=2.0")
        v /= 2.0
    while v < 0.5:
        filtros.append("atempo=0.5")
        v /= 0.5
    filtros.append(f"atempo={v:.4f}")
    return ",".join(filtros)


def _efeito_entrada(efeito, W, H):
    """Transições dos templates CapCut oficiais (Seção 03/06), reproduzidas no 1º instante do
    trecho que entra. Não alteram a duração: a linha do tempo e a legenda seguem exatas."""
    fps = marca.FPS_SAIDA
    if efeito == "flash":                    # 04-Transicao-flash-1-RD
        return ("fade=t=in:st=0:d=0.35:color=white,"
                "colorbalance=rs=0.10:bs=0.22:rm=0.05:bm=0.15:enable='lt(t,0.30)',"
                "boxblur=8:enable='lt(t,0.10)'")
    if efeito == "zoom_shake":               # 05-Transicao-zoom-shake-RD
        n = 9
        return (f"zoompan=z='if(lt(in,{n}),1+0.35*(1-in/{n}),1)':"
                f"x='iw/2-iw/zoom/2+16*sin(in*3.2)*max(0,1-in/{n})':y='ih/2-ih/zoom/2':"
                f"d=1:s={W}x{H}:fps={fps},boxblur=12:enable='lt(t,0.12)',"
                "eq=brightness=0.06:enable='lt(t,0.15)'")
    if efeito in ("brilho_azul", "deslize_azul"):  # 01-Transicao-brilho-azul / 03-deslize-azul
        partes = ["fade=t=in:st=0:d=0.30"] if efeito == "brilho_azul" else []
        for k in range(9):
            y = int(H * (0.78 - 0.09 * k)) if efeito == "brilho_azul" else None
            en = f"enable='between(t,{k / fps - 0.015:.4f},{k / fps + 0.015:.4f})'"
            if efeito == "brilho_azul":
                partes += [f"drawbox=x=0:y={y - 50}:w=iw:h=140:color=0x00DBFF@0.28:t=fill:{en}",
                           f"drawbox=x=0:y={y - 10}:w=iw:h=60:color=0x00DBFF@0.6:t=fill:{en}",
                           f"drawbox=x=0:y={y + 10}:w=iw:h=20:color=0xE6FBFF@0.95:t=fill:{en}"]
            else:   # faixa de luz entrando pela lateral
                x = int(W * (1.0 - 0.14 * k))
                partes += [f"drawbox=x={x - 90}:y=0:w=220:h=ih:color=0x00DBFF@0.30:t=fill:{en}",
                           f"drawbox=x={x - 30}:y=0:w=60:h=ih:color=0xBFF6FF@0.7:t=fill:{en}"]
        return ",".join(partes)
    return None


def _movimento(mov, W, H, dur):
    """Movimento de câmera virtual no trecho (gancho visual para vídeo parado).
    mov = {"tipo": "zoom_rapido"|"push_in"|"push_out", "zoom": 1.3, "dur": 0.3, "foco_y": 0.36}
    - zoom_rapido: aproxima rápido (ease-out) no início do trecho e segura: o "soco" do gancho.
    - push_in / push_out: aproximação/afastamento lento e contínuo ao longo do trecho.
    O foco fica no rosto (foco_y = altura do rosto no quadro de saída, 0..1)."""
    if not mov:
        return None
    if isinstance(mov, str):
        mov = {"tipo": mov}
    fps = marca.FPS_SAIDA
    z = float(mov.get("zoom", 1.3 if mov.get("tipo") == "zoom_rapido" else 1.15))
    fy = float(mov.get("foco_y", 0.36))
    tipo = mov.get("tipo")
    if tipo == "zoom_rapido":
        n = max(2, int(float(mov.get("dur", 0.3)) * fps))
        p = f"min(1,in/{n})"
        zexp = f"1+{z - 1:.4f}*(1-pow(1-{p},3))"
    elif tipo in ("push_in", "push_out"):
        n = max(2, int(dur * fps))
        p = f"min(1,in/{n})"
        zexp = (f"1+{z - 1:.4f}*{p}" if tipo == "push_in" else f"{z:.4f}-{z - 1:.4f}*{p}")
    else:
        return None
    # superamostra 2x para o zoom lento não "tremer" (zoompan anda em pixels inteiros)
    return (f"scale={W * 2}:{H * 2}:flags=lanczos,"
            f"zoompan=z='{zexp}':x='iw/2-iw/zoom/2':y='max(0,min(ih-ih/zoom,ih*{fy}-ih/zoom*{fy}))':"
            f"d=1:s={W}x{H}:fps={fps}")


def _clipe_segmento(src, info, seg, W, H, reenq, destino, previa):
    dur = seg["fim"] - seg["inicio"]
    vel = seg.get("velocidade", 1.0) or 1.0
    reenq_seg = dict(reenq)
    for k in ("x_centro", "y_centro"):          # enquadramento por trecho (punch-in no rosto)
        if seg.get(k) is not None:
            reenq_seg[k] = seg[k]
    vf = "setpts=PTS-STARTPTS," + _filtro_recorte(info, W, H, reenq_seg, seg.get("zoom", 1.0) or 1.0)
    if vel != 1.0:
        vf += f",setpts=PTS/{vel}"
    vf += f",fps={marca.FPS_SAIDA}"
    mv = _movimento(seg.get("movimento"), W, H, dur / vel)
    if mv:
        vf += "," + mv
    ef = _efeito_entrada(seg.get("transicao_entrada"), W, H)
    if ef:
        vf += "," + ef
    vf += ",format=yuv420p"
    saida_dur = dur / vel
    af = "aresample=48000,aformat=channel_layouts=stereo"
    if vel != 1.0:
        af += "," + _atempo(vel)
    # fades curtos na voz para suavizar cada corte (Seção 04 · Orientações)
    af += f",afade=t=in:d=0.015,afade=t=out:st={max(0, saida_dur - 0.025):.3f}:d=0.025"
    cmd = ["ffmpeg", "-ss", f"{seg['inicio']:.3f}", "-i", src, "-t", f"{dur:.3f}", "-vf", vf]
    if info.get("tem_audio"):
        cmd += ["-af", af]
    else:
        cmd += ["-f", "lavfi", "-t", f"{saida_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
                "-map", "0:v", "-map", "1:a"]
    cmd += _enc_video(previa) + ENC_AUDIO_PCM + ["-t", f"{saida_dur:.3f}", destino]
    run(cmd)
    return saida_dur


def _clipe_insercao(asset, W, H, destino, previa, dur_max=None):
    """Normaliza um asset da marca (com ou sem alfa) sobre azul-marinho, no tamanho de saída."""
    info = info_midia(asset)
    dur = min(info["duracao"], dur_max) if dur_max else info["duracao"]
    fc = (f"color=c={AZUL_MARINHO}:s={W}x{H}:r={marca.FPS_SAIDA}:d={dur:.3f}[bg];"
          f"[0:v]scale={W}:{H}:force_original_aspect_ratio=decrease,format=rgba[fg];"
          f"[bg][fg]overlay=(W-w)/2:(H-h)/2:eof_action=pass:shortest=0,format=yuv420p,setsar=1[v]")
    cmd = ["ffmpeg", "-i", asset]
    if info["tem_audio"]:
        fc += ";[0:a]aresample=48000,aformat=channel_layouts=stereo,apad[a]"
        mapa = ["-map", "[v]", "-map", "[a]"]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        mapa = ["-map", "[v]", "-map", "1:a"]
    cmd += ["-filter_complex", fc] + mapa + _enc_video(previa) + ENC_AUDIO_PCM + ["-t", f"{dur:.3f}", destino]
    run(cmd)
    return dur


def _palavras_saida(transc, linha):
    out = []
    for s in transc["segmentos"]:
        for w in s["palavras"]:
            meio = (w["i"] + w["f"]) / 2
            if linha.para_saida(meio) is None:
                continue
            i = linha.para_saida(w["i"], "proximo")
            f = linha.para_saida(w["f"], "anterior")
            if i is None or f is None or f <= i:
                continue
            out.append({"p": w["p"], "i": i, "f": f})
    return out


def _frases_saida(palavras, gap=0.6):
    frases, atual = [], []
    for w in palavras:
        if atual and (w["i"] - atual[-1]["f"] > gap or re.search(r"[.!?]$", atual[-1]["p"])):
            frases.append(atual)
            atual = []
        atual.append(w)
    if atual:
        frases.append(atual)
    return [{"inicio": f[0]["i"], "fim": f[-1]["f"], "texto": " ".join(w["p"] for w in f)} for f in frases]


def _norm(p):
    import unicodedata
    p = "".join(c for c in unicodedata.normalize("NFKD", p.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9%]", "", p)


def _coberta(w, cineticos):
    """A palavra falada w (tempo de saída) está dentro de um texto animado que a exibe?"""
    meio = (w["i"] + w["f"]) / 2
    for g in cineticos:
        if g["inicio"] - 0.02 <= meio <= g["fim"]:
            mostrados = {_norm(x) for pc in (g.get("pecas") or [p for l in g["linhas"] for p in l])
                         for x in (pc.get("fala") or pc["p"]).split() + pc["p"].split()}
            if _norm(w["p"]) in mostrados or _norm(w["p"])[:5] in {m[:5] for m in mostrados if m}:
                return True
    return False


def _cineticos_saida(plano, transc, linha, pendencias):
    """Converte plano["texto_cinetico"] (tempos do bruto) em grupos com o instante de SAÍDA de
    cada peça, casando cada peça com a palavra falada na transcrição (sincronia por palavra)."""
    grupos = []
    todas = [w for s in transc["segmentos"] for w in s["palavras"]]
    for g in plano.get("texto_cinetico", []):
        ini = linha.para_saida(g["inicio"], "proximo")
        fim = linha.para_saida(g["fim"], "anterior")
        if ini is None or fim is None or fim <= ini:
            pendencias.append(f"Texto cinético '{g.get('id', '')}' cai em trecho cortado: revisar tempos.")
            continue
        janela = [w for w in todas if g["inicio"] - 0.4 <= w["i"] <= g["fim"] + 0.2]
        cursor, linhas = 0, []
        if g.get("pecas"):
            pecas = [g["pecas"]]
        else:
            pecas = g["linhas"] if isinstance(g["linhas"][0], list) else [g["linhas"]]
        n_total = sum(len(l) for l in pecas)
        k_global = 0
        for l in pecas:
            nova = []
            for pc in l:
                pc = {"papel": "base", **pc} if isinstance(pc, dict) else {"p": pc, "papel": "base"}
                alvo = _norm((pc.get("fala") or pc["p"]).split()[0])
                t = None
                for j in range(cursor, len(janela)):
                    if _norm(janela[j]["p"]).startswith(alvo[:5]) and alvo:
                        t, cursor = janela[j]["i"], j + 1
                        break
                if pc.get("t") is not None:
                    t = pc["t"]
                if t is None:
                    t = g["inicio"] + (g["fim"] - g["inicio"]) * k_global / max(1, n_total)
                ts = linha.para_saida(t, "proximo")
                nova.append({**pc, "i": ts if ts is not None else ini})
                k_global += 1
            linhas.append(nova)
        if g.get("pecas"):
            extra = {k: g[k] for k in ("ancora_y", "centro_y", "respiro", "x") if k in g}
            # na tela dividida o bloco fica CENTRALIZADO no quadrante azul-marinho de cima (entre o topo
            # da área segura e a metade da tela), não encostado na borda de baixo do quadrante
            meio = (g["inicio"] + g["fim"]) / 2
            if "centro_y" not in extra and any(td["inicio"] - 0.05 <= meio <= td["fim"] + 0.05
                                               for td in plano.get("tela_dividida") or []):
                extra.pop("ancora_y", None)
                extra["centro_y"] = (marca.AREA_SEGURA["y0"] + marca.FORMATOS["vertical"]["h"] // 2) / 2
            grupos.append({"inicio": ini, "fim": fim, "pecas": linhas[0], "linhas": linhas, "id": g.get("id"),
                           **extra})
        else:
            grupos.append({"inicio": ini, "fim": fim, "y": g.get("y", 820), "linhas": linhas, "id": g.get("id")})
    return grupos


def _tela_dividida(plano, linha, W, H, vfc, entradas, pendencias):
    """Template CapCut "Tela dividida [RD]": metade de cima com BG oficial animado (onde entra o
    texto cinético), metade de baixo com o apresentador recortado no rosto."""
    itens = plano.get("tela_dividida") or []
    if not itens:
        return vfc, entradas
    cadeia = vfc.replace("[v0]", "[vtd0]")
    atual = "[vtd0]"
    for k, td in enumerate(itens):
        ini = linha.para_saida(td["inicio"], "proximo")
        fim = linha.para_saida(td["fim"], "anterior")
        p = caminho_asset(td.get("bg", "bg_rd_10_animado"))
        if not p or ini is None or fim is None or fim <= ini:
            pendencias.append(f"Tela dividida {k} não aplicada (BG ausente ou tempo cortado).")
            continue
        entradas += ["-stream_loop", "-1", "-i", str(p)]
        idx = sum(1 for x in entradas if x == "-i") - 1
        y_corte = int(td.get("y_corte", 60))        # onde começa o recorte do apresentador
        h2 = H // 2
        cadeia += (f";[{idx}:v]scale={W}:{H},setsar=1,fps={marca.FPS_SAIDA},"
                   f"trim=0:{fim - ini + 0.5:.3f},setpts=PTS-STARTPTS+{ini:.3f}/TB[bg{k}]"
                   f";{atual}split=2[base{k}][src{k}]"
                   f";[src{k}]crop={W}:{h2}:0:{y_corte}[low{k}]"
                   f";[bg{k}][low{k}]overlay=0:{h2}:eof_action=pass[comp{k}]"
                   f";[base{k}][comp{k}]overlay=0:0:enable='between(t,{ini:.3f},{fim:.3f})'[vtd{k + 1}]")
        atual = f"[vtd{k + 1}]"
    cadeia += f";{atual}null[v0]"
    return cadeia, entradas


def renderizar(plano, transc, saida_dir, previa=False, slug=None, limite_s=None):
    saida = Path(saida_dir)
    work = saida / "_work"
    work.mkdir(parents=True, exist_ok=True)
    fmt = plano["formato"]
    W, H = marca.FORMATOS[fmt]["w"], marca.FORMATOS[fmt]["h"]
    src = plano["fonte"]
    info = info_midia(src)
    _COR[:] = _flags_cor(info.get("cor") or {})
    reenq = plano.get("reenquadramento") or {"modo": "nenhum"}
    pendencias, linha, clipes = [], Linha(), []
    slug = slug or re.sub(r"[^a-z0-9]+", "-", (plano.get("titulo_trabalho") or Path(src).stem).lower()).strip("-")

    # --- abertura (pre_roll) -------------------------------------------------
    ab = plano.get("abertura") or {}
    overlay_abertura = None
    if ab.get("ativo"):
        p = caminho_asset(ab["asset"])
        if not p:
            pendencias.append(f"Asset de abertura '{ab['asset']}' não está no cache: baixe pelo Drive.")
        elif ab.get("modo") == "apos_gancho":
            pass  # inserida depois do segmento indicado (abaixo)
        elif ab.get("modo", "pre_roll") == "pre_roll":
            d = _clipe_insercao(str(p), W, H, str(work / "000_abertura.mkv"), previa)
            clipes.append(work / "000_abertura.mkv")
            linha.add(tipo="insercao", papel="abertura", asset=ab["asset"], dur=d)
        else:
            overlay_abertura = str(p)

    # --- segmentos + transições ----------------------------------------------
    trans = {t["apos_segmento"]: t for t in plano.get("transicoes", [])}
    if ab.get("ativo") and ab.get("modo") == "apos_gancho" and caminho_asset(ab["asset"]):
        trans[ab.get("apos_segmento", 0)] = {"asset": ab["asset"], "papel": "abertura"}
    segmentos = plano["segmentos"]
    if limite_s:   # prévia de trecho: só os primeiros N segundos do bruto, para aprovação
        segmentos = [sg for sg in segmentos if sg["inicio"] < limite_s]
    for k, seg in enumerate(segmentos):
        destino = work / f"{k + 1:03d}_seg.mkv"
        d = _clipe_segmento(src, info, seg, W, H, reenq, str(destino), previa)
        clipes.append(destino)
        linha.add(tipo="seg", id=seg.get("id", k), src_ini=seg["inicio"], src_fim=seg["fim"],
                  vel=seg.get("velocidade", 1.0) or 1.0, zoom=seg.get("zoom", 1.0), dur=d,
                  transicao_entrada=seg.get("transicao_entrada"))
        if seg.get("id", k) in trans:
            t = trans[seg.get("id", k)]
            p = caminho_asset(t["asset"])
            if not p:
                pendencias.append(f"Transição '{t['asset']}' não está no cache (após segmento {k}).")
                continue
            destino = work / f"{k + 1:03d}_trans.mkv"
            d = _clipe_insercao(str(p), W, H, str(destino), previa)
            clipes.append(destino)
            linha.add(tipo="insercao", papel=t.get("papel", "transicao"), asset=t["asset"], dur=d)

    # --- encerramento ---------------------------------------------------------
    enc = plano.get("encerramento") or {}
    if enc.get("ativo") and not limite_s:
        p = caminho_asset(enc["asset"])
        if not p:
            pendencias.append(f"Assinatura final '{enc['asset']}' indisponível no cache: o vídeo saiu SEM "
                              "assinatura final. Envie o arquivo e renderize de novo.")
        else:
            destino = work / "999_encerramento.mkv"
            d = _clipe_insercao(str(p), W, H, str(destino), previa)
            clipes.append(destino)
            linha.add(tipo="insercao", papel="encerramento", asset=enc["asset"], dur=d)

    lista = work / "lista.txt"
    lista.write_text("".join(f"file '{c.resolve()}'\n" for c in clipes))
    timeline = work / "timeline.mkv"
    run(["ffmpeg", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", timeline])
    total = linha.t

    # --- legendas e textos ----------------------------------------------------
    palavras = _palavras_saida(transc, linha)
    leg = plano.get("legendas") or {}
    blocos = []
    cineticos = _cineticos_saida(plano, transc, linha, pendencias)
    if leg.get("ativo") and fmt == "vertical":
        pal_leg = palavras
        if leg.get("ocultar_no_cinetico", True):
            # palavra a palavra: sai da legenda só o que o texto animado já mostra na tela
            pal_leg = [w for w in palavras if not _coberta(w, cineticos)]
        blocos = blocos_legenda(pal_leg, leg.get("correcoes"), leg.get("destaques"),
                                marca.LEGENDA["max_caracteres"], marca.LEGENDA["min_duracao_s"],
                                limite=linha.inicio_encerramento())
        # legenda nunca aparece junto com um texto animado (evita dois textos disputando a leitura)
        for b in blocos:
            for g in cineticos:
                if b["inicio"] < g["inicio"] < b["fim"]:
                    b["fim"] = round(g["inicio"] - 0.02, 3)
    elif leg.get("ativo") and fmt == "horizontal":
        pendencias.append("Legenda queimada ignorada no horizontal: o guia usa legenda automática do "
                          "YouTube (Seção 02 · Legendas).")
    textos = []
    for t in plano.get("textos_tela", []):
        ini = linha.para_saida(t["inicio"], "proximo")
        fim = linha.para_saida(t["fim"], "anterior")
        if ini is None or fim is None or fim <= ini:
            pendencias.append(f"Texto na tela '{t['texto'][:30]}' cai em trecho cortado: revisar tempos.")
            continue
        textos.append({**t, "inicio": ini, "fim": fim})
    metricas = {"legendas": [], "textos": []}
    ass = None
    y_leg = marca.LEGENDA_POSICOES.get(leg.get("posicao", "padrao"), marca.LEGENDA["y_base"])
    if leg.get("y"):
        y_leg = int(leg["y"])
    if blocos or textos or cineticos:
        if fmt == "horizontal" and textos:
            pendencias.append("Textos na tela no horizontal foram queimados como prévia; na finalização, "
                              "troque pelos MOGRTs oficiais (Seção 02).")
        ass = work / "textos.ass"
        metricas = gerar_ass(W, H, blocos, textos, str(ass), fmt, cineticos=cineticos, y_legenda=y_leg)
    metricas["legenda_y"] = y_leg
    gerar_srt(_frases_saida(palavras), str(saida / f"{slug}_legenda.srt"), leg.get("correcoes"))

    # --- áudio: voz + trilha (ducking) + efeitos ------------------------------
    entradas, fc = ["-i", timeline], []
    au = plano.get("audio") or {}
    voz = "highpass=f=70"
    if au.get("reduzir_ruido", True):
        voz += ",afftdn=nf=-25"
    voz += ",acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2"
    fc.append(f"[0:a]{voz}[voz]")
    mix = ["[voz1]"]
    tr = plano.get("trilha") or {}
    fim_trilha = linha.inicio_encerramento()
    if tr.get("ativo") and tr.get("asset"):
        p = caminho_asset(tr["asset"])
        if not p:
            pendencias.append(f"Trilha '{tr['asset']}' não está no cache: vídeo saiu sem trilha.")
            fc.append("[voz]anull[voz1]")
        else:
            entradas += ["-stream_loop", "-1", "-i", str(p)]
            idx = sum(1 for x in entradas if x == "-i") - 1
            fade_out = max(0.5, fim_trilha - 2.5)
            fc.append("[voz]asplit=2[voz1][sc]")
            fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{fim_trilha:.3f},"
                      f"asetpts=PTS-STARTPTS,volume={tr.get('volume_db', -24)}dB,afade=t=in:d=1.5,"
                      f"afade=t=out:st={fade_out:.3f}:d=2.5[tr]")
            if tr.get("ducking", True):
                fc.append("[tr][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[trd]")
                mix.append("[trd]")
            else:
                fc.append("[sc]anullsink")
                mix.append("[tr]")
    else:
        fc.append("[voz]anull[voz1]")
    sfx_lista = list(plano.get("sfx", []))
    auto = plano.get("sfx_automatico") or {}
    if auto.get("cinetico", True):
        for g in cineticos:
            for pc in [p for l in g["linhas"] for p in l]:
                sfx_lista.append({"t": max(g["inicio"], pc["i"]), "tempo": "saida",
                                  "asset": auto.get("asset_cinetico", "sfx_clique_teclado"),
                                  "volume_db": auto.get("volume_cinetico_db", -38)})
    for it in linha.itens:
        if it.get("transicao_entrada") and auto.get("transicoes", True):
            sfx_lista.append({"t": it["saida_ini"], "tempo": "saida",
                              "asset": auto.get("asset_transicao", "sfx_brilho_entrada"),
                              "volume_db": auto.get("volume_transicao_db", -38)})
    for k, s in enumerate(sfx_lista):
        p = caminho_asset(s["asset"])
        t = linha.para_saida(s["t"], "proximo") if s.get("tempo", "bruto") == "bruto" else s["t"]
        if not p or t is None:
            pendencias.append(f"Efeito '{s['asset']}' em {mmss_curto(s['t'])} não aplicado (asset ausente ou "
                              "tempo cortado).")
            continue
        entradas += ["-i", str(p)]
        idx = sum(1 for x in entradas if x == "-i") - 1
        ms = int(t * 1000)
        fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
                  f"volume={s.get('volume_db', -12)}dB,adelay={ms}|{ms}[sfx{k}]")
        mix.append(f"[sfx{k}]")
    if len(mix) > 1:
        fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:dropout_transition=0,"
                  f"atrim=0:{total:.3f}[mix]")
    else:
        fc.append(f"{mix[0]}atrim=0:{total:.3f}[mix]")
    mix_wav = work / "mix.wav"
    run(["ffmpeg", *entradas, "-filter_complex", ";".join(fc), "-map", "[mix]", "-ar", "48000", mix_wav])

    # loudness em 2 passadas (linear) para não "bombear" a voz
    alvo = au.get("lufs", marca.LUFS_ALVO)
    medida = run(["ffmpeg", "-hide_banner", "-nostats", "-i", mix_wav, "-af",
                  f"loudnorm=I={alvo}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], quiet=False)
    js = json.loads(medida.stderr[medida.stderr.rfind("{"):])
    ln = (f"loudnorm=I={alvo}:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:"
          "linear=true,alimiter=limit=0.89:level=false,aresample=48000")

    # --- final ----------------------------------------------------------------
    vfc = "[0:v]null[v0]"
    entradas_f = ["-i", timeline, "-i", mix_wav]
    if overlay_abertura:
        entradas_f += ["-i", overlay_abertura]
        vfc = f"[2:v]scale={W}:{H}:force_original_aspect_ratio=decrease,format=rgba[ab];[0:v][ab]overlay=(W-w)/2:(H-h)/2:eof_action=pass[v0]"
    vfc, entradas_f = _tela_dividida(plano, linha, W, H, vfc, entradas_f, pendencias)
    vfc, entradas_f, met_ins = insercoes.aplicar(plano, linha, W, H, vfc, entradas_f, work, pendencias, previa)
    metricas["insercoes"] = met_ins
    if ass:
        fontes = dir_fontes()
        vfc += f";[v0]ass={ass}:fontsdir={fontes}[v]"
    else:
        vfc += ";[v0]null[v]"
    master = saida / f"{slug}_{fmt}.mp4"
    run(["ffmpeg", *entradas_f, "-filter_complex", vfc + f";[1:a]{ln}[a]", "-map", "[v]", "-map", "[a]",
         *_enc_video(previa), "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", "-t", f"{total:.3f}", master])

    arquivos = {}
    for canal in plano.get("canais", []):
        destino = saida / f"{slug}_{canal}.mp4"
        if destino.exists():
            destino.unlink()
        try:
            os.link(master, destino)
        except OSError:
            shutil.copy2(master, destino)
        arquivos[canal] = str(destino)

    resultado = {"master": str(master), "por_canal": arquivos, "duracao": round(total, 2),
                 "largura": W, "altura": H, "linha_do_tempo": linha.itens, "pendencias": pendencias,
                 "metricas_texto": metricas, "previa": previa, "slug": slug, "limite_s": limite_s,
                 "legenda_srt": str(saida / f"{slug}_legenda.srt")}
    salvar_json(resultado, saida / "render.json")
    return resultado
