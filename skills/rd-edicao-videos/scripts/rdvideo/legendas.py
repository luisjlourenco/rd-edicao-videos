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


def blocos_legenda(palavras_saida, correcoes=None, destaques=None, max_chars=12, min_dur=1.4,
                   gap_quebra=0.5):
    """Agrupa palavras (tempo de SAÍDA) em blocos de 1 linha com até max_chars."""
    destaques_n = {_sem_acento(d.lower()) for d in (destaques or [])}
    # aplica correções no texto corrido para preservar nomes compostos (ex.: RD Vendas)
    tokens = []
    for w in palavras_saida:
        p = _limpa_palavra(w["p"])
        if p:
            tokens.append({"p": p, "i": w["i"], "f": w["f"],
                           "fim_frase": bool(re.search(r"[.!?…]$", w["p"].strip()))})
    texto = " ".join(t["p"] for t in tokens)
    corrigido = aplicar_correcoes(texto, correcoes)
    if corrigido != texto:  # realinha simples: se o nº de tokens mudou, redistribui no tempo
        novos = corrigido.split()
        if len(novos) != len(tokens) and tokens:
            ini, fim = tokens[0]["i"], tokens[-1]["f"]
            passo = (fim - ini) / len(novos)
            tokens = [{"p": n, "i": ini + k * passo, "f": ini + (k + 1) * passo} for k, n in enumerate(novos)]
        else:
            for t, n in zip(tokens, novos):
                t["p"] = n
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
        ini = b[0]["i"]
        fim_fala = b[-1]["f"]
        prox = blocos[k + 1][0]["i"] if k + 1 < len(blocos) else None
        fim = max(fim_fala, ini + min_dur)        # segura a legenda até 1,4 s quando há espaço
        if prox is not None:
            fim = min(fim, prox - 0.01)            # nunca sobrepõe a próxima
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


def _texto_colorido(palavras):
    ciano = _c(marca.LEGENDA["cor_destaque"])
    branco = _c(marca.LEGENDA["cor"])
    partes = []
    for p in palavras:
        partes.append(f"{{\\c{ciano}}}{p['p']}{{\\c{branco}}}" if p["destaque"] else p["p"])
    return " ".join(partes)


def gerar_ass(W, H, blocos, textos, destino, formato="vertical"):
    """Monta o .ass com legendas (vertical) e textos na tela. Retorna métricas para o QA."""
    leg = marca.LEGENDA
    area = marca.AREA_SEGURA
    med_leg = Medidor("TOTVS ExtraBold")
    linhas = [_cab_ass(W, H)]
    metricas = {"legendas": [], "textos": []}
    x = W // 2
    larg_max = 2 * min(x - area["x0"], area["x1"] - x)        # 600 px em 1080x1920
    for b in blocos:
        tam = med_leg.caber(b["texto"], 78, larg_max)
        y = leg["y_base"]
        desce = leg["entrada_desce_px"]
        ent = int(leg["entrada_s"] * 1000)
        anim = f"\\move({x},{y - desce},{x},{y},0,{ent})\\fad({ent},0)\\fs{tam}"
        txt = _texto_colorido(b["palavras"])
        sombra = (f"Dialogue: 0,{_t(b['inicio'])},{_t(b['fim'])},Legenda,,0,0,0,,"
                  f"{{\\an2\\move({x},{y - desce + 5},{x},{y + 5},0,{ent})\\fad({ent},0)\\fs{tam}"
                  f"\\blur8\\c&H000000&\\alpha&H70&}}{b['texto']}\n")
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
    with open(destino, "w", encoding="utf-8") as fh:
        fh.writelines(linhas)
    return metricas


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
