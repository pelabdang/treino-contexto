---
tipo: meta
status: em-uso
dono: paulo
atualizado: 2026-12-14
links: [[produto/roadmap]], [[produto/roadmap-arquivo]], [[produto/meta-17-como-rodar]], [[produto/qa-meta-17]], [[produto/meta-17-busca-diaria-agendador]], [[produto/meta-17-esforco-garmin-como-conferir]], [[produto/termo-2-texto]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0013-feedback-automatico]], [[decisoes/0012-check-in-pos-treino]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/feedback-professor]], [[design/telas/checkin]], [[metricas/checagens-rascunho]], [[metricas/feedback-professor-oraculo]], [[modulos/api]], [[modulos/banco]], [[modulos/mobile]], [[modulos/worker]], [[modulos/camada-llm]], [[modulos/ingestao-garmin]], [[produto/metas/meta-16-leitura-do-professor]], [[diario/2026-12-14]], [[glossario]]
---
# Meta 17: feedback escrito pelo professor por treino, rascunho e botão da IA

> **Situação: fechada em 14/12.** Todas as issues do critério estão fechadas (#752 a #755, #757 a #763; a #756 saiu para a Meta 18 em
> 07/12) e o código está no `main` (PRs #765 a #845). A Bia conferiu o critério na #762 (PR #801) num clone limpo seguindo só o guia:
> `tests/test_e2e_meta17.py` com 26 testes, sem data fixa, verdes no SQLite e no Postgres, provedor falso, sem rede; nenhum bug de
> código, 4 divergências de texto do guia (corrigidas no PR #802). A Lia deu **design-ok** nas capturas das telas (PRs #806 e #807, três
> rodadas). A rodada no Groq (#763, PR #845) foi feita com o sim do Angelo, só fixtures: **12 chamadas, 12 respostas, 11 aprovadas**, 1
> reprovada (`forma_sem_verbo`, botão, caso com dor). Não verificados, entre outros (lista abaixo): celular e leitor de tela reais, a
> tela contra a API real, `npm run gerar` com Node, a repetição do caso de dor e a consulta de LGPD do `termo@2`.

## Objetivo
O professor escreve, de dentro da ficha, o **feedback de cada treino**, podendo começar de um **rascunho da IA** que usa os 10 últimos
feedbacks dele como exemplos; o aluno vê o do professor em cima e o da IA só ao tocar "Gerar feedback da IA", marcado "da IA". O
feedback automático por check-in acaba. O `termo@2` pede o novo aceite. Os resumos semanal e quinzenal saíram em 07/12 para a Meta 18
(item 14 de "PRECISA DO ANGELO").

## Entrega visível
- **Professor:** a tela de escrever o feedback de um treino (`/alunos/<id>/treino/<id>/feedback`): aviso de nomes, contador de 700,
  "Usar rascunho da IA", enviar, editar e apagar; na ficha e no treino do aluno, o feedback dele e o "da IA" que o aluno gerou, marcado.
- **Atleta:** no treino, "Do seu professor" em cima (com "editado em dd/mm") e o botão **"Gerar feedback da IA"** em todo treino
  elegível, também sem check-in e sem professor; o feedback automático antigo só aparece no toque, sem nova chamada.
- **API:** `GET`, `PUT`, `DELETE .../feedbacks` e `POST .../feedbacks/rascunho` do professor; `POST /atletas/{id}/feedback-ia` do
  atleta; `feedback_professor` e `feedback_ia` no `GET` da atividade, na ficha e na caixa do dia (adendo 25 da
  [[decisoes/0004-contrato-tela-evolucao]]). `worker.gerar_feedback` só gera com `--operador`.
- **Banco:** migração `0023` (feedback do professor por treino e por período).
- **Termo:** `termo@2` com novo aceite, provisório ([[produto/termo-2-texto]]).
- **Guia:** [[produto/meta-17-como-rodar]]; relatório da QA em [[produto/qa-meta-17]].
- **Paralelas (fora do critério):** a busca diária do Garmin ([[produto/meta-17-busca-diaria-agendador]]) e o esforço percebido e a
  sensação do Garmin pré-preenchendo o check-in ([[produto/meta-17-esforco-garmin-como-conferir]]).

## Critério de pronto
Resultado de cada item conforme a QA da Bia (#762, PR #801, [[produto/qa-meta-17]]), os PRs e as revisões, só com dado sintético.

| Item | Onde | Resultado |
|---|---|---|
| Migração `0023` com os itens 11 e 12 de "A confirmar" da ADR 0019, aprovada pelo Theo | #753 | **ok** (PR #769) |
| **Condição 1 do Caio:** feedback de aluno desconectado fora dos exemplos, com teste do oráculo; os 10 últimos, de qualquer tipo, de todos os alunos conectados | #754, #762 | **ok**. PR #771; na QA, 10 exemplos, 7 depois de desconectar, 7 depois do reaceite, e o teste do oráculo |
| **Condição 2 do Caio:** aviso de nomes na tela de escrever, com teste por estado e design-ok da Lia | #758, #762 | **ok**. `aviso_nomes` com o texto exato da ADR 0019 (QA); faixa neutra acima do campo nos estados capturados (Lia) |
| Nada em nome do professor sem o toque dele; o worker não gera sozinho; antigos só no toque, sem nova chamada | #755, #762 | **ok**. PR #772; na QA, `worker.gerar_feedback` sem `--operador` dá "nada gerado"; o toque devolve o guardado com `uso_ia` e `tentado_em` iguais |
| Botão da IA do atleta sem texto do professor no pedido; feedback de aluno desconectado visível a ele e apagado com a conta | #755, #762 | **ok**. Teste no PR #772 (nenhum texto de professor no pedido); na QA, `worker.excluir_conta` apagou os 5 feedbacks, o `uso_ia` e o `feedback_treino` do atleta, sem tocar o outro |
| Checagens da ADR 0019 (`checagens_feedback@7`, `checagens_rascunho@1`); reprovado não chega ao app nem ao banco; nada em log; tetos (500, 3.500, 14.000) com teste | #754, #755, #762 | **ok**. PRs #771 e #772; na QA, log da API e do e2e sem texto de feedback |
| `termo@2` no código e no texto, na mesma constante, com o `escopo` novo; vínculos na `@1` sem consentimento até o novo aceite; provisório; fala dos resumos que ainda vão chegar; Nina e Caio conferem | #760, #762 | **ok**. PR #785: a Nina conferiu por script que nota e código são idênticos; o Caio revisou o que vai à IA; na QA, `termo_desatualizado`, `404` único e reaceite. Continua provisório |
| Com a API real, nenhuma entrada de semana ou quinzena no app | #758, #759, #762 | **ok**. O código de período **saiu** dos PRs #766 e #767 (guardado nas branches `rafa/773-semana-quinzena-rascunho` e `rafa/774-resumos-rascunho`); na QA, nenhum corpo da API traz período, `422 alvo_invalido` para `semana` e `quinzena` e nenhuma rota de período no OpenAPI |
| Teste por papel no app; frases prontas novas com tamanho máximo e teste de comprimento | #758, #759 | **ok**. `textosPorPapel` e `feedbackNaFicha` (papel e tamanho das frases) no app |
| e2e sem data fixa | #762 | **ok**. As datas saem do dia da execução |
| Telas com teste por estado e design-ok da Lia; QA num clone limpo seguindo só o guia, provedor falso, sem rede | #758, #759, #762, #804 | **ok, com ressalva.** QA no clone limpo, sem rede. Design-ok da Lia em 14/12 depois de três rodadas (PR #806 e spec no PR #807), sobre **capturas** geradas em contêiner com a **API falsa** do app, não sobre a tela contra a API real |
| Uma rodada no Groq só com fixtures do rascunho e do botão, com o sim do Angelo na hora, depois de um ensaio curto | #757, #763 | **ok, com ressalva.** Rodada única em 14/12, `openai/gpt-oss-120b`: rascunho 6 de 6, botão 5 de 6. Não há registro de um ensaio curto separado antes dela |
| Testes | todos | `tests/test_e2e_meta17.py`: 26 verdes no SQLite e no Postgres (QA). Testes da API do passo 11 do guia: `482 passed, 3 skipped`. App (Node 22 no Docker, cópia em LF): as 4 suítes da meta verdes; pasta inteira `889 passed, 1 failed` com tempo maior (a `TelaChat`, fora da meta, uma vez). No PR desta nota (Paulo, em `d152dc5`): `tests/test_e2e_meta17.py` com 26 verdes no SQLite, já com a migração `0024` no `main` |

## O que foi entregue
| Issue | Entrega | PR |
|---|---|---|
| #752 | Roteiro com os números das issues; spec do feedback em uso | #765 |
| #753 | Migração `0023` | #769 |
| #754 | API do feedback do professor por treino e rascunho da IA; adendo 25 da ADR 0004 | #770, #771 |
| #755 | "Gerar feedback da IA" sob pedido, fim do automático, `fatos_treino@3`, `checagens_feedback@7`, `feedback_prompt@10` | #772 |
| #757 | Fixtures sintéticas e oráculo do rascunho e do botão (as de período ficaram no `main` para a Meta 18) | #768 |
| #758 | App do professor: escrever o feedback de treino (só treino) | #767 |
| #759 | App do atleta: feedback do professor e botão da IA no treino (só treino) | #766 |
| #779 | Adendo 2 da ADR 0019: a recuperação entra nos resumos (princípio), antes do texto do `termo@2` | #781 |
| #760 | `termo@2` com novo aceite | #785 |
| #761 | Guia [[produto/meta-17-como-rodar]], módulos, glossário e diário | #798 |
| #762 | QA de ponta a ponta, `tests/test_e2e_meta17.py`, [[produto/qa-meta-17]] | #801 |
| #800 | 4 divergências de texto do guia achadas na QA | #802 |
| #804 | Ajustes de texto, selo "da IA", estado de carregando e rotas de captura dos estados (revisão da Lia) | #806, #807 |
| #763 | Rodada no Groq (só contagens, em [[modulos/camada-llm]] e [[metricas/checagens-rascunho]]) | #845 |
| #764 | Resultado da meta e roteiro | este PR |

**Paralela, busca diária do Garmin** (item 17, fora do critério): #778, comando único com trava, paradas e testes sem rede (PR #782);
#783, guia do Agendador de Tarefas e notas (PR #784).

**Paralela, esforço percebido e sensação do Garmin no check-in (#786)** (item 19, fora do critério): #787, roteiro (PR #788); #789, P14,
adendo 2 da ADR 0012 aceito pelo Theo (PR #790); #796, números das issues (PR #797); #791, migração `0024` e tabela
`checkin_sugestao_garmin` (PR #799); #792, leitor de FIT e `esforco_garmin@1` (PR #803); #793, `sugestao_garmin` no `GET` da atividade,
adendo 26 da ADR 0004 (PR #808); #794, check-in pré-preenchido, com design-ok da Lia em 32 capturas (PR #809; spec nos PRs #805 e #810);
#795, guia [[produto/meta-17-esforco-garmin-como-conferir]] e notas (PR #811). A P15b não abriu (decisão do Angelo de 14/12). Todas as
subtarefas fechadas; **a #786 segue aberta** (ver "O que não foi verificado").

**Em aberto, fora do critério:** #786 (acima); #750 e #745 (Caio, da Meta 16); #680 e #687 (eslint e `tsc` no CI, da Meta 15).

## Decisões (regra de produto)
**Do Angelo:** as de 29/11 e 30/11 estão no [[produto/roadmap-arquivo]], seções "Meta 16" e "Meta 17". No meio da meta:
- **07/12 (item 14):** semanal e quinzenal saem para a Meta 18. **(item 16, resposta (a)):** o `termo@2` já fala dos resumos, um aceite
  só. **(item 17):** busca diária do Garmin como paralela.
- **08/12 (item 18 (b)):** sim de princípio, a recuperação entra nos resumos; o `termo@2` já diz isso.
- **14/12 (item 19):** a #786 entra como paralela desta meta; a P15b não abre: o esforço do relógio vale só quando o FIT trouxer.
  **(item 20, resposta (b)):** a Meta 18 é dividida em professor (Meta 18) e atleta (Meta 19).
- **14/12 (#763):** sim na hora para a rodada no Groq só com fixtures.

**Do Theo:** o `termo@2` mantém sono, VFC e FC de repouso no trecho dos resumos, contra a sugestão A do Caio, para não abrir `termo@3`
(PR #785); a P15b condicional no aceite da P14 (PR #790); o código de período sai dos PRs do app em vez de ficar escondido (#766, #767).

**Da Lia:** o rodapé do professor sem pronome, "<Primeiro nome> lê este texto no treino." (PR #807).

## O que não foi verificado
- **Celular de verdade e leitor de tela real** (TalkBack, VoiceOver): nem na QA nem na revisão da Lia. Amarrado ao ensaio (decisão 10
  da Meta 11).
- **A tela viva contra a API real:** a QA não subiu o Expo web contra a API (a máquina não tem Node fora do Docker); os testes do app e as
  capturas da Lia usam a API falsa do app. O formato foi conferido por leitura contra o OpenAPI na revisão dos PRs #766 e #767 (que achou
  o `feedback_professor` como lista, corrigido no `c97ac48`), não na tela rodando.
- **O aceite do `termo@2` e o estado "termo desatualizado" na tela:** fora do veredito da Lia (item 4 da lista da Bia).
- **A escala do esforço do Garmin nos FITs reais:** o esforço de 10 a 100 e a sensação em 0, 25, 50, 75 e 100 vêm do adendo 2 da ADR 0012
  e **não foram conferidos com FIT reais**. É um passo manual do Theo ou do Angelo, na máquina dele, que imprime **só contagens**
  (`distintos` e `fora`) ([[produto/meta-17-esforco-garmin-como-conferir]]). Se `fora` passar de zero, a regra sobe para
  `esforco_garmin@2` por nova decisão.
- **`npm run gerar` do cliente com Node:** nos PRs #808 (#793) e #840 (#819, Meta 18) o `schema.d.ts` foi ajustado **à mão** no formato
  do gerador, com o carimbo recalculado, porque a máquina não tinha Node; o `test_contrato_cliente.py` passa, mas ninguém rodou o gerador
  para conferir que não há diferença.
- **O caso de dor do botão repetido:** a única reprovação da rodada (F05, `forma_sem_verbo`) apareceu uma vez em 6 e sem o texto
  guardado; não dá para dizer se é o prompt ou variação do modelo. É o mesmo tipo das rodadas #403 e #405. A proposta do PR #845 é
  repetir só o F05 do botão (3 a 4 chamadas); se repetir, a mudança é de redação do prompt e fica com o Theo. Também não exercitados
  na rodada: a segunda tentativa do rascunho, `pedido_grande_demais`, clima `sem_posicao` e `falha`, natação no botão e os tokens por
  chamada.
- **Consulta de LGPD do `termo@2`:** não feita; o termo segue provisório, só o Angelo e dado sintético. As duas observações do Caio no
  adendo 3 da ADR 0019, aceitas pelo Theo como itens de redação e de consulta, sem `termo@3`, seguem abertas: (1) a frase explícita de
  que o professor também pode pedir o rascunho de um resumo (o bloco do rascunho no `@2` fala só de um treino), ajuste de redação
  **antes** de o texto ir ao ar; (2) a consulta de LGPD deve olhar o atleta **sem professor**, que não aceita termo nenhum e já usa o
  botão com sono, VFC e FC de repouso. A Nina também levantou na revisão do PR #785 se consentir hoje um envio futuro vale.
- **A exclusão da sugestão do Garmin pelo e2e:** a QA rodou num `main` sem a `0024` (ela entrou pelo PR #799, 23 minutos
  antes do merge da QA), e o relatório a dá como fora. O e2e percorre toda tabela com `atleta_id`, mas não grava sugestão, então só a vê vazia; quem prova a exclusão com uma linha é o
  teste unitário `test_exclusao.py` (PR #799).
- Também não: a tarefa da busca diária no Agendador do Angelo (passo dele); a busca contra a conta real do Garmin; o passo 10 da Meta 15
  e o reaceite do `termo@2` no vínculo de teste dele (itens 10, 11 e 13 de "PRECISA DO ANGELO").

## O que ficou de fora
Como planejado: os resumos semanal e quinzenal (Metas 18 e 19); **como** a recuperação entra nos resumos (P0 da Meta 18, feita) e a
implementação dela (meta depois da 19); a #786 no critério; o feedback mensal; filtro de nomes; plano por data; aviso por push; aluno
real e a revisão jurídica do termo; servidor e deploy (Meta 13 pausada).

## Limitações conhecidas
Detalhes em [[modulos/api]], [[modulos/mobile]], [[modulos/camada-llm]], [[metricas/checagens-rascunho]] e no guia.
- **O provedor falso devolve sempre o mesmo texto:** o estilo dos exemplos, `texto_reprovado` e `provedor_erro` ficam só nos testes
  unitários.
- **A primeira chamada de um processo frio levou 15 e 18 s** na rodada, a 2 a 5 s do `LLM_TIMEOUT_S=20`; com a API já quente é menos
  provável, mas vale observar no botão.
- **O nome do aluno** no começo da frase ou em minúsculas ainda passa nas checagens do chat (#745); o rascunho reprova nome no começo da
  frase (`checagens_rascunho@1`).
- **A sugestão do Garmin só existe para a conta do Angelo** enquanto a busca for o piloto local da #335.

## Achados e o que se aprendeu
Todos genéricos; nada do dado real.
- **PRs entrelaçados (#766 e #767).** A branch do #766 recebeu um merge da branch do #767 e o CI falhou num teste do outro PR. O Rafa
  desemaranhou com um commit que restaura só o conteúdo do #766, **sem force push**, mas o histórico guarda o merge antigo e os dois
  mexiam em `TelaTreino.tsx`, `api-falsa.mjs`, `capturas-lib.js` e `mobile.md`; foi preciso fixar a ordem (o #767 primeiro). **Daqui em
  diante:** nunca mesclar a branch de outro PR aberto; quando dois PRs tocam os mesmos arquivos, a issue já diz quem entra primeiro.
- **A API falsa divergiu da real** (`feedback_professor` como objeto na falsa, lista na real): os testes do app passavam e a tela real
  abriria sempre vazia. Só a revisão contra o OpenAPI pegou. **Daqui em diante:** a API falsa de cada tela nova é conferida contra o
  OpenAPI no mesmo PR que liga a tela na API real.
- **Código escrito antes de a meta mudar.** Os PRs do app nasceram com semana e quinzena e foram cortados depois da decisão de 07/12; o
  corte custou commits e conflitos. O código ficou em branches para a #773 e a #774.
- **Conflitos de documentação em paralelo:** `docs/modulos/mobile.md`, `docs/modulos/api.md`, `docs/modulos/camada-llm.md` e a nota do
  oráculo foram tocados por vários PRs ao mesmo tempo (#766, #767, #771, #772). Ajudou o que o #772 fez: copiar byte a byte o arquivo de
  código comum do #771 e ensaiar o merge antes. As specs foram para PRs de docs separados da tela (#805, #807, #810), o que deixou a
  revisão da Lia andar sem travar o código.
- **Falhas só do Windows**, repetidas em vários PRs e que também falham no `main` limpo nessa máquina (o CI passa):
  `test_carga_oraculo::test_zips_versionados_sao_os_do_gerador`; `test_buscar_garmin::test_arquivo_de_ids_tem_so_o_par_e_permissao_0600`
  (permissão `0600`); `test_e2e_meta3::test_3_nome_guardado_e_atleta_id_sha256`; `test_e2e_meta9::test_20`; o determinismo de
  `test_fixtures_clima`, `test_fixtures_garmin` e `test_fixtures_saude` (fim de linha com `autocrlf`); no app, o `tema.test.tsx` com
  `docs/design/tokens.md` em CRLF e estouros de tempo do jest no Docker. Também o `test_e2e_meta11` com o venv editável apontando para o
  checkout principal (corrigido no PR #785 pelo `PYTHONPATH` dos subprocessos). **Daqui em diante:** um PR que cita "falha do Windows"
  aponta para esta lista; falha fora dela é tratada como nova.
- **O `test_17` da Meta 6 acusou a chave nova.** `test_17_nenhum_valor_de_saude_na_api` procura nomes de chave de saúde por expressão e
  pegou `sugestao_garmin` (por "garmin"). A saída foi uma exceção explícita e estreita, só dessa chave e só nas respostas do atleta dono,
  com os campos de dentro ainda sob a regra (PR #808). Bom sinal: o teste antigo fez o trabalho dele.
- **Máquina sem Node:** o cliente foi regerado em contêiner `node:22` em uns PRs e ajustado à mão em outros (#808, #840). Na Meta 18, a
  #833 regera o cliente com o gerador, em contêiner, e confere a diferença.
- **O design-ok levou três rodadas** porque os estados de erro, carregando, limite e diálogos não tinham rota de captura; a #804 criou as
  rotas. **Daqui em diante:** a tela nova já vem com uma rota de captura por estado da spec.
- **A paralela #786 coube no mesmo dia** (P14 a P18 em 14/12) sem tocar o caminho crítico, porque a decisão sem código (P14) veio antes
  e o critério dela era próprio.
- **A rodada no Groq ficou para o fim**, apesar do plano de rodá-la assim que a P3 e a P4 entrassem (08/12): esperou o sim do Angelo,
  que veio em 14/12. Correu sem `429` e sem erro, numa só passada.

## PRECISA DO ANGELO
Na volta dele (o time segue em volta delas; itens no [[produto/roadmap]]):
1. **Repetir só o F05 do botão no Groq** (3 a 4 chamadas, só fixtures): o sim na hora. Pode ir junto da rodada da Meta 18 (#828).
2. **Conferir a escala do esforço do Garmin nos FITs dele** (ou o Theo): passo manual, só contagens; nada vai ao repositório. É o que
   falta para a #786.
3. **Consulta de LGPD sobre o `termo@2`**, com as duas observações do Caio (rascunho de resumo pedido pelo professor; atleta sem
   professor). Sem ela, só o Angelo e dado sintético.
4. **Passos locais dele:** reaceitar o `termo@2` no vínculo de teste (com o passo 10 da Meta 15) e cadastrar a busca diária no
   Agendador.

## Resultado
**Meta 17 fechada em 14/12.** Com dado sintético, o professor escreve, edita e apaga o feedback de cada treino, pode começar de um
rascunho da IA que usa os 10 últimos feedbacks dele sem os de aluno desconectado, e vê o aviso de nomes; o aluno vê o do professor em
cima e o da IA só no toque, também sem check-in e sem professor; o worker não gera mais sozinho; o `termo@2` pede o novo aceite. No Groq,
11 de 12 aprovadas. Em paralelo, a busca diária do Garmin e o check-in pré-preenchido pelo relógio entraram. Versões no fechamento:
`termo@2` (provisório), `fatos_treino@3`, `feedback_prompt@10`, `checagens_feedback@7`, `rascunho_prompt@1`, `checagens_rascunho@1`,
`esforco_garmin@1`; migrações até a `0024`.

Atual: **Meta 18**, o professor escreve o feedback de semana e quinzena, com rascunho da IA (em andamento desde 14/12); depois, a
**Meta 19**, o atleta vê os resumos ([[produto/roadmap]]).
