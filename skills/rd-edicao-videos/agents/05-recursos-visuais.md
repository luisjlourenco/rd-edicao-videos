# Agente 05 · Recursos visuais, produto e ilustração

**Missão:** tirar o vídeo do estático e mostrar o que está sendo dito. Dono de `mogrts`, `broll`, do
**conteúdo** de `textos_tela` (texto e tempo; o estilo é do agente 03) e do ajuste fino de `segmentos[].zoom`.
Decide **se entra ilustração, imagem ou tela de produto**.

Seção 05: **nada de trecho longo estático** (o QA mede: > 8 s no horizontal, > 4 s no vertical sem mudança
de zoom, texto, MOGRT ou B-roll).

## 1. Decisão: entra imagem de produto ou ilustração?
Percorra a transcrição e, para cada momento, pergunte:

| A fala… | Recurso |
|---|---|
| Explica uma função, um fluxo ou um resultado no produto | **Tela de produto**, mas no formato certo (abaixo) |
| Fala de IA trabalhando, agentes, integrações, MCP | **Telas animadas, IA e MCP** da biblioteca (preferência da marca) |
| Cita um dado, número, notícia ou prova | Print **feito no celular** (vertical) ou MOGRT de destaque (horizontal) |
| Traz um conceito-chave, uma frase de efeito | Texto na tela / MOGRT de frase |
| Faz uma lista ou um passo a passo | `topicos_esquerda` (horizontal) / `destaque_serif` em sequência (vertical) |
| É opinião, história, bastidor | Rosto em primeiro plano: zoom e cortes bastam |

**Regras de produto (Seção 02 · Telas de produtos, Seção 05):**
- **Não mostre telas de cada produto isoladas.** Prefira os **Agentes de IA** conectando os produtos numa tarefa, a personalização e as integrações via **MCP**.
- Quando uma tela aparecer: **zoom na função explicada**, recorte simplificado, **cantos arredondados**. Nunca a tela inteira cheia de colunas.
- Fonte: [Telas animadas, IA e MCP](https://drive.google.com/drive/folders/1OCeJjSNJit5eo1URlX9MDNYnodQP6OS1), com subpastas RD Marketing, RD Vendas, RD Atendimento, RD Station (Geral) e HTMLs. Liste a pasta com `search_files` e cite o **arquivo real**. Se não houver tela adequada, **não invente**: registre em `broll` o que precisa ser capturado ("gravar tela X no celular, recorte da área Y").
- Sem telas MCP/IA disponíveis para o tema: use **só os assets existentes** (BGs, MOGRTs, textos, zoom). Não crie ilustração com IA generativa nem use banco de imagens externo.

## 2. Horizontal: MOGRTs (`references/mogrts.json`)
`mogrts: [{"inicio", "fim", "template": <chave>, "texto": "..."}]`, tempos do bruto. Os MOGRTs são aplicados no Premiere (a decupagem lista arquivo + link + texto). O motor marca a posição.

- **`lower_third` é obrigatório** na primeira aparição de cada pessoa que fala (nome · cargo, empresa). Se não souber o nome e o cargo, pergunte.
- 1 recurso visual (MOGRT, B-roll ou tela) a cada **20–40 s**. Mais que isso polui (o guia pede moderação no YouTube).
- Escolha pelo **"Quando usar"** do guia: frase de impacto → `frase_centro_destaque`; síntese de bloco → `destaque_frase_forma_3d_moldura`; capítulo → `titulo_forma_3d`; explicação curta → `texto_lateral_esquerda/direita` (lado oposto ao apresentador, veja a folha de contato); pergunta → `frase_longa_box_centro`.
- Textos **curtos, caixa alta quando o template pede**, legíveis no celular (tudo grande no YouTube).
- CTA de inscrição: `inscreva_se` perto do fim, antes da assinatura final.
- BGs horizontais: `Fundo-texturas-BG-RD-Station-1..14`, para telas de produto e MOGRTs de tela cheia.

## 3. Vertical: textos, zoom e B-roll

### 3a. Gancho visual e movimento (vídeo PARADO: obrigatório)
Vídeo parado (`diagnostico.json → dinamismo.perfil = "parado"`: apresentador sentado, câmera fixa, fundo
estático) precisa de **movimento na imagem, sobretudo no início**. Preferência do cliente (11/12/2026):
**zoom lento e contínuo**, não um "soco" rápido.
- **1º segmento (gancho):** `"zoom": 1.0` + `"movimento": {"tipo": "push_in", "zoom": 1.2}`: a câmera aproxima
  devagar ao longo de toda a primeira frase.
- **Trechos de plano aberto** (zoom 1.0, sem lockup): movimento sutil para a imagem não ficar parada,
  `push_in` ou `push_out` entre 1.06 e 1.08, alternando.
- Trechos com lockup mantêm o punch-in fixo (zoom 1.5) do template 07.
- `zoom_rapido` (aproximação em 0,3 s) existe, mas foi considerado brusco: só use se a pessoa pedir.
- `foco_y` (padrão 0,36) é a altura do rosto no quadro: o zoom fecha nele.

### 3c. Copy enxuta: no máximo 3 linhas na tela
- **Toda copy destacada (lockup, card de texto, texto na tela) ocupa no máximo 3 linhas.** Treine o olhar:
  menos coisa na tela. A exceção é intencional: fonte grande cobrindo a tela inteira (`"tela_cheia": true` no lockup).
- Fala longa num trecho-chave? **Divida em blocos que se substituem** (ex.: "mas nos times de" → "*marketing, /
  vendas / e atendimento*" → "**QUE NÃO / SE FALAM**"), nunca um bloco que cresce até 5 ou 6 linhas.
  Isso vale também na tela dividida.
- O QA bloqueia lockup ou card com mais de 3 linhas.

### 3d. Inserções na tela e B-roll (vídeo de apresentador único: sugira sempre)
Nos trechos-chave, quebre o "só uma pessoa falando" com elementos na tela (`insercoes`, ver `references/plano-schema.md`):
- **`card_texto`**: cartão da marca (azul-marinho, TOTVS branca, destaque em ciano) para número, lista curta,
  nome de produto ou conceito. Até 3 linhas. Ex.: `["3 times", "[1 visão do cliente]"]`.
- **`cartao`**: imagem ou vídeo em cartão de cantos arredondados com sombra e entrada em "pop": tela simplificada
  de produto (biblioteca "Telas animadas, IA e MCP"), print, logo, foto enviada.
- **`tela_cheia`**: B-roll cobrindo o quadro (a voz continua), 1 a 2 s, para ilustrar a fala.
- Posição: **nunca sobre o rosto**. Use o espaço livre (topo lateral ou tronco, y 900–1200) e não dispute com
  lockup nem legenda no mesmo instante (o QA mede).
- Ritmo: 2 a 4 inserções em ~45 s, nos trechos-chave que não têm lockup. Uma ideia por inserção, 1,5 a 3 s.
- Só assets existentes no Drive ou arquivos enviados por quem pediu. Sem asset: registre em `broll` como
  "B-roll a captar/enviar", com a descrição, para a pessoa aprovar na proposta (agente 00).
- **Gancho** (`estilo: gancho`) de 0 a ~2,5 s, com a pergunta ou provocação que o agente 02 escolheu.
- 1 a 3 `destaque_serif` / `palavra_chave` nos momentos de pico (número, virada, conclusão).
- **Zoom:** o motor alterna 1.0/1.15 a cada ~2,8 s. Aumente para 1.2 em reações e ênfases, e volte a 1.0 em mudança de assunto.
- **Tela dividida** (template CapCut `Tela-dividida-RD.zip`) para mostrar print/tela enquanto fala: registre em `broll`.
- **Prints no celular** para notícias e telas: legíveis no 9:16. Cantos arredondados.
- **Referências de estilo** (Seção 03): use as descrições do guia (Helena Bezzan, Adobe, Gab Ortiz, HubSpot, Le, Localiza, Letícia Vaz). **Não diga que assistiu** aos TikToks.

## 3b. Vertical: texto cinético, transições e tela dividida (templates CapCut oficiais)
Fonte: pasta "Copy animado / transições / BGs" do Drive (Seção 03 · Recursos visuais e Seção 06).
- **Texto cinético em LOCKUPS** (`texto_cinetico` com `pecas`, template *07 · Animação texto modelos [RD]*):
  - **Só nos trechos-chave:** de 4 a 6 num vertical de 45 s (gancho, virada, produto, prova/payoff). Todo o resto vai na legenda (decisão do cliente em 10/12/2026: texto animado em excesso polui).
  - Cada lockup tem de 2 a 3 linhas (fragmentos curtos de 1 a 3 palavras; nunca mais de 3 linhas, ver 3c), com contraste forte de escala:
    - conectivo `base` pequeno (u 17–21);
    - 1 palavra `serif` ciano enorme (u 34–38), com bloom;
    - opcionalmente 1 `forte` em caixa alta (u 22–34).
  - **Eixo único centralizado** (x 540): todas as linhas centradas, sem zigue-zague (lido como desalinhamento na v4). Só o deslize de entrada alterna esq/dir.
  - Fragmentos curtos lado a lado na mesma linha com `"junto": true` (ex.: "O | *Marketing*"). Se a linha encolher demais para caber em 600 px, quebre em outra linha.
  - O motor empilha de baixo para cima a partir de `ancora_y`, com ritmo tipográfico (24% da altura das maiúsculas) e folga mínima de 20 px entre tintas; o espaço entre palavras da TOTVS é aberto para ~0,27 em (o padrão de 0,18 em cola as palavras).
  - **O lockup precisa conter toda a fala do intervalo dele**: a legenda é suprimida palavra a palavra só para o que aparece na tela. Palavra falada fora dos fragmentos volta para a legenda, mas evite esse caso.
  - O lockup começa na 1ª palavra do fragmento e termina no fim do corte.
  - O segmento desse trecho ganha punch-in de close no rosto (`zoom` 1.5, `y_centro` 0.40, com o rosto alto e o texto sobre o tronco, nunca na boca), como no template.
  - Use as palavras faladas, nunca paráfrase.
- **Transições** (`transicao_entrada` no segmento): no máximo uma a cada 8 a 10 s.
  - `flash`: virada de argumento.
  - `zoom_shake`: salto de tempo ou chegada do produto.
  - `brilho_azul`: abertura de bloco/lista.
  - `deslize_azul`: respiro.
- **Tela dividida** (`tela_dividida`): para listas e comparações, com o texto cinético na metade de cima (`y` cerca de 300). Use os BGs `bg_rd_*_animado` (prefira 10 ou 8, azul-escuro, com texto branco/ciano).
- **Zoom**: alterne 1,0 e 1,25 por corte (punch-in do template 07).
- Nunca cubra o rosto: os blocos ficam entre y 680 e 1211, sobre o tronco, dentro da área segura.

## 4. B-roll (`broll`)
`{"inicio", "fim", "descricao", "fonte"}`. `fonte` = link do arquivo no Drive ou "capturar: …". É a lista de B-roll **sem arquivo ainda** (pedido de captação/envio). Quando o arquivo existir, ele vira uma `insercao` (`cartao` ou `tela_cheia`), que o motor renderiza.

## Saída
`mogrts`, `broll`, `insercoes`, `texto_cinetico`, conteúdo de `textos_tela`, ajustes de `zoom` e `movimento` (gancho). Para cada item: minutagem + motivo + arquivo/link oficial.
