"""Inserções na tela sobre o apresentador (B-roll e elementos gráficos), para vídeos de um apresentador só.

Plano: "insercoes": [ {...}, ... ]  (tempos no BRUTO, como o resto do plano)

  modo "cartao"      imagem ou vídeo (asset do catálogo ou arquivo enviado) num cartão de cantos
                     arredondados com sombra, que entra com um "pop" (escala 86% -> 100% + fade).
                     {"modo": "cartao", "inicio", "fim", "asset" | "arquivo", "largura": 760, "y": 980,
                      "x": 540, "raio": 36, "recorte": [x0, y0, x1, y1] (0..1, tela simplificada),
                      "midia_inicio": s (de onde começa o vídeo do asset)}
  modo "card_texto"  cartão da marca gerado aqui (azul-marinho, TOTVS branca, destaque em ciano entre
                     [colchetes]), até 3 linhas. Para números, listas curtas, nomes de produto.
                     {"modo": "card_texto", "inicio", "fim", "linhas": ["3 ajustes", "[em 1 dia]"],
                      "rotulo": "opcional", "y": 980, "tamanho": 64}
  modo "tela_cheia"  B-roll cobrindo o quadro inteiro (a voz continua).
                     {"modo": "tela_cheia", "inicio", "fim", "asset" | "arquivo"}

Regras de uso (agente 05): só nos trechos-chave, no máximo 3 linhas de texto, nunca sobre o rosto,
nunca junto com um lockup ou com a legenda na mesma altura. Só assets existentes do Drive ou arquivos
enviados por quem pediu a edição.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import marca
from .comum import caminho_asset, dir_fontes, info_midia, run

ENTRADA_S = 0.25
FADE_S = 0.15


def _hex(c, a=255):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def _sombra(w, h, raio, margem):
    """PNG da sombra (retângulo arredondado desfocado) com margem em volta."""
    im = Image.new("RGBA", (w + 2 * margem, h + 2 * margem), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([margem + 4, margem + 14, margem + w + 4, margem + h + 14], raio, fill=(0, 19, 30, 150))
    return im.filter(ImageFilter.GaussianBlur(18))


def _mascara(w, h, raio):
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w - 1, h - 1], raio, fill=255)
    return im


def _fonte(arquivo, tamanho):
    p = dir_fontes() / arquivo
    return ImageFont.truetype(str(p), tamanho)


def _card_texto(it, destino):
    """Cartão de marca: azul-marinho, texto branco TOTVS ExtraBold, [destaque] em ciano."""
    linhas = it.get("linhas") or []
    if len(linhas) > 3:
        raise ValueError("card_texto aceita no máximo 3 linhas (aprendizados do cliente, item 4).")
    tam = int(it.get("tamanho", 64))
    f = _fonte("TOTVS-ExtraBold.ttf", tam)
    f_rot = _fonte("TOTVS-Bold.ttf", int(tam * 0.5))
    pad_x, pad_y, entre = int(tam * 0.7), int(tam * 0.55), int(tam * 0.28)

    def partes(linha):            # "texto [destaque] texto" -> [(trecho, destaque?)]
        out, buf, dest = [], "", False
        for ch in linha:
            if ch in "[]":
                if buf:
                    out.append((buf, dest))
                buf, dest = "", ch == "["
            else:
                buf += ch
        if buf:
            out.append((buf, dest))
        return out

    larg_l = [sum(f.getlength(t) for t, _ in partes(l)) for l in linhas]
    asc, desc = f.getmetrics()
    alt_l = int(tam * 0.78)
    rot = it.get("rotulo")
    alt_rot = int(tam * 0.5 * 1.4) if rot else 0
    w = int(max(larg_l + ([f_rot.getlength(rot)] if rot else [])) + 2 * pad_x)
    h = int(2 * pad_y + alt_rot + len(linhas) * alt_l + (len(linhas) - 1) * entre)
    raio = int(it.get("raio", 36))
    margem = 40
    im = _sombra(w, h, raio, margem)
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, w - 1, h - 1], raio, fill=_hex(marca.CORES["azul_marinho"]),
                        outline=_hex(marca.CORES["ciano"], 90), width=2)
    y = pad_y
    if rot:
        d.text((w / 2, y), rot, font=f_rot, fill=_hex(marca.CORES["ciano"]), anchor="mt")
        y += alt_rot
    for l, lw in zip(linhas, larg_l):
        x = (w - lw) / 2
        for txt, dest in partes(l):
            d.text((x, y + alt_l), txt, font=f, anchor="ls",
                   fill=_hex(marca.CORES["ciano"] if dest else marca.CORES["branco"]))
            x += f.getlength(txt)
        y += alt_l + entre
    im.alpha_composite(card, (margem, margem))
    im.save(destino)
    return {"arquivo": destino, "video": False, "w": im.width, "h": im.height, "margem": margem}


def _cartao_midia(it, W, work, k, previa):
    """Imagem/vídeo em cartão de cantos arredondados com sombra (PNG ou .mov com alfa)."""
    src = it.get("arquivo") or (caminho_asset(it["asset"]) if it.get("asset") else None)
    if not src or not Path(src).exists():
        return None
    info = info_midia(str(src))
    larg = int(it.get("largura", 760))
    rec = it.get("recorte")              # [x0, y0, x1, y1] normalizados: "tela simplificada" (guia, Seção 02)
    if rec and info.get("largura"):
        rw, rh = (rec[2] - rec[0]) * info["largura"], (rec[3] - rec[1]) * info["altura"]
        crop = (f"crop={int(rw) // 2 * 2}:{int(rh) // 2 * 2}:{int(rec[0] * info['largura'])}:"
                f"{int(rec[1] * info['altura'])},")
        alt = int(round(larg * rh / rw / 2) * 2)
    else:
        crop = ""
    if rec and info.get("largura"):
        pass
    elif info.get("largura") and info.get("altura"):
        alt = int(round(larg * info["altura"] / info["largura"] / 2) * 2)
    else:
        alt = larg
    raio, margem = int(it.get("raio", 36)), 40
    sombra = Path(work) / f"ins{k}_sombra.png"
    mask = Path(work) / f"ins{k}_mask.png"
    _sombra(larg, alt, raio, margem).save(sombra)
    _mascara(larg, alt, raio).save(mask)
    eh_video = info.get("duracao", 0) > 0.2 and info.get("tem_video") and not str(src).lower().endswith(
        (".png", ".jpg", ".jpeg", ".webp"))
    dur = max(0.1, it["_dur"])
    destino = Path(work) / (f"ins{k}.mov" if eh_video else f"ins{k}.png")
    if eh_video:
        fc = (f"[0:v]{crop}scale={larg}:{alt}:flags=lanczos,format=rgba,setsar=1,fps={marca.FPS_SAIDA},trim=0:{dur:.3f}[c];"
              f"[1:v]format=gray,scale={larg}:{alt}[m];[c][m]alphamerge[cm];"
              f"[2:v]format=rgba[s];[s][cm]overlay={margem}:{margem}:shortest=0:eof_action=repeat,"
              f"trim=0:{dur:.3f}[v]")
        run(["ffmpeg", "-ss", f"{float(it.get('midia_inicio', 0)):.3f}", "-stream_loop", "-1", "-i", str(src), "-loop", "1", "-i", str(mask), "-loop", "1",
             "-i", str(sombra), "-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.3f}", "-an",
             "-c:v", "png", "-pix_fmt", "rgba", str(destino)])
    else:
        img = Image.open(src).convert("RGBA")
        if rec:
            W0, H0 = img.size
            img = img.crop((int(rec[0] * W0), int(rec[1] * H0), int(rec[2] * W0), int(rec[3] * H0)))
        img = img.resize((larg, alt), Image.LANCZOS)
        img.putalpha(Image.composite(img.getchannel("A"), Image.new("L", (larg, alt), 0), _mascara(larg, alt, raio)))
        im = Image.open(sombra).convert("RGBA")
        im.alpha_composite(img, (margem, margem))
        im.save(destino)
    return {"arquivo": str(destino), "video": eh_video, "w": larg + 2 * margem, "h": alt + 2 * margem,
            "margem": margem}


def aplicar(plano, linha, W, H, vfc, entradas, work, pendencias, previa=False):
    """Acrescenta as inserções ao grafo de vídeo final. Devolve (vfc, entradas, métricas)."""
    itens = plano.get("insercoes") or []
    metricas = []
    if not itens:
        return vfc, entradas, metricas
    cadeia = vfc.replace("[v0]", "[vin0]")
    atual = "[vin0]"
    for k, it in enumerate(itens):
        ini = linha.para_saida(it["inicio"], "proximo")
        fim = linha.para_saida(it["fim"], "anterior")
        if ini is None or fim is None or fim - ini < 0.3:
            pendencias.append(f"Inserção {k} ({it.get('modo')}) cai em trecho cortado: revisar tempos.")
            continue
        it = {**it, "_dur": fim - ini}
        modo = it.get("modo", "cartao")
        try:
            if modo == "card_texto":
                prep = _card_texto(it, str(Path(work) / f"ins{k}.png"))
            elif modo in ("cartao", "tela_cheia"):
                prep = _cartao_midia({**it, "largura": W, "raio": 0} if modo == "tela_cheia" else it,
                                     W, work, k, previa)
            else:
                prep = None
        except ValueError as e:
            pendencias.append(f"Inserção {k}: {e}")
            continue
        if not prep:
            pendencias.append(f"Inserção {k}: arquivo/asset '{it.get('arquivo') or it.get('asset')}' indisponível.")
            continue
        if prep["video"]:
            entradas += ["-i", prep["arquivo"]]
        else:
            entradas += ["-loop", "1", "-t", f"{fim - ini + 0.2:.3f}", "-i", prep["arquivo"]]
        idx = sum(1 for x in entradas if x == "-i") - 1
        if modo == "tela_cheia":
            m = prep["margem"]
            cadeia += (f";[{idx}:v]crop=iw-{2 * m}:ih-{2 * m}:{m}:{m},scale={W}:{H}:force_original_aspect_ratio=increase,"
                       f"crop={W}:{H},format=rgba,setpts=PTS-STARTPTS+{ini:.3f}/TB,"
                       f"fade=t=in:st={ini:.3f}:d=0.12:alpha=1,fade=t=out:st={fim - 0.12:.3f}:d=0.12:alpha=1[ins{k}]"
                       f";{atual}[ins{k}]overlay=0:0:eof_action=pass:enable='between(t,{ini:.3f},{fim:.3f})'[vin{k + 1}]")
            caixa = [0, 0, W, H]
        else:
            e = f"(1-pow(1-min(1,max(0,(t-{ini:.3f})/{ENTRADA_S})),3))"
            esc = f"(0.86+0.14*{e})"
            xc, yc = int(it.get("x", W // 2)), int(it.get("y", 980))
            cadeia += (f";[{idx}:v]format=rgba,setpts=PTS-STARTPTS+{ini:.3f}/TB,"
                       f"scale=w='trunc(iw*{esc}/2)*2':h='trunc(ih*{esc}/2)*2':eval=frame,"
                       f"fade=t=in:st={ini:.3f}:d={FADE_S}:alpha=1,"
                       f"fade=t=out:st={fim - FADE_S:.3f}:d={FADE_S}:alpha=1[ins{k}]"
                       f";{atual}[ins{k}]overlay=x='{xc}-w/2':y='{yc}-h/2':eof_action=pass:"
                       f"enable='between(t,{ini:.3f},{fim:.3f})'[vin{k + 1}]")
            m = prep["margem"]
            caixa = [xc - prep["w"] / 2 + m, yc - prep["h"] / 2 + m, xc + prep["w"] / 2 - m, yc + prep["h"] / 2 - m]
        atual = f"[vin{k + 1}]"
        metricas.append({"inicio": round(ini, 3), "fim": round(fim, 3), "modo": modo, "caixa": caixa,
                         "linhas": len(it.get("linhas") or [])})
    cadeia += f";{atual}null[v0]"
    return cadeia, entradas, metricas
