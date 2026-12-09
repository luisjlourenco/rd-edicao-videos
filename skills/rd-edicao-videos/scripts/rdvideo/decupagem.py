"""Decupagem para finalização: tudo o que foi feito e o que falta, em minutagem do vídeo final."""
from pathlib import Path

from .comum import REFS, carregar_json, catalogo, mmss_curto


def _link(asset_id):
    return f"https://drive.google.com/file/d/{asset_id}/view"


def gerar(plano, analise, render, qa, saida_dir):
    from .render import Linha
    linha = Linha()
    linha.itens = render["linha_do_tempo"]
    linha.t = render["duracao"]
    cat = catalogo()
    mog = carregar_json(REFS / "mogrts.json")
    L = [f"# Decupagem — {plano.get('titulo_trabalho') or render['slug']}", "",
         f"- **Formato:** {plano['formato']} ({render['largura']}×{render['altura']}) · **Canais:** "
         f"{', '.join(plano.get('canais', []))}",
         f"- **Duração:** bruto {mmss_curto(analise.get('duracao_bruto', 0))} → final {mmss_curto(render['duracao'])}",
         f"- **QA:** {qa['status'].replace('_', ' ')} · loudness {qa['loudness']['lufs_integrado']} LUFS",
         f"- **Arquivo mestre:** `{Path(render['master']).name}`", ""]

    L += ["## 1. Linha do tempo", "", "| Final | Bruto | Item | Ajuste |", "|---|---|---|---|"]
    for it in render["linha_do_tempo"]:
        if it["tipo"] == "seg":
            aj = []
            if it.get("zoom", 1) != 1:
                aj.append(f"zoom {it['zoom']}x")
            if it.get("vel", 1) != 1:
                aj.append(f"{it['vel']}x")
            L.append(f"| {mmss_curto(it['saida_ini'])} | {mmss_curto(it['src_ini'])}–{mmss_curto(it['src_fim'])} | "
                     f"fala | {', '.join(aj) or '—'} |")
        else:
            a = cat.get(it["asset"], {})
            L.append(f"| {mmss_curto(it['saida_ini'])} | — | **{it['papel']}**: [`{a.get('arquivo', it['asset'])}`]"
                     f"({_link(a['id']) if a else ''}) | {it['dur']:.1f}s |")

    cortes = [f for f in analise.get("frases", []) if f.get("remover")]
    if cortes:
        L += ["", "## 2. O que foi cortado do bruto", ""]
        for f in cortes:
            L.append(f"- `{mmss_curto(f['inicio'])}` {f['texto']} — _{f['motivo']}_")

    if plano.get("mogrts"):
        L += ["", "## 3. MOGRTs para aplicar no Premiere (finalização)", "",
              "| Final | Template | Texto | Arquivo |", "|---|---|---|---|"]
        for m in plano["mogrts"]:
            t = linha.para_saida(m["inicio"], "proximo")
            info = mog.get(m["template"], {})
            L.append(f"| {mmss_curto(t) if t is not None else '—'} | {info.get('nome', m['template'])} | "
                     f"{m.get('texto', '')} | [`{info.get('arquivo', '?')}`]({info.get('link', '')}) |")

    if plano.get("textos_tela"):
        L += ["", "## 4. Textos na tela (já aplicados)", "", "| Final | Estilo | Texto |", "|---|---|---|"]
        for t in render.get("metricas_texto", {}).get("textos", []):
            L.append(f"| {mmss_curto(t['inicio'])} | {t['estilo']} | {t['texto']} |")

    if plano.get("broll"):
        L += ["", "## 5. B-roll, telas e imagens para inserir", "", "| Final | O quê | Fonte sugerida |", "|---|---|---|"]
        for b in plano["broll"]:
            t = linha.para_saida(b["inicio"], "proximo")
            L.append(f"| {mmss_curto(t) if t is not None else '—'} | {b.get('descricao', '')} | {b.get('fonte', '')} |")

    L += ["", "## 6. Som", ""]
    tr = plano.get("trilha") or {}
    if tr.get("ativo") and tr.get("asset") in cat:
        a = cat[tr["asset"]]
        L.append(f"- Trilha: [`{a['arquivo']}`]({_link(a['id'])}) a {tr.get('volume_db')} dB com ducking sob a voz.")
    for s in plano.get("sfx", []):
        a = cat.get(s["asset"], {})
        t = linha.para_saida(s["t"], "proximo")
        L.append(f"- `{mmss_curto(t) if t is not None else '—'}` efeito [`{a.get('arquivo', s['asset'])}`]"
                 f"({_link(a['id']) if a else ''}) — {s.get('motivo', '')}")

    pend = [x for x in qa["apontamentos"]]
    L += ["", "## 7. Pendências e apontamentos do QA", ""]
    L += [f"- **{x['nivel']}** {('`' + x['tempo'] + '` ') if x['tempo'] else ''}{x['mensagem']} _({x['secao']})_"
          for x in pend] or ["- Nenhum."]
    Path(saida_dir, "decupagem.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return str(Path(saida_dir, "decupagem.md"))
