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
    {"id": 0, "inicio": 12.40, "fim": 15.10, "velocidade": 1.0, "zoom": 1.0,
     "movimento": {"tipo": "push_in", "zoom": 1.2, "foco_y": 0.36}}
  ],                                      // movimento (05): push_in | push_out = zoom lento ao longo do trecho
                                          //   (gancho de vídeo parado: push_in 1.2 no 1º segmento; sutil 1.06–1.08
                                          //   nos planos abertos) | zoom_rapido (0,3 s; brusco, só se pedirem)

  "abertura": {"ativo": true, "asset": "intro_16x9", "modo": "apos_gancho", "apos_segmento": 0}, // modo: apos_gancho|pre_roll|overlay (04)
  "encerramento": {"ativo": true, "asset": "assinatura_final_vertical_curta"},                    // (04)
  "transicoes": [{"apos_segmento": 3, "asset": "transicao_rapida_clique"}],                      // (04) clipe inserido
  // nos segmentos: "transicao_entrada": "flash" | "brilho_azul" | "zoom_shake" | "deslize_azul"
  // = templates CapCut 01/03/04/05 reproduzidos no 1º instante do trecho (não muda a duração) (04/06)

  "legendas": {"ativo": true, "destaques": ["MCP", "agentes"], "correcoes": {"rd vendas": "RD Vendas"},
               "posicao": "padrao"},     // (03) "padrao" (y=1200, guia) | "inferior" (y=1480, a pedido; QA sinaliza) | "y": px
  "texto_cinetico": [                     // vertical · template CapCut "07 · Animação texto modelos [RD]" (03)
    {"id": "gancho", "inicio": 1.14, "fim": 4.82, "y": 700,      // tempos no bruto; y = topo do bloco (px)
     "linhas": [[{"p": "Você já reparou", "papel": "base"}],
                [{"p": "FERRAMENTA", "papel": "forte"}],
                [{"p": "nas empresas?", "papel": "serif"}]]}
  ],                                      // papel: base (TOTVS Bold 74) | medio | forte (ExtraBold 150) | serif (DM Serif Italic ciano 128) | numero
                                          // cada peça entra no instante em que a palavra é falada (casada na transcrição;
                                          // "fala" ajusta o casamento, "t" força o tempo); "cor": ciano|branco|#hex.
                                          // A legenda some enquanto o bloco está na tela (ele já é a legenda).
  // Formato preferido: LOCKUP (fiel ao template 07) — um por trecho-chave, vive o tempo do corte:
  // {"id": "produto", "inicio": 83.7, "fim": 86.64,
  //  "pecas": [{"p": "O", "papel": "base", "u": 22},
  //            {"p": "Marketing", "papel": "serif", "u": 38, "junto": true, "de": "dir"},
  //            {"p": "CONTÍNUO", "papel": "forte", "u": 32, "fala": "Continuo"},
  //            {"p": "vem para", "papel": "base", "u": 19},
  //            {"p": "resolver isso", "papel": "base", "u": 19}]}
  // u = tamanho em unidades do CapCut (template: conectivo 17–21, forte 22–34, serif 28–41, número 55);
  // junto = mesma linha da peça anterior (alinhada pela linha de base); todas as linhas centradas em x (padrão 540);
  // ancora_y = base do bloco (padrão 1197); empilhamento automático, ritmo tipográfico e folga mínima de 20 px;
  // de = esq | dir | baixo (direção do deslize). Segmento-chave: "zoom": 1.5, "y_centro": 0.40 (close no rosto).
  // As peças devem conter TODA a fala do intervalo: a legenda só some para as palavras que estão na tela.
  // "centro_y": y do centro do bloco (alternativa a ancora_y). Na tela dividida o motor centraliza sozinho
  // no quadrante de cima. "tela_cheia": true no lockup libera mais de 3 linhas (fonte grande cobrindo a tela). Sem isso, o QA
  // bloqueia lockup com mais de 3 linhas: divida em blocos seguidos que se substituem.
  "insercoes": [                          // (05) elementos na tela sobre o apresentador (renderizados pelo motor)
    {"modo": "card_texto", "inicio": 20.0, "fim": 22.5, "linhas": ["3 times", "[1 visão do cliente]"],
     "rotulo": "RD STATION", "y": 1000, "tamanho": 64, "motivo": "número-chave"},     // [ ] = ciano; máx. 3 linhas
    {"modo": "cartao", "inicio": 30.0, "fim": 32.5, "asset": "<chave>" , "largura": 620, "x": 540, "y": 1000},
                                          // ou "arquivo": caminho de imagem/vídeo enviado; cantos arredondados + pop
    {"modo": "tela_cheia", "inicio": 40.0, "fim": 41.8, "arquivo": "<b-roll.mp4>"}   // cobre o quadro, voz continua
  ],
  "tela_dividida": [{"inicio": 14.12, "fim": 17.86, "bg": "bg_rd_10_animado", "y_corte": 80}], // (03) metade de cima BG oficial, de baixo o apresentador
  "sfx_automatico": {"cinetico": true, "volume_cinetico_db": -38, "transicoes": true, "volume_transicao_db": -38}, // clique por palavra / brilho por transição (06); padrão: todos ligados
  "textos_tela": [                        // vertical: queimados; horizontal: só prévia (03 estilo / 05 conteúdo)
    {"inicio": 0.0, "fim": 2.2, "texto": "Ainda atualiza|o CRM na mão?", "estilo": "gancho", "destaques": ["CRM"], "cor": "#FFFFFF"}
  ],                                      // estilo: gancho | destaque_serif | palavra_chave
                                          // opcional "posicao": topo (padrão) | centro | baixo, ou "y" em px,
                                          // para não cobrir o rosto; o QA confere sobreposição com a legenda
  "mogrts": [{"inicio": 6.1, "fim": 10.0, "template": "lower_third", "texto": "Nome · Cargo, RD Station"}], // chaves de mogrts.json (05)
  "broll":  [{"inicio": 20.0, "fim": 24.0, "descricao": "Tela animada de agente de IA", "fonte": "<link do Drive ou 'capturar: …'>"}], // (05)

  "trilha": {"ativo": false, "asset": "din_helium_2_38", "volume_db": -41.6, "ducking": true}, // (06) desligada por padrão; ligar só se a pessoa pedir após as prévias
  "sfx": [{"t": 0.05, "asset": "sfx_pop", "volume_db": -14, "motivo": "entrada do gancho"}], // t no bruto; "tempo":"saida" p/ tempo final (06)
  "audio": {"reduzir_ruido": true, "lufs": -14.0},                                           // (06)
  "cor": {"ajuste": "natural"}                                                               // (03)
}
```

## Regras
- `segmentos` não se sobrepõem no bruto. Para reordenar (gancho no início), mude a ordem da lista. `id` único.
- `velocidade` ≤ 1.15 no vertical e ≤ 1.08 no horizontal. `zoom` entre 1.0 e 1.3 (o template 07 usa punch-in de 1,2 a 1,5).
- Um `textos_tela` que cai inteiro num trecho cortado é descartado, com uma pendência no `render.json`. Um `sfx` em trecho cortado encosta no início do próximo segmento mantido. `mogrts`/`broll` em trecho cortado aparecem com minutagem "—" na decupagem: revise os tempos.
- Templates CapCut: o motor reproduz o texto animado (07), as transições (01/03/04/05) e a tela dividida a partir das especificações extraídas dos próprios templates; os demais vão para a decupagem.
- O que o motor **não** renderiza: `mogrts` (Premiere), `broll` e templates CapCut sem equivalente. Eles vão para a `decupagem.md`.
- Legendas no horizontal são ignoradas (Seção 02). O `.srt` é sempre gerado.
