---
tipo: meta
status: em-uso
dono: paulo
atualizado: 2026-12-23
links: [[produto/roadmap]], [[produto/roadmap-arquivo]], [[produto/meta-19-como-rodar]], [[produto/meta-19-qa]], [[produto/termo-2-texto]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/feedback-professor]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[modulos/api]], [[modulos/api-client]], [[modulos/mobile]], [[modulos/camada-llm]], [[produto/metas/meta-18-resumos-semanal-quinzenal]], [[produto/metas/meta-17-feedback-do-professor]], [[diario/2026-12-23]], [[glossario]]
---
# Meta 19: o atleta vê os resumos semanal e quinzenal

> **Situação em 23/12: fechada.** Todas as issues com label `meta-19` fecharam (#821, #822, #824, #825, #774, #834, #835, #836 e as
> achadas #868, #878, #886, #887 e #888; o guarda-chuva #756 fechou com a #825). O código está no `main` (15 PRs, #866 a #890, todos de
> 23/12). A QA da Bia (#835, PR #885, [[produto/meta-19-qa]]) achou o critério atendido na API, no banco, no provedor falso e na
> integração do app, **sem bug de código**, com o e2e verde **no SQLite e no Postgres**. A Lia deu **design-ok na tela viva** sem ajustes
> novos (comentário no PR #885). A rodada no Groq do botão de período (#836) rodou com o sim do Angelo: 6 de 8. O `termo@2` diz o que o
> atleta vê e pede desde a #888 ("sim para as 3" do Angelo). **Seguem abertas, fora do critério:** a #880 (lista de verbos da checagem
> `forma_sem_verbo`) e a #873 (F05 do botão de treino), as duas de ciência, que entram no planejamento da Meta 20.

## Objetivo
O aluno vê o resumo semanal e quinzenal do professor em cima e o da IA só ao tocar "Gerar feedback da IA", marcado "da IA", num cartão
no Início quando há resumo novo e na lista em Conta → Resumos. É a segunda metade da antiga Meta 18 (divisão de 14/12, item 20, resposta
(b) do Angelo).

## Entrega visível
- **App do atleta:** cartão do resumo no Início (com o texto do professor, "Ler resumo ›", ou com o botão "Gerar feedback da IA"; um por
  vez, some depois de lido e volta quando o professor edita), Conta → Resumos (quinzena antes da semana no empate) e a tela de um resumo
  (o do professor em cima, o "Da IA" embaixo, com os estados `nao_pedido`, `pronto`, `desatualizado`, `indisponivel`, `429` e sem
  internet), ligado na API real (#875); Início e abas que aguentam fonte grande (#883).
- **App do professor:** o cartão "Da IA" do período que o aluno gerou, só leitura e recolhido, na tela de escrever o resumo; some quando
  fica desatualizado.
- **API:** `GET /resumos` (`itens`, `resumo_novo`), o `GET` de um período, `PUT .../visto` (#871) e o `POST /feedback-ia` de semana e
  quinzena, com o guardado em dia sem gastar o contador e a linha `sem_feedback` com `tentativas = 0` no `429` (#874).
- **Ciência:** `feedback_periodo_prompt@1` e a geração do "da IA" do período (`feedback_ia_periodo`, `pacote_visto`, desatualizado,
  nada em log; #866); `feedback_periodo_prompt@2` (#879): toda linha tem verbo, inclusive a de ausência.
- **Contrato e cliente:** teste de contrato das rotas de período do atleta contra o adendo 25 da
  [[decisoes/0004-contrato-tela-evolucao]], cliente conferido; **fecha a #756** (#877).
- **Termo:** `termo@2` com a frase dos resumos trocada duas vezes por redação, sem `termo@3` e sem migração: a da Meta 18 (#869, PR
  #870) e a da Meta 19 (#888, PR #890: o atleta vê o que o professor escreveu e pode pedir o "da IA" do período; o professor vê esse
  texto). [[produto/termo-2-texto]].
- **Guia e QA:** [[produto/meta-19-como-rodar]] (#882, acertos no #889) e [[produto/meta-19-qa]] com `tests/test_e2e_meta19.py` (#885).
- **Sem migração:** o `main` segue na `0024`.

## Critério de pronto
Resultado de cada item conforme a QA da Bia (#835, PR #885), o design-ok da Lia (comentário no PR #885), a rodada da #836, os PRs e as
revisões, só com dado sintético.

| Item | Onde | Resultado |
|---|---|---|
| "Gerar feedback da IA" de período com o prompt de período (sem exemplos do professor), `checagens_periodo@1` e uma nova tentativa; ao provedor **sem datas, sem a observação, sem sono, VFC e FC de repouso, sem texto de professor** (teste com o oráculo); reprovado não chega ao app nem ao banco; desatualizado quando o pacote muda; nada em log | #821, #822, #835 | **ok.** PRs #866 e #874. Na QA, o provedor falso que grava o pedido levou só o prompt e `{"fatos": pacote}` (na nova tentativa, só os códigos em `reprovado_antes_por`), sem data, observação, recuperação, texto de professor, exemplo, nome nem id; `texto_reprovado` e duas reprovações sem texto no banco; `desatualizado` sem o texto antigo; log sem texto |
| `resumo_novo`, o "visto" (com a exceção do cartão com botão) e o pedido que falhou registrado (`sem_feedback` com `tentativas = 0` no `429`), com teste | #824, #822, #774, #835 | **ok.** PRs #871, #874 e #875. As duas condições do `resumo_novo`, o `GET` que nunca grava o "visto", a edição que traz o resumo de volta, o `429` com a linha `sem_feedback` (`limite_de_chamadas`, `tentativas = 0`). O "visto" só depois do `200` do botão é do app: conferido pela integração e pelo `rotaResumos`, sem navegador |
| Contrato de período completo contra o adendo 25, cliente regerado, **#756 fechada** | #825 | **ok.** PR #877; a #756 fechou em 23/12 |
| Telas do atleta com teste por estado, frases prontas com tamanho máximo e teste de comprimento, ligadas na API real, design-ok da Lia na tela rodando; e2e sem data fixa; QA num clone limpo seguindo só o guia, provedor falso, sem rede | #774, #834, #835 | **ok, com ressalva.** PRs #867 (API falsa, rotas de captura por estado), #875 (API real, integração sem nome nem dado fixo) e #883 (fonte grande). Design-ok da Lia **na tela viva** (Expo web em contêiner `node:22` contra a API do guia), a 390, 360 e 360 com fonte a 2x, claro e escuro, sem ajuste novo. **Ressalva:** vazio, erro, carregando e sem internet **da lista** só nas rotas de captura (fixtures, aprovadas no #867), não ao vivo |
| Uma rodada no Groq **do botão da IA de período**, só fixtures, com o sim do Angelo na hora | #836 | **ok, com ressalva.** PR #876: 8 chamadas, 6 aprovadas, 2 reprovadas (R06, `forma_sem_verbo`). **Ressalva:** a correção que veio dela, o `feedback_periodo_prompt@2` (#879), **não rodou no Groq**; nem a #880 |
| Sem termo novo: o que o botão leva à IA está dentro do `termo@2` (Nina e Caio na QA), com a frase dos resumos trocada antes da #836 e sem o "ainda não mostra esses resumos a você" | #888, #835 | **ok.** O conteúdo de cada bloco do pacote tem a sua frase no termo (conferido no e2e). Os dois achados de redação da QA (a frase falsa e "quem pede") foram resolvidos na #888 (PR #890) com o "sim para as 3" do Angelo, sem `termo@3`. A frase da Meta 18 (#869) tinha sido trocada antes da #836 |
| As rotas novas do atleta com o teste do corpo ilegível (`400`, #856) e o e2e verde também no Postgres | #835 | **ok.** Byte cp1252, JSON malformado e corpo vazio dão `400` ou `422`, nunca `500`; o `PUT .../visto` não lê corpo. e2e no Postgres: 26 de 26, com **14 pedidos ao mesmo tempo dando 10 `200` e 4 `429`** e o `uso_ia` em 10 (a reserva com `FOR UPDATE` trava de verdade) |
| Testes | todos | `tests/test_e2e_meta19.py`: 25 verdes e 1 pulado no SQLite (o do Postgres), 26 verdes no Postgres (QA). **De novo no PR desta nota**, no `main` `25f8720` (depois do #890), junto do e2e da Meta 18: `56 passed, 1 skipped` em 37 s, SQLite, sem chave de provedor no ambiente. API do passo 15 do guia: `436 passed`. App (Node 22 no Docker): 6 suítes, `194 passed`; integração contra a API de pé, 4 de 4 |

## O que foi entregue
| Issue | Entrega | PR |
|---|---|---|
| #821 (P1.8) | Prompt de período do atleta (`feedback_periodo_prompt@1`) e geração do "da IA" do período | #866 |
| #774 (P3) | App do atleta contra a API falsa (cartão no Início, Conta → Resumos, tela de um resumo, rotas de captura) | #867 |
| #869 (Meta 18, item 23) | `termo@2`: nova frase dos resumos de período e a modalidade e o tipo dos exemplos | #870 |
| #824 (P1.11) | `GET /resumos` com `resumo_novo`, um período e `PUT .../visto` | #871 |
| #828 (Meta 18, P6) | Rodada no Groq do rascunho de período e repetição do F05 do botão, só contagens | #872 |
| #822 (P1.9) | `POST /feedback-ia` de semana e quinzena, com o `429` gravado | #874 |
| #774 (P3) | App do atleta na API real, API falsa alinhada ao OpenAPI, integração sem dado fixo | #875 |
| #836 (P6) | Rodada no Groq do botão de período e ensaio com o provedor falso, só contagens | #876 |
| #825 (P1.12) | Contrato das rotas de período do atleta, cliente conferido; fecha a #756 | #877 |
| #878 (achado da #836) | `feedback_periodo_prompt@2`: toda linha tem verbo, inclusive a de ausência | #879 |
| #834 (P4) | Guia [[produto/meta-19-como-rodar]], glossário, notas de módulo e diário | #882 |
| #868 e #887 (achados) | Início e abas com fonte grande; `jest.setTimeout` no `rotaResumos` | #883 |
| #835 (P5) | QA de ponta a ponta, `tests/test_e2e_meta19.py` (SQLite e Postgres), [[produto/meta-19-qa]] | #885 |
| #886 (achado da QA) | Acertos do guia (passos 8, 13 a 16; `127.0.0.1` no Postgres) | #889 |
| #888 (achados 1 e 2 da QA) | `termo@2`: o atleta vê e pede os resumos; o professor vê o "da IA" de semana e quinzena | #890 |
| #837 (P7) | Resultado da meta e roteiro | este PR |

**Proposta que não entrou:** o PR #881 (rascunho da redação do termo) ficou substituído pelo #890. **Ajuste da Meta 18 que esta meta
pediu antes:** a #863 (diálogo empilhado com fonte grande e os outros 2 ajustes da Lia), PR #864, em 15/12.

**Abertas, fora do critério** (`gh issue list --label meta-19 --state open`: só a #837 até este PR): **#880** (a checagem
`forma_sem_verbo` reprova frases de ausência corretas, porque "há", "existe" e "consta" não estão em `VERBOS`), **#873** (o F05 do botão
de treino reprova 2 de 4 por `forma_sem_verbo`), **#884** (Início do atleta: "Pergunte ao seu treino", Conversas e números grandes com
fonte grande, visto de novo pela Lia) e a paralela da Meta 17 **#786** (escala do esforço do Garmin nos FITs reais, item 22). A **#829**
(resultado da Meta 18) fecha com este PR: a #828 rodou em 23/12 (PR #872) e a contagem foi registrada em
[[produto/metas/meta-18-resumos-semanal-quinzenal]].

## Como foi verificado
- **e2e:** `tests/test_e2e_meta19.py` (Bia, #835), 26 testes, sem data fixa (as semanas saem do dia da execução, no fuso do atleta),
  provedor falso que grava o pedido e aceita uma fila de respostas, guarda de rede no processo e nos subprocessos, sem chave de provedor.
  **SQLite e Postgres** (banco vazio e próprio, `postgres:16` descartável, nunca a 5433, `127.0.0.1` em vez de `localhost`). Verde de
  novo neste PR no SQLite, depois do #890 que mexeu no e2e.
- **QA da Bia** num clone limpo seguindo só o guia: as duas condições do `resumo_novo`, o "visto", o botão em todos os estados, o `429`
  compartilhado entre treino e período, o que vai ao provedor, o "da IA" do aluno na API do professor, o atleta desconectado, só o próprio
  atleta (`404` uniforme), fora das 12 semanas, erros, `400` do corpo ilegível, exclusão da conta, teste por papel e o `termo@2` contra o
  pedido. Nenhum bug de código; 2 achados de produto no termo (resolvidos na #888), 1 de teste do app (#887) e 6 do guia (#886).
- **Design-ok da Lia na tela viva** (comentário no PR #885): `origin/main` `d2af5a2` (com o #883), API do guia com SQLite, provedor falso
  e dado sintético, Expo web em contêiner `node:22`, como `atleta1` e `professor1`, a 390, 360 e 360 com fonte a 2x (aproximação),
  claro e escuro. Início, Conta → Resumos, a tela de um resumo em `desatualizado`, `indisponivel`, `429` e sem internet, e o cartão
  "Da IA" do professor. Sem ajuste novo para a Rafa.
- **Rodada no Groq do botão** (#836, PR #876): o Theo, com o sim do Angelo de 23/12, só fixtures, só contagens (abaixo).
- **Conferência do `termo@2`:** Caio (comentário no PR #881) e Nina, com os blocos 2 e 3 de [[produto/termo-2-texto]] iguais ao código
  (conferido por script no #890).

## As rodadas no Groq de 23/12 (só contagens)
Mesma configuração das rodadas anteriores: camada do `main`, Groq, `openai/gpt-oss-120b`, plano gratuito, `LLM_MAX_TOKENS=1200`,
`LLM_REASONING_EFFORT=low`, 65 s entre chamadas, a chave só no `.env` do Angelo. Nenhum texto gerado gravado, impresso ou copiado.
Detalhe em [[modulos/camada-llm]].
- **Botão de período, #836 (`feedback_periodo_prompt@1`, `checagens_periodo@1`, `fatos_periodo@1`):** **8 chamadas** (7 pacotes, 1 com
  nova tentativa), **6 aprovadas, 2 reprovadas por `forma_sem_verbo`, as duas no R06** (semana sem série de forma e sem carga pela PSE).
  A nova tentativa não corrigiu. Nenhum `429` nem erro do provedor. Pacotes de 477 a 979 caracteres (teto 3.500), prompt de 3.157 (teto
  4.000); 3,16 a 3,23 caracteres por token (a estimativa de 3,5 subestima uns 9%). A frase da dor passou nos dois casos com dor; R05 não
  rodou (teto de 8).
- **Rascunho de período e F05 do botão de treino, #828 (Meta 18, mesma sessão):** **8 chamadas, 6 aprovadas.** Rascunho de período
  (`rascunho_prompt@2`): 4 chamadas, 3 aprovadas, **`numero_por_extenso` 1 em 4, na quinzena** (R07); rascunho de treino 1 de 1; F05 do
  botão de treino 2 de 3, com 1 `forma_sem_verbo` (somado à Meta 17, 2 de 4: virou a #873).
- **Leitura do Caio (#878, medido em memória, sem rodar o modelo):** a hipótese dos fragmentos "Sem ..." estava errada (`_tem_verbo`
  aceita linha que começa com "sem"). O que reprova é a frase de ausência com "há" ("Não há carga pela PSE.", "Não há check-in."),
  porque **"há" não está em `checagens.VERBOS`**: causa provável das duas reprovações do R06, não confirmada porque o texto não foi
  guardado. O `feedback_periodo_prompt@2` (#879) contorna no prompt (manda "teve", "ficou" ou "foi" e dá as frases prontas de ausência);
  a checagem não mudou. A decisão sobre a lista de verbos (ampliar ou manter) é a **#880**, aberta; pode ser também a causa do F05 da
  #873, não verificado.

## Decisões (regra de produto)
**Do Angelo:**
- **14/12 (item 20, resposta (b)):** dividir a antiga Meta 18: o professor escreve (18), o atleta vê (19), com duas rodadas no Groq
  (#828 e #836), cada uma com o seu sim, duas QAs, dois guias e dois resultados.
- **23/12 (item 23, #869):** a frase do `termo@2` sobre os resumos da Meta 18 trocada como redação, sem `termo@3`, com "mais adiante
  poderá incluir" para a recuperação e a modalidade e o tipo do exemplo no texto.
- **23/12 ("sim para as 3", #888):** (1) a redação da Meta 19 entra como redação, sem `termo@3` e sem migração; (2) o termo e o `escopo`
  dizem que o professor também vê o "da IA" de semana e quinzena; (3) o atleta sem professor segue para a consulta de LGPD (observação 2
  do adendo 3 da [[decisoes/0019-feedback-escrito-pelo-professor]]), sem mudança de código.
- **23/12:** o sim na hora para a #828 (com a repetição do F05, item 21) e para a #836, na mesma sessão. Com a #828 feita, o item 24
  (fechar a Meta 18 com a #828 aberta) perdeu o objeto.

**Do Theo:**
- **`feedback_periodo_prompt@2`** (#878, PR #879), com a revisão do Caio: a regra "toda linha tem verbo conjugado" vale também para a
  linha de ausência, com frases prontas; nunca "há", "existe" ou "consta"; nunca só rótulo e valor. As `checagens_periodo@1` não
  mudaram. A linha guardada com o `@1` segue válida (mudar o prompt não desatualiza).

**Da Lia:** a lista de resumos **não** traz o nome do professor (#867).

## O que não foi verificado
- **Celular de verdade, `fontScale` real a 2x, `adjustsFontSizeToFit` no aparelho e leitor de tela** (TalkBack, VoiceOver): nem na QA
  nem no design-ok. Amarrado ao ensaio (decisão 10 da Meta 11; item 1 de "PRECISA DO ANGELO").
- **O `feedback_periodo_prompt@2` no Groq:** só o provedor falso e o teste de que as frases novas passam nas checagens. Não se sabe se o
  modelo passa a obedecer. Idem a **#880** (a lista de verbos) e o efeito dela no F05 do botão de treino (#873). Uma nova rodada pede
  novo sim do Angelo na hora.
- **Vazio, erro, carregando e sem internet da lista** (Conta → Resumos): só nas rotas de captura, com fixtures (#867); a Lia viu ao
  vivo o sem internet da tela de um resumo, não o da lista.
- **O `indisponivel` "não está ligado neste app"** (provedor `groq` sem chave) e o diálogo da #863 na tela viva; o `periodo_texto` de 31
  caracteres da quinzena que cruza o ano (só em janeiro); o cartão "Da IA" do professor sumindo no `desatualizado` (visto só na API).
- **As datas fixas** (horário de verão, quinzena que cruza o ano, semana com buraco) com a API de pé: só nos testes unitários.
- **A suíte inteira do app** (`npm test`): só as 6 suítes do guia e a integração.
- **No Groq:** quinzena com forma `ok` (nenhuma fixture), o R05, `pedido_grande_demais`, o limite por hora e `tipos_omitidos`.
- **Passos do Angelo:** a escala do esforço do Garmin nos FITs reais (#786, item 22), a tarefa da busca diária no Agendador, o reaceite do
  `termo@2` no vínculo de teste dele e a consulta de LGPD.

## O que ficou de fora
Como planejado: sono, VFC e FC de repouso nos resumos (Meta 20, lista R1 a R8 do adendo 3); o feedback mensal; plano por data; aviso
por push; aluno real.

## Limitações conhecidas
Detalhes em [[modulos/api]], [[modulos/mobile]], [[modulos/camada-llm]], [[metricas/checagens-periodo]] e no guia.
- **`forma_sem_verbo` reprova frases de ausência corretas** ("Não há ..."), em treino, rascunho e período (#880). O prompt de período
  contorna; os prompts de treino não. O botão trata como `texto_reprovado` (o atleta vê `indisponivel` e pode tentar de novo); nada trava.
- **Com dor marcada no período, o provedor falso dá `texto_reprovado`** (o texto de teste não traz a frase da dor): é o único jeito de ver
  esse estado sem Groq, e o guia o usa.
- **`resumo_novo` sem professor** é a última semana fechada com treino: o atleta o tem antes de qualquer texto. **Pode apontar uma semana
  fora das 12** se for a única com texto do professor ainda não aberta. Não é erro.
- **A primeira montagem das telas no Docker do Windows** passa dos 5 s do Jest (`rotaResumos`, resolvido com `jest.setTimeout`, #883).
- **"Atleta" como primeiro nome** nas fixtures segue soando como o papel no rodapé do professor (a Lia sugeriu "Iara Fixture Chat A");
  decisão da Duda, sem issue.

## Achados e o que se aprendeu
Todos genéricos; nada do dado real.
- **A meta coube num dia de PRs; o que esperou foi a decisão, de novo.** Estimada em 4 a 5 dias úteis, a meta ficou parada de 15/12 a
  23/12 (nenhum PR no `main`) e os 15 PRs (#866 a #890) entraram em 23/12, em trilhas paralelas, sem conflito. O que destravou foi o Angelo
  responder os itens 23, 15, 21 e o sim da #836 **numa sessão só**, como a revisão da Meta 18 propôs. **Daqui em diante:** as perguntas
  que a meta vai exigir (termo e sim do Groq) saem na largada, juntas, e o time marca com o Angelo a sessão da rodada.
- **O termo ficou para trás do código outra vez, mas foi visto a tempo.** A #875 tornou falsa a frase "ainda não mostra esses resumos" e
  a QA achou que o termo não dizia **quem pede** o "da IA" de período. A Nina viu no guia (#834) antes da QA, a proposta (#881) saiu no
  mesmo dia e a troca (#888) entrou antes do fechamento. **Daqui em diante:** o PR que liga um envio novo à IA ou uma tela nova traz a
  frase do termo conferida **no mesmo PR** (ou o PR espera a troca); na Meta 20, a mudança do "mais adiante poderá incluir" entra antes de
  a recuperação ir ao pedido.
- **A reprovação do modelo era da checagem.** A nova tentativa do R06 não corrigiu, e a medida em memória do Caio (#878) mostrou que a
  frase de ausência correta reprova porque "há" falta na lista. **Daqui em diante:** antes de mudar um prompt por causa de uma reprovação,
  passar as frases candidatas pela checagem em memória; e a rodada guarda o trecho reprovado só em memória, para o Caio ler sem gravar.
- **Postgres no e2e, enfim, e com valor:** o teste de 14 pedidos ao mesmo tempo só faz sentido no Postgres (`FOR UPDATE`). No Windows,
  `127.0.0.1` em vez de `localhost` (10 s por conexão com `localhost`).
- **O guia conferido contra o último PR de código** reduziu os achados (6, todos baixos, contra 7 na 18), mas o passo do `429` ainda
  trazia números que não batiam com os comandos. **Daqui em diante:** passo que conta chamadas diz "peça até o contador chegar a N".
- **Tela viva de primeira, de novo:** a rota de captura por estado já no PR da tela (#867) e o Expo web em contêiner contra a API do
  guia. Ficaram só fixtures para os estados de lista vazia, erro e carregando.
- **A fonte a 2x a 360 segue sendo o caso que quebra** (#868 corrigida; #884 aberta). Vale pôr a 360 com fonte a 2x no teste de cada tela
  nova (`tetoDeFonte`).
- **Falhas só do Windows:** o tempo do Jest na primeira montagem (#887) e o `localhost` do Postgres; a lista segue em
  [[produto/metas/meta-17-feedback-do-professor]].

## PRECISA DO ANGELO
Na volta dele (o time segue em volta; itens no [[produto/roadmap]]):
1. **Meta 20, na largada (item 25):** a troca, como redação e sem `termo@3`, do "Mais adiante o resumo também poderá incluir o sono, a
   VFC e a FC de repouso" por uma frase no presente, que entra **antes** de a recuperação ir ao pedido; e o sim na hora para a rodada no
   Groq da Meta 20, que confirma também o `feedback_periodo_prompt@2` e a #880.
2. **Item 22:** a escala do esforço do Garmin nos FITs reais (só contagens), o que falta para a #786.
3. **Consulta de LGPD do `termo@2`**, com o atleta sem professor (decisão 3 da #888 e observação 2 do adendo 3).
4. **Passos locais:** reaceitar o `termo@2` no vínculo de teste e cadastrar a busca diária no Agendador.
5. **Celular de verdade:** sem data, amarrado ao ensaio.

## Resultado
**Meta 19 fechada em 23/12.** Com dado sintético, o atleta vê no Início o cartão do resumo novo e em Conta → Resumos a lista de semanas e
quinzenas; abre um resumo com o texto do professor em cima e pode tocar "Gerar feedback da IA" para o texto da IA do período, marcado
"Da IA", que o professor também lê. Ao provedor vão só o prompt e o pacote do período, sem datas, observação, sono, VFC, FC de repouso,
texto de professor nem exemplos. Versões no fechamento: `fatos_periodo@1`, `checagens_periodo@1`, `feedback_periodo_prompt@2` (o `@1`
foi o que rodou no Groq), `rascunho_prompt@2`, `checagens_rascunho@1`, `termo@2` (provisório até a consulta de LGPD, redação de 23/12);
migrações até a `0024` (nenhuma nova).

Atual: **Meta 20**, sono, VFC e FC de repouso nos resumos semanal e quinzenal ([[produto/roadmap]]; adendo 3 da ADR 0019, lista R1 a
R8).
