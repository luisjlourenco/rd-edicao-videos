# `plano.json`: contrato entre os agentes e o motor

Gerado por `rdv.py analisar` e editado pelos agentes. **Todos os tempos estão no tempo do bruto**, em segundos.
O motor (`render.py`) mapeia para o tempo de saída depois dos cortes, das velocidades e das inserções.

```jsonc
{
  "versao": 1,
  "fonte": "/caminho/bruto.mp4",
  "formato": "vertical",                 // "vertical" | "horizontal"            (agente 01)
  "canais": ["instagram", "tiktok"],     // youtube|linkedin|instagram|tiktok|shorts (01)
  "titulo_trabalho": "agentes de ia",    // vira o slug dos arquivos            (01)
  "reenquadramento": {"modo": "recorte", "x_centro": 0.5, "y_centro": null}, // ou {"modo":"nenhum"} (01)

  "segmentos": [                          // ordem = ordem no vídeo final         (02; zoom: 05)
    {"id": 0, "inicio": 12.40, "fim": 15.10, "velocidade": 1.0, "zoom": 1.0}
  ],

  "abertura": {"ativo": true, "asset": "intro_16x9", "modo": "apos_gancho", "apos_segmento": 0}, // modo: apos_gancho|pre_roll|overlay (04)
  "encerramento": {"ativo": true, "asset": "assinatura_final_vertical_curta"},                    // (04)
  "transicoes": [{"apos_segmento": 3, "asset": "transicao_rapida_clique"}],                      // (04)

  "legendas": {"ativo": true, "destaques": ["MCP", "agentes"], "correcoes": {"rd vendas": "RD Vendas"}}, // (03)
  "textos_tela": [                        // vertical: queimados; horizontal: só prévia (03 estilo / 05 conteúdo)
    {"inicio": 0.0, "fim": 2.2, "texto": "Ainda atualiza|o CRM na mão?", "estilo": "gancho", "destaques": ["CRM"], "cor": "#FFFFFF"}
  ],                                      // estilo: gancho | destaque_serif | palavra_chave
                                          // opcional "posicao": topo (padrão) | centro | baixo, ou "y" em px,
                                          // para não cobrir o rosto; o QA confere sobreposição com a legenda
  "mogrts": [{"inicio": 6.1, "fim": 10.0, "template": "lower_third", "texto": "Nome · Cargo, RD Station"}], // chaves de mogrts.json (05)
  "broll":  [{"inicio": 20.0, "fim": 24.0, "descricao": "Tela animada de agente de IA", "fonte": "<link do Drive ou 'capturar: …'>"}], // (05)

  "trilha": {"ativo": true, "asset": "din_helium_2_38", "volume_db": -20, "ducking": true}, // chaves de assets-runtime.json (06)
  "sfx": [{"t": 0.05, "asset": "sfx_pop", "volume_db": -14, "motivo": "entrada do gancho"}], // t no bruto; "tempo":"saida" p/ tempo final (06)
  "audio": {"reduzir_ruido": true, "lufs": -14.0},                                           // (06)
  "cor": {"ajuste": "natural"}                                                               // (03)
}
```

## Regras
- `segmentos` não se sobrepõem no bruto. Para reordenar (gancho no início), mude a ordem da lista. `id` único.
- `velocidade` ≤ 1.15 no vertical e ≤ 1.08 no horizontal. `zoom` entre 1.0 e 1.2.
- Um `textos_tela` que cai inteiro num trecho cortado é descartado, com uma pendência no `render.json`. Um `sfx` em trecho cortado encosta no início do próximo segmento mantido. `mogrts`/`broll` em trecho cortado aparecem com minutagem "—" na decupagem: revise os tempos.
- O que o motor **não** renderiza: `mogrts` (Premiere), `broll` e templates CapCut. Eles vão para a `decupagem.md`.
- Legendas no horizontal são ignoradas (Seção 02). O `.srt` é sempre gerado.
