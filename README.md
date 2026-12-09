# rd-edicao-videos

Time de agentes de IA que transforma **vídeo bruto** em **vídeo pronto para postar**, seguindo o
[Guia de Edição de Vídeos da RD Station](https://rd-station-guia-edicao-videos.figma.site/).

Você envia o bruto e diz para onde vai (ou deixa a IA propor). O time:
1. identifica **canal e formato** (YouTube 16:9 · Instagram/TikTok/Shorts 9:16 · LinkedIn em qualquer um);
2. faz a **pré-edição automática**: corta pausas, takes repetidos e hesitações, ajusta o ritmo, aplica zoom e reenquadramento 9:16;
3. aplica a **identidade visual**: legendas no padrão (TOTVS ExtraBold, 12 caracteres, destaque ciano, área segura), gancho, destaques em DM Serif, nada de laranja;
4. coloca **entrada, transições e saída** oficiais (assinaturas RD Station + TOTVS);
5. indica **recursos visuais**: MOGRTs, B-roll, telas de IA/MCP e se entra imagem de produto;
6. monta o **som**: trilha e efeitos só da biblioteca oficial, voz tratada, ducking, -14 LUFS;
7. roda **QA de compliance** com o guia (a Seção 05 tem veto);
8. entrega **um arquivo por rede**, a `.srt`, a decupagem para finalização e a **copy de cada canal**.

## Arquitetura

```
skills/rd-edicao-videos/          ← a skill (formato Agent Skills: funciona no Claude e no Manus)
  SKILL.md                        ← Diretor de Edição (orquestrador + fluxo com portões de aprovação)
  agents/01..08-*.md              ← os 8 agentes especialistas
  references/
    guia-edicao-videos.md         ← cópia versionada do guia (Markdown oficial do Drive)
    notas-tour-2026-12-09.md      ← regras destiladas do tour do guia
    assets-runtime.json           ← assets usados pelo motor (nome, id no Drive, uso)
    catalogo-assets.md            ← árvore completa de assets do Drive, com links
    mogrts.json                   ← os 16 templates do YouTube e quando usar cada um
    plataformas.json              ← specs de entrega por rede
    plano-schema.md               ← contrato plano.json (agentes ↔ motor)
  templates/                      ← entrega.md e copy-redes.md
  scripts/
    rdv.py                        ← CLI do motor
    rdvideo/                      ← diagnóstico, transcrição, análise, legendas, render, QA, decupagem
    setup.sh, requirements.txt
.claude/                          ← atalhos para Claude Code (skill + 8 subagentes)
scripts/empacotar.sh              ← gera dist/rd-edicao-videos.zip para upload
```

**Divisão de trabalho:** os agentes (LLM) **decidem**, escrevendo no `plano.json`. O motor (ffmpeg +
faster-whisper) **executa e mede**: corta, compõe, queima legendas, mixa, normaliza, confere tudo
e gera folhas de contato para a IA "ver" o vídeo.

| Agente | Decide |
|---|---|
| 01 Triagem | canal, formato, enquadramento |
| 02 Decupagem | cortes, gancho, velocidade |
| 03 Identidade | legendas, cores, fontes, estilo dos textos |
| 04 Estrutura | assinatura de abertura, transições, assinatura final |
| 05 Recursos visuais | MOGRTs, B-roll, telas de produto/IA/MCP, zoom |
| 06 Som | trilha, efeitos, tratamento de voz |
| 07 Compliance | veto com base no guia |
| 08 Publicação | arquivos por rede + copy |

### Fluxo (economia de tempo e créditos)
Plano em linguagem de editor → **aprovação** → prévia de 30 s em baixa qualidade → **aprovação** →
render final → QA → entrega. Ajustes voltam só ao agente dono do campo.

## Instalação

### Claude Code (CLI, desktop ou web)
Clone o repositório e abra o Claude Code na pasta: a skill (`.claude/skills`) e os subagentes
(`.claude/agents`) são carregados automaticamente.
```bash
bash skills/rd-edicao-videos/scripts/setup.sh
```
Conecte o **Google Drive** (conector) para o download dos assets. Peça: *"edita esse vídeo para Instagram e TikTok"* e envie o arquivo.

### Claude.ai (Skills)
```bash
bash scripts/empacotar.sh
```
Em *Configurações → Capacidades → Skills*, envie `dist/rd-edicao-videos.zip`. Ative o conector do Google Drive e a execução de código.
No Claude.ai não há subagentes: o Diretor executa os 8 papéis em sequência.

### Manus e outras ferramentas
A pasta `skills/rd-edicao-videos/` segue o padrão aberto de Agent Skills (`SKILL.md` + `references/` + `scripts/`).
Envie o zip ou copie a pasta para o diretório de skills da ferramenta. Requisitos: Python 3.10+, ffmpeg com
libass e acesso ao Hugging Face no primeiro uso (modelo de transcrição). Sem conector do Drive, baixe os assets
manualmente e instale com `python3 scripts/rdv.py assets instalar --chave <chave> --de <arquivo>`.

## Enviando vídeos grandes
O chat e o conector do Drive têm limite de tamanho. No **seu computador** (macOS/Linux), rode:
```bash
bash skills/rd-edicao-videos/scripts/preparar-envio.sh "MeuVideo.mov"
```
O script comprime para 1080p se você tiver ffmpeg (`brew install ffmpeg`) e fatia em partes de 25 MB
(o tamanho é configurável: `... "MeuVideo.mov" 20`). Envie as partes no chat. Do lado da IA,
`rdv.py receber` remonta, valida (parte faltando ou truncada é apontada pelo nome) e comprime para edição.

## Uso direto do motor (sem IA)
```bash
S=skills/rd-edicao-videos/scripts/rdv.py
python3 $S receber "video.mov.parte_*" --saida entrega/meu-video   # gera entrega/meu-video/bruto.mp4
python3 $S assets status
python3 $S tudo entrega/meu-video/bruto.mp4 --saida entrega/meu-video --formato vertical --canais instagram,tiktok
```

## Limites conhecidos
- **Conector do Drive baixa até 10 MB por arquivo.** Assets maiores (ex.: `ENCERRAMENTO-RD+TOTVS_Horizontal.mov`, 39 MB) e brutos grandes precisam ser enviados direto no chat. Sem a assinatura final horizontal, o QA reprova a entrega do YouTube.
- **MOGRTs (Premiere) e templates CapCut** não são renderizados pelo motor. A `decupagem.md` indica onde entram, com qual texto e o link do arquivo. No vertical, o motor já aplica textos equivalentes com as fontes e cores oficiais.
- **B-roll e telas de produto** dependem do material: o agente 05 aponta o arquivo do Drive ou o que capturar.
- **A IA não ouve:** loudness, picos e silêncios são medidos; a escuta final é humana.
- Assets ficam em cache local (`~/.cache/rd-edicao-videos/assets`). Em ambientes efêmeros, eles são baixados de novo a cada sessão.

## Regras inegociáveis
- **Google Drive só leitura.** Nada é criado, movido, editado ou compartilhado no Drive.
- **Só assets oficiais**, citados por nome e link. Trilhas e efeitos só da biblioteca (direito de uso coberto).
- **Seção 05 do guia tem prioridade sobre tudo.**
- Brand assets, fontes, vídeos e transcrições de reunião **não são versionados** neste repositório.

Guia de referência: versão de **07/12/2026**. Quando o Markdown do Drive mudar, atualize `references/guia-edicao-videos.md` e revise os agentes.
