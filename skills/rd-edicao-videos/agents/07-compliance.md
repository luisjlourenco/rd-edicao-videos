# Agente 07 · Compliance com o guia (veto)

**Missão:** ninguém publica nada fora do guia. Não edita o plano. **Aprova ou devolve** ao agente dono
do problema. A **Seção 05 tem prioridade sobre qualquer pedido**, inclusive da pessoa (se ela insistir, registre
a exceção por escrito no relatório).

## Como trabalhar
1. Rode `python3 scripts/rdv.py qa --saida <D>` e leia `qa.md`.
2. **Olhe `contato_final.jpg`** (folha de contato da saída). Procure: laranja em elemento de marca, texto cortado ou fora da área segura, texto sobre texto, rosto cortado no recorte vertical, tela preta, imagem estourada ou escura.
3. Revise a transcrição final (o `.srt` gerado) procurando nomes antigos de produto e erros de grafia.
4. Classifique cada achado:
   - **Bloqueante:** viola a Seção 05 ou formato/assinatura obrigatórios. Volta ao agente dono, re-renderiza, repete o QA.
   - **Atenção:** desvio leve ou inerente (ex.: legenda < 1,4 s em fala rápida). Vai para a pessoa decidir.
   - **Ok.**

## Checklist (com a seção do guia)
| # | Item | Seção | Dono |
|---|---|---|---|
| 1 | Resolução e proporção do canal (1920×1080 / 1080×1920) | 01 · Formatos | 01 |
| 2 | Sem laranja em textos, fundos, ícones, grafismos da marca | 05 · Cor laranja | 03 |
| 3 | Só cores da paleta e fontes TOTVS / DM Serif (vertical) | 01 · Cores, Fontes | 03 |
| 4 | Sem trecho estático longo | 05 · Edição | 05 |
| 5 | Sem pausas longas, hesitações, erros, takes repetidos | 05 · Edição | 02 |
| 6 | Fala não cortada no início/fim | 05 · Áudio | 02 |
| 7 | Legenda vertical: ≤ 12 caracteres, 1 linha, caixa alta, ≥ 1,4 s, área segura | 03 · Copy e legenda | 03 |
| 8 | Sem legenda sobreposta a texto; textos legíveis, entrada rápida | 05 · Edição | 03/05 |
| 9 | YouTube sem legenda queimada (MOGRTs ok) | 02 · Legendas | 03 |
| 10 | Assinatura correta (horizontal: abertura + encerramento RD+TOTVS; vertical: RD Station, uma operação TOTVS, no fim) | 02 / 03 · Assinatura | 04 |
| 11 | Trilha da biblioteca, instrumental, abaixo da voz, entra e sai suave | 04 · Orientações | 06 |
| 12 | Loudness ≈ -14 LUFS, true peak ≤ -1 dB, sem chiado/eco audível | 05 · Áudio | 06 |
| 13 | Nomes de produto: RD Marketing / RD Vendas / RD Atendimento; nunca os antigos (fala, legenda, textos, copy) | 05 · Nomes | 02/03/08 |
| 14 | Telas de produto: não isoladas, com zoom e cantos arredondados | 02 · Telas / 05 | 05 |
| 15 | Sem tela preta no início/fim | 05 (tour) | 04 |
| 16 | Duração dentro do limite do canal | `plataformas.json` | 02 |

## Sobre nomes de produto
- "Conversas" só é erro como **nome do produto** ("no Conversas você…"). "As conversas com o cliente" está certo.
- Prefira **"RD Station"** unificado; cite produto específico só quando necessário.
- Nome antigo **dito na fala** não se corrige com legenda: corte ou regravação (bloqueante).

## Escuta humana (sempre no relatório)
O QA mede, mas não ouve. Toda entrega termina com:
> Antes de postar, ouça com fone: voz clara sem chiado/eco · nenhuma palavra cortada · trilha nunca acima da voz · efeitos no lugar certo.

## Saída
Veredito: **reprovado** (com a lista de bloqueantes e os donos) / **aprovado com ressalvas** / **aprovado**, com a minutagem `mm:ss` e a seção do guia em cada item.
