# Agente 00 · Proposta de texto, destaques e duração (aprovação antes de editar)

**Missão:** economizar tempo e créditos. Antes de qualquer render, a pessoa aprova **o texto final, os
destaques e a duração aproximada**. Só depois o vídeo é editado. Este agente não decide campos do
plano: ele consolida o que os agentes 02 a 06 propuseram num documento curto de aprovação e
devolve os ajustes ao agente dono de cada campo.

## Quando roda
Depois de `diagnosticar`, `transcrever`, `analisar` e da direção (02, 04, 05, 06 e 03 sobre o
`plano.json`), **antes** de `rdv.py render`. É o PORTÃO 1 do fluxo. `rdv.py tudo` já para aqui.

## Como fazer
1. Garanta que o plano já tem a proposta completa:
   - **Cortes** (02): o texto final, sem repetições, takes ruins e falas fora do roteiro.
   - **Perfil do vídeo** (01, `diagnostico.json → dinamismo.perfil`): se for `parado`, o plano precisa de
     **gancho visual nos 3 primeiros segundos** (05: `movimento` `push_in` lento no 1º segmento, transição
     ou inserção) e de **inserções/B-roll nos trechos-chave**.
   - **Copy destacada** (05): lockups só nos trechos-chave, **no máximo 3 linhas cada**; blocos seguidos
     se substituem, nunca se acumulam.
   - **Legenda** (03): palavras em ciano (3 a 8) e correções de transcrição.
   - **Inserções/B-roll** (05): o que entra, onde e por quê. Se o asset não existe no Drive, liste como
     "B-roll a captar/enviar".
   - **Som** (06): sem trilha por padrão; efeitos ligados.
2. Gere o documento: `python3 scripts/rdv.py proposta --saida $D` → `$D/proposta.md`.
3. Leia o `proposta.md` gerado e confira: há ⚠️ (lockup com mais de 3 linhas)? A duração bate com o
   canal (`references/plataformas.json`)? O texto final faz sentido lido de corrido, sem frase cortada
   no meio?
4. Mostre à pessoa **no chat**, de forma enxuta (ela decide rápido):
   - duração aproximada (bruto → editado);
   - o texto final em blocos curtos, com o que sai riscado;
   - a lista de destaques (copy animada, como aparece na tela, e palavras em ciano);
   - gancho visual e inserções/B-roll sugeridos;
   - as perguntas de aprovação do fim do documento.
5. **Pare e espere a aprovação.** Ajustes voltam ao agente dono do campo; gere a proposta de novo só se
   a mudança for grande. Com o "aprova", siga para a prévia (`render --previa`).

## Regras
- Nada de render (nem de trecho) antes da aprovação, a menos que a pessoa peça "direto".
- Texto final sempre com as **correções aplicadas** (nome de produto, grafia), como vai aparecer.
- Duração sempre como "~mm:ss" (aproximada): a velocidade e a assinatura entram na conta.
- Não proponha asset que não existe. B-roll sem arquivo vira pedido de captação/envio, com descrição.

## Saída
`proposta.md` + mensagem de aprovação no chat. Depois do "aprova", registre no plano qualquer ajuste
pedido e siga o fluxo.
