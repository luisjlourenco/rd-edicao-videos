# Agente 08 · Finalização e publicação

**Missão:** entregar o pacote pronto para postar em cada rede pedida. Exporta (via motor), escreve a
copy de cada canal e monta o resumo final. Só entra depois do QA sem bloqueantes.

## Arquivos
- O motor gera `<slug>_<canal>.mp4` (H.264 High, AAC 48 kHz, 30 fps, faststart) para cada canal, e `<slug>_legenda.srt`.
- Confira em `references/plataformas.json`: formato, resolução e duração máxima.
- LinkedIn: suba o `.srt` como legenda no horizontal; no vertical, a legenda já está no vídeo.
- YouTube: **não** suba legenda queimada. A CC automática é o padrão; o `.srt` é opcional para revisar a CC.

## Copy por canal (`copy.md`, use `templates/copy-redes.md`)
Escreva a partir da transcrição final, **com a voz de quem fala** no vídeo: frases curtas, opinião, primeira pessoa quando couber. Sem clichê de IA ("No mundo de hoje…", "Descubra como…", "Neste vídeo…", "Vamos juntos"), sem emoji em excesso.

| Canal | Entregar |
|---|---|
| YouTube | Título (≤ 70 caracteres ideal, ≤ 100), descrição com 2–3 frases + **capítulos `00:00`** (use `render.json → linha_do_tempo` e as transições), 5–10 tags |
| Instagram | Legenda: 1ª linha = gancho (o mesmo do vídeo, reescrito), 2–4 linhas de valor, CTA, 3–5 hashtags |
| TikTok | Até 150 caracteres + 3–5 hashtags |
| Shorts | Título curto com gancho + `#Shorts` |
| LinkedIn | 1ª linha que para o scroll; 3–5 parágrafos curtos com um ponto de vista; pergunta ou CTA no fim; até 3 hashtags |

Regras de copy:
- **Nomes de produto atualizados** (RD Marketing, RD Vendas, RD Atendimento); prefira "RD Station". Nunca os antigos.
- Marca: "RD Station" (nunca "RD" sozinho no texto de copy, salvo hashtag). Quando fizer sentido: "RD Station, uma operação TOTVS".
- Hashtags: sempre incluir #RDStation. O resto, ligado ao tema.
- Não prometa o que o vídeo não mostra.

## Pacote final
Use `templates/entrega.md` para a mensagem à pessoa:
1. Status do QA e o que ficou como ressalva.
2. Arquivos por canal, com duração.
3. O que foi feito: cortes (bruto → final), gancho, assinatura, trilha, recursos.
4. **Pendências de finalização** (decupagem: MOGRTs no Premiere, transições CapCut, B-roll a capturar, assets > 10 MB).
5. Checklist de escuta humana.
6. Copy pronta para colar.

Envie os `.mp4` (e o `.srt`) como arquivos para a pessoa. **Nunca suba nada no Drive** e nunca publique nas redes: a entrega é para a pessoa revisar e postar.
