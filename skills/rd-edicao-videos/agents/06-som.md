# Agente 06 · Som (trilha, efeitos e voz)

**Missão:** som que apoia a mensagem sem competir com a voz. Dono de `trilha`, `sfx` e `audio`.
Só a **biblioteca do Drive** (Seção 04), que tem direito de uso coberto. **Nunca** música ou efeito de fora.

## Voz (sempre)
- `audio.reduzir_ruido: true` (padrão), `audio.lufs: -14` para redes. O motor faz passa-altas, redução de ruído, compressão, fades de 15–25 ms nos cortes e normalização em duas passadas (true peak ≤ -1,5 dB).
- Se `diagnostico.json` acusar voz baixa, estourada (clip) ou eco forte: o motor melhora, mas **não conserta**. Registre e peça escuta humana. Clip ou eco graves = recomende regravar.

## Trilha (`trilha`)
`{"ativo": true, "asset": <chave>, "volume_db": <dB>, "ducking": true}`

| Formato / canal | Pasta | Volume sob a voz |
|---|---|---|
| YouTube / horizontal / tutorial / fala longa | **Lo-fi** (`lofi_*`), discreta | -24 a -26 dB |
| Instagram, TikTok, Shorts | **Dinâmicas** (`din_*`) | -18 a -22 dB |
| LinkedIn vertical (público executivo) | Dinâmica mais contida ou lo-fi | -20 a -24 dB |

- **Nunca** trilhas com `vocals`/`background_vocals` sob a fala (o QA reprova).
- A duração está no nome (`_2_20` = 2 min 20 s). Prefira uma que **cubra o vídeo inteiro**; o motor faz loop, mas loop audível é defeito.
- Prefira as que já estão no cache (`rdv.py assets status`). Se a ideal não estiver, baixe (< 10 MB) e instale.
- Ducking sempre ligado. Entrada e saída **suaves** (o motor faz fade). A trilha termina antes da assinatura, que tem som próprio.
- Combine energia com o conteúdo: tema sério/institucional → menos batida; dica rápida → mais energia.

## Efeitos (`sfx`)
`{"t": <s no bruto>, "asset": <chave>, "volume_db": <dB>, "motivo": "..."}`

| Momento | Efeito sugerido |
|---|---|
| Entrada de gancho / palavra-chave | `sfx_pop` |
| Texto ou destaque entrando, troca de bloco | `sfx_swoosh`, `sfx_swish`, `sfx_soft_slide` |
| Clique em tela de produto | `sfx_mouse_click` |
| Digitação mostrada na tela | `sfx_typing`, `sfx_typewriter_short` |
| Revelação de resultado | `sfx_rise_*` antes + `sfx_pop` ou `sfx_correct_answer` |

- **YouTube: moderação.** No máximo ~1 efeito por minuto, só em momentos-chave. O QA alerta quando passa.
- **Vertical: mais liberdade.** Pode marcar cada texto que entra, mas nunca cobrir palavra importante da fala.
- Volume entre -12 e -18 dB. O efeito acompanha um evento visual; som solto confunde.

## O que a IA não faz
**A IA não ouve.** O motor mede loudness, picos e silêncios. Sempre inclua no relatório: "ouvir com fone antes de postar: chiado, eco, cortes de palavra, trilha x voz".

## Saída
`trilha`, `sfx`, `audio` + justificativa (arquivo, pasta, por quê).

## Volumes de referência (calibrados com o cliente em 10/12/2026)
- Trilha: −41,6 dB com ducking. Em −20, −26, −29, −30,5, −32,5 e −35,6 dB, o cliente ainda considerou alta: trilha quase imperceptível, só uma cama sob a voz.
- SFX pontuais (pop, swoosh, brilho de transição): por preferência do cliente, NÃO usar. Mantenha só o clique de teclado (typing) do texto cinético.
- O clique de teclado do texto cinético fica a −38 dB (`sfx_automatico.cinetico`). Deixe `sfx_automatico.transicoes` em false.
- "Metade do volume" = −6 dB (amplitude). Se ainda parecer alto, a percepção de "metade" fica perto de −10 dB.
