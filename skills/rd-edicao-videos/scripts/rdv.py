#!/usr/bin/env python3
"""rdv — motor de pré-edição e finalização de vídeos da RD Station.

Fluxo (cada etapa grava em --saida; os agentes leem e editam o plano.json entre elas):
  rdv.py assets status                         # o que falta baixar do Drive
  rdv.py assets instalar --chave X --de ARQ    # coloca um arquivo baixado no cache
  rdv.py receber ARQ|PARTES…|LINK --saida DIR  # remonta/baixa e comprime o bruto -> DIR/bruto.mp4
  rdv.py diagnosticar BRUTO --saida DIR        # formato, áudio, enquadramento, folha de contato
  rdv.py transcrever BRUTO --saida DIR         # transcrição com minutagem por palavra
  rdv.py analisar --saida DIR --formato vertical --canais instagram,tiktok
  rdv.py proposta --saida DIR                  # PORTÃO 1: texto, destaques e duração p/ aprovar (sem render)
  rdv.py render --saida DIR --previa --trecho 30   # prévia rápida de um trecho p/ aprovação
  rdv.py render --saida DIR                    # render final
  rdv.py qa --saida DIR                        # compliance com o guia
  rdv.py decupagem --saida DIR                 # relatório para finalização
  rdv.py tudo BRUTO --formato vertical --canais instagram --saida DIR   # até a proposta (sem render)
  rdv.py tudo BRUTO ... --renderizar [--previa]                        # segue até render, QA e decupagem
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rdvideo import analise, comum, decupagem, diagnostico, entrada, proposta, qa, render, transcricao  # noqa: E402


def _dir(a):
    d = Path(a.saida)
    d.mkdir(parents=True, exist_ok=True)
    return d


def cmd_assets(a):
    if a.acao == "status":
        linhas = comum.status_assets()
        if a.json:
            print(json.dumps(linhas, ensure_ascii=False, indent=2))
            return
        print(f"Cache: {comum.assets_dir()}")
        for l in linhas:
            marca_ = "✔" if l["presente"] else ("⚠ >10MB, pedir upload" if l["excede_10mb"] else "✗ baixar")
            print(f"  {marca_:24} {l['chave']:38} {l['arquivo']}  (id {l['id_drive']})")
    elif a.acao == "instalar":
        cat = comum.catalogo()
        item = cat[a.chave]
        destino = comum.assets_dir() / item["subpasta"] / item["arquivo"]
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(a.de, destino)
        print(f"Instalado: {destino}")
        if item.get("extrair"):
            print(f"Fontes em: {comum.dir_fontes()}")


def cmd_diagnosticar(a):
    r = diagnostico.diagnosticar(a.bruto, _dir(a))
    print(json.dumps({k: v for k, v in r.items() if k != "audio"} | {"audio": {k: v for k, v in (r.get("audio") or {}).items() if k != "silencios"}}, ensure_ascii=False, indent=2))


def cmd_transcrever(a):
    d = _dir(a)
    if a.importar:
        transcricao.importar(a.importar, d)
    else:
        transcricao.transcrever(a.bruto, d, modelo=a.modelo)
    print((d / "transcricao.txt").read_text(encoding="utf-8"))


def cmd_analisar(a):
    d = _dir(a)
    tr = comum.carregar_json(d / "transcricao.json")
    dg = comum.carregar_json(d / "diagnostico.json")
    canais = [c.strip() for c in a.canais.split(",") if c.strip()]
    analise.analisar(tr, dg, a.formato, canais, d, velocidade=a.velocidade)
    print((d / "analise.md").read_text(encoding="utf-8"))


def cmd_render(a):
    d = _dir(a)
    plano = comum.carregar_json(Path(a.plano) if a.plano else d / "plano.json")
    tr = comum.carregar_json(d / "transcricao.json")
    r = render.renderizar(plano, tr, d, previa=a.previa, limite_s=a.trecho)
    print(json.dumps({k: r[k] for k in ("master", "por_canal", "duracao", "pendencias")}, ensure_ascii=False, indent=2))


def cmd_qa(a):
    d = _dir(a)
    plano = comum.carregar_json(d / "plano.json")
    r = qa.verificar(plano, comum.carregar_json(d / "render.json"), d)
    print((d / "qa.md").read_text(encoding="utf-8"))
    return 1 if r["status"] == "reprovado" else 0


def cmd_decupagem(a):
    d = _dir(a)
    p = decupagem.gerar(comum.carregar_json(d / "plano.json"), comum.carregar_json(d / "analise.json"),
                        comum.carregar_json(d / "render.json"), comum.carregar_json(d / "qa.json"), d)
    print(Path(p).read_text(encoding="utf-8"))


def cmd_receber(a):
    r = entrada.receber(a.origem, _dir(a), alvo_mb=a.alvo_mb, comprimir_sempre=not a.sem_comprimir,
                        manter_original=a.manter_original,
                        tamanho_esperado=a.tamanho_esperado)
    for e in r["etapas"]:
        print("·", e)
    o, b = r["original"], r["edicao"]
    print(f"Original: {r['arquivo_original']} · {r['tamanho_original_mb']} MB · {o.get('largura')}x{o.get('altura')} "
          f"· {o.get('fps')} fps · {comum.mmss(o['duracao'])}")
    print(f"Edição:   {r['bruto']} · {r['tamanho_bruto_mb']} MB ({r['reducao_pct']}% menor) · "
          f"{b.get('largura')}x{b.get('altura')} · {b.get('fps')} fps")
    return 0


def cmd_proposta(a):
    p = proposta.gerar(_dir(a))
    print(Path(p).read_text(encoding="utf-8"))


def cmd_tudo(a):
    d = _dir(a)
    diagnostico.diagnosticar(a.bruto, d)
    transcricao.transcrever(a.bruto, d, modelo=a.modelo)
    a.velocidade = None
    cmd_analisar(a)
    if not a.renderizar:
        # economia: nada de render antes de a pessoa aprovar texto, destaques e duração (agente 00)
        cmd_proposta(a)
        return 0
    a.plano, a.trecho = None, None
    cmd_render(a)
    rc = cmd_qa(a)
    cmd_decupagem(a)
    return rc


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("assets")
    x.add_argument("acao", choices=["status", "instalar"])
    x.add_argument("--chave")
    x.add_argument("--de")
    x.add_argument("--json", action="store_true")
    x.set_defaults(f=cmd_assets)
    x = s.add_parser("receber", help="arquivo, partes fatiadas (split/7-Zip), zip ou link compartilhado")
    x.add_argument("origem", nargs="+", help="arquivo, várias partes (ou glob 'video.mov.parte_*') ou URL")
    x.add_argument("--saida", required=True)
    x.add_argument("--alvo-mb", type=float, help="tamanho alvo da cópia de edição (padrão: qualidade CRF 20)")
    x.add_argument("--sem-comprimir", action="store_true", help="só remonta/valida, sem recodificar")
    x.add_argument("--manter-original", action="store_true", help="guarda o original remontado (usa disco)")
    x.add_argument("--tamanho-esperado", type=int, help="bytes do original (ex.: fileSize do Drive) p/ checar se chegou tudo")
    x.set_defaults(f=cmd_receber)
    x = s.add_parser("diagnosticar"); x.add_argument("bruto"); x.add_argument("--saida", required=True)
    x.set_defaults(f=cmd_diagnosticar)
    x = s.add_parser("transcrever"); x.add_argument("bruto", nargs="?"); x.add_argument("--saida", required=True)
    x.add_argument("--modelo", default="small", help="small (rápido) ou medium (mais preciso)")
    x.add_argument("--importar", help=".srt/.vtt/.json já existente")
    x.set_defaults(f=cmd_transcrever)
    for nome, fn in (("analisar", cmd_analisar), ("tudo", cmd_tudo)):
        x = s.add_parser(nome)
        if nome == "tudo":
            x.add_argument("bruto")
            x.add_argument("--modelo", default="small")
            x.add_argument("--previa", action="store_true")
            x.add_argument("--renderizar", action="store_true", help="segue até o render (depois da aprovação)")
        x.add_argument("--saida", required=True)
        x.add_argument("--formato", choices=["horizontal", "vertical"], required=True)
        x.add_argument("--canais", required=True, help="youtube,linkedin,instagram,tiktok,shorts")
        x.add_argument("--velocidade", type=float, default=None, help="força velocidade (ex.: 1.1)")
        x.set_defaults(f=fn)
    x = s.add_parser("render"); x.add_argument("--saida", required=True); x.add_argument("--plano")
    x.add_argument("--previa", action="store_true", help="render rápido em qualidade baixa")
    x.add_argument("--trecho", type=float, help="só os primeiros N segundos do bruto (aprovação)")
    x.set_defaults(f=cmd_render)
    x = s.add_parser("proposta"); x.add_argument("--saida", required=True); x.set_defaults(f=cmd_proposta)
    x = s.add_parser("qa"); x.add_argument("--saida", required=True); x.set_defaults(f=cmd_qa)
    x = s.add_parser("decupagem"); x.add_argument("--saida", required=True); x.set_defaults(f=cmd_decupagem)
    a = p.parse_args()
    sys.exit(a.f(a) or 0)


if __name__ == "__main__":
    main()
