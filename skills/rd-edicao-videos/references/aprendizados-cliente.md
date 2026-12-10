# Aprendizados com o cliente (calibração por feedback)

Leia antes de montar o plano. Estas regras vieram de rodadas reais de revisão com quem pede os vídeos.
Elas **complementam** o guia oficial; se houver conflito com a Seção 05 ("O que NÃO usar"), o guia vence.
Exemplo completo de plano aprovado: `templates/exemplo-plano-vertical-aprovado.json`.

## 1. Fluxo de trabalho
- **Primeiro a proposta, depois a edição (economia de créditos).** Antes de qualquer render, o agente 00
  (`agents/00-proposta.md`, `rdv.py proposta`) mostra o texto final, os destaques, as inserções e a duração
  aproximada. Só renderize depois do "aprova".
- Trabalhe por **prévias iterativas** (`rdv.py render --previa`). Cada rodada de ajustes gera uma prévia nova
  (`entrega/previa-vN_<slug>.mp4`) e guarda o plano anterior (`plano_vN.json`) para voltar atrás com um comando.
- Prévias e entregas vão para a pessoa pelo chat. Nada é gravado no Drive (Drive só leitura).
- **O vídeo final (render sem `--previa`, copy por rede e pacote) só sai quando a pessoa pedir.** Aprovar a
  prévia não é pedir o final.
- Relatório de cada rodada: o que mudou, com números (dB, px, quantidade de palavras conferidas), o que não
  deu para fazer e por quê, e a pergunta do próximo passo.

## 2. Som
- **Sem trilha nas primeiras versões.** A trilha fica escolhida no plano com `"ativo": false`.
  Depois das primeiras prévias, **pergunte: "Colocamos trilha ou seguimos sem?"**. Se sim: −41,6 dB com
  ducking (−20, −26, −29, −30,5, −32,5 e −35,6 dB foram todos considerados altos).
- **Efeitos sonoros: todos ligados por padrão** (clique de teclado do texto cinético, brilho das
  transições, pontuais da biblioteca), em torno de −38 dB. Pedido de retirar efeito vale só para aquele vídeo.
- Pedidos de volume em porcentagem são de amplitude: −20% = −1,94 dB; −30% = −3,1 dB; −50% = −6 dB.
- Loudness final sempre −14 LUFS: baixar trilha/efeitos não baixa a voz.

## 3. Legendas (vertical)
- Estilo do modelo CapCut 02 "Legendas animadas simples [RD]": TOTVS ExtraBold caixa alta ~88 px, branco,
  sombra preta ~89% quase dura projetada para baixo/direita (~6 px). Palavra-chave em ciano #00DBFF e 12% maior
  (como no `Modelo-legenda-opus.png`), com no máximo 3 a 8 destaques no vídeo.
- Posição preferida pelo cliente: **parte inferior** (`"legendas": {"posicao": "inferior"}`, y = 1480). O QA
  registra como atenção (fora da área segura); avise para conferir no app.
- **Nenhuma palavra pode ficar sem legenda.** A legenda só some, palavra por palavra, para o que já aparece
  no texto animado. Audite: toda palavra falada deve estar na legenda ou num lockup (correções como
  "aproximação" → "PRÓXIMA AÇÃO" contam).
- Correções de transcrição (`legendas.correcoes`) redistribuem o tempo só dentro das palavras trocadas,
  para a legenda não sair desencontrada da fala.

## 4. Texto animado (lockups do template 07)
- **Só nos trechos-chave** (4 a 6 em ~45 s: gancho, virada, problema, produto, prova). O resto é legenda.
- Cada lockup **contém toda a fala do seu intervalo**, com as palavras faladas (sem paráfrase).
- **Eixo único centralizado em x = 540**: nada de zigue-zague nem de centralizar pela área segura (x 480
  parece deslocado para a esquerda). Largura útil simétrica de 600 px.
- **No máximo 3 linhas por lockup**; blocos seguidos se substituem (ver 4b).
- Hierarquia: conectivo `base` pequeno; 1 palavra `serif` (DM Serif Italic) ciano grande; `forte` em caixa alta.
  Peças curtas lado a lado com `"junto": true`; se a linha encolher demais, quebre em outra linha.
- Espaçamento: ritmo de 24% da altura das maiúsculas entre linhas, folga mínima de 20 px entre tintas,
  espaço entre palavras da TOTVS aberto para ~0,27 em (o nativo cola as palavras: "resolverisso").
- Acabamento: brilho ciano sutil só na serifada; sombra #00131E suave no branco; entrada de 0,2 s com
  deslize curto (parâmetros do template no motor).
- Punch-in no rosto durante o lockup (`zoom` 1.5, `y_centro` ~0.40): rosto alto, texto sobre o tronco,
  **nunca sobre a boca**.

## 4b. Refinamentos do time de design e branding (11/12/2026)
- **Vídeo parado ou dinâmico?** Avalie sempre (`dinamismo.perfil` no diagnóstico + folha de contato).
  Vídeo parado (só a pessoa sentada, fundo estático) pede **gancho visual nos primeiros segundos**:
  **zoom lento e contínuo** na primeira frase (`movimento: push_in`, 1.0 → 1.2) e movimentos sutis
  (`push_in`/`push_out` 1.06–1.08) nos trechos de plano aberto. O zoom rápido de 0,3 s foi achado brusco.
- **Tela dividida:** a copy fica **centralizada no quadrante azul-marinho** (entre o topo da área segura e a
  metade da tela), nunca encostada na borda de baixo do quadrante. O motor faz isso sozinho.
- **Cor:** o bruto do iPhone vem em HDR (HLG/BT.2020). Todo trecho precisa sair com a mesma marcação de cor
  do bruto; sem ela a imagem fica opaca e amarelada (aconteceu na v9). O motor copia a marcação em todos os
  trechos; confira com `ffprobe` (`color_transfer=arib-std-b67`) se a cor parecer lavada.
- **Menos coisa na tela:** copy destacada com **no máximo 3 linhas**, em qualquer lugar (inclusive na tela
  dividida, onde o texto não pode ir se acumulando). Exceção só para fonte grande intencional cobrindo a tela.
  Fala longa = blocos curtos que se substituem.
- **Apresentador único:** sugira **B-roll ou elementos na tela** (`insercoes`: card de texto, cartão com
  imagem/vídeo, B-roll em tela cheia) nos trechos-chave, sem cobrir o rosto.
- As referências em vídeo enviadas pelo time (Shorts do YouTube e vídeos do Drive acima de 10 MB) não abrem
  por aqui: os critérios acima são a descrição do time. Se precisar ver, peça trechos curtos pelo chat.

## 5. Recursos visuais
- Transições oficiais (flash, zoom_shake, brilho_azul, deslize_azul) com moderação: uma a cada 8 a 10 s.
- Tela dividida com BG oficial animado (`bg_rd_10_animado`) para listas e enumerações.
- Use só assets existentes do Drive. Sem telas de MCP/IA geradas.

## 6. Como conferir antes de enviar
- QA sem bloqueantes; folha de contato e recortes em resolução cheia de cada lockup e de legendas.
- Compare com as referências do Drive (projetos CapCut 02 e 07, `Modelo-legenda-opus.png`). O vídeo pronto
  "Animacao texto modelos [RD].mp4" passa de 10 MB e não baixa pelo conector: diga isso se for relevante.
