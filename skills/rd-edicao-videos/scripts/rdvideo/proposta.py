"""Proposta de edição para aprovação ANTES de renderizar (agente 00).

Gera proposta.md a partir de plano.json + transcricao.json + diagnostico.json, sem tocar no vídeo:
texto final (com o que sai riscado), duração aproximada, perfil do vídeo e gancho visual, lockups
(copy destacada, como vai aparecer na tela), destaques de legenda, inserções/B-roll e som.
Renderizar custa tempo e créditos: só renderize depois que a pessoa aprovar esta proposta.
"""
import re
from pathlib import Path

from .comum import caminho_asset, carregar_json, info_midia, mmss_curto


def _dur_asset(chave):
    try:
        p = caminho_asset(chave)
    except KeyError:
        return 0.0
    return info_midia(str(p))["duracao"] if p else 0.0


def _linhas_lockup(g):
    linhas = []
    for k, pc in enumerate(g.get("pecas") or []):
        papel = pc.get("papel", "base")
        txt = pc["p"]
        if papel == "serif":
            txt = f"*{txt}*"
        elif papel in ("forte", "numero"):
            txt = f"**{txt}**"
        if (pc.get("cor") or "") == "ciano" or papel == "serif":
            txt += "ᶜ"
        if k and pc.get("junto"):
            linhas[-1] += " " + txt
        else:
            linhas.append(txt)
    if not linhas:
        linhas = [" ".join(p["p"] for p in l) if isinstance(l, list) else str(l) for l in g.get("linhas", [])]
    return linhas


def gerar(saida_dir):
    d = Path(saida_dir)
    plano = carregar_json(d / "plano.json")
    transc = carregar_json(d / "transcricao.json")
    diag = carregar_json(d / "diagnostico.json") if (d / "diagnostico.json").exists() else {}
    segs = plano.get("segmentos", [])
    dentro = lambda t: any(s["inicio"] - 0.02 <= t <= s["fim"] + 0.02 for s in segs)  # noqa: E731

    dur_fala = sum((s["fim"] - s["inicio"]) / (s.get("velocidade") or 1.0) for s in segs)
    enc = plano.get("encerramento") or {}
    ab = plano.get("abertura") or {}
    dur_enc = _dur_asset(enc["asset"]) if enc.get("ativo") else 0.0
    dur_ab = _dur_asset(ab["asset"]) if ab.get("ativo") and ab.get("asset") else 0.0
    total = dur_fala + dur_enc + dur_ab
    dur_bruto = diag.get("duracao") or (transc["segmentos"][-1]["fim"] if transc.get("segmentos") else 0)

    perfil = (diag.get("dinamismo") or {}).get("perfil", "indefinido")
    s0 = segs[0] if segs else {}
    mov = s0.get("movimento")
    gancho = (f"`{mov['tipo'] if isinstance(mov, dict) else mov}` no 1º trecho" if mov else
              (f"transição `{s0['transicao_entrada']}`" if s0.get("transicao_entrada") else "nenhum"))

    L = [f"# Proposta de edição: {plano.get('titulo_trabalho') or d.name}", "",
         "> Aprovação antes de renderizar. Responda **aprova** ou diga o que muda em cada bloco.", "",
         "## Resumo", "",
         f"- **Formato / canais:** {plano.get('formato')} · {', '.join(plano.get('canais', []))}",
         f"- **Duração:** bruto {mmss_curto(dur_bruto)} → editado **~{mmss_curto(total)}** "
         f"(fala {mmss_curto(dur_fala)}" + (f" + assinatura {dur_enc:.1f}s" if dur_enc else "") +
         (f" + abertura {dur_ab:.1f}s" if dur_ab else "") + ")",
         f"- **Perfil do vídeo:** {perfil}" + (" (câmera fixa, um plano: pede gancho visual e inserções)"
                                               if perfil == "parado" else ""),
         f"- **Gancho visual nos 3 primeiros segundos:** {gancho}",
         f"- **Trilha:** {'sim, ' + str(plano['trilha'].get('volume_db')) + ' dB' if (plano.get('trilha') or {}).get('ativo') else 'sem trilha (padrão; pergunto depois das primeiras prévias)'}",
         "- **Efeitos sonoros:** " + (", ".join(
             x for x, on in (("clique de teclado nos textos animados", (plano.get("sfx_automatico") or {}).get("cinetico", True)),
                             ("brilho nas transições", (plano.get("sfx_automatico") or {}).get("transicoes", True)))
             if on) or "nenhum") + ((f" + {len(plano['sfx'])} pontuais" if plano.get("sfx") else "")),
         "", "## Texto final", "",
         "Trechos ~~riscados~~ saem na edição. Tempo = posição no bruto.", ""]
    for s in transc.get("segmentos", []):
        pal = s.get("palavras") or []
        if not pal:
            continue
        partes, buf, cortando = [], [], None
        for w in pal:
            fora = not dentro(w["i"])
            if cortando is None:
                cortando = fora
            if fora != cortando:
                partes.append((cortando, " ".join(buf)))
                buf, cortando = [], fora
            buf.append(w["p"])
        partes.append((cortando, " ".join(buf)))
        corr = (plano.get("legendas") or {}).get("correcoes") or {}

        def corrige(t):
            for errado, certo in corr.items():
                t = re.sub(rf"\b{re.escape(errado)}\b", f"{certo}", t)
            return t
        txt = " ".join(f"~~{t}~~" if c else corrige(t) for c, t in partes)
        L.append(f"- `{mmss_curto(s['inicio'])}` {txt}")

    L += ["", "## Copy destacada (texto animado nos trechos-chave)", "",
          "Máximo de 3 linhas por bloco; blocos seguidos se substituem. *itálico* = serifada, "
          "**negrito** = caixa alta forte, ᶜ = ciano.", "",
          "| # | Tempo (bruto) | Como aparece na tela | Linhas |", "|---|---|---|---|"]
    for k, g in enumerate(plano.get("texto_cinetico", []), 1):
        linhas = _linhas_lockup(g)
        alerta = " ⚠️" if len(linhas) > 3 and not g.get("tela_cheia") else ""
        L.append(f"| {k} | {mmss_curto(g['inicio'])}–{mmss_curto(g['fim'])} | {' / '.join(linhas)} | "
                 f"{len(linhas)}{alerta} |")
    if not plano.get("texto_cinetico"):
        L.append("| — | — | (nenhum) | — |")

    leg = plano.get("legendas") or {}
    L += ["", "## Legenda", "",
          f"- Posição: {leg.get('posicao', 'padrao')} · palavras em ciano: "
          f"{', '.join(leg.get('destaques', [])) or '(nenhuma)'}",
          f"- Correções de transcrição: " +
          (", ".join(f"{a} → {b}" for a, b in (leg.get("correcoes") or {}).items()) or "(nenhuma)")]

    L += ["", "## Inserções e B-roll", ""]
    for i in plano.get("insercoes", []):
        o_que = i.get("linhas") or i.get("arquivo") or i.get("asset")
        L.append(f"- `{mmss_curto(i['inicio'])}–{mmss_curto(i['fim'])}` **{i.get('modo')}**: {o_que}"
                 + (f" — {i['motivo']}" if i.get("motivo") else ""))
    for b in plano.get("broll", []):
        L.append(f"- `{mmss_curto(b['inicio'])}–{mmss_curto(b['fim'])}` B-roll a captar/enviar: "
                 f"{b.get('descricao')} ({b.get('fonte', '')})")
    if not plano.get("insercoes") and not plano.get("broll"):
        L.append("- (nenhuma)")

    trans = [f"{mmss_curto(s['inicio'])} {s['transicao_entrada']}" for s in segs if s.get("transicao_entrada")]
    if plano.get("tela_dividida"):
        trans += [f"{mmss_curto(t['inicio'])} tela dividida ({t.get('bg')})" for t in plano["tela_dividida"]]
    L += ["", "## Transições e recursos", "", "- " + (" · ".join(trans) if trans else "(nenhum)"),
          "", "## Para aprovar", "",
          "1. O texto final está certo (cortes e correções)?",
          "2. Os destaques (copy animada e palavras em ciano) são esses?",
          "3. Inserções/B-roll: aprova, troca ou tem arquivo para enviar?",
          f"4. Duração de ~{mmss_curto(total)} está boa?"]
    destino = d / "proposta.md"
    destino.write_text("\n".join(L) + "\n", encoding="utf-8")
    return destino
