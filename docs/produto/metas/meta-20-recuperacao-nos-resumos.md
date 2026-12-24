---
tipo: meta
status: em-uso
dono: paulo
atualizado: 2026-12-24
links: [[produto/roadmap]], [[produto/roadmap-arquivo]], [[produto/meta-20-como-rodar]], [[produto/meta-20-qa]], [[produto/termo-2-texto]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0014-recuperacao-diaria]], [[metricas/recuperacao-periodo]], [[metricas/recuperacao]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[metricas/checagens-feedback]], [[modulos/api]], [[modulos/mobile]], [[modulos/camada-llm]], [[produto/metas/meta-19-resumos-do-atleta]], [[produto/metas/meta-18-resumos-semanal-quinzenal]], [[diario/2026-12-24]], [[glossario]]
---
# Meta 20: sono, VFC e FC de repouso nos resumos semanal e quinzenal

> **Situação em 24/12: concluída com ressalvas.** Todas as issues de código e de docs com label `meta-20` fecharam (#892 a #899, #901,
> a #880 como P2 e as achadas #916, #917 e #924); a #900 (QA) fica registrada aqui como **concluída**, com o que foi e o que não foi visto
> (abaixo), e a #902 fecha com este PR. O código está no `main` (PRs #904 a #925, de 23 e 24/12), **sem migração** (`0024`). A QA da Bia
> (#900, PR #919, [[produto/meta-20-qa]]) achou o critério atendido na API, no banco, no provedor falso e nas checagens, com o e2e verde
> **no SQLite e no Postgres** e **um** bug baixo (#917, corrigido no PR #921). Duas rodadas no Groq: a 1ª com 4 de 12 aprovadas e a 2ª,
> depois dos prompts `@4`, com 6 de 11. **Ressalva principal:** as duas lacunas que a 2ª rodada expôs foram corrigidas nas checagens
> (`checagens_periodo@5` e `checagens_rascunho@4`, PR #925) **sem nova rodada contra o modelo real**; a 3ª rodada depende de um "sim" do
> Angelo.

## Objetivo
Os resumos semanal e quinzenal passam a levar o sono, a VFC e a FC de repouso **do período**: a mediana das noites, comparada com o
normal do próprio atleta (as 28 noites antes), com mínimo de noites, sem causa, sem conselho e sem julgamento. Vale para o rascunho do
professor, o "da IA" do atleta e as frases da tela do professor. Do "sim" de princípio do Angelo (08/12, item 18) e do adendo 3 da
[[decisoes/0019-feedback-escrito-pelo-professor]] (aceito pelo Theo em 14/12), lista R1 a R8.

## Entrega visível
- **Ciência:** `recuperacao_periodo@1`, função pura com oráculo à mão ([[metricas/recuperacao-periodo]], #905; o limite `|z| = 2,0`
  pertence ao estado com folga de ponto flutuante desde o #921); `fatos_periodo@2` com o bloco `recuperacao` depois de `checkins`, lista
  fechada de sete campos por medida ([[metricas/fatos-periodo]], #907).
- **Banco:** o pacote lê a `recuperacao_dia` (as 28 noites antes e as 7 ou 14 do período, pela data de acordar) numa consulta só, sem
  migração; a noite que chega depois deixa o "da IA" `desatualizado` (#908).
- **Checagens:** a lista de verbos da #880 (`checagens_feedback@8`, `checagens_periodo@2`, #906); as sete regras da recuperação
  (`checagens_periodo@3`, `checagens_rascunho@2`, `checagens_feedback@9`, #909); depois das rodadas, `checagens_periodo@4` e
  `checagens_rascunho@3` (#918) e **`checagens_periodo@5` e `checagens_rascunho@4`** (#925: "FC repouso" lida como FC de repouso e a
  frase de `poucas_noites` cortada antes do "; sem comparação com o normal").
- **Prompts:** `feedback_periodo_prompt@3` e `rascunho_prompt@3` com a seção da recuperação (#910) e, depois da 1ª rodada,
  **`feedback_periodo_prompt@4` (3.998 caracteres) e `rascunho_prompt@4` (3.989)**, teto 4.000 (#918).
- **Tela do professor:** uma linha por medida com dado no cartão "Resumo do período" (`resumo_periodo.frases`, até 90 caracteres, sem
  segunda pessoa, depois da dor; #911), a frase fixa de `poucas_noites` (#913) e as rotas de captura de semana e quinzena (#912).
- **Termo:** a frase da recuperação no `termo@2` passou ao presente **antes** de a recuperação ir ao pedido (#898, PR #904), sem
  `termo@3` e sem reaceite ([[produto/termo-2-texto]]).
- **Guia e QA:** [[produto/meta-20-como-rodar]] (#914, acertos no #922 e neste PR) e [[produto/meta-20-qa]] com `tests/test_e2e_meta20.py`
  (#919).

## Critério de pronto
Resultado de cada item conforme a QA da Bia (#900, PR #919), as duas rodadas no Groq (#915 e #923), os PRs e as revisões, só com dado
sintético.

| Item | Onde | Resultado |
|---|---|---|
| `recuperacao_periodo@1` pura, oráculo à mão com os exemplos 1 a 6 do adendo 3 e as bordas (4 de 7, 8 de 14, `z` exatamente 2,0, número par e ímpar, período antes da primeira noite) | #892, #917 | **ok.** PR #905. A QA achou a VFC no limite exato saindo `dentro` por ponto flutuante (#917); corrigido no PR #921, e o `xfail` do e2e saiu. O mesmo problema na `linha_base@3` e na `recuperacao@1` ficou na **#920** (aberta, fora da meta: mexer muda versões e o oráculo da ADR 0011) |
| `fatos_periodo@2` com o bloco depois de `checkins`; provedor falso que grava o pedido: nenhuma data, dia da semana, noite individual, mediana numérica, MAD, `z`, estágio do sono nem observação; pacote dentro de 3.500 | #893, #900 | **ok.** PR #907. No e2e, em **todo** pedido, só os sete campos; o valor cru das noites não aparece; o maior pacote real tem 1.161 caracteres. O corte dos 3.500 (tipos de treino, nunca a recuperação) só foi atingido com o teto trocado no teste |
| Pacote a partir do banco, sem migração, com o oráculo; a noite que chega depois deixa o "da IA" `desatualizado` | #895, #900 | **ok.** PR #908. No e2e: a noite do domingo do período deixa semana e quinzena `desatualizado`; a da semana seguinte, a de outro atleta, a de fora da janela e a mudança de uma noite que não é a mediana não mexem em nada; a noite que chega **durante** a chamada nasce `desatualizado`. Na API, não na tela |
| `checagens_periodo` e `checagens_rascunho` com as sete regras, fixtures boas e ruins, sem quebrar as aprovadas; decisão da #880 registrada e aplicada | #894, #880, #916, #924 | **ok.** PRs #906 e #909 e, depois das rodadas, #918 e #925. Versões no fechamento: **`checagens_periodo@5`, `checagens_rascunho@4`**, `checagens_feedback@9`. A #880 ampliou `VERBOS` ("há", "existe", "consta"...) |
| Frases da tela até 90 caracteres, sem segunda pessoa, com teste de comprimento; prompts de período dentro de 4.000 | #896, #897, #916 | **ok.** PRs #911, #913 e #918. Maior frase: 83 (`poucas_noites` da FC de repouso na quinzena). Prompts `@4`: 3.998 (botão) e 3.989 (rascunho) |
| `termo@2` com a frase no presente **antes** de a recuperação ir ao pedido, sem `termo@3`, conferido frase a frase contra o pedido | #898, #900 | **ok.** PR #904 entrou antes do #908. No e2e: cada medida do pedido tem a sua palavra no termo; o vínculo `termo@2` segue `termo_desatualizado` `false`. Dois pontos para a consulta de LGPD (achados 2 e 3 da QA): o atleta sem professor e a mediana com número par |
| e2e sem data fixa, verde no SQLite e no Postgres; QA seguindo o guia, provedor falso, sem rede; design-ok da Lia na tela viva (professor com as linhas novas; atleta com o "da IA" que cita a recuperação), a 360 com fonte a 2x | #900 | **ok, com ressalva.** e2e: `28 passed, 1 skipped, 1 xfailed` no SQLite e `29 passed, 1 xfailed` no Postgres na QA; **de novo neste PR**, no `main` `19b92a4`, `29 passed, 1 skipped` (SQLite, sem o `xfail` depois do #921). **Design-ok da Lia na tela viva do professor** (comentário no PR #919, 23/12): o cartão "Resumo do período" com as linhas novas, a 390, 360 e 360 com fonte a 2x (aproximação), claro e escuro. **Ressalva:** a QA rodou o guia em processo (não com `uvicorn` e `curl`); **a tela do atleta, o `desatualizado` na tela e o "da IA" com a recuperação não foram vistos** (o provedor falso nunca cita a recuperação; ver "O que não foi verificado") |
| Uma rodada no Groq só com fixtures de período com recuperação, rascunho e botão, com o sim do Angelo na hora | #901, #916, #924 | **ok, com ressalva.** Duas rodadas (abaixo). **Ressalva:** as correções do PR #925 vieram da 2ª rodada e **não rodaram contra o modelo**; a 3ª rodada espera o "sim" do Angelo |
| Testes | todos | **Neste PR**, no `main` `19b92a4`, sem chave de provedor: os 22 arquivos do passo 13 do guia, `733 passed` em 138 s (eram 729 no `528567b`); e2e das Metas 18, 19 e 20 juntos, `85 passed, 2 skipped` em 48 s (SQLite). No PR #925: API `4369 passed`, worker `378` |

## A QA (#900): o que foi e o que não foi visto
Registrada como **concluída** ([[produto/meta-20-qa]], PR #919; acertos do guia no PR #922).
- **Visto:** API, banco, provedor falso que grava o pedido e as checagens, no SQLite e no Postgres (`postgres:16` descartável,
  `127.0.0.1`): a lista fechada de campos em todo pedido, os seis estados da medida, a noite que chega depois (inclusive durante a
  chamada), o termo contra o pedido, o atleta sem consentimento, os tetos 500, 3.500 e 14.000 (os dois últimos só com o valor trocado), o
  contador e o `429`, os **14 rascunhos ao mesmo tempo** no Postgres (10 `200`, 4 `429`), os erros `400`, `404`, `409` e `422`, as datas
  fixas (quinzena que cruza o ano, meia-noite do atleta), a exclusão da conta e os logs. Duas mutações no código foram pegas pelo e2e.
  As linhas da tela do professor, pela API, pelas rotas de captura do #912 (testes do app, `4 suites, 141 passed`, no guia) e **ao vivo**:
  **design-ok da Lia** (comentário no PR #919, 23/12) no cartão "Resumo do período" do professor, Expo web em contêiner `node:22` contra
  a API do guia (SQLite, provedor falso, dado sintético), logada de verdade como `professor1@exemplo.com`, a 390, 360 e 360 com fonte a 2x
  (aproximação), claro e escuro, sem rolagem horizontal; as linhas vêm depois da dor e do cansaço, sem destaque.
- **Não visto:** **a tela do atleta** com o "da IA" que cita a recuperação, o **`desatualizado` na tela** depois da noite que chega e
  o **"da IA" com a recuperação** escrito por um modelo de verdade, mostrado no app; o celular, o `fontScale` real a 2x e o leitor de
  tela; o guia seguido à mão com `uvicorn` e `curl`; o e2e num sábado ou domingo; a corrida entre dois processos; os tetos de 3.500 e
  14.000 com dado real.

## O que foi entregue
| Issue | Entrega | PR |
|---|---|---|
| #898 (P8) | `termo@2`: a recuperação nos resumos no presente, sem números | #904 |
| #892 (P1) | `recuperacao_periodo@1`, nota e oráculo à mão | #905 |
| #880 (P2) | `checagens_feedback@8` e `checagens_periodo@2` aceitam "há", "existe", "consta"... | #906 |
| #893 (P3) | `fatos_periodo@2` com o bloco `recuperacao`, lista fechada | #907 |
| #895 (P4) | Pacote de período com a recuperação lida do banco | #908 |
| #894 (P5) | `checagens_periodo@3`, `checagens_rascunho@2`, `checagens_feedback@9` | #909 |
| #897 (P7) | `feedback_periodo_prompt@3` e `rascunho_prompt@3` com a recuperação | #910 |
| #896 (P6) | `resumo_periodo.frases` com uma linha por medida; captura da tela do professor; frase fixa de `poucas_noites` | #911, #912, #913 |
| #899 (P9) | Guia [[produto/meta-20-como-rodar]], notas, glossário e diário | #914 |
| #901 (P11) | 1ª rodada no Groq, só contagens | #915 |
| #916 (achado da #901) | Prompts de período `@4`, `checagens_periodo@4`, `checagens_rascunho@3` | #918 |
| #900 (P10) | QA, `tests/test_e2e_meta20.py` (SQLite e Postgres), [[produto/meta-20-qa]] | #919 |
| #917 (achado da QA) | Limite `|z| = 2,0` com folga de ponto flutuante | #921 |
| #900 (achados do guia) | Comprimento das frases de `poucas_noites` e mediana par no guia | #922 |
| #901 e #916 | 2ª rodada no Groq dos `@4`, só contagens | #923 |
| #924 (achado da #923) | `checagens_periodo@5` e `checagens_rascunho@4` | #925 |
| #902 (P12) | Resultado da meta e roteiro | este PR |

**Abertas, relacionadas e fora do critério:** **#920** (o mesmo limite em ponto flutuante na `linha_base@3` e na `recuperacao@1`;
ciência), **#873** (o F05 do botão de treino: 3 de 4 na 1ª rodada, contra 2 de 4 antes; a linha que falha começa por um rótulo, não
pelo "há") e **#884** (Início do atleta com fonte grande; Rafa com a Lia). A **#786** (escala do esforço do Garmin) fechou em 23/12 com a
conferência nos FITs reais (só contagens, `fora` = 0), o que fecha o item 22 de "PRECISA DO ANGELO".

## As rodadas no Groq (só contagens)
Groq, `openai/gpt-oss-120b`, plano gratuito, `LLM_MAX_TOKENS=1200`, `LLM_REASONING_EFFORT=low`, 65 s entre chamadas, a chave só no
processo da rodada; só fixtures sintéticas; **nenhum texto gerado** gravado, impresso ou copiado. Detalhe em [[modulos/camada-llm]] e
[[metricas/checagens-periodo]].
- **1ª rodada (23/12, #901, PR #915; prompts `@3`, `checagens_periodo@3`, `checagens_rascunho@2`):** **12 chamadas, 4 aprovadas, 8
  reprovadas.** Rascunho 0 de 4, botão de período 1 de 4, F05 do botão de treino 3 de 4. Mais frequentes: `recuperacao_forma` 5,
  `linguagem_conselho` 3. Sem nova tentativa; o processo terminou ao fim das chamadas e os textos não puderam ser lidos.
- **2ª rodada (24/12, #923; prompts `@4`, `checagens_periodo@4`, `checagens_rascunho@3`):** **11 chamadas, 6 aprovadas, 5 reprovadas.**
  Botão **1 de 4 para 4 de 4**; rascunho **0 de 4 para 1 de 4** na primeira chamada (**2 de 4 com a nova tentativa**). Só
  `recuperacao_forma` e `recuperacao_mistura` reprovaram. O processo ficou aberto e as causas foram lidas só na memória dele: o modelo corta
  a frase de `poucas_noites` antes do "; sem comparação com o normal" e escreve "FC repouso" sem o "de".
- **Depois (PR #925, sem Groq):** as duas causas viraram `checagens_periodo@5` e `checagens_rascunho@4`, com teste de mutação (17
  variações reprovadas). Os prompts não mudaram. **Não se sabe ainda quanto o rascunho passa a aprovar com o modelo**: é a 3ª rodada.
- **Não exercitado em nenhuma rodada:** o F05 do botão na 2ª, `pedido_grande_demais`, o limite por hora, o bloco `recuperacao` inteiro
  em `sem_dado`, a natação no período.

## Decisões (regra de produto)
**Do Angelo:**
- **08/12 (item 18 (b)):** sim de princípio à recuperação nos resumos.
- **23/12 (item 25, "sim para as duas"):** a frase do `termo@2` passa ao presente como redação, sem `termo@3` e sem reaceite; sim na hora
  para **uma** rodada de até 12 chamadas (#901). A 2ª rodada (#923) teve o seu próprio sim.

**Do time (Caio e Duda, revisão e merge do Theo):** a lista de verbos ampliada (#880); prompts `@4` depois da 1ª rodada (#916); a folga de ponto
flutuante no limite só na `recuperacao_periodo` (#917), deixando a `linha_base@3` e a `recuperacao@1` para a #920; as checagens `@5`
como o menor ajuste seguro, sem mudar os prompts (perto do teto de 4.000), em vez de pôr a frase pronta no pacote (que exigiria
`fatos_periodo@3`).

## O que não foi verificado
- **O modelo de verdade com as `checagens_periodo@5` e `checagens_rascunho@4`** (risco aberto; abaixo).
- **A tela do atleta** com o "da IA" que cita a recuperação e o `desatualizado` na tela; **o celular**, o `fontScale` real e o leitor de
  tela (item 1 de "PRECISA DO ANGELO").
- **Os tetos de 3.500 e 14.000 com dado real**, o `pedido_grande_demais` e o limite por hora no Groq.
- **A busca das noites no Garmin de verdade** (as noites entraram direto no banco) e o sono com estágios.
- **O guia com `uvicorn` e `curl` num clone limpo** na QA (só em processo), o e2e num fim de semana e a corrida entre processos.
- **Passos do Angelo:** a consulta de LGPD, o reaceite do `termo@2` no vínculo de teste dele, o celular real.

## Riscos e pendências
- **Risco 1 (rascunho no modelo real):** com os `@4`, o rascunho de período aprovou 2 de 4 com a nova tentativa. As causas lidas foram
  cobertas pelo #925, mas **sem rodada**; se o modelo achar outra variação, o professor recebe "rascunho indisponível" e escreve sem ele.
  Nada trava: o professor sempre escreve o texto final. **A 3ª rodada** (as mesmas fixtures de rascunho e botão, até 12 chamadas,
  processo aberto para ler na memória) **depende do "sim" do Angelo** (item 26 do roteiro).
- **Risco 2 (atleta sem professor):** manda sono, VFC e FC de repouso (só estado, contagem e texto pronto) ao provedor no toque do botão
  sem ter aceitado termo nenhum. Já decidido como observação 2 do adendo 3; vai para a **consulta de LGPD**.
- **Risco 3 (redação da mediana):** o termo diz "a mediana, o valor do meio"; com número par de noites é a média das duas do meio e pode
  não ser o valor de nenhuma noite. Também para a consulta de LGPD.
- **Pendências técnicas, fora da meta:** #920, #873, #884.

## O que ficou de fora
Como planejado: comparação com o período anterior; estágios do sono, prontidão e outras métricas proprietárias do Garmin; a série das
noites no pedido; o feedback mensal; plano por data; aviso por push; aluno real.

## Achados e o que se aprendeu
Todos genéricos; nada do dado real.
- **A meta coube em dois dias de PRs, sem esperar decisão.** As perguntas saíram juntas na largada (item 25) e foram respondidas no mesmo
  dia, como a revisão da Meta 19 propôs. O que levou tempo foi a qualidade do texto do modelo, não a decisão.
- **O termo antes do código funcionou.** O PR #904 entrou antes do #908; ao contrário das Metas 18 e 19, nenhuma frase do termo ficou
  falsa por causa de um PR de código.
- **Ler o texto reprovado na memória é o que destrava.** A 1ª rodada fechou o processo e só deixou hipóteses; a 2ª ficou aberta e achou
  as duas causas reais em minutos. **Daqui em diante:** toda rodada deixa o processo aberto até as causas serem lidas.
- **Regra de frase fixa palavra por palavra é frágil contra o modelo.** O modelo reescreve, corta ou junta a frase pronta. A checagem
  `@4` aceitou a reescrita e a `@5` aceitou a frase cortada. Vale como argumento para a **checagem de forma menos heurística**.
- **Corrigir a checagem depois da rodada sem rodar de novo deixa um risco aberto.** Na próxima meta com texto do modelo, o plano já traz
  **duas** rodadas no pedido ao Angelo (a primeira e a de confirmação), para a correção não esperar um terceiro sim.
- **Ponto flutuante no limite.** Um teste de borda com valor exato (`z` = 2,0) achou o bug que a nota não pegava (#917) e revelou o mesmo
  em mais duas métricas (#920). Toda métrica com limite ganha o caso exato no oráculo.
- **Tela do atleta com texto do modelo não dá para ver com o provedor falso.** Para o design-ok do "da IA" com a recuperação, o caminho é
  uma captura com texto escrito à mão (que passe nas checagens) ou a 3ª rodada com a leitura só na memória.

## PRECISA DO ANGELO
Na volta dele (o time segue em volta; itens no [[produto/roadmap]]):
1. **Item 26 (novo): escolher a Meta 21** entre as candidatas do roteiro (resumo mensal, checagem de forma menos heurística, gráfico da
   carga) e, se quiser, dar o **"sim" para a 3ª rodada no Groq** da Meta 20 (até 12 chamadas, só fixtures, só contagens).
2. **Consulta de LGPD do `termo@2`**, com o atleta sem professor e a redação da mediana com número par (achados 2 e 3 da QA).
3. **Reaceite do `termo@2`** no vínculo de teste dele (passo local).
4. **Celular de verdade:** sem data, amarrado ao ensaio.

## Resultado
**Meta 20 concluída com ressalvas em 24/12.** Com dado sintético, o professor vê no cartão "Resumo do período" uma linha por medida com
dado ("Sono: 7 h 3 min por noite, dentro do normal."), e o rascunho do professor e o "da IA" do atleta recebem a recuperação do período
como estado, contagem de noites e texto pronto, sem datas, noites, mediana numérica, desvio, `z`, estágio do sono nem observação. Versões
no fechamento: `recuperacao_periodo@1`, `fatos_periodo@2`, `checagens_periodo@5`, `checagens_rascunho@4`, `checagens_feedback@9`,
`feedback_periodo_prompt@4`, `rascunho_prompt@4`, `feedback_prompt@10`, `termo@2` (provisório até a consulta de LGPD); migrações até a
`0024` (nenhuma nova). Ressalvas: as checagens `@5` e `@4` sem rodada no modelo real e a tela do atleta com a recuperação não vista.

Próxima: **Meta 21, a escolher pelo Angelo** ([[produto/roadmap]], item 26).
