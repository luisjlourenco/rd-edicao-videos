"""Legendas verticais (padrão da Seção 03) e textos na tela, em ASS (libass).

Também gera um .srt "limpo" (frases inteiras, sem caixa alta) para upload como
legenda opcional nas plataformas (ex.: LinkedIn). No YouTube, o guia manda NÃO
queimar legenda: usamos as automáticas (Seção 02 · Legendas).
"""
import re
import unicodedata

from PIL import ImageFont

from . import marca
from .comum import fonte_ttf

ARQ_TTF = {
    "TOTVS ExtraBold": "TOTVS-ExtraBold.ttf",
    "TOTVS": "TOTVS-Bold.ttf",
    "DM Serif Display": "DMSerifDisplay-Regular.ttf",
    "TOTVS Bold": "TOTVS-Bold.ttf",
    "TOTVS SemiBold": "TOTVS-SemiBold.ttf",
    "DM Serif Italic": "DMSerifDisplay-Italic.ttf",
}


def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


class Medidor:
    """Mede largura de texto como o libass renderiza (fonte em unidades da PlayRes)."""

    def __init__(self, familia):
        ttf = fonte_ttf(ARQ_TTF[familia])
        if not ttf:
            raise FileNotFoundError(f"Fonte {familia} não encontrada no cache de assets. "
                                    "Baixe fonte_totvs/fonte_dm_serif (rdv.py assets).")
        self.ttf = str(ttf)
        self._cache = {}

    def largura(self, texto, tamanho):
        chave = (texto, tamanho)
        if chave not in self._cache:
            f = ImageFont.truetype(self.ttf, 200)
            asc, desc = f.getmetrics()
            escala = tamanho / (asc + desc)          # libass: tamanho = altura asc+desc
            self._cache[chave] = f.getlength(texto) * escala
        return self._cache[chave]

    def descida(self, tamanho):
        """Altura abaixo da linha de base (px) — para alinhar fontes diferentes na mesma linha."""
        f = ImageFont.truetype(self.ttf, 200)
        asc, desc = f.getmetrics()
        return tamanho * desc / (asc + desc)

    def caber(self, texto, tamanho_max, largura_max, minimo=40):
        t = tamanho_max
        while t > minimo and self.largura(texto, t) > largura_max:
            t -= 2
        return t


def aplicar_correcoes(texto, correcoes):
    for errado, certo in (correcoes or {}).items():
        texto = re.sub(rf"\b{re.escape(errado)}\b", certo, texto, flags=re.I)
    for padrao, certo in marca.NOMES_PRODUTO[:8]:   # exclui a regra só-sinalização de "Conversas"
        texto = re.sub(padrao, certo, texto, flags=re.I)
    return texto


def _limpa_palavra(p):
    return re.sub(r"[^\w%$+#@&/-]", "", p, flags=re.U)


def _padroes(correcoes):
    pads = [(rf"\b{re.escape(e)}\b", c) for e, c in (correcoes or {}).items()]
    return pads + list(marca.NOMES_PRODUTO[:8])


def corrigir_tokens(tokens, correcoes):
    """Aplica as correções PALAVRA A PALAVRA, preservando o tempo de cada palavra.

    Uma correção que muda o número de palavras ("aproximação" -> "próxima ação")
    só redistribui o tempo dentro das palavras envolvidas. (Antes, o texto inteiro
    era redistribuído de forma uniforme e as legendas saíam do sincronismo.)
    """
    toks = [dict(t) for t in tokens]
    for padrao, certo in _padroes(correcoes):
        pos = 0
        while True:
            texto, spans, c = "", [], 0
            for t in toks:
                spans.append((c, c + len(t["p"])))
                texto += t["p"] + " "
                c += len(t["p"]) + 1
            m = re.compile(padrao, re.I).search(texto, pos)
            if not m:
                break
            idx = [k for k, (a, b) in enumerate(spans) if a < m.end() and b > m.start()]
            if not idx:
                break
            k0, k1 = idx[0], idx[-1]
            pre = toks[k0]["p"][:max(0, m.start() - spans[k0][0])]
            suf = toks[k1]["p"][max(0, m.end() - spans[k1][0]):]
            novas = certo.split()
            novas[0] = pre + novas[0]
            novas[-1] = novas[-1] + suf
            ini, fim = toks[k0]["i"], toks[k1]["f"]
            pesos = [max(1, len(n)) for n in novas]
            tot, acc, subst = sum(pesos), 0, []
            for j, (n, w) in enumerate(zip(novas, pesos)):
                a = ini + (fim - ini) * acc / tot
                acc += w
                subst.append({"p": n, "i": a, "f": ini + (fim - ini) * acc / tot,
                              "fim_frase": toks[k1].get("fim_frase", False) if j == len(novas) - 1 else False})
            toks[k0:k1 + 1] = subst
            pos = spans[k0][0] + len(" ".join(novas)) + 1
    return toks


def blocos_legenda(palavras_saida, correcoes=None, destaques=None, max_chars=12, min_dur=1.4,
                   gap_quebra=0.5, limite=None, antecipa=0.04):
    """Agrupa palavras (tempo de SAÍDA) em blocos de 1 linha com até max_chars."""
    destaques_n = {_sem_acento(d.lower()) for d in (destaques or [])}
    # aplica correções no texto corrido para preservar nomes compostos (ex.: RD Vendas)
    tokens = []
    for w in palavras_saida:
        p = _limpa_palavra(w["p"])
        if p:
            tokens.append({"p": p, "i": w["i"], "f": w["f"],
                           "fim_frase": bool(re.search(r"[.!?…]$", w["p"].strip()))})
    tokens = corrigir_tokens(tokens, correcoes)
    blocos, atual = [], []
    for t in tokens:
        cand = " ".join(x["p"] for x in atual + [t])
        quebra = atual and (len(cand) > max_chars or t["i"] - atual[-1]["f"] > gap_quebra
                            or atual[-1].get("fim_frase"))
        if quebra:
            blocos.append(atual)
            atual = []
        atual.append(t)
    if atual:
        blocos.append(atual)
    out = []
    for k, b in enumerate(blocos):
        ini = max(0.0, b[0]["i"] - antecipa)   # entra junto do início da fala (fade de 130 ms)
        fim_fala = b[-1]["f"]
        prox = blocos[k + 1][0]["i"] if k + 1 < len(blocos) else None
        fim = max(fim_fala, ini + min_dur)        # segura a legenda até 1,4 s quando há espaço
        if prox is not None:
            fim = min(fim, prox - antecipa - 0.01)  # nunca sobrepõe a próxima
        if limite is not None:
            if ini >= limite:
                break
            fim = min(fim, limite)                 # nunca invade a assinatura final
        palavras = []
        for t in b:
            n = _sem_acento(t["p"].lower())
            palavras.append({"p": t["p"].upper(), "destaque": n in destaques_n})
        out.append({"inicio": round(ini, 3), "fim": round(fim, 3), "palavras": palavras,
                    "texto": " ".join(p["p"] for p in palavras)})
    return out


def _cab_ass(W, H):
    return (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\n"
            "WrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
            "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
            "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: Legenda,TOTVS ExtraBold,72,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,2,0,0,0,1\n"
            "Style: Gancho,TOTVS ExtraBold,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,8,0,0,0,1\n"
            "Style: Serif,DM Serif Display,88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,8,0,0,0,1\n"
            "Style: Palavra,TOTVS ExtraBold,150,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")


def _c(hex_cor):
    """#RRGGBB -> &HBBGGRR& (tag de cor do ASS)."""
    h = hex_cor.lstrip("#").upper()
    return f"&H{h[4:6]}{h[2:4]}{h[0:2]}&"


def _t(s):
    s = max(0.0, s)
    h, r = divmod(s, 3600)
    m, r = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{r:05.2f}"


def ciano_ass():
    return _c(marca.LEGENDA["cor_destaque"])


def _texto_colorido(palavras):
    ciano = _c(marca.LEGENDA["cor_destaque"])
    branco = _c(marca.LEGENDA["cor"])
    partes = []
    for p in palavras:
        # destaque como no Modelo-legenda-opus.png: ciano e um pouco maior que as vizinhas
        partes.append(f"{{\\c{ciano}\\fscx112\\fscy112}}{p['p']}{{\\c{branco}\\fscx100\\fscy100}}"
                      if p["destaque"] else p["p"])
    return " ".join(partes)


def gerar_ass(W, H, blocos, textos, destino, formato="vertical", cineticos=None, y_legenda=None):
    """Monta o .ass com legendas (vertical) e textos na tela. Retorna métricas para o QA."""
    leg = marca.LEGENDA
    area = marca.AREA_SEGURA
    med_leg = Medidor("TOTVS ExtraBold")
    linhas = [_cab_ass(W, H)]
    metricas = {"legendas": [], "textos": []}
    x = W // 2
    larg_max = 2 * min(x - area["x0"], area["x1"] - x)        # 600 px em 1080x1920
    for b in blocos:
        # modelo 02 (CapCut "Legendas animadas simples [RD]"): TOTVS ExtraBold 14,5 u ≈ 88 px,
        # sombra preta 89%, quase dura, projetada a −45° (para baixo/direita)
        tam = med_leg.caber(b["texto"], 88, larg_max - 40)
        y = y_legenda or leg["y_base"]
        desce = leg["entrada_desce_px"]
        ent = int(leg["entrada_s"] * 1000)
        anim = f"\\move({x},{y - desce},{x},{y},0,{ent})\\fad({ent},0)\\fs{tam}"
        txt = _texto_colorido(b["palavras"])
        so = max(4, round(tam * 0.068))
        txt_sombra = _texto_colorido(b["palavras"]).replace(ciano_ass(), "&H000000&").replace(_c(leg["cor"]), "&H000000&")
        sombra = (f"Dialogue: 0,{_t(b['inicio'])},{_t(b['fim'])},Legenda,,0,0,0,,"
                  f"{{\\an2\\move({x + so},{y - desce + so},{x + so},{y + so},0,{ent})\\fad({ent},0)\\fs{tam}"
                  f"\\blur2.2\\bord0\\c&H000000&\\alpha&H1C&}}{txt_sombra}\n")
        linhas.append(sombra)
        linhas.append(f"Dialogue: 1,{_t(b['inicio'])},{_t(b['fim'])},Legenda,,0,0,0,,{{\\an2{anim}}}{txt}\n")
        largura = med_leg.largura(b["texto"], tam)
        metricas["legendas"].append({**{k: b[k] for k in ("inicio", "fim", "texto")}, "fonte_px": tam,
                                     "caixa": [x - largura / 2, y - tam, x + largura / 2, y]})
    for t in textos:
        estilo = {"gancho": "Gancho", "destaque_serif": "Serif", "palavra_chave": "Palavra"}[t["estilo"]]
        familia = "DM Serif Display" if estilo == "Serif" else "TOTVS ExtraBold"
        med = Medidor(familia)
        # quebra de linha: "\n" real, "\\n" literal ou "|" (antes da caixa alta)
        linhas_txt = [l.strip() for l in re.split(r"\\n|\n|\|", t["texto"]) if l.strip()]
        if estilo != "Serif":
            linhas_txt = [l.upper() for l in linhas_txt]
        destaques = {d.upper() for d in t.get("destaques", [])}
        if estilo == "Palavra":
            an, y, tam_max = 5, 860, 150
        elif estilo == "Gancho":
            an, y, tam_max = 8, area["y0"] + 40, 120
        else:
            an, y, tam_max = 8, area["y0"] + 140, 110
        # posição por texto: evita cobrir o rosto quando a cabeça está no alto do quadro
        pos = {"topo": None, "centro": 720, "baixo": 880}.get(t.get("posicao"))
        if t.get("y") is not None:
            an, y = 8, int(t["y"])
        elif pos is not None and estilo != "Palavra":
            an, y = 8, pos
            tam_max = min(tam_max, 100)
        larg = larg_max if formato == "vertical" else W * 0.8
        tam = min(med.caber(l, tam_max, larg) for l in linhas_txt)
        cor = _c(t.get("cor", marca.CORES["branco"]))
        ciano = _c(marca.CORES["ciano"])

        def pinta(l):
            return " ".join(f"{{\\c{ciano}}}{p}{{\\c{cor}}}" if p.strip(".,!?").upper() in destaques else p
                            for p in l.split(" "))
        corpo = "\\N".join(pinta(l) for l in linhas_txt)
        corpo_sombra = "\\N".join(linhas_txt)
        def anim(dy):
            if estilo == "Palavra":
                return f"\\pos({x},{y + dy})\\fscx125\\fscy125\\t(0,140,\\fscx100\\fscy100)\\fad(60,80)"
            return f"\\move({x},{y - 30 + dy},{x},{y + dy},0,130)\\fad(130,100)"
        linhas.append(f"Dialogue: 2,{_t(t['inicio'])},{_t(t['fim'])},{estilo},,0,0,0,,"
                      f"{{\\an{an}{anim(5)}\\fs{tam}\\blur8\\c&H000000&\\alpha&H70&}}{corpo_sombra}\n")
        linhas.append(f"Dialogue: 3,{_t(t['inicio'])},{_t(t['fim'])},{estilo},,0,0,0,,"
                      f"{{\\an{an}{anim(0)}\\fs{tam}\\c{cor}}}{corpo}\n")
        maior = max(med.largura(l, tam) for l in linhas_txt)
        altura = tam * len(linhas_txt)
        if an == 5:
            caixa = [x - maior / 2, y - altura / 2, x + maior / 2, y + altura / 2]
        else:
            caixa = [x - maior / 2, y, x + maior / 2, y + altura]
        metricas["textos"].append({"inicio": t["inicio"], "fim": t["fim"], "texto": t["texto"],
                                   "estilo": t["estilo"], "fonte_px": tam, "caixa": caixa,
                                   "cor": t.get("cor", marca.CORES["branco"])})
    for g in cineticos or []:
        novas, met = _lockup(W, g) if g.get("pecas") else _cinetico(W, g)
        linhas.extend(novas)
        metricas["textos"].extend(met)
    with open(destino, "w", encoding="utf-8") as fh:
        fh.writelines(linhas)
    return metricas


# ------------------------------------------------------------- texto cinético
# Reproduz o "07 · Animação de texto modelos [RD]" (CapCut, Seção 03 · Recursos visuais):
# cada palavra entra no instante em que é falada, deslizando ~70 px com fade de 0,2 s,
# brilho "néon bloom" e hierarquia TOTVS Bold (conectivos) / TOTVS ExtraBold (palavra-
# chave, grande) / DM Serif Display Italic ciano (ênfase). O grupo inteiro sai junto.
PAPEIS = {
    #  papel        fonte ASS (tag)                    medidor            px   cor
    "base":    ("\\fnTOTVS\\b1\\i0",              "TOTVS Bold",      74,  "branco"),
    "medio":   ("\\fnTOTVS SemiBold\\b0\\i0",     "TOTVS SemiBold",  96,  "branco"),
    "forte":   ("\\fnTOTVS ExtraBold\\b0\\i0",    "TOTVS ExtraBold", 150, "branco"),
    "serif":   ("\\fnDM Serif Display\\b0\\i1",   "DM Serif Italic", 128, "ciano"),
    "numero":  ("\\fnTOTVS\\b1\\i0",              "TOTVS Bold",      300, "branco"),
}


def _cinetico(W, g, desliza=70, ent_ms=200, sai_ms=150):
    """g = {"inicio","fim","y","cor_base"?, "linhas":[[{"p","papel","i","cor"?}, ...], ...]}"""
    meds = {}

    def med(f):
        if f not in meds:
            meds[f] = Medidor(f)
        return meds[f]
    out, met = [], []
    y = g.get("y", 820)
    area = marca.AREA_SEGURA
    centro = W / 2                                 # centralizado na tela (como o template 07)
    # largura simétrica que não invade a coluna de botões à direita (x1) nem a margem esquerda
    largura_max = 2 * min(centro - area["x0"], area["x1"] - centro) - 10
    for linha in g["linhas"]:
        # tamanhos: reduz a linha inteira se passar da largura útil
        esc = 1.0
        while True:
            larg = []
            for pc in linha:
                tag, fam, px, _ = PAPEIS[pc.get("papel", "base")]
                tam = int(pc.get("px", px) * esc)
                larg.append((tam, med(fam).largura(pc["p"], tam)))
            espaco = 0.28 * max(t for t, _ in larg)
            total = sum(l for _, l in larg) + espaco * (len(linha) - 1)
            if total <= largura_max or esc < 0.35:
                break
            esc *= 0.94
        altura = max(t for t, _ in larg)
        yb = int(y + altura)                 # \\an2: base da caixa da linha; libass alinha as bases
        cores = []
        for pc in linha:
            _, _, _, cor_padrao = PAPEIS[pc.get("papel", "base")]
            cores.append(marca.CORES.get(pc.get("cor", cor_padrao), pc.get("cor", cor_padrao)))

        def linha_ass(k_vis, cor_vis=None, extra=""):
            """A linha inteira, com só a peça k_vis visível (as outras transparentes): cada palavra
            anima sozinha, mas todas ficam na mesma linha de base e no espaçamento real."""
            partes = []
            for j, (pc, (tam, _)) in enumerate(zip(linha, larg)):
                tag = PAPEIS[pc.get("papel", "base")][0]
                vis = "\\alpha&H00&" if j == k_vis else "\\alpha&HFF&"
                if j == k_vis and extra:
                    vis = extra
                cor = cor_vis or _c(cores[j])
                partes.append(f"{{{tag}\\fs{tam}\\c{cor}{vis}}}{pc['p']}")
            return " ".join(partes)
        x_txt = int(centro)
        for k, (pc, (tam, l)) in enumerate(zip(linha, larg)):
            ini = max(g["inicio"], min(pc["i"], g["fim"] - 0.3))
            dx = -desliza if k % 2 == 0 else desliza
            forte = pc.get("papel") in ("forte", "numero")
            if forte:
                mov = (f"\\move({x_txt + dx // 3},{yb},{x_txt},{yb},0,{ent_ms})"
                       f"\\fscx92\\fscy92\\t(0,{ent_ms},0.6,\\fscx100\\fscy100)")
            else:
                mov = f"\\move({x_txt + dx},{yb},{x_txt},{yb},0,{ent_ms})"
            cab = f"{{\\an2\\q2\\bord0\\shad0{mov}\\fad({ent_ms},{sai_ms})"
            t0, t1 = _t(ini), _t(g["fim"])
            out.append(f"Dialogue: 4,{t0},{t1},Legenda,,0,0,0,,{cab}\\blur10}}"
                       f"{linha_ass(k, '&H000000&', '\\alpha&H60&')}\n")       # sombra
            out.append(f"Dialogue: 5,{t0},{t1},Legenda,,0,0,0,,{cab}\\blur14}}"
                       f"{linha_ass(k, None, '\\alpha&HA0&')}\n")             # bloom néon
            out.append(f"Dialogue: 6,{t0},{t1},Legenda,,0,0,0,,{cab}}}{linha_ass(k)}\n")
            x0 = centro - total / 2 + sum(w for _, w in larg[:k]) + espaco * k
            met.append({"inicio": round(ini, 3), "fim": round(g["fim"], 3), "texto": pc["p"],
                        "estilo": "cinetico_" + pc.get("papel", "base"), "fonte_px": tam,
                        "caixa": [x0, yb - tam, x0 + l, yb], "cor": cores[k]})
        y += altura * 1.12
    return out, met


def gerar_srt(frases_saida, destino, correcoes=None, max_chars=42):
    """SRT em caixa normal, 1–2 linhas, para upload opcional (LinkedIn etc.)."""
    def t(s):
        h, r = divmod(max(0.0, s), 3600)
        m, r = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(r):02d},{int(round((r % 1) * 1000)) % 1000:03d}"
    n, out = 1, []
    for fr in frases_saida:
        texto = aplicar_correcoes(fr["texto"], correcoes)
        palavras = texto.split()
        grupos, atual = [], []
        for p in palavras:
            if len(" ".join(atual + [p])) > max_chars * 2 and atual:
                grupos.append(atual)
                atual = []
            atual.append(p)
        if atual:
            grupos.append(atual)
        dur = (fr["fim"] - fr["inicio"]) / max(1, len(grupos))
        for k, g in enumerate(grupos):
            ini = fr["inicio"] + k * dur
            linha = " ".join(g)
            if len(linha) > max_chars:
                meio = len(g) // 2
                linha = " ".join(g[:meio]) + "\n" + " ".join(g[meio:])
            out.append(f"{n}\n{t(ini)} --> {t(ini + dur)}\n{linha}\n")
            n += 1
    with open(destino, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))

# ------------------------------------------------------------------ lockups (template 07)
# Especificação extraída do draft do CapCut "07 · Animação texto modelos [RD]":
#  - tamanho CapCut (u) -> px de fonte ASS: TOTVS 5,7 px/u · DM Serif 6,7 px/u (em = 4,87 px/u);
#    no template: conectivos 17–21 u, palavra forte 26–32 u, serifada 28–41 u, número 55 u.
#  - entrada: opacidade 0 -> 76% em 0,1 s -> 100% em 0,2 s; posição desliza 0,13 da meia-largura
#    (~70 px) com ~83% do trajeto na 1ª metade (ease-out). Palavra forte/número: escala 92% -> 100%.
#  - branco: sombra #00131E 55%, suave, deslocada para baixo/direita.
#  - serifada ciano: contorno preto fino, sombra preta ~68% e "néon brilhante" (bloom).
#  - o lockup inteiro vive o tempo do corte de vídeo e sai junto com ele.
PX_POR_U = {"TOTVS": 6.1, "DM": 6.6}      # calibrado: libass fs100 -> caixa-alta 56 px (TOTVS), 49 px (DM)
CAP_POR_FS = {"TOTVS": 0.56, "DM": 0.49}
EM_POR_FS = {"TOTVS": 0.80, "DM": 0.74}


def _tinta(ttf, texto, fs, chave):
    """(sobe, desce): quanto a tinta do texto passa acima e abaixo da linha de base, em px."""
    f = ImageFont.truetype(ttf, max(8, int(fs * EM_POR_FS[chave])))
    b = f.getbbox(texto, anchor="ls")
    return -b[1], b[3]
ESTILO_PECA = {
    #  papel    tag ASS                          medidor            u padrão  cor padrão
    "base":   ("\\fnTOTVS\\b1\\i0",           "TOTVS Bold",      18, "branco"),
    "medio":  ("\\fnTOTVS SemiBold\\b0\\i0",  "TOTVS SemiBold",  20, "branco"),
    "forte":  ("\\fnTOTVS ExtraBold\\b0\\i0", "TOTVS ExtraBold", 30, "branco"),
    "serif":  ("\\fnDM Serif Display\\b0\\i1", "DM Serif Italic", 32, "ciano"),
    "numero": ("\\fnTOTVS\\b1\\i0",           "TOTVS Bold",      55, "branco"),
}


def _alpha_hex(opac):
    return f"&H{int(round(255 * (1 - max(0.0, min(1.0, opac))))):02X}&"


def _lockup(W, g):
    """Lockup tipográfico do template 07.

    g = {"inicio","fim","ancora_y"?, "x"?, "pecas":[{"p","papel","i","u"?,"cor"?,"de"?,"junto"?}]}
    - Peças com "junto": true ficam na MESMA linha da anterior (ex.: "E a | gente", "3 | ajustes"),
      alinhadas pela linha de base.
    - Todas as linhas são centralizadas no mesmo eixo (x, padrão 540): nada de zigue-zague.
    - Ritmo vertical tipográfico: distância da base de uma linha ao topo das maiúsculas da seguinte
      = 24% da maior altura de maiúsculas entre as duas linhas (os descendentes podem se encaixar,
      como no template), e a tinta de uma linha nunca encosta na outra (folga mínima de 20 px).
    - Bloco ancorado embaixo (ancora_y, padrão logo acima do limite da área segura).
    """
    area = marca.AREA_SEGURA
    eixo = g.get("x", W / 2)
    larg_max = 2 * min(eixo - area["x0"], area["x1"] - eixo)
    meds, out, met = {}, [], []
    # 1) linhas
    linhas = []
    for pc in g["pecas"]:
        if pc.get("junto") and linhas:
            linhas[-1].append(pc)
        else:
            linhas.append([pc])
    # 2) tamanhos, larguras, tinta
    info_linhas = []
    for linha in linhas:
        itens = []
        for pc in linha:
            tag, fam, u_pad, cor_pad = ESTILO_PECA[pc.get("papel", "base")]
            if fam not in meds:
                meds[fam] = Medidor(fam)
            ch = "DM" if fam.startswith("DM") else "TOTVS"
            itens.append({"pc": pc, "tag": tag, "fam": fam, "ch": ch, "cor_pad": cor_pad,
                          "fs": pc.get("u", u_pad) * PX_POR_U[ch]})
        esc = 1.0
        while True:
            for it in itens:
                it["f"] = int(it["fs"] * esc)
                it["w"] = (meds[it["fam"]].largura(it["pc"]["p"], it["f"]) + _tracking(it) * len(it["pc"]["p"])
                           + _espaco_extra(it) * it["pc"]["p"].count(" "))
            espaco = 0.26 * min(it["f"] * EM_POR_FS[it["ch"]] for it in itens)
            total = sum(it["w"] for it in itens) + espaco * (len(itens) - 1)
            if total <= larg_max or esc < 0.4:
                break
            esc *= 0.97
        for it in itens:
            it["sobe"], it["desce"] = _tinta(meds[it["fam"]].ttf, it["pc"]["p"], it["f"], it["ch"])
            it["cap"] = CAP_POR_FS[it["ch"]] * it["f"]
        x = eixo - total / 2
        for it in itens:
            it["x"] = x + it["w"] / 2
            x += it["w"] + espaco
        info_linhas.append({"itens": itens, "cap": max(i["cap"] for i in itens),
                            "acento": max(i["sobe"] - i["cap"] for i in itens),
                            "desce": max(i["desce"] for i in itens)})
    # 3) linhas de base, de baixo para cima
    base = g.get("ancora_y", area["y1"] - 14) - info_linhas[-1]["desce"]
    for k in range(len(info_linhas) - 1, -1, -1):
        L = info_linhas[k]
        L["base"] = base
        if k:
            cima = info_linhas[k - 1]
            ritmo = 0.24 * max(L["cap"], cima["cap"]) + 4
            topo_tinta = base - L["cap"] - max(0, L["acento"])      # topo real da linha de baixo
            # base da linha de cima: ritmo tipográfico, mas a tinta nunca encosta (folga mínima 20 px)
            base = min(base - L["cap"] - ritmo, topo_tinta - 20 - cima["desce"])
    # 3b) centro_y: centraliza a TINTA do bloco num ponto (ex.: quadrante de cima da tela dividida)
    if g.get("centro_y") is not None:
        L0, Ln = info_linhas[0], info_linhas[-1]
        topo = L0["base"] - L0["cap"] - max(0, L0["acento"])
        fundo = Ln["base"] + Ln["desce"]
        desloc = g["centro_y"] - (topo + fundo) / 2
        topo_min = area["y0"] + 10
        if topo + desloc < topo_min:
            desloc = topo_min - topo
        for L in info_linhas:
            L["base"] += desloc
    # 4) eventos
    seq = 0
    for L in info_linhas:
        for it in L["itens"]:
            pc = it["pc"]
            cor_hex = marca.CORES.get(pc.get("cor", it["cor_pad"]), pc.get("cor", it["cor_pad"]))
            serif = it["ch"] == "DM"
            forte = pc.get("papel") in ("forte", "numero")
            x = int(round(it["x"]))
            y = int(round(L["base"] - it["cap"] / 2))          # \\an5 centraliza as maiúsculas
            de = pc.get("de") or ("esq" if seq % 2 == 0 else "dir")
            seq += 1
            dx, dy = {"esq": (-70, 0), "dir": (70, 0), "baixo": (0, 50)}[de]
            t0 = max(g["inicio"], min(pc["i"], g["fim"] - 0.35))
            t1, t2, tf = t0 + 0.1, t0 + 0.2, g["fim"]
            p0 = (x + dx, y + dy)
            p1 = (x + int(dx * 0.17), y + int(dy * 0.17))
            fsp = f"\\fsp{_tracking(it):g}"
            ext = _espaco_extra(it)
            texto = pc["p"].replace(" ", f"{{\\fsp{_tracking(it) + ext:g}}} {{\\fsp{_tracking(it):g}}}") if ext else pc["p"]
            if serif:   # sombra preta suave + bloom sutil ("néon brilhante") + contorno fino
                camadas = [(4, "#000000", 0.50, "\\blur5\\bord0", (3, 4)),
                           (5, cor_hex, 0.30, "\\blur13\\bord2", (0, 0)),
                           (7, cor_hex, 1.0, "\\bord0.9\\3c&H000000&\\3a&H70&\\blur0.5", (0, 0))]
            else:       # sombra azul-marinho #00131E 55%, suave, para baixo/direita
                camadas = [(4, "#00131E", 0.55, "\\blur6\\bord0", (4, 5)),
                           (7, cor_hex, 1.0, "\\bord0\\blur0.4", (0, 0))]
            for layer, cor, op, extra, (ox, oy) in camadas:
                a_fim, a_meio = _alpha_hex(op), _alpha_hex(op * 0.76)
                b = f"{{\\an5{it['tag']}\\fs{it['f']}{fsp}\\shad0\\c{_c(cor)}{extra}"
                esc0 = "\\fscx92\\fscy92\\t(\\fscx98\\fscy98)" if forte else ""
                esc1 = "\\fscx98\\fscy98\\t(\\fscx100\\fscy100)" if forte else ""
                fa = (f"{b}\\move({p0[0] + ox},{p0[1] + oy},{p1[0] + ox},{p1[1] + oy})"
                      f"\\alpha&HFF&\\t(\\alpha{a_meio}){esc0}}}")
                fb = (f"{b}\\move({p1[0] + ox},{p1[1] + oy},{x + ox},{y + oy})"
                      f"\\alpha{a_meio}\\t(\\alpha{a_fim}){esc1}}}")
                fc = f"{b}\\pos({x + ox},{y + oy})\\alpha{a_fim}\\fad(0,90)}}"
                for ini, fim, txt in ((t0, t1, fa), (t1, t2, fb), (t2, tf, fc)):
                    out.append(f"Dialogue: {layer},{_t(ini)},{_t(fim)},Legenda,,0,0,0,,{txt}{texto}\n")
            met.append({"inicio": round(t0, 3), "fim": round(tf, 3), "texto": pc["p"],
                        "estilo": "lockup_" + pc.get("papel", "base"), "fonte_px": it["f"],
                        "caixa": [x - it["w"] / 2, L["base"] - it["sobe"], x + it["w"] / 2, L["base"] + it["desce"]],
                        "cor": cor_hex})
    return out, met


def _espaco_extra(it):
    """A TOTVS tem espaço de palavra estreito (0,18 em): abre para ~0,27 em, como no template CapCut."""
    return round(0.07 * it["f"], 1) if it["ch"] == "TOTVS" else round(0.02 * it["f"], 1)


def _tracking(it):
    """Espaçamento entre letras (px): caixa-alta forte levemente aberta, serifada levemente fechada."""
    papel = it["pc"].get("papel", "base")
    if papel in ("forte", "numero"):
        return round(0.012 * it["f"], 1)
    if papel == "serif":
        return round(-0.006 * it["f"], 1)
    return 0
