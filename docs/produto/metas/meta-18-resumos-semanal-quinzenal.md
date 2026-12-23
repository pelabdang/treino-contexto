---
tipo: meta
status: em-uso
dono: paulo
atualizado: 2026-12-23
links: [[produto/metas/meta-19-resumos-do-atleta]], [[produto/roadmap]], [[produto/roadmap-arquivo]], [[produto/meta-18-como-rodar]], [[produto/meta-18-qa]], [[produto/termo-2-texto]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/feedback-professor]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[modulos/api]], [[modulos/mobile]], [[modulos/camada-llm]], [[produto/metas/meta-17-feedback-do-professor]], [[produto/meta-17-esforco-garmin-como-conferir]], [[produto/meta-17-busca-diaria-agendador]], [[diario/2026-12-15]], [[glossario]]
---
# Meta 18: o professor escreve o feedback de semana e quinzena, com rascunho da IA

> **Situação em 15/12: entregue e verificada do lado do professor, com a rodada no Groq (#828) ainda aberta.** Todas as issues de
> código, documentação e QA fecharam (#812 a #820, #823, #826, #827, #833, #773 e as achadas #847, #856, #858, #860); o código está no
> `main` (PRs #831 a #862). A QA da Bia (#827, PR #861, [[produto/meta-18-qa]]) achou o critério atendido na API, no banco e no worker,
> **sem bug de código**: `tests/test_e2e_meta18.py` com 31 testes, sem data fixa, provedor falso, sem rede, **só no SQLite**. A Lia deu
> **design-ok com ressalvas** na **tela viva** (Expo web contra a API real, comentário na #829), com 3 ajustes para a Rafa (#863). **Falta:**
> a rodada no Groq do rascunho de período (#828), que espera o sim do Angelo **e** a troca da frase do `termo@2` (item 23 de "PRECISA
> DO ANGELO"). Por isso este resultado entra com "Refs #829": a #829 fecha quando a #828 rodar e a contagem entrar aqui, ou quando o
> Angelo decidir fechar a meta sem ela (item 24). O roteiro já passa a Meta 19 a atual (nenhuma issue dela depende da #828).
>
> **Atualização de 23/12: fechada.** A frase do `termo@2` foi trocada (#869, PR #870) e a #828 rodou com o sim do Angelo (PR #872):
> **8 chamadas, 6 aprovadas**; rascunho de período 3 de 4 (`numero_por_extenso` 1 vez, na quinzena R07), rascunho de treino 1 de 1, F05
> do botão de treino 2 de 3 (`forma_sem_verbo`; somado à Meta 17, 2 de 4, virou a #873). Contagens em [[modulos/camada-llm]], "Rodada com
> o provedor de verdade, Meta 18". O item 24 perdeu o objeto e a #829 fecha com o PR do resultado da Meta 19 (#837,
> [[produto/metas/meta-19-resumos-do-atleta]]). O `rascunho_prompt@2` rodou no Groq; o Postgres no e2e rodou na QA da Meta 19.

## Objetivo
O professor escreve, de dentro da ficha, os resumos **semanal e quinzenal** do aluno, podendo começar de um **rascunho da IA** no estilo
dele. O atleta ainda não vê nada: o lado do atleta é a Meta 19 (divisão de 14/12, item 20, resposta (b)).

## Entrega visível
- **App do professor:** "Feedback da semana" e "Feedback da quinzena" na tela de escrever: botão do período e folha "Escolher período"
  ("Já enviados" acima das 12 semanas), texto antigo fora da janela (só editar ou apagar), cartão "Resumo do período" com as frases,
  "Sem treinos nesta semana.", contador de 1.000, "Usar rascunho da IA", o `429`, editar, apagar e os diálogos de sair e de trocar de
  período; ligada na API real (PR #854).
- **API:** `GET`, `PUT` e `DELETE` de período do professor e `POST .../rascunho` de período (adendo 25 da
  [[decisoes/0004-contrato-tela-evolucao]]); `periodos_enviados`; o `400` para corpo ilegível nas rotas de feedback (#856).
- **Ciência:** período fechado (segunda a domingo; quinzena = duas semanas fechadas) e janela de 12 semanas; `fatos_periodo@1` (função
  pura e a partir do banco), `resumo_periodo.frases`, `checagens_periodo@1` e o ramo de período da `checagens_rascunho@1`;
  `rascunho_prompt@2` (adendo 4 da [[decisoes/0019-feedback-escrito-pelo-professor]]).
- **Contrato e cliente:** teste de contrato das rotas de período do professor e cliente regerado com o gerador (#833).
- **Decisão sem código (P0):** **como** sono, VFC e FC de repouso entram nos resumos (adendo 3 da ADR 0019) e a lista R1 a R8 da meta da
  recuperação.
- **Guia:** [[produto/meta-18-como-rodar]] (só o professor); relatório da QA em [[produto/meta-18-qa]]; proposta de redação do `termo@2`
  em [[produto/termo-2-texto]].
- **Sem migração:** a `0023` bastou; o `main` segue na `0024` (da paralela do Garmin, Meta 17).

## Critério de pronto
Resultado de cada item conforme a QA da Bia (#827, PR #861), o design-ok da Lia (comentário na #829), os PRs e as revisões, só com dado
sintético.

| Item | Onde | Resultado |
|---|---|---|
| Período fechado com a semana-padrão, o normal, a carga e a forma, **sem datas, sem a observação e sem sono, VFC e FC de repouso** no que o rascunho leva ao provedor (teste com o oráculo) | #814, #816, #818, #827 | **ok**. PRs #832, #841 e #844; na QA, o provedor falso que grava o pedido não achou data, observação, recuperação, nome, id, mês nem dia da semana, com as noites e a observação existindo no banco |
| Casos do item 6 da ADR 0019 com valores à mão (buraco, sem semana-padrão, mudança de vigência, quinzena que cruza mês e ano, horário de verão, semana em curso) | #813, #814, #816 | **ok, só nos testes.** Fixtures e oráculo (PR #838) e `test_periodo.py`; a QA não os repetiu com a API de pé (pedem datas fixas) |
| `checagens_periodo@1` e o ramo de período da `checagens_rascunho` (sem elogio; frase de dor; CTL, ATL e TSB só com a forma `ok`); reprovado não chega ao app nem ao banco; nada em log; tetos 1.000, 3.500 e 14.000 com teste | #815, #823, #827 | **ok**. PRs #842 e #852; na QA, 1.000 caracteres (também `é` e emoji) dão `200`, 1.001 dá `texto_longo`; pedido e pacote dentro dos tetos; log sem texto. O `texto_reprovado` só nos testes unitários (o provedor falso nunca reprova) |
| **Condição 1 do Caio** no rascunho de período (aluno desconectado fora dos exemplos, com o oráculo) | #823, #827 | **ok**. 13 textos de qualquer escopo, 10 exemplos, 7 depois de desconectar, nenhum texto do desconectado no pedido gravado |
| Contrato das rotas do professor contra o adendo 25 e cliente regerado | #833 | **ok**. PR #853, com o gerador em contêiner `node:22` (fecha o "ajustado à mão" dos PRs #808 e #840 da Meta 17) |
| Tela do professor com teste por estado e por papel, frases com tamanho máximo, ligada na API real, design-ok da Lia na tela rodando | #773, #827, #829 | **ok, com ressalvas.** PRs #851 e #854; integração contra a API de pé verde depois do #859 (6 de 6). Design-ok da Lia na **tela viva** a 390 e 360, claro e escuro, fonte a 2x, com 3 ajustes (#863, nenhum bloqueia) |
| e2e sem data fixa; QA num clone limpo seguindo só o guia, provedor falso, sem rede | #827 | **ok**. 31 testes; 7 divergências baixas do guia corrigidas no PR #862 (#860) |
| **Rodada no Groq do rascunho de período**, só fixtures, com o sim do Angelo na hora | #828 | **ok em 23/12** (PR #872): 4 chamadas de período, 3 aprovadas, 1 `numero_por_extenso` na quinzena. Em 15/12 estava aberto: faltavam o sim do Angelo e a troca da frase do `termo@2` (item 23) |
| Sem termo novo: o que o rascunho de período leva à IA está dentro do `termo@2` (Nina e Caio) | #826, #827 | **ok.** O Caio conferiu (comentário no PR #855): o conteúdo cabe no `@2`, sem `termo@3`. A frase "esses resumos ainda não existem e nada deles é enviado hoje" (achado 1 da QA) foi trocada em 23/12/2026, com o aceite do Angelo (#869); ver [[produto/termo-2-texto]] |
| **P0 fechada** antes de a P1.4 começar, com a lista das issues da meta da recuperação | #812 | **ok**. Adendo 3 da ADR 0019 (PR #831), aceito pelo Theo em 14/12, com a lista R1 a R8 |
| Testes | todos | `tests/test_e2e_meta18.py`: 31 verdes no SQLite (QA, e de novo no PR desta nota, no `main` `0110eaf`, em 20 s). Testes da API do passo 13 do guia: `690 passed, 1 skipped`. App (Node 22 no Docker): as 5 suítes do guia, `169 passed`; integração contra a API do guia, 6 de 6 com o #859 |

## O que foi entregue
| Issue | Entrega | PR |
|---|---|---|
| #812 (P0) | Adendo 3 da ADR 0019: como a recuperação entra nos resumos, lista R1 a R8 | #831 |
| #813 (P1.1) | Fixtures de período, ajustes 1 a 4 do adendo 25 | #838 |
| #814 (P1.2) | Período fechado, janela de 12 semanas e `periodo_texto` | #832 |
| #815 (P1.3) | `checagens_periodo@1` e o ramo de período do rascunho | #842 |
| #816 (P1.4) | `fatos_periodo@1`, função pura, pronta para o bloco da recuperação | #841 |
| #817 (P1.5) | `resumo_periodo.frases` | #843 |
| #847 (achado) | Frase da forma na quinzena, "do domingo anterior à quinzena" | #848 |
| #818 (P1.6) | Pacote de período a partir do banco | #844 |
| #819 (P1.7a) | `PUT` e `DELETE` de período e `periodos_enviados` | #840 |
| #820 (P1.7b) | `GET` da tela de período do professor | #849 |
| #773 (P2) | App do professor contra a API falsa (com a spec do PR #846) e depois na API real | #851, #854 |
| #823 (P1.10) | Rascunho de período do professor, `rascunho_prompt@2` | #852 |
| #833 (P1.12a) | Contrato das rotas de período do professor e cliente regerado | #853 |
| #826 (P4) | Guia [[produto/meta-18-como-rodar]], adendo 4 da ADR 0019, glossário, notas, diário e a proposta de redação do `termo@2` | #855 |
| #856 (achado) | Corpo ilegível do feedback do professor responde `400`, não `500` | #857 |
| #858 (achado) | Integração do app sem nome nem dados fixos | #859 |
| #827 (P5) | QA de ponta a ponta, `tests/test_e2e_meta18.py`, [[produto/meta-18-qa]] | #861 |
| #860 (achado) | Sete passos do guia que não batiam com o código | #862 |
| #829 (P7) | Resultado da meta e roteiro | este PR ("Refs #829") |

**Largada e divisão:** PR #830 (issues #812 a #825) e o PR da divisão de 14/12. O resultado da Meta 17 que passou esta meta a atual é o
PR #850.

**Ficou para a Meta 19:** a **#756** (guarda-chuva das duas metas) fecha com a **#825** (contrato de período completo, com as rotas do
atleta), como planejado na divisão; e o "da IA" do aluno na tela do professor na API real, que só a QA da Meta 19 confere (na Meta 18
ninguém gera esse texto).

**Abertas com label `meta-18`** (`gh issue list --label meta-18 --state open`, 15/12): **#828** (rodada no Groq), **#863** (3 ajustes da
Lia, Rafa), **#756** (guarda-chuva, fecha com a #825) e a própria #829. **Paralela que segue da Meta 17, fora do critério:** #786
(conferência da escala do esforço do Garmin nos FITs reais, item 22).

## Como foi verificado
- **e2e:** `tests/test_e2e_meta18.py` (Bia, #827), 31 testes, datas tiradas do dia da execução, provedor falso que grava o pedido, guarda
  de rede no processo e nos subprocessos, sem chave de provedor no ambiente. Verde no SQLite na QA e de novo neste PR.
- **QA da Bia** num clone limpo seguindo só o guia: escolha do período, frases, semana vazia, 1.000 e 1.001, escrever, editar, apagar,
  ordem das checagens do `PUT`, texto antigo, rascunho com o provedor falso e recusado sem provedor, o que vai à IA, condição 1, `termo@2`
  contra o pedido, `429` compartilhado entre treino e período, `400` do corpo ilegível, teste por papel (o atleta não vê nenhum texto de
  período), sem segunda pessoa, exclusão da conta (agora também a `checkin_sugestao_garmin`, a pendência da QA da Meta 17) e log sem
  texto. Nenhum bug de código.
- **Design-ok da Lia na tela viva** (comentário na #829): `main` `0110eaf`, API do guia com SQLite e provedor falso, Expo web em contêiner
  `node:22`, dado sintético, a 390 e 360, claro e escuro, fonte a 2x, sem rolagem horizontal. É a primeira vez desde a Meta 16 que o
  design-ok vem da tela contra a API real, não de capturas com a API falsa.
- **Conferência do `termo@2`** pelo Caio, no código (`rascunho.py`, `fatos_periodo_banco.py`), registrada no PR #855.

## Decisões (regra de produto)
**Do Angelo:**
- **07/12 (item 14):** os resumos semanal e quinzenal saem da Meta 17 e vão para a 18. **(item 16, resposta (a)):** o `termo@2` já fala
  dos resumos, com um aceite só. **(item 18 (a)):** a decisão sem código sobre a recuperação vem antes do pacote.
- **08/12 (item 18 (b)):** sim de princípio, a recuperação entra nos resumos; a implementação fica para depois da 19.
- **14/12 (item 20, resposta (b)):** a antiga Meta 18 é **dividida**: professor (Meta 18) e atleta (Meta 19), com duas rodadas no Groq
  (#828 e #836), duas QAs, dois guias e dois resultados. A fronteira: fica na 18 o que o professor precisa para escrever e rascunhar; vai
  para a 19 o que só o atleta usa (o prompt de período da #821, o contrato completo da #825 e o fechamento da #756).
- **14/12 (item 19):** o esforço percebido do Garmin vale **só quando o FIT trouxer** (a P15b não abre); sem ele, o atleta preenche no
  check-in. É da paralela #786, fora do critério desta meta.

**Do Theo:**
- **14/12:** aceite dos adendos 2 e 3 da ADR 0019 (o princípio e o **como** da recuperação nos resumos), com as duas observações do Caio
  como itens de redação e de consulta, sem `termo@3`.
- **Contrato de período:** não muda nesta meta (item 6 da ADR 0019 e adendo 25 da ADR 0004); para a tela ligar na API real ainda na 18,
  a #825 foi partida e nasceu a **#833** (só as rotas do professor); a #825 estende o mesmo teste com as do atleta na 19.

**Do Caio:** `rascunho_prompt@2` = `@1` mais o parágrafo "SEMANA OU QUINZENA", a mesma versão para treino e período (adendo 4, PR #852);
a `checagens_rascunho` fica na `@1`.

**Da Lia:** o rodapé do professor sem pronome também no período ("<Primeiro nome> lê este texto no resumo da semana.").

## O que não foi verificado
- **O Groq:** o `rascunho_prompt@2` **nunca rodou com um provedor real**, nem no treino nem no período. O provedor falso devolve sempre o
  mesmo texto e nunca é reprovado; o `texto_reprovado` contra texto real, o `provedor_erro`, os tetos de 3.500 e 14.000 na prática e a
  estimativa de 3,5 caracteres por token são da #828.
- **Celular de verdade e leitor de tela real** (TalkBack, VoiceOver): nem na QA nem no design-ok. Amarrado ao ensaio (decisão 10 da Meta
  11).
- **O Postgres no e2e:** o `tests/test_e2e_meta18.py` roda no Postgres com `E2E_META18_DATABASE_URL`, mas **só rodou no SQLite**. O
  `SELECT ... FOR UPDATE` da reserva de `uso_ia` só trava de verdade no Postgres.
- **O rascunho recusado na tela viva** (a Lia não pôde subir a API com o provedor real sem chave; coberto por testes e pela captura do
  #854), a frase de 90 caracteres na tela viva (as do banco do guia têm até ~46) e a quinzena que cruza o ano com treinos (só vazia).
- **Os casos de datas do item 6** (horário de verão, quinzena que cruza o ano, semana com buraco) com a API de pé: só nos testes.
- **A suíte inteira do app** (`npm test`): só as 5 suítes do guia e a integração.
- **Paralelas e passos do Angelo:** a escala do esforço do Garmin nos FITs reais (#786), a tarefa da busca diária no Agendador, o
  reaceite do `termo@2` no vínculo de teste dele e a consulta de LGPD.

## O que ficou de fora
Como planejado: **tudo o que o atleta vê** (Meta 19: cartão no Início, Conta → Resumos, o "visto", o botão "Gerar feedback da IA" de
período, o prompt de período, o contrato completo e o fechamento da #756); **implementar** a recuperação no pacote de período (lista R1
a R8, meta depois da 19); o feedback mensal; plano por data; aviso por push; aluno real.

## Limitações conhecidas
Detalhes em [[modulos/api]], [[modulos/mobile]], [[modulos/camada-llm]], [[metricas/fatos-periodo]] e no guia.
- **(Resolvido em 23/12/2026, #869: a frase foi trocada.) O `termo@2` dizia que os resumos "ainda não existem e nada deles é enviado hoje"**, e o rascunho de período existe. Sem chave do Groq o
  rascunho responde `provedor_nao_configurado` e nada sai; com dado sintético e só o Angelo, não há aluno enganado. Mas a frase tem de
  estar trocada **antes** da #828 e de qualquer professor ou aluno reais.
- **O pedido leva, com cada exemplo de treino, a modalidade e o tipo** daquele treino do outro aluno; o termo não diz isso (decisão 3 da
  proposta).
- **O `espere_texto` do `429` arredonda para cima** ("60 minutos" para 59,4): informativo.
- **"Atleta" como primeiro nome** nas fixtures faz o rodapé soar como o papel. A Lia sugere "Iara Fixture Chat A" e "Bruno Fixture Chat
  B"; é decisão de quem mantém `worker/carregar_chat` (Duda), sem issue.

## Achados e o que se aprendeu
Todos genéricos; nada do dado real.
- **O gargalo foi a decisão, não o código.** A meta foi estimada em 6 a 7 dias úteis; o código, o guia e a QA entraram no `main` entre
  14/12 e 15/12, em trilhas paralelas, sem conflito entre os PRs de `rotas/feedback_professor.py` (a ordem P1.7b, P1.10, P1.12a, escrita
  na issue, funcionou). O que segura o fechamento é a #828, que espera dois passos do Angelo (a frase do termo e o sim). **Daqui em
  diante:** a pergunta ao Angelo que uma rodada no Groq vai pedir sai **na largada da meta**, não no fim.
- **O termo ficou para trás do código.** A frase do `@2` foi escrita para "os resumos ainda vão chegar" e o rascunho de período a tornou
  falsa no meio da meta; só a documentação (#826) e a QA (#827) viram. **Daqui em diante:** a issue que põe no ar um envio novo à IA
  confere a frase do termo no mesmo PR e, se ela ficar falsa, abre o "PRECISA DO ANGELO" na hora. Na Meta 19, a frase "Hoje o
  aplicativo ainda não mostra esses resumos a você" saiu em 23/12/2026 (decisão do Angelo, #888), quando o atleta passou a ver os resumos.
- **Teste de integração com nome e dado fixos** (#858): a integração do app supunha o aluno "Ana" e "só a semana mais recente com
  treino", e falhava contra a API do guia. **Daqui em diante:** teste contra a API real acha o aluno e o período pela própria API.
- **Corpo ilegível dava `500`** (#856): o `curl` do Git Bash manda acento em cp1252. Corrigido nas rotas de feedback com teste; as rotas
  novas da Meta 19 entram com o mesmo teste.
- **O guia envelhece com os PRs que entram junto dele.** Quatro dos sete achados da #860 (2, 3, 4 e 8) eram números ou textos que
  mudaram com o #857 (mesclado enquanto o guia era escrito sobre um `main` anterior) e com o #859 (depois). **Daqui em diante:** a Nina
  confere os números do guia contra o último PR de código antes da QA.
- **Design-ok na tela viva de primeira**, porque a #773 já trouxe uma rota de captura por estado da spec (lição da Meta 17) e a Lia subiu
  o Expo web em contêiner contra a API real. As 3 ressalvas são de fonte a 2x numa tela de 360, o caso que mais aperta.
- **O cliente pelo gerador** (#833) fechou a dúvida da Meta 17 sobre o `schema.d.ts` ajustado à mão.
- **Falhas só do Windows:** nenhuma nova nesta meta; a lista segue em [[produto/metas/meta-17-feedback-do-professor]].

## PRECISA DO ANGELO
Na volta dele (o time segue em volta; itens no [[produto/roadmap]]):
1. **(Aceito pelo Angelo em 23/12/2026, #869.) Item 23, a frase do `termo@2` e as 3 decisões da proposta** ([[produto/termo-2-texto]], "Proposta de redação da Meta 18"): aceitar
   a troca como redação, sem `termo@3`; "mais adiante poderá incluir" ou "pode incluir" para a recuperação; a modalidade e o tipo do
   exemplo no texto ou fora dele. **Precisa sair antes da #828 e de qualquer professor real.**
2. **Item 15, o sim na hora para a #828** (rascunho de período no Groq, só fixtures), **depois** do item 23.
3. **Item 21, repetir o caso de dor F05 do botão no Groq** (3 a 4 chamadas, só fixture), junto da #828.
4. **Item 24, fechar a Meta 18 com a #828 aberta?** Na Meta 14 a resposta foi "não" (a meta ficou aberta até o Groq). A recomendação
   aqui é **sim**: a #828 vira paralela da Meta 19 e roda na mesma sessão da #836 e do F05, com um sim só na hora. Até a resposta, a #829
   fica aberta.
5. **Item 22, a escala do esforço do Garmin nos FITs reais** (dele ou do Theo; só contagens): o que falta para a #786.
6. **Consulta de LGPD do `termo@2`** (itens 6 e 13), com as duas observações do Caio no adendo 3 (o rascunho de resumo pedido pelo
   professor; o atleta sem professor).
7. **Passos locais:** cadastrar a busca diária no Agendador ([[produto/meta-17-busca-diaria-agendador]]) e reaceitar o `termo@2` no
   vínculo de teste (itens 10, 11, 13 e 17).

## Resultado
**Meta 18 entregue do lado do professor em 15/12, com a rodada no Groq (#828) aberta.** Com dado sintético, o professor escolhe uma
semana ou quinzena fechada, vê as frases do período, escreve, edita e apaga o resumo (até 1.000 caracteres), abre textos antigos e pode
começar de um rascunho da IA que usa os 10 últimos textos dele de qualquer escopo, sem os de aluno desconectado; ao provedor não vão
datas, observação, sono, VFC nem FC de repouso. O atleta ainda não vê nada. Versões no fechamento: `fatos_periodo@1`,
`checagens_periodo@1`, `rascunho_prompt@2`, `checagens_rascunho@1`, `termo@2` (provisório, frase dos resumos a trocar); migrações até a
`0024` (nenhuma nova).

Atual: **Meta 19**, o atleta vê os resumos semanal e quinzenal ([[produto/roadmap]]); depois, a **Meta 20**, a recuperação nos resumos
(lista R1 a R8 do adendo 3).
