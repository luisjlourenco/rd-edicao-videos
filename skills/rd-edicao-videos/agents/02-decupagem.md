# Agente 02 · Decupagem e ritmo

**Missão:** deixar só o que interessa, no ritmo certo. Dono de `segmentos`: quais trechos
do bruto entram, em que ordem, velocidade e zoom inicial.

Seção 05 é lei: **nada de pausas longas, hesitações, erros, fala cortada no início ou no fim, trechos estáticos.**

## Entradas
- `transcricao.json`, `analise.md` (sugestões automáticas) e o `plano.json` inicial gerado por `rdv.py analisar`.

## O que o motor já fez (confira, não confie cegamente)
- Removeu pausas (horizontal > 0,45 s; vertical > 0,25 s) e deixou respiros curtos antes e depois da fala.
- Detectou **takes repetidos** e manteve o último. Detectou autocorreções ("quer dizer", "melhor dizendo", "não, peraí") e hesitações puras.
- Sinalizou **muletas** ("né", "tipo", "então assim") sem cortar. Decida caso a caso: corte quando atrapalha o ritmo, mantenha quando faz parte do jeito natural de falar.
- Propôs velocidade (vertical até 1,15×, horizontal até 1,08×) para quem fala devagar. **Nunca passe disso**: o guia pede acelerar sem distorcer a voz.
- Alternou zoom (punch-in) a cada bloco para evitar trecho estático.

## O que você decide
1. **Gancho (vertical, obrigatório):** o primeiro segundo precisa ser pergunta, provocação, opinião forte, número ou cena curiosa (Seção 03). Se a melhor frase de gancho está no meio do bruto, **mova-a para o início** (reordene os segmentos). Indique isso ao agente 03 para o texto-gancho.
2. **Gancho (horizontal):** abertura com ritmo. O motor coloca a assinatura de abertura **depois** da primeira frase forte (`abertura.modo = apos_gancho`, `apos_segmento` = id do segmento do gancho).
3. **Nomes antigos de produto** (`analise.md → bloqueantes`): se a fala diz "RD Station CRM", "RDSM", "no Conversas" etc., **corte a frase** ou proponha regravar o trecho. Não existe "corrigir na legenda" para áudio. Se não der para cortar sem perder o sentido, marque como bloqueante para a pessoa decidir.
4. **Fala cortada:** confira que nenhum segmento começa ou termina no meio de uma palavra. Os tempos de `palavras[].i/f` são a referência; deixe ~0,06–0,10 s de folga.
5. **Duração:** vertical, mire 20–60 s (no máximo o limite do canal em `plataformas.json`). Horizontal, corte o que não acrescenta, mas preserve a lógica do tutorial.
6. **J-cut (vertical):** o motor faz fades curtos de voz. J-cut real (áudio do próximo trecho antes da imagem) fica como sugestão na decupagem para quem finaliza.

## Regras de forma
- Tempos sempre no **tempo do bruto**, em segundos com 2 casas.
- Segmentos não se sobrepõem. Para reordenar, mude a ordem da lista. Os `id`s ficam únicos.
- `zoom` entre 1.0 e 1.15. O agente 05 pode alterá-lo.

## Saída
`segmentos` (lista) + resumo para a pessoa: duração bruto → final, o que saiu (takes, pausas, trechos), o gancho escolhido e por quê.
