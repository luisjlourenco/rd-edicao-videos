"""Análise da fala e geração do PLANO DE EDIÇÃO inicial (plano.json).

O plano é o contrato entre os agentes (que decidem) e o renderizador (que executa).
Todos os tempos do plano estão no tempo do VÍDEO BRUTO, em segundos.
"""
import re
import unicodedata
from difflib import SequenceMatcher

from . import marca
from .comum import catalogo, mmss_curto, salvar_json

MARCADORES_CORRECAO = ["quer dizer", "ou melhor", "digo", "desculpa", "desculpe", "perdão",
                       "corrigindo", "na verdade não", "deixa eu falar de novo", "vou repetir"]
HESITACOES_PURAS = {"hã", "ãh", "ã", "hum", "hmm", "humm", "eh", "uh", "ahn", "éé", "ééé", "aaa"}
MULETAS = {"né", "tipo", "basicamente", "enfim"}

PARAMS = {
    # pausa máxima mantida entre frases e respiro antes/depois da fala
    "horizontal": {"pausa_max": 0.45, "pad_in": 0.10, "pad_out": 0.18, "bloco_zoom_s": 7.0, "zoom": 1.08},
    "vertical": {"pausa_max": 0.25, "pad_in": 0.06, "pad_out": 0.12, "bloco_zoom_s": 2.8, "zoom": 1.15},
}


def _norm(t):
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", t).split()


def _frases(transc, quebra_pausa=0.35):
    """Divide a fala em frases: fronteiras do Whisper + pausas internas."""
    frases = []
    for s in transc["segmentos"]:
        atual = []
        for w in s["palavras"]:
            if atual and w["i"] - atual[-1]["f"] > quebra_pausa:
                frases.append(atual)
                atual = []
            atual.append(w)
        if atual:
            frases.append(atual)
    out = []
    for k, ws in enumerate(frases):
        texto = " ".join(w["p"] for w in ws)
        out.append({"id": k, "inicio": ws[0]["i"], "fim": ws[-1]["f"], "texto": texto,
                    "palavras": ws, "remover": False, "motivo": None})
    return out


def _duracao_trilha(nome):
    m = re.search(r"_(\d)_(\d\d)(?:\.\w+)?$", nome)
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def escolher_trilha(formato, duracao_s):
    """Trilha instrumental (nunca background_vocals sob a fala) com duração >= vídeo."""
    grupo = "trilhas_lofi" if formato == "horizontal" else "trilhas_dinamicas"
    opcoes = [(k, v) for k, v in catalogo().items() if v["grupo"] == grupo and not v.get("vocais")]
    from .comum import caminho_asset
    # prefere trilhas já no cache (evita download); dentro disso, a mais curta que cobre o vídeo
    com_dur = sorted(((0 if caminho_asset(k) else 1, _duracao_trilha(v["arquivo"]) or 0, k)
                      for k, v in opcoes))
    for _, d, k in com_dur:
        if d >= duracao_s + 3:
            return k
    return com_dur[-1][2] if com_dur else None


def analisar(transc, diagnostico, formato, canais, saida_dir, velocidade=None):
    p = PARAMS[formato]
    frases = _frases(transc)
    achados = []

    # 1) Takes repetidos: mantém o ÚLTIMO (em geral o melhor take)
    for i, f in enumerate(frases):
        a = _norm(f["texto"])
        if not a:
            continue
        for j in range(i + 1, min(i + 4, len(frases))):
            b = _norm(frases[j]["texto"])
            curta = len(a) < 4
            igual = (a == b) if curta else SequenceMatcher(None, a, b).ratio() >= 0.8
            if igual:
                f["remover"], f["motivo"] = True, f"take repetido (mantido #{frases[j]['id']})"
                achados.append({"tipo": "take_repetido", "tempo": f["inicio"], "texto": f["texto"],
                                "acao": "removido", "auto": True, "secao": marca.SECOES["nao_ritmo"]})
                break

    # 2) Autocorreções ("quer dizer", "ou melhor"...): remove a frase errada
    for i, f in enumerate(frases):
        t = " ".join(_norm(f["texto"]))
        marcador = next((m for m in MARCADORES_CORRECAO if re.search(rf"\b{m}\b", t)), None)
        if not marcador or f["remover"]:
            continue
        resto = t.split(marcador, 1)[1].strip()
        if len(resto.split()) <= 2:   # correção no fim da frase: a frase toda sai
            f["remover"], f["motivo"] = True, f"autocorreção ('{marcador}')"
        else:                         # correção no meio: corta até o marcador
            n_marc = len(marcador.split())
            toks = [w for w in f["palavras"]]
            idx = None
            normal = [" ".join(_norm(w["p"])) for w in toks]
            for k in range(len(toks)):
                if " ".join(x for x in normal[k:k + n_marc] if x) == marcador:
                    idx = k + n_marc
                    break
            if idx is not None and idx < len(toks):
                f["palavras"] = toks[idx:]
                f["inicio"] = toks[idx]["i"]
                f["texto"] = " ".join(w["p"] for w in toks[idx:])
                f["motivo"] = f"autocorreção ('{marcador}'): mantido só o trecho corrigido"
        achados.append({"tipo": "autocorrecao", "tempo": f["inicio"], "texto": t,
                        "acao": f["motivo"], "auto": True, "secao": marca.SECOES["nao_ritmo"]})

    # 3) Hesitações puras (palavra isolada) saem; muletas só são sinalizadas
    for f in frases:
        if f["remover"]:
            continue
        mantidas = []
        for w in f["palavras"]:
            n = " ".join(_norm(w["p"]))
            if n in HESITACOES_PURAS:
                achados.append({"tipo": "hesitacao", "tempo": w["i"], "texto": w["p"], "acao": "removida",
                                "auto": True, "secao": marca.SECOES["nao_ritmo"]})
                continue
            if n in MULETAS:
                achados.append({"tipo": "muleta", "tempo": w["i"], "texto": w["p"],
                                "acao": "avaliar", "auto": False, "secao": marca.SECOES["nao_ritmo"]})
            mantidas.append(w)
        f["palavras"] = mantidas
        if not mantidas:
            f["remover"], f["motivo"] = True, "só hesitação"

    # 4) Nomes de produto (Seção 05)
    for f in frases:
        for padrao, certo in marca.NOMES_PRODUTO:
            for m in re.finditer(padrao, f["texto"], re.I):
                achados.append({"tipo": "nome_produto", "tempo": f["inicio"], "texto": f["texto"],
                                "encontrado": m.group(0), "correto": certo,
                                "acao": "resolvido pelo corte" if f["remover"] else
                                "regravar trecho ou cortar; corrigir em textos e legendas",
                                "auto": False, "bloqueante": not f["remover"],
                                "secao": marca.SECOES["nao_produtos"]})

    # 4b) Nomes atuais de produto: avaliar se vale citar (marca caminha para "RD Station")
    if marca.PREFERIR_RD_STATION_UNIFICADO:
        for f in frases:
            if f["remover"]:
                continue
            for nome in marca.NOMES_ATUAIS:
                if re.search(rf"\b{nome}\b", f["texto"], re.I):
                    achados.append({"tipo": "nome_produto_atual", "tempo": f["inicio"], "texto": f["texto"],
                                    "encontrado": nome, "acao": "ok; avaliar se a especificidade é necessária "
                                    "ou se 'RD Station' basta (direção de marca)", "auto": False,
                                    "secao": marca.SECOES["nao_produtos"]})

    # 4c) Ritmo da fala: acelera levemente quem fala devagar, sem distorcer a voz
    vivas_ = [f for f in frases if not f["remover"] and f["palavras"]]
    n_pal = sum(len(f["palavras"]) for f in vivas_)
    t_fala = sum(f["palavras"][-1]["f"] - f["palavras"][0]["i"] for f in vivas_) or 1
    pps = n_pal / t_fala
    if velocidade is None:
        alvo, teto = (3.0, 1.15) if formato == "vertical" else (2.5, 1.08)
        velocidade = round(min(teto, max(1.0, alvo / pps)), 2) if pps > 0 else 1.0
    if velocidade > 1.0:
        achados.append({"tipo": "velocidade", "tempo": 0, "texto": f"{pps:.1f} palavras/s",
                        "acao": f"fala acelerada para {velocidade}x (ajustável no plano)", "auto": True,
                        "secao": marca.SECOES["v_ritmo"]})

    # 5) Monta segmentos mantidos (tempo do bruto), unindo frases com pausa curta
    vivas = [f for f in frases if not f["remover"] and f["palavras"]]
    blocos = []
    for f in vivas:
        ini = max(0.0, f["palavras"][0]["i"] - p["pad_in"])
        fim = f["palavras"][-1]["f"] + p["pad_out"]
        if blocos and ini - blocos[-1]["fim"] <= p["pausa_max"] and blocos[-1]["_frase_fim"] == f["id"] - 1:
            blocos[-1]["fim"] = fim
            blocos[-1]["frases"].append(f["id"])
        else:
            blocos.append({"inicio": ini, "fim": fim, "frases": [f["id"]]})
        blocos[-1]["_frase_fim"] = f["id"]

    # 6) Quebra blocos longos em fronteiras de frase e alterna zoom (evita trecho estático)
    segmentos, zoom_on, acumulado = [], False, 0.0
    por_id = {f["id"]: f for f in vivas}
    for b in blocos:
        corte_ini = b["inicio"]
        for k, fid in enumerate(b["frases"]):
            f = por_id[fid]
            ultimo = k == len(b["frases"]) - 1
            fim_frase = b["fim"] if ultimo else f["palavras"][-1]["f"] + 0.02
            acumulado += fim_frase - max(corte_ini, f["inicio"] if k else corte_ini)
            if ultimo or acumulado >= p["bloco_zoom_s"]:
                segmentos.append({"inicio": round(corte_ini, 3), "fim": round(fim_frase, 3),
                                  "velocidade": velocidade,
                                  "zoom": p["zoom"] if zoom_on else 1.0})
                corte_ini = fim_frase
                zoom_on = not zoom_on
                acumulado = 0.0
    # 6b) Frase longa demais para um plano só: corta entre palavras (punch-in) e alterna zoom
    todas = sorted((w for f in vivas for w in f["palavras"]), key=lambda w: w["i"])
    limite = marca.ESTATICO_MAX_S[formato] * 0.85
    fila, novos = list(segmentos), []
    while fila:
        x = fila.pop(0)
        if (x["fim"] - x["inicio"]) / x["velocidade"] <= limite:
            novos.append(x)
            continue
        dentro = [w for w in todas if x["inicio"] < w["i"] and w["f"] < x["fim"]]
        meio = (x["inicio"] + x["fim"]) / 2
        cortes = [(a["f"] + b["i"]) / 2 for a, b in zip(dentro, dentro[1:])
                  if x["inicio"] + 1.0 < (a["f"] + b["i"]) / 2 < x["fim"] - 1.0]
        if not cortes:
            novos.append(x)
            continue
        c = round(min(cortes, key=lambda g: abs(g - meio)), 3)
        fila[:0] = [dict(x, fim=c), dict(x, inicio=c)]
    segmentos = novos
    for i, s in enumerate(segmentos):
        s["zoom"] = p["zoom"] if i % 2 else 1.0
    for i, s in enumerate(segmentos):
        s["id"] = i
        dur = (s["fim"] - s["inicio"]) / s["velocidade"]
        if dur > marca.ESTATICO_MAX_S[formato]:
            achados.append({"tipo": "trecho_estatico", "tempo": s["inicio"],
                            "texto": f"segmento de {dur:.1f}s sem corte",
                            "acao": "inserir B-roll/tela/MOGRT ou zoom", "auto": False,
                            "secao": marca.SECOES["nao_ritmo"]})

    dur_saida = sum((s["fim"] - s["inicio"]) / s["velocidade"] for s in segmentos)
    dur_bruto = diagnostico.get("duracao") or transc.get("meta", {}).get("duracao") or 0

    # 7) Gancho (verticais): o que a pessoa ouve no primeiro segundo
    gancho = vivas[0]["texto"] if vivas else ""
    if formato == "vertical":
        tem_gancho = bool(re.search(r"\?|\d|você|voce|pare|nunca|sempre|erro|segredo|ninguém", gancho, re.I))
        achados.append({"tipo": "gancho", "tempo": vivas[0]["inicio"] if vivas else 0, "texto": gancho,
                        "acao": "ok" if tem_gancho else "avaliar: abertura sem pergunta/número/provocação",
                        "auto": False, "secao": marca.SECOES["v_gancho"]})

    plano = plano_base(formato, canais, diagnostico, segmentos, dur_saida)
    analise = {"formato": formato, "canais": canais, "duracao_bruto": dur_bruto,
               "duracao_estimada_saida": round(dur_saida, 2),
               "palavras_por_segundo": round(pps, 2), "velocidade_aplicada": velocidade,
               "frases": [{k: f[k] for k in ("id", "inicio", "fim", "texto", "remover", "motivo")}
                          for f in frases],
               "achados": achados}
    salvar_json(analise, f"{saida_dir}/analise.json")
    salvar_json(plano, f"{saida_dir}/plano.json")
    _resumo_md(analise, plano, f"{saida_dir}/analise.md")
    return analise, plano


def plano_base(formato, canais, diagnostico, segmentos, dur_saida):
    vertical = formato == "vertical"
    reenq = {"modo": "nenhum"}
    if diagnostico.get("orientacao") != ("vertical" if vertical else "horizontal"):
        reenq = {"modo": "recorte", "x_centro": diagnostico.get("enquadramento", {}).get("x_centro_movimento", 0.5),
                 "y_centro": 0.5}
    return {
        "versao": 1,
        "fonte": diagnostico.get("arquivo"),
        "formato": formato,
        "canais": canais,
        "titulo_trabalho": "",
        "reenquadramento": reenq,
        "segmentos": segmentos,
        # YouTube: gancho primeiro, assinatura curta logo depois (tour do guia, 09/12/2026)
        "abertura": {"ativo": True, "asset": "intro_16x9", "modo": "apos_gancho", "apos_segmento": 0}
        if not vertical else {"ativo": False},
        "encerramento": {"ativo": True,
                         "asset": "assinatura_final_vertical_curta" if vertical else "encerramento_horizontal"},
        "transicoes": [],
        "legendas": {"ativo": vertical, "posicao": "inferior", "destaques": [], "correcoes": {}},  # preferência do cliente
        "textos_tela": [],
        "mogrts": [],
        "broll": [],
        # Padrão do cliente (10/12/2026): SEM trilha nas primeiras versões; a trilha fica pré-escolhida
        # e só liga ("ativo": true) se a pessoa pedir depois de ver as prévias. Efeitos sonoros: todos.
        "trilha": {"ativo": False, "asset": escolher_trilha(formato, dur_saida),
                   "volume_db": -41.6, "ducking": True},
        "sfx": [],
        "sfx_automatico": {"cinetico": True, "volume_cinetico_db": -38,
                           "transicoes": True, "volume_transicao_db": -38},
        "audio": {"reduzir_ruido": True, "lufs": marca.LUFS_ALVO},
        "cor": {"ajuste": "natural"},
    }


def _resumo_md(analise, plano, destino):
    L = [f"# Análise da fala — formato {analise['formato']}", "",
         f"- Duração do bruto: {mmss_curto(analise['duracao_bruto'])}",
         f"- Duração estimada após cortes: {mmss_curto(analise['duracao_estimada_saida'])}",
         f"- Segmentos mantidos: {len(plano['segmentos'])}", "", "## Achados", "",
         "| mm:ss (bruto) | Tipo | Trecho | Ação | Seção do guia |", "|---|---|---|---|---|"]
    for a in sorted(analise["achados"], key=lambda x: x["tempo"]):
        trecho = a.get("encontrado") or a["texto"]
        L.append(f"| {mmss_curto(a['tempo'])} | {a['tipo']} | {trecho[:70]} | {a['acao']} | {a['secao']} |")
    L += ["", "## Frases", ""]
    for f in analise["frases"]:
        marca_ = "~~" if f["remover"] else ""
        extra = f" — _{f['motivo']}_" if f["motivo"] else ""
        L.append(f"- `{mmss_curto(f['inicio'])}` (#{f['id']}) {marca_}{f['texto']}{marca_}{extra}")
    from pathlib import Path
    Path(destino).write_text("\n".join(L) + "\n", encoding="utf-8")
