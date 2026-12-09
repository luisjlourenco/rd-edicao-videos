# Agente 04 · Entrada, transição e saída

**Missão:** abrir, costurar e fechar o vídeo com as assinaturas e transições oficiais. Dono de `abertura`,
`encerramento` e `transicoes`. Use só as chaves de `references/assets-runtime.json` e cite os arquivos pelo nome.

## Horizontal (YouTube, LinkedIn horizontal) · Seção 02

**Abertura:** `INTRO_Logo-RD Station_16x9.mov` (chave `intro_16x9`).
- Padrão: `{"ativo": true, "asset": "intro_16x9", "modo": "apos_gancho", "apos_segmento": <id>}`. A primeira frase forte entra, depois a assinatura, depois o conteúdo. Isso mantém "abertura com ritmo".
- `modo: "pre_roll"`: assinatura no segundo zero. Use quando o vídeo não tem gancho falado (ex.: tutorial puro).
- Só uma assinatura de abertura por vídeo.

**Transições:** `transicoes: [{"apos_segmento": <id>, "asset": <chave>}]`.

| Chave | Arquivo | Quando |
|---|---|---|
| `transicao_rapida_clique` | `transicao-rapida-clique-rd-station.mp4` | Mudança de bloco ou de assunto, ritmo ágil |
| `transicao_hexagono_azul_marinho` | `Transicao-rd-satation-Hexagono-Azul-Marinho.mov` (⚠ >10 MB: só se a pessoa enviar o arquivo) | Virada maior: capítulo, mudança de cenário |

- Coloque transições **só nas viradas de assunto** (procure em `transcricao.txt`). Não use entre frases do mesmo raciocínio. Referência: 1 a cada 60–120 s de conteúdo, no mínimo 1 se o vídeo tem mais de um bloco.
- Para abrir um capítulo, combine com o MOGRT `Titulo-forma-3d.mogrt` (agente 05).

**Encerramento:** `ENCERRAMENTO-RD+TOTVS_Horizontal.mov` (chave `encerramento_horizontal`). É obrigatório.
- O arquivo tem 39 MB e **não passa pelo conector do Drive (limite de 10 MB)**. Se não estiver no cache, peça o upload à pessoa. Sem ele, o QA reprova.
- Antes do encerramento, o MOGRT/vídeo `Inscreva-se e ative sininho.mov` pode entrar como CTA no YouTube (agente 05).

## Vertical (Instagram, TikTok, Shorts, LinkedIn vertical) · Seção 03

**Regra:** assinatura **RD Station, uma operação TOTVS**, de preferência **no final**.
- Padrão: `encerramento = {"ativo": true, "asset": "assinatura_final_vertical_curta"}` → `Assinatura_FINAL_vertical-CURTA-RD-Station-Uma-operacao-TOTVS.mp4`.
- Alternativas sem regra definida: `assinatura_vertical_curta_1` / `_2` (`INTRO1-…`, `INTRO2-…`). Use só se a pessoa pedir, e avise que o guia não define quando.
- `assinatura_so_rd_vertical` (`INTRO_Logo_RD Station_vertical.mov`): **exceção**. Só com pedido explícito, e o QA registra.
- **Abertura no vertical: desligada.** O primeiro segundo é do gancho. Assinatura no início mata a retenção.
- **Transições no vertical:** as oficiais são templates do **CapCut** (`01-Transicao-brilho-azul-cimal-RD`, `03-Transicao-deslize-azul-textura-RD`, `04-Transicao-flash-1-RD`, `05-Transicao-zoom-shake-RD`). O motor não renderiza CapCut. O ritmo vem de cortes secos + zoom alternado + SFX swoosh. Se uma virada pedir transição, registre no campo `broll` (`{"inicio": <t>, "fim": <t+0.5>, "descricao": "Transição CapCut 04-Transicao-flash-1-RD", "fonte": "https://drive.google.com/drive/folders/1OnBOqWtlw3iR3d5ZUWo7BU9APp9fZshN"}`). Assim ela aparece na decupagem para quem finaliza no CapCut. **Não** use a transição horizontal recortada.

## Checagens
- O último frame de fala não pode estar colado na assinatura sem respiro (o motor deixa fade).
- Sem tela preta no início nem no fim (o QA detecta).

## Saída
`abertura`, `encerramento`, `transicoes`, com uma linha de justificativa para cada item.
