"""QA de compliance: confere a entrega contra o guia. A Seção 05 é veto (bloqueante)."""
import re
from pathlib import Path

from . import marca
from .comum import REFS, carregar_json, catalogo, ffprobe, mmss_curto, run, salvar_json
from .diagnostico import medir_loudness

ASSINATURAS_VERTICAIS_OK = {"assinatura_final_vertical_curta", "assinatura_vertical_curta_1",
                            "assinatura_vertical_curta_2"}


def _sobrepoe(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def _no_tempo(a, b):
    return a["inicio"] < b["fim"] and b["inicio"] < a["fim"]


def verificar(plano, render, saida_dir):
    apont = []

    def add(nivel, secao, msg, tempo=None):
        apont.append({"nivel": nivel, "secao": secao, "mensagem": msg,
                      "tempo": mmss_curto(tempo) if tempo is not None else None})

    fmt = plano["formato"]
    plats = carregar_json(REFS / "plataformas.json")
    cat = catalogo()

    # 1) Arquivo técnico
    d = ffprobe(render["master"])
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    W, H = marca.FORMATOS[fmt]["w"], marca.FORMATOS[fmt]["h"]
    if (int(v["width"]), int(v["height"])) != (W, H):
        add("bloqueante", marca.SECOES["formatos"], f"Resolução {v['width']}x{v['height']} ≠ {W}x{H}.")
    if not a:
        add("bloqueante", marca.SECOES["nao_audio"], "Arquivo final sem áudio.")
    dur = float(d["format"]["duration"])
    for canal in plano.get("canais", []):
        lim = plats.get(canal, {}).get("dur_max_s")
        if lim and dur > lim:
            add("bloqueante", "Plataformas", f"{canal}: {dur:.0f}s acima do limite de {lim}s.")
        pf = plats.get(canal, {}).get("formato", "")
        if fmt not in pf:
            add("bloqueante", marca.SECOES["formatos"], f"Canal {canal} não usa formato {fmt}.")

    # 2) Áudio (Seção 04/05)
    ld = medir_loudness(render["master"])
    alvo = (plano.get("audio") or {}).get("lufs", marca.LUFS_ALVO)
    if ld["lufs_integrado"] is not None and abs(ld["lufs_integrado"] - alvo) > 1.5:
        add("atencao", marca.SECOES["nao_audio"], f"Loudness {ld['lufs_integrado']} LUFS (alvo {alvo}).")
    if ld["true_peak_db"] is not None and ld["true_peak_db"] > marca.TRUE_PEAK_MAX:
        add("bloqueante", marca.SECOES["nao_audio"], f"Pico {ld['true_peak_db']} dBTP: risco de estouro.")
    tr = plano.get("trilha") or {}
    if tr.get("ativo") and tr.get("asset") and cat.get(tr["asset"], {}).get("vocais"):
        add("bloqueante", marca.SECOES["som"], "Trilha com background_vocals sob a fala.")
    if tr.get("ativo") and fmt == "horizontal" and cat.get(tr["asset"], {}).get("grupo") == "trilhas_dinamicas":
        add("atencao", marca.SECOES["som"], "Trilha dinâmica no horizontal: em tutoriais/falas longas o guia "
            "indica lo-fi discreta.")
    if len(plano.get("sfx", [])) > max(3, dur / 15) and fmt == "horizontal":
        add("atencao", marca.SECOES["som"], "Muitos efeitos sonoros para YouTube: use com moderação.")

    # 3) Estrutura: abertura e assinatura
    enc = plano.get("encerramento") or {}
    papeis = [i.get("papel") for i in render["linha_do_tempo"]]
    trecho = bool(render.get("limite_s"))
    if "encerramento" not in papeis and not trecho:
        add("bloqueante", marca.SECOES["v_assinatura" if fmt == "vertical" else "yt_assinaturas"],
            "Vídeo sem assinatura final.")
    if fmt == "vertical" and enc.get("asset") not in ASSINATURAS_VERTICAIS_OK:
        nivel = "atencao" if enc.get("asset") == "assinatura_so_rd_vertical" else "bloqueante"
        add(nivel, marca.SECOES["v_assinatura"], "Vertical deve assinar 'RD Station, uma operação TOTVS' "
            "(só a marca da RD é exceção).")
    if fmt == "horizontal" and not trecho and "abertura" not in papeis and not (plano.get("abertura") or {}).get("modo") == "overlay":
        add("bloqueante", marca.SECOES["yt_assinaturas"], "YouTube sem assinatura de abertura.")
    if fmt == "horizontal" and (plano.get("legendas") or {}).get("ativo"):
        add("bloqueante", marca.SECOES["yt_legendas"], "Não queimar legenda no YouTube (usar CC automática).")
    if fmt == "vertical" and not (plano.get("legendas") or {}).get("ativo"):
        add("atencao", marca.SECOES["v_legenda"], "Vertical sem legenda: o padrão da marca prevê legenda.")

    # 4) Ritmo (Seção 05)
    for it in render["linha_do_tempo"]:
        if it["tipo"] == "seg" and it["dur"] > marca.ESTATICO_MAX_S[fmt]:
            cobertos = [b for b in plano.get("broll", []) + plano.get("mogrts", [])
                        if it["src_ini"] <= b.get("inicio", -1) <= it["src_fim"]]
            if not cobertos:
                add("atencao", marca.SECOES["nao_ritmo"], f"Trecho de {it['dur']:.1f}s sem corte, zoom ou apoio.",
                    it["saida_ini"])

    # 5) Legendas e textos (Seção 03 / 05)
    met = render.get("metricas_texto") or {}
    area = marca.AREA_SEGURA
    curtas = 0
    leg_plano = plano.get("legendas") or {}
    leg_inferior = leg_plano.get("posicao") == "inferior" or (leg_plano.get("y") or 0) > area["y1"]
    if leg_inferior and met.get("legendas"):
        add("atencao", marca.SECOES["v_area"], f"Legenda na parte inferior (y={met.get('legenda_y')}), abaixo da "
            "área segura do guia (y≤1211), por decisão de quem pediu a edição. Confira no app se a descrição "
            "do TikTok/Reels não cobre a legenda.")
    for lg in met.get("legendas", []):
        if len(lg["texto"]) > marca.LEGENDA["max_caracteres"] and " " in lg["texto"]:
            add("bloqueante", marca.SECOES["v_legenda"], f"Legenda com mais de 12 caracteres: '{lg['texto']}'.",
                lg["inicio"])
        elif len(lg["texto"]) > marca.LEGENDA["max_caracteres"]:
            add("atencao", marca.SECOES["v_legenda"], f"Palavra única com mais de 12 caracteres: '{lg['texto']}'.",
                lg["inicio"])
        if lg["fim"] - lg["inicio"] < marca.LEGENDA["min_duracao_s"] - 0.01:
            curtas += 1
        c = lg["caixa"]
        y1 = 1920 - 250 if leg_inferior else area["y1"]
        if c[0] < area["x0"] or c[2] > area["x1"] or c[1] < area["y0"] or c[3] > y1:
            add("bloqueante", marca.SECOES["v_area"], f"Legenda fora da área segura: '{lg['texto']}'.", lg["inicio"])
    if curtas:
        add("atencao", marca.SECOES["v_legenda"], f"{curtas} legenda(s) com menos de 1,4 s: a fala é mais rápida "
            "que o mínimo; ficaram até a próxima entrar, sem sobrepor.")
    for tx in met.get("textos", []):
        c = tx["caixa"]
        x1 = area["faixa_topo_x1"] if c[3] <= area["faixa_topo_y1"] else area["x1"]
        if fmt == "vertical" and (c[0] < area["x0"] or c[2] > x1 or c[1] < area["y0"] or c[3] > area["y1"]):
            add("bloqueante", marca.SECOES["v_area"], f"Texto fora da área segura: '{tx['texto']}'.", tx["inicio"])
        if marca.eh_laranja(tx.get("cor", "#FFFFFF")):
            add("bloqueante", marca.SECOES["nao_laranja"], f"Texto em laranja: '{tx['texto']}'.", tx["inicio"])
        for lg in met.get("legendas", []):
            if _no_tempo(tx, lg) and _sobrepoe(c, lg["caixa"]):
                add("bloqueante", marca.SECOES["nao_ritmo"], f"Legenda sobreposta ao texto '{tx['texto']}'.",
                    tx["inicio"])
                break
    # 5b) Copy enxuta (aprendizados do cliente, item 4): no máximo 3 linhas de copy destacada na tela,
    #     salvo lockup intencional de tela cheia ("tela_cheia": true). Na tela dividida, troque o bloco
    #     em vez de acumular linhas.
    for g in plano.get("texto_cinetico", []):
        if g.get("pecas"):
            linhas = sum(1 for k, pc in enumerate(g["pecas"]) if not (k and pc.get("junto")))
        else:
            linhas = len(g.get("linhas", []))
        if linhas > 3 and not g.get("tela_cheia"):
            add("bloqueante", marca.SECOES["v_legenda"], f"Lockup '{g.get('id', '')}' com {linhas} linhas: máximo 3. "
                "Divida em blocos que se substituem (ou marque tela_cheia se a fonte grande cobrir a tela).",
                g.get("inicio"))
    for ins in plano.get("insercoes", []):
        if ins.get("modo") == "card_texto" and len(ins.get("linhas") or []) > 3:
            add("bloqueante", marca.SECOES["v_legenda"], "Card de texto com mais de 3 linhas.", ins.get("inicio"))
    # inserções: nada de duas camadas de copy disputando a leitura, nada sobre o rosto
    for ins in met.get("insercoes", []):
        if ins["modo"] == "tela_cheia":
            continue
        c = ins["caixa"]
        if c[0] < 300 + 180 and c[2] > 780 - 180 and c[1] < 760 and c[3] > 330:
            add("atencao", marca.SECOES["v_recursos"], "Inserção na faixa do rosto (y 330–760, centro): confira na "
                "folha de contato que não cobre a cara de quem fala.", ins["inicio"])
        for lg in met.get("legendas", []):
            if _no_tempo(ins, lg) and _sobrepoe(c, lg["caixa"]):
                add("bloqueante", marca.SECOES["nao_ritmo"], "Legenda sobreposta a uma inserção.", ins["inicio"])
                break
        for tx in met.get("textos", []):
            if _no_tempo(ins, tx) and _sobrepoe(c, tx["caixa"]):
                add("bloqueante", marca.SECOES["nao_ritmo"], f"Inserção sobreposta ao texto '{tx['texto']}'.",
                    ins["inicio"])
                break
    # vídeo parado (diagnóstico): pede gancho visual nos 3 primeiros segundos e inserções nos trechos-chave
    diag_p = Path(saida_dir) / "diagnostico.json"
    perfil = (carregar_json(diag_p).get("dinamismo") or {}).get("perfil") if diag_p.exists() else None
    if perfil == "parado" and fmt == "vertical":
        segs = plano.get("segmentos", [])
        s0 = segs[0] if segs else {}
        t0 = s0.get("inicio", 0) + 3
        gancho = bool(s0.get("movimento") or s0.get("transicao_entrada")) or any(
            i.get("inicio", 99) <= t0 for i in plano.get("insercoes", []))
        if not gancho:
            add("atencao", marca.SECOES["v_gancho"], "Vídeo parado sem gancho visual nos 3 primeiros segundos: use "
                "\"movimento\": {\"tipo\": \"push_in\", \"zoom\": 1.2} no 1º segmento, uma transição ou uma inserção.")
        if not plano.get("insercoes") and not plano.get("broll"):
            add("atencao", marca.SECOES["v_recursos"], "Vídeo parado com apresentador único e nenhuma inserção/B-roll: "
                "sugira elementos na tela nos trechos-chave.")

    for tx in plano.get("textos_tela", []) + plano.get("mogrts", []):
        cor = tx.get("cor")
        if cor and marca.eh_laranja(cor):
            add("bloqueante", marca.SECOES["nao_laranja"], f"Cor laranja em '{tx.get('texto', '')}'.")

    # 6) Nomes de produto em tudo que aparece escrito
    escritos = [(t.get("texto", ""), t.get("inicio")) for t in plano.get("textos_tela", []) + plano.get("mogrts", [])]
    escritos += [(lg["texto"], lg["inicio"]) for lg in met.get("legendas", [])]
    for txt, t in escritos:
        for padrao, certo in marca.NOMES_PRODUTO:
            if re.search(padrao, txt or "", re.I):
                add("bloqueante", marca.SECOES["nao_produtos"], f"'{txt}': use {certo}.", t)
    srt = Path(render.get("legenda_srt", ""))
    if srt.exists():
        for padrao, certo in marca.NOMES_PRODUTO[:8]:
            if re.search(padrao, srt.read_text(encoding="utf-8"), re.I):
                add("bloqueante", marca.SECOES["nao_produtos"], f"Legenda .srt contém nome antigo: use {certo}.")

    # 7) Pendências do render
    for p in render.get("pendencias", []):
        nivel = "bloqueante" if "SEM" in p or "sem trilha" in p else "atencao"
        add(nivel, "Render", p)
    if render.get("limite_s"):
        add("atencao", "Render", f"Prévia de TRECHO (primeiros {render['limite_s']}s do bruto) para aprovação.")
    if render.get("previa"):
        add("atencao", "Render", "Arquivo em qualidade de PRÉVIA (render rápido). Renderize sem --previa para postar.")

    # 7b) Telas pretas no início/fim (tour do guia: "às vezes fica uma tela preta no final")
    import subprocess
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", render["master"], "-vf",
                        "blackdetect=d=0.25:pix_th=0.08", "-an", "-f", "null", "-"], capture_output=True, text=True)
    for ini, fim in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr):
        ini, fim = float(ini), float(fim)
        if ini < 0.3 or fim > dur - 0.3:
            add("bloqueante", marca.SECOES["nao_ritmo"], f"Tela preta de {fim - ini:.1f}s "
                f"{'no início' if ini < 0.3 else 'no fim'} do vídeo.", ini)

    # 7c) Escuta humana: a IA não ouve. Itens que só uma pessoa confirma.
    escuta = ["Ouvir no fone e no alto-falante do notebook: voz limpa, sem chiado, eco ou estalo nos cortes.",
              "Conferir se nenhuma fala ficou cortada no início ou no fim de um trecho.",
              "Conferir se nenhum efeito sonoro encobre uma palavra da fala."]
    if (plano.get("trilha") or {}).get("ativo"):
        escuta.append("Conferir se a trilha não compete com a voz em nenhum momento.")

    # 8) Folha de contato do resultado (para revisão visual do agente)
    contato = Path(saida_dir) / "contato_final.jpg"
    larg = 320 if fmt == "horizontal" else 180
    n = 18
    run(["ffmpeg", "-i", render["master"], "-vf",
         f"fps=1/{max(dur / n, 0.2):.3f},scale={larg}:-2,drawtext=text='%{{pts\\:hms}}':x=6:y=6:fontsize=16:"
         f"fontcolor=white:box=1:boxcolor=black@0.6,tile=6x3:padding=4:color=black", "-frames:v", "1", contato])

    bloq = [x for x in apont if x["nivel"] == "bloqueante"]
    aten = [x for x in apont if x["nivel"] == "atencao"]
    status = "reprovado" if bloq else ("aprovado_com_ressalvas" if aten else "aprovado")
    res = {"status": status, "loudness": ld, "duracao": round(dur, 2), "apontamentos": apont,
           "escuta_humana": escuta,
           "contato_final": str(contato)}
    salvar_json(res, Path(saida_dir) / "qa.json")
    L = [f"# QA de compliance — {status.upper().replace('_', ' ')}", "",
         f"- Duração: {mmss_curto(dur)} · Loudness: {ld['lufs_integrado']} LUFS · Pico: {ld['true_peak_db']} dBTP",
         f"- Bloqueantes: {len(bloq)} · Atenção: {len(aten)}", "",
         "| Nível | mm:ss | Seção do guia | Apontamento |", "|---|---|---|---|"]
    for x in bloq + aten:
        L.append(f"| {x['nivel']} | {x['tempo'] or '—'} | {x['secao']} | {x['mensagem']} |")
    L += ["", "## Escuta humana (obrigatória antes de postar)", ""] + [f"- [ ] {e}" for e in escuta]
    (Path(saida_dir) / "qa.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return res
