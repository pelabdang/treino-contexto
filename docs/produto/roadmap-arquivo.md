---
tipo: roteiro
status: arquivo
dono: paulo
atualizado: 2026-12-25
links: [[produto/plano-mvp-execucao]], [[produto/metas/meta-21-checagem-de-forma-e-limites]], [[produto/meta-21-qa]], [[metricas/regressao-forma]], [[produto/metas/meta-20-recuperacao-nos-resumos]], [[produto/meta-20-como-rodar]], [[produto/meta-20-qa]], [[metricas/recuperacao-periodo]], [[produto/metas/meta-19-resumos-do-atleta]], [[produto/meta-19-como-rodar]], [[produto/meta-19-qa]], [[produto/metas/meta-18-resumos-semanal-quinzenal]], [[produto/meta-18-como-rodar]], [[produto/meta-18-qa]], [[produto/metas/meta-17-feedback-do-professor]], [[produto/meta-17-como-rodar]], [[produto/qa-meta-17]], [[produto/meta-17-busca-diaria-agendador]], [[produto/meta-17-esforco-garmin-como-conferir]], [[produto/termo-2-texto]], [[produto/metas/meta-16-leitura-do-professor]], [[produto/meta-16-como-rodar]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[produto/metas/meta-15-conexoes-por-convite]], [[produto/meta-15-como-rodar]], [[produto/termo-1-texto]], [[produto/metas/meta-14-chat-do-atleta]], [[produto/meta-14-como-rodar]], [[decisoes/0017-chat-do-atleta]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[design/telas/professor-e-conexoes]], [[design/telas/inicio-v5-direcoes]], [[produto/metas/meta-12-treino-inteiro]], [[produto/meta-12-como-rodar]], [[design/telas/treino]], [[produto/metas/meta-11-caixa-do-dia]], [[produto/meta-11-como-rodar]], [[decisoes/0015-caixa-do-dia-do-professor]], [[metricas/atencao]], [[design/telas/caixa-do-dia]], [[design/telas/conferencia-369]], [[produto/metas/meta-10-recuperacao]], [[produto/meta-10-como-rodar]], [[decisoes/0014-recuperacao-diaria]], [[metricas/recuperacao]], [[diario/2026-11-12]], [[diario/2026-11-13]], [[diario/2026-11-16]], [[produto/metas/meta-9-feedback-automatico]], [[produto/meta-9-como-rodar]], [[decisoes/0013-feedback-automatico]], [[diario/2026-11-11]], [[decisoes/0001-modelo-de-dados-minimo]], [[decisoes/0005-serie-de-tiros-o-que-entra]], [[produto/metas/meta-1-tiros-1km]], [[produto/metas/meta-2-evolucao-tiros-app]], [[produto/metas/meta-3-upload-fit]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0006-upload-de-fit]], [[decisoes/0003-fuso-da-atividade]], [[diario/2026-11-03]], [[00-inicio]], [[produto/metas/meta-4-clima-atividade]], [[decisoes/0007-clima-da-atividade]], [[produto/meta-4-como-rodar]], [[metricas/tiros-1km]], [[decisoes/0008-deteccao-de-esforcos]], [[diario/2026-11-04]], [[produto/metas/meta-5-deteccao-esforcos]], [[produto/meta-5-como-rodar]], [[decisoes/0009-treino-de-transicao]], [[metricas/esforcos]], [[metricas/transicao]], [[modulos/ingestao-garmin]], [[diario/2026-11-06]], [[produto/metas/meta-6-carga-treino]], [[produto/meta-6-como-rodar]], [[decisoes/0010-carga-de-treino]], [[metricas/carga-treino]], [[metricas/serie-carga]], [[metricas/conferencia-carga]], [[diario/2026-11-07]], [[diario/2026-11-08]], [[diario/2026-11-09]], [[produto/metas/meta-7-linha-de-base-semana-padrao]], [[produto/meta-7-como-rodar]], [[decisoes/0011-linha-de-base-e-semana-padrao]], [[metricas/linha-base]], [[metricas/tipo-treino]], [[design/tokens]], [[produto/metas/meta-8-check-in]], [[produto/meta-8-como-rodar]], [[decisoes/0012-check-in-pos-treino]], [[metricas/carga-pse]], [[design/telas/checkin]], [[diario/2026-11-10]]
---
# Roteiro de metas: arquivo (Metas 0 a 21)

Metas já fechadas ou pausadas. Não leia inteiro: busque a meta pelo título (`### Meta N:`). O roteiro vivo está em [[produto/roadmap]].

| Meta | Tema | Situação |
|---|---|---|
| 0 | Fundação: monorepo, modelo mínimo, CI, base de docs | feita (#1, #3) |
| 1 | Tiros de 1 km a partir da exportação Garmin | feita (fixtures e dado real; [[produto/metas/meta-1-tiros-1km]]) |
| 2 | Evolução dos tiros no app | feita (web com fixtures; [[produto/metas/meta-2-evolucao-tiros-app]]) |
| 3 | Upload de arquivo FIT | feita (web com FIT sintéticos; [[produto/metas/meta-3-upload-fit]]) |
| 4 | Clima de cada atividade | feita (fixtures e resposta gravada, sem rede; [[produto/metas/meta-4-clima-atividade]]) |
| 5 | Detecção de esforços (corrida por distância, ciclismo por duração) e série de tiros com o melhor tiro | feita (fixtures, sem rede; conferência local com o histórico real; [[produto/metas/meta-5-deteccao-esforcos]]) |
| 6 | Carga de treino (rTSS, hrTSS, CTL, ATL, TSB) | feita (fixtures, sem rede; conferência local com o histórico real; [[produto/metas/meta-6-carga-treino]]) |
| 7 | Linha de base pessoal e semana-padrão (tipo de treino pelo plano, regra como reserva) | feita (fixtures, sem rede; conferência local com o histórico real; [[produto/metas/meta-7-linha-de-base-semana-padrao]]) |
| 8 | Check-in pós-treino e carga pela PSE | feita (fixtures, sem rede; celular não verificado; [[produto/metas/meta-8-check-in]]) |
| 9 | Feedback automático por treino | feita (fixtures e provedor falso; tela rodando, celular e revisão da Lia na tela não verificados; [[produto/metas/meta-9-feedback-automatico]]) |
| 10 | Sono, VFC e FC de repouso no contexto do treino | feita (fixtures, sem rede; conferência visual no Chrome em 390 px sem bloqueantes; celular de verdade não verificado; [[produto/metas/meta-10-recuperacao]]) |
| 11 | Caixa do dia do professor (piloto local, sem login, atletas sintéticos) | feita (fixtures, sem rede; design-ok da Lia na tela rodando; celular, leitor de tela, login e aluno real não verificados; [[produto/metas/meta-11-caixa-do-dia]]) |
| 12 | O treino inteiro na tela do atleta (linha de base, carga, esforços) | feita (fixtures, sem rede; tela viva contra a API e design-ok da Lia; celular, leitor de tela, login e aluno real não verificados; [[produto/metas/meta-12-treino-inteiro]]) |
| 13 | Login e deploy do piloto | **pausada** (login, consentimento e backup local no `main`; deploy parado desde 18/11 e, por decisão do Angelo em 28/11, nada vai para servidor por enquanto; #504 a #509 abertas) |
| 14 | Chat do atleta: perguntas sobre os próprios treinos, com ferramentas de consulta | **fechada em 29/11**, depois da rodada no Groq real de 29/11 (decisão 1 do Angelo): F01, C04, R01 e K02 passaram com o `prompt_chat@3`, a L01 com o `prompt_chat@4` (#674); o resto feito com dado sintético, sem rede, login de verdade nos e2e e tela viva contra a API; celular, leitor de tela e aluno real não verificados; [[produto/metas/meta-14-chat-do-atleta]] |
| 15 | Conexões professor e atleta por convite, Início v5 com "Seu professor" e `termo@1` | **fechada em 29/11** (QA da Bia na #669 com 24 e2e, login de verdade, SQLite e Postgres, tela viva contra a API e design-ok da Lia; sem rede; celular, leitor de tela, aluno real, o passo 10 do Angelo e o Groq não verificados; [[produto/metas/meta-15-conexoes-por-convite]]) |
| 16 | Leitura do professor: ficha do aluno, rotas de leitura, caixa do dia v3 e chat do professor (com a ADR 0019 e a spec do feedback em paralelo) | **fechada em 04/12** (QA da Bia na #711 com 28 e2e, login de verdade, SQLite e Postgres, tela viva contra a API e design-ok da Lia; rodada no Groq só com fixtures, 36 de 38 com a repetição, as 2 restantes da fixture, #750; celular, consulta de LGPD e exclusão de conta pelo comando à mão não verificados; [[produto/metas/meta-16-leitura-do-professor]]) |
| 17 | Feedback escrito pelo professor por treino, rascunho e botão da IA, `termo@2` (paralelas: busca diária do Garmin e esforço do Garmin no check-in) | **fechada em 14/12** (QA da Bia na #762 com 26 e2e sem data fixa, SQLite e Postgres, clone limpo, sem bug de código; design-ok da Lia sobre capturas com a API falsa; rodada no Groq só com fixtures, 11 de 12, a reprovada no caso de dor do botão; celular, leitor de tela, tela contra a API real, `npm run gerar` com Node, a escala do Garmin nos FITs reais e a consulta de LGPD do `termo@2` não verificados; [[produto/metas/meta-17-feedback-do-professor]]) |
| 18 | O professor escreve o feedback de semana e quinzena, com rascunho da IA (lado do professor; o atleta é a Meta 19) | **fechada em 23/12** (entregue em 15/12; QA da Bia na #827 com 31 e2e sem data fixa, clone limpo, sem bug de código; design-ok da Lia na tela viva contra a API real, 3 ajustes na #863; rodada no Groq do rascunho de período na #828 em 23/12, depois da troca da frase do `termo@2` (#869): 8 chamadas, 6 aprovadas; o Postgres no e2e rodou na QA da Meta 19; celular e leitor de tela não verificados; [[produto/metas/meta-18-resumos-semanal-quinzenal]]) |
| 19 | O atleta vê os resumos semanal e quinzenal (cartão no Início, Conta → Resumos, o "visto" e o botão "Gerar feedback da IA" de período) | **fechada em 23/12** (QA da Bia na #835 com 26 e2e sem data fixa, SQLite e Postgres, clone limpo, sem bug de código; design-ok da Lia na tela viva, sem ajuste novo; rodada no Groq do botão de período na #836: 8 chamadas, 6 aprovadas, 2 `forma_sem_verbo` no R06; `termo@2` com a redação de 23/12 (#888); o `feedback_periodo_prompt@2` e a #880 sem rodada no Groq; celular, `fontScale` real e leitor de tela não verificados; [[produto/metas/meta-19-resumos-do-atleta]]) |
| 20 | Sono, VFC e FC de repouso nos resumos semanal e quinzenal (rascunho do professor, "da IA" do atleta e frases da tela do professor) | **concluída com ressalvas em 24/12** (QA da Bia na #900 com 30 e2e sem data fixa, SQLite e Postgres, um bug baixo corrigido (#917); design-ok da Lia na tela viva do professor; duas rodadas no Groq: 4 de 12 e 6 de 11; as `checagens_periodo@5` e `checagens_rascunho@4` sem rodada no modelo real; tela do atleta com a recuperação, celular e leitor de tela não verificados; [[produto/metas/meta-20-recuperacao-nos-resumos]]) |
| 21 | Checagem de forma menos heurística (leitura por campos) e limites `|z|` na conta exata | **concluída com ressalvas em 25/12** (QA da Bia na #936 com 54 e2e sem data fixa, SQLite e Postgres, um falso reprovado achado e corrigido (#952); corpus de 108 casos com 0 falsos reprovados; sem migração, prompts e termo sem mudança; P7 (#934) adiada; P11 (#938, Groq) não feita, sem o sim; nada rodou no modelo real; [[produto/metas/meta-21-checagem-de-forma-e-limites]]) |

Entre a Meta 13 e a Meta 14 (18 a 28/11, sem número): identidade e UX v3 (início, treino, selos do normal), Evolução v1 (catálogo,
série, gráfico com a faixa do normal), Início v4 com "Seus números", clima em inteiro e "Verificar de novo" no feedback pendente. Pendências
na #586 e na #521.

Numeração: em 03/11 a linha de base virou meta própria e as metas seguintes andaram um número. Em 04/11 (decisão do
Angelo) a detecção de esforços entrou como Meta 5, antes da carga, e as seguintes andaram mais um número: carga = 6,
linha de base = 7, check-in = 8, feedback = 9, caixa do professor = 10, agente = 11. Notas antigas que citam "Meta 5"
para a carga falam da atual Meta 6; "Meta 8" para o feedback com LLM, da atual Meta 9. Em 12/11 (decisão do Angelo) a recuperação
(sono, VFC e FC de repouso) entrou como Meta 10, a caixa do professor virou 11 e o agente virou 12. Notas até a Meta 9 que citam
"Meta 10" para o professor e "Meta 11" para o agente falam das atuais Metas 11 e 12. Em 17/11 (decisões 5 e 6 do Angelo na Meta 12)
login e deploy viraram a Meta 13 e o agente a Meta 14; notas até a Meta 11 que citam "Meta 12" para o agente falam da atual Meta 14.


---

## Meta 1: tiros de 1 km a partir da exportação Garmin (feita)

### Objetivo
Provar o caminho completo do dado: exportação da Garmin, banco, métrica determinística, gráfico e API.
Definida pelo Angelo: ler a exportação em `dados-teste/garmin/`, guardar as atividades no Postgres local e
mostrar a evolução dos tiros de 1 km dos intervalados de corrida (pace e FC médios por sessão).

### Entrega visível
- `entregas/meta-1/tiros-1km-atleta-<id>.png`: dois painéis com o mesmo eixo X (data do treino, `dd/mm/aa`).
  Em cima, "Pace médio dos tiros (min/km)", eixo invertido (mais rápido para cima); embaixo,
  "FC média dos tiros (bpm)". Um ponto por sessão. Junto vai um `.csv` com a mesma série.
- `GET /atletas/{atleta_id}/evolucao/tiros-1km` (JSON) e `GET /atletas/{atleta_id}/evolucao/tiros-1km.png`.
  O formato exato está em #15 (gráfico) e #16 (JSON).
- `entregas/` e `dados-teste/` ficam fora do git: o gráfico com dado real é dado pessoal.

### Critério de pronto
Cumprido com as fixtures (QA da Bia, #18 / PR #45) e com o dado real (#19). Resultado completo em
[[produto/metas/meta-1-tiros-1km]].
- [x] Com as fixtures sintéticas (`tests/fixtures/garmin/`), num clone limpo e seguindo só a documentação:
      importar, gerar o PNG e o CSV e chamar os dois endpoints (Bia, #18).
- [x] Pace e FC de cada sessão batem com o cálculo à mão a partir da tabela das fixtures.
      Pace da sessão = soma das durações dos tiros / soma das distâncias x 1000; FC = média ponderada pela duração.
- [x] Reimportar a mesma exportação não duplica atividades nem segmentos.
- [x] Rodagem leve com auto-lap de 1 km, natação e intervalado sem arquivo FIT ficam fora da série.
- [x] Check `testes` verde (SQLite local e Postgres no CI) e "docs ok" da Nina em todos os PRs.
- [x] Notas: [[modulos/ingestao-garmin]], [[metricas/tiros-1km]], ADR 0002 e o passo a passo de reprodução.
- [x] **Com dado real (#19):** a exportação do Angelo importada no Postgres local, PNG gerado e a série conferida
      pelo atleta. Ficou de acordo com a conferência depois da evolução da regra até a `tiros_1km@4` (#48, #51, #53,
      #58). O gabarito fica só no relatório privado em `entregas/meta-1/`, fora do git.

### Issues e ordem
| # | Issue | Dono | Depende de | Situação |
|---|---|---|---|---|
| #8 | Formato da exportação Garmin e fixtures sintéticas | duda-dados | (#1, feita) | feita |
| #9 | ADR 0002: intensidade da volta e versão do cálculo no `segmento` | duda-dados (aprovação do Theo) | (#1, feita) | feita |
| #10 | Parser da exportação Garmin (JSON e FIT) | duda-dados | #8 | feita |
| #11 | Detecção dos tiros de 1 km numa corrida | caio-ciencia | (#1, feita) | feita |
| #12 | Agregação por sessão (pace e FC médios) | caio-ciencia | #11 | feita |
| #29 | `versao_deteccao` (`tiros_1km@1`) em `SessaoTiros`/`PontoSessao` | caio-ciencia | (#12, feita) | feita |
| #30 | Oráculo das fixtures: pace e FC por sessão calculados à mão | caio-ciencia | (#8, #12, feitas) | feita |
| #13 | Importar no banco (idempotente) | duda-dados | #9, #10 | feita |
| #14 | Classificar tiros no banco e montar a série (data local da sessão, ADR do fuso) | duda-dados | #12, #13, #29 (referência: #30) | feita (ADR 0003) |
| #39 | Desenho do gráfico com dados fixos (`render_png`, `linhas_csv`, `formatar_pace`) | caio-ciencia | (#29, #30, feitas) | feita |
| #15 | Comando que grava o gráfico e o CSV em `entregas/` | caio-ciencia (antes duda-dados) | #14, #39 | feita |
| #16 | Endpoint da API (JSON e PNG), com o serviço `sessoes_tiros_1km` | duda-dados | #14, #39 | feita |
| #17 | Documentação da Meta 1 e diário do ciclo | nina-docs | #16 | feita |
| #18 | QA de ponta a ponta com fixtures | bia-qa | #16, #17 (oráculo #30) | feita: critério de pronto ok com fixtures |
| #43 | Resultado da meta em `docs/produto/metas/` e roteiro (fixtures) | paulo-planejador | #18 | feita |
| #48 | Regra `tiros_1km@2`: separação por recuperação e bloco principal | caio-ciencia | #19 (achado no dado real) | feita |
| #51 | Esteira fora da série | duda-dados | #19 (decisão do Angelo) | feita |
| #53 | Regra `tiros_1km@3`: ritmo habitual do atleta | caio-ciencia | #48 | feita |
| #58 | Regra `tiros_1km@4`: progressivo e fartlek de 1 km não são tiros | caio-ciencia | #53 | feita |
| #19 | Validar com a exportação real e o Postgres local | duda-dados (com bia-qa) | #18, #58 e itens do Angelo | feita |
| #60 | Resultado com o dado real, roteiro e meta feita | paulo-planejador | #19 | esta |

Caminhos paralelos: a Duda começa por #8 e #9; o Caio faz #11 e #12 ao mesmo tempo, com voltas montadas à mão.
Os dois se encontram em #14. Depois de #12, o Caio faz #29 e #30, que servem de referência para #14 e #18.
Enquanto a Duda faz a #14, o Caio desenha o gráfico com dados fixos (#39). `formatar_pace` é a regra única de `m:ss`
(ao segundo, meio para cima) para o CSV da #15 e o JSON da #16.
Manutenção do roteiro (paulo-planejador): #27, #36 e #43 (feitas), #60.
Com o dado real, a regra evoluiu em quatro versões (#48, #53, #58) e a esteira saiu da série (#51); ver
[[metricas/tiros-1km]] e [[decisoes/0005-serie-de-tiros-o-que-entra]].
Resultado da meta: [[produto/metas/meta-1-tiros-1km]].

### Quem participa
- **duda-dados:** ingestão, banco, gráfico e API.
- **caio-ciencia:** regra dos tiros de 1 km e agregação por sessão, com testes calculados à mão.
- **nina-docs:** revisa as notas a cada PR ("docs ok"), fecha a documentação e escreve o diário (#17).
- **bia-qa:** entra em #18 para conferir o critério de pronto de ponta a ponta, e repete com o dado real em #19.
- **Theo:** aprova a ADR 0002 (#9) e faz os merges.
- **rafa-app:** não participa da Meta 1; entra na Meta 2.

### Fora desta meta
Tela no app; upload de FIT pela API; outras distâncias de tiro (400 m, 2 km) e outras modalidades;
clima, sono, check-in; tipo de treino confirmado pelo professor (o tipo `intervalado` entra só como sugestão
automática); séries por segundo em Parquet; webhook da Garmin; login e várias assessorias.

---

## Metas seguintes (esboço)

Revisadas ao fim de cada meta com o que se aprendeu. Ordem tirada da "Fundação de dados" do
[[produto/plano-mvp-execucao]] (seção 9), começando pelo que já dá para mostrar.

### Meta 2: evolução dos tiros no app (feita)
- **Objetivo:** o atleta vê no app (web, iOS e Android) a evolução dos tiros de 1 km da Meta 1, sem o app formatar
  pace nem escolher a escala dos eixos por conta própria.
- **Entrega visível:** tela "Evolução dos tiros de 1 km" no Expo, com os dados do endpoint da Meta 1, rodando local
  na web e no Expo Go.
- **Critério de pronto:**
  - na web, com as fixtures e seguindo só a documentação, a tela mostra a evolução com os valores da API;
  - estados carregando, vazio e erro cobertos no `npm test` e conferidos à mão;
  - o app não tem nenhuma função de pace: todo `m:ss` vem pronto da API (`formatar_pace`);
  - escala mínima nos eixos (5 bpm na FC; 30 s/km no pace para começar), a mesma no PNG e no app;
  - cliente TypeScript em `packages/api-client/` gerado do OpenAPI, com teste que pega cliente desatualizado;
  - o OpenAPI declara o que o endpoint devolve (404 incluído);
  - iOS e Android abertos no Expo Go, ou registrados como não verificados.
- **Decisões já tomadas (03/11):** sem deploy; atleta fixo por `EXPO_PUBLIC_ATLETA_ID` até a meta de login; stack
  Expo; a API devolve todo pace em `m:ss`; `versao_calculo` é a versão da regra, com o campo
  `reclassificacao_pendente` (a API não reclassifica na leitura). O contrato é formalizado na ADR 0004, aprovada
  no PR dela. Ver [[diario/2026-11-03]].
- **Resultado:** feita. Na web, com as fixtures, a tela mostra a evolução com os valores da API (QA da Bia, #72 /
  PR #85). Não verificados: iOS e Android (sem simulador) e os estados carregando e vazio na tela (só pelo
  `npm test`). Resultado completo em [[produto/metas/meta-2-evolucao-tiros-app]].
- **Issues e ordem:**

  | # | Issue | Dono | Situação |
  |---|---|---|---|
  | #62 | ADR 0004, contrato da tela | duda-dados (aprovação do Theo) | feita |
  | #63 | Escala mínima dos eixos, regra única também no PNG | caio-ciencia | feita |
  | #64 | Endpoint de acordo com o contrato e `worker.reclassificar` | duda-dados | feita |
  | #65 | CORS por `CORS_ORIGENS` | duda-dados | feita |
  | #66 | Bloco `eixos` no JSON | duda-dados | feita |
  | #67 | Expo Router, tela vazia e configuração | rafa-app | feita |
  | #68 | Cliente gerado do OpenAPI e exemplo de contrato | duda-dados | feita |
  | #69 | Gráfico de dois painéis | rafa-app | feita |
  | #70 | Tela ligada à API com os estados | rafa-app | feita |
  | #71 | Documentação e passo a passo de API e app | nina-docs | feita |
  | #72 | QA de ponta a ponta com fixtures | bia-qa | feita |
  | #73 | Resultado da meta e roteiro | paulo-planejador | esta |

- **Melhorias abertas depois da meta:** nenhuma. A #86 (aviso do `react-native-svg` na web) foi feita no PR #90 e a
  #87 (eixo de pace com poucas marcas) no PR #89.
- **Aprendido na Meta 2:** contrato antes do código (ADR 0004) evitou retrabalho; o teste com texto trocado (`9:99`)
  prova que o app não recalcula; ver a tela é uma etapa própria do QA; estados difíceis de provocar à mão precisam
  de um jeito documentado de forçar.
- **Quem:** rafa-app, duda-dados, caio-ciencia, nina-docs, bia-qa.
- **Fora:** login e lista de atletas; outras métricas; edição de dados; filtro de período na tela; deploy, EAS,
  lojas e conta Expo; dado real em prints, testes ou PRs.

### Meta 3: upload de arquivo FIT (feita)
- **Objetivo:** plano B enquanto a API da Garmin não é aprovada: o atleta envia um `.fit` pelo app, e a atividade
  entra no banco e, se for um treino de tiros, na série da Meta 2.
- **Entrega visível:** `POST /atletas/{atleta_id}/atividades/fit` na API e o botão "Enviar arquivo FIT" no app; a
  atividade aparece na série.
- **Critério de pronto:**
  - reaproveita o leitor FIT da Meta 1;
  - reenviar o mesmo arquivo não duplica, e a mesma atividade vinda do upload e da exportação também não;
  - arquivo inválido, que não é atividade ou grande demais dá erro claro, declarado no OpenAPI;
  - cliente regerado e botão com os estados enviando, sucesso e erro no `npm test`;
  - QA na web com FIT sintéticos, com um jeito documentado de forçar cada estado.
- **Decisões (Angelo e Theo, 03/11):** guardar o FIT localmente em `FIT_DIR`; sem login, só local; 10 MB; qualquer
  modalidade, só corrida na série; regra dos 60 s nos dois caminhos; leitor dentro da API. Tudo na
  [[decisoes/0006-upload-de-fit]].
- **Resultado:** feita. Na web, com FIT sintéticos, o envio pelo botão grava a atividade sem duplicar e o treino de
  tiros aparece na série (QA da Bia, #98 / PR #107). Não verificados: iOS e Android (sem aparelho) e, na tela, o
  `404` e a falta de rede (só nos testes). Passo a passo em [[produto/meta-3-como-rodar]]; resultado completo em
  [[produto/metas/meta-3-upload-fit]].
- **Issues e ordem:**

  | # | Issue | Dono | Situação |
  |---|---|---|---|
  | #91 | ADR 0006, upload de FIT | duda-dados (aprovação do Theo) | feita |
  | #92 | Leitor FIT num lugar que a API e o worker usam | duda-dados | feita |
  | #93 | FIT sintéticos para o upload | caio-ciencia | feita |
  | #94 | `importar_fit`, idempotente, regra dos 60 s e `apagar_fit` | duda-dados | feita |
  | #95 | Endpoint de upload e cliente regerado | duda-dados | feita |
  | #96 | Botão "Enviar arquivo FIT" no app | rafa-app | feita |
  | #97 | Documentação e diário | nina-docs | feita |
  | #98 | QA de ponta a ponta com FIT sintéticos | bia-qa | feita |
  | #99 | Resultado da meta e roteiro | paulo-planejador | esta |

- **Achados depois da meta (propostas, sem issue criada):** app web declara `lang="en"` e o Chrome traduz as
  mensagens (proposta: `pt-BR`, issue pequena do Rafa); o servidor grava o upload inteiro num temporário antes do
  limite de 10 MB (aceito local; limitar no proxy na meta de deploy); docs-ok aplicado antes do CI travou dois PRs
  (regra decidida pelo Theo em 03/11); a série de tiros com o histórico real pode estar incompleta (proposta de investigação, ordem com o Angelo). Detalhes em [[produto/metas/meta-3-upload-fit]].
- **Aprendido na Meta 3:** conferir o código antes da ADR achou o ciclo API-worker e a duplicação entre fontes; a
  identidade da atividade é regra única para toda fonte nova; o FIT do upload não traz horário local nem posição
  guardada; o navegador (tradutor, seletor de arquivo) também é parte do QA.
- **Quem:** duda-dados, caio-ciencia, rafa-app, nina-docs, bia-qa.
- **Fora:** GPX/TCX, webhook e API da Garmin, storage em nuvem, vários arquivos de uma vez, login, deploy, edição ou
  exclusão de atividade.

### Meta 4: clima de cada atividade (feita)
- **Objetivo:** cada atividade ao ar livre ganha temperatura, umidade, vento e sensação térmica na hora e no local do
  treino; esteira, piscina e pedal virtual ficam `indoor`, sem clima.
- **Entrega visível:** o objeto `clima` em `GET /atletas/{atleta_id}/atividades/{atividade_id}` (estado e, em `ok`, os
  quatro valores, nunca a posição) e o comando `worker.preencher_clima`, que preenche o passado relendo os arquivos locais.
- **Critério de pronto:**
  - ADR do clima aprovada pelo Theo (tabela, posição, indoor, API do Open-Meteo, falhas);
  - o leitor guarda a posição de início arredondada a 2 casas, do FIT (exportação e upload) e do JSON;
  - cliente Open-Meteo testado só com resposta gravada; clima de atividade sintética bate com o oráculo;
  - preencher o clima é idempotente;
  - esteira, piscina e atividade sem posição nunca ganham clima inventado;
  - funciona para exportação e upload; QA com fixtures com posição fictícia.
- **Decisões do Angelo (03/11):** só a posição de início, arredondada a ~1 km, nunca o trajeto; ao Open-Meteo só posição
  arredondada e horário, sem identificador, na API gratuita do desenvolvimento; o passado relendo os arquivos locais; a
  investigação da série de tiros em paralelo. Tudo na [[decisoes/0007-clima-da-atividade]].
- **Resultado:** feita. Com fixtures sintéticas e a resposta gravada, todos os itens do critério bateram, incluindo o
  upload de FIT seguido do clima (QA da Bia, #116 / PR #130). Não verificados: a chamada real ao Open-Meteo pelo código
  (só uma manual, na #112, com posição inventada), o `worker.importar_garmin` na linha de comando com as fixtures de clima
  e a tela (o clima não tem tela). Passo a passo em [[produto/meta-4-como-rodar]]; resultado completo em
  [[produto/metas/meta-4-clima-atividade]].
- **Issues e ordem:**

  | # | Issue | Dono | Situação |
  |---|---|---|---|
  | #109 | ADR 0007, clima da atividade | duda-dados (aprovação do Theo) | feita |
  | #110 | Leitor guarda a posição de início arredondada, migração 0004 | duda-dados | feita |
  | #111 | Fixtures sintéticas com posição e oráculo do clima | caio-ciencia | feita |
  | #112 | Cliente Open-Meteo com resposta gravada | duda-dados | feita |
  | #113 | `clima_atividade` e `preencher_clima` idempotente | duda-dados | feita |
  | #114 | Clima na resposta da API e cliente regerado | duda-dados | feita |
  | #115 | Documentação e diário | nina-docs | feita |
  | #116 | QA de ponta a ponta com fixtures com posição | bia-qa | feita |
  | #117 | Resultado da meta e roteiro | paulo-planejador | esta |
  | #118 | Investigação da série de tiros com o histórico real (paralela) | caio-ciencia | relatório privado entregue; recomendações esperam o Angelo |
  | #119 | App web em `pt-BR` (proposta da Meta 3) | rafa-app | feita |
  | #120 | Regra do docs-ok no `AGENTS.md` (proposta da Meta 3) | Theo | feita |

- **Achados depois da meta (propostas, sem issue criada):** o `worker.importar_garmin` chamava o Open-Meteo por padrão no
  fim da importação, e reimportar o histórico real mandaria as posições na hora (resolvido na #132, PR #160: o padrão
  virou sem rede, e o clima só entra com `--com-clima`); um FIT avulso importado depois do JSON duplica a atividade, porque a exclusão "exportação não casa
  com exportação" vale também para `fonte_id` `fit-…` (proposta: a exclusão só quando os dois lados têm `activityId`); a
  investigação da série de tiros deixou recomendações (R1, melhor tiro junto da média; R2, `tiros_1km@5`, que amplia
  o que entra) que esperam o Angelo; clima na tela do app fica como candidata a meta futura. Detalhes em
  [[produto/metas/meta-4-clima-atividade]].
- **Aprendido na Meta 4:** ADR com fontes e uma lista "a confirmar" deixou para a chamada real só a conferência; efeito
  colateral de rede que manda dado do atleta tem de ser pedido explícito; toda exceção à regra de identidade precisa de
  teste com as duas fontes; limite escrito como "no máximo N chamadas" e contador nomeado pelo que conta; investigação
  com dado real em paralelo, com só a conclusão genérica no repositório, funcionou.
- **Quem:** duda-dados, caio-ciencia, nina-docs, bia-qa, Theo (ADR); rafa-app só na #119.
- **Fora:** previsão do tempo; ajuste por vento ou calor; clima na tela; trajeto completo; plano comercial do Open-Meteo;
  deploy.

### Meta 5: detecção de esforços (feita)
- **Objetivo:** cada treino lido como blocos (aquecimento, esforços, recuperações, desaquecimento, treino leve), com
  esforços de qualquer distância na corrida e por **duração** no ciclismo, laps automáticos do mesmo esforço juntados e a
  recuperação reconhecida pelo tempo de pausa entre as voltas. Treinos contínuos fortes ficam marcados como treinos-chave.
  A série de tiros de 1 km passa a sair dos esforços e mostra o melhor tiro de cada sessão.
- **Entrega visível:** o objeto `esforcos` em `GET /atletas/{atleta_id}/atividades/{atividade_id}`, o comando
  `worker.detectar_esforcos` e a série de tiros com o **melhor pace** e a **FC do melhor tiro** como valores principais
  (média no detalhe) no JSON, no PNG/CSV e na tela do app.
- **Critério de pronto:**
  - ADR 0008 (detecção de esforços) aprovada pelo Theo;
  - oráculo sintético calculado à mão; blocos, esforços de corrida por distância, de ciclismo por duração e treino-chave,
    cada um com teste de valor à mão;
  - um esforço cortado pelo lap automático (ex.: 1000 m + 500 m no mesmo ritmo) vira um esforço só; aquecimento e
    desaquecimento nunca contam como esforço;
  - detecção idempotente e versionada (`esforcos@1`): rodar de novo não duplica, e mudar a versão detecta de novo;
  - série de tiros a partir dos esforços: mínimo de 2 tiros, tiros de 1 km do bloco principal de um treino misto contam,
    esteira fora; os casos das regras anteriores viram testes de regressão;
  - OpenAPI declarado e cliente regerado; QA com fixtures num clone limpo, seguindo só o guia;
  - conferência local com o histórico real, com os números só em `entregas/`.
- **Decisões de produto (04/11):** a detecção vem antes da carga, e as metas foram renumeradas. Na corrida o esforço se
  mede por distância e no ciclismo por tempo. Sessões com 2 tiros entram. Num treino misto, os tiros de 1 km do bloco
  principal contam. O valor principal da série é o melhor pace de tiro, e o painel de FC mostra a FC do melhor tiro.
  O treino de transição vira um rótulo sim/não (sugerido por regra e corrigível pelo atleta), em vez de juntar atividades.
  Dois esforços vizinhos que a regra de 5% não junta contam como dois.
- **Decisões de 06/11:** parada de 15 s ou mais (corrida) ou 30 s (ciclismo) corta a sequência do treino-chave (Angelo);
  "ok para todas" as recomendações do treino de transição (Angelo); ADR 0009 aceita, `ref_origem` recalculado na leitura,
  um único ponto de detecção (`classificar_atividades`), adendos 2 a 4 da ADR 0004 e subtipos do multiesporte sem migração
  (Theo). Ver [[diario/2026-11-06]].
- **Resultado:** feita. Com fixtures sintéticas, num clone limpo e seguindo só o [[produto/meta-5-como-rodar]], todos os
  itens do critério bateram (QA da Bia, #172 / PR #239, com `tests/test_e2e_meta5.py`); a conferência com o histórico real
  foi local (#169), e no repositório ficaram só as limitações genéricas ([[metricas/esforcos]], [[metricas/tiros-1km]]).
  Não verificados: a tela no navegador, no iOS e no Android (só `npm test` e capturas sintéticas) e o `downgrade` das
  migrações 0006 e 0007. Resultado completo em [[produto/metas/meta-5-deteccao-esforcos]].
- **Issues e ordem:**

  | # | Issue | Dono | Situação |
  |---|---|---|---|
  | #148 | ADR 0008, detecção de esforços | caio-ciencia com duda-dados (aprovação do Theo) | feita (PR #180) |
  | #161 | Fixtures sintéticas e oráculo dos esforços | caio-ciencia | feita (PR #187) |
  | #162 | Blocos do treino: pausas, laps juntados, aquecimento e desaquecimento | caio-ciencia | feita (PR #188) |
  | #163 | Esforços de corrida por distância (d200 a d5000) | caio-ciencia | feita (PR #200) |
  | #164 | Esforços de ciclismo por duração (t1 a t60) | caio-ciencia | feita (PR #205) |
  | #165 | Treino-chave contínuo | caio-ciencia | feita (PR #210) |
  | #151 | Melhor tiro da sessão na agregação | caio-ciencia | feita (PR #178) |
  | #152 | Melhor pace e FC do melhor tiro no contrato (ADR 0004) e na API | duda-dados (aprovação do Theo) | feita (PR #185) |
  | #153 | Melhor pace no PNG e no CSV | caio-ciencia | feita (PR #199) |
  | #154 | Melhor pace como valor principal na tela | rafa-app | feita (PR #201) |
  | #166 | Esforços no banco e `worker.detectar_esforcos` | duda-dados | feita (PR #222) |
  | #167 | Esforços na API e cliente regerado | duda-dados | feita (PR #226) |
  | #168 | Série de tiros de 1 km a partir dos esforços (`tiros_1km@5`) | caio-ciencia | feita (PR #228) |
  | #169 | Conferência local da detecção com o histórico real | caio-ciencia (com duda-dados) | feita (PR #235; relatório só em `entregas/`) |
  | #171 | Documentação, guia `meta-5-como-rodar` e diário | nina-docs | feita (PR #238) |
  | #172 | QA de ponta a ponta com fixtures de esforços | bia-qa | feita (PR #239) |
  | #173 | Resultado da meta e roteiro | paulo-planejador | esta |

- **Paralelas na Meta 5** (fora do critério de pronto), todas feitas: #132 (PR #160), #133 (PR #186), #183 (PR #184),
  treino de transição #155, #156, #157 e #170 (PRs #214, #223, #229, #232), tela de um treino #158, #159, #216, #217,
  #219, #220 e #233 (PRs #212, #215, #231, #227, #225, #221, #234), tela de evolução #202 (PR #211), HTML do app web #218
  (PR #224) e multiesporte #230 (PR #236). As #149 e #150 foram absorvidas pela #168. Lista com as entregas em
  [[produto/metas/meta-5-deteccao-esforcos]].
- **Pendências fora da meta (abertas):** #213 (rafa-app, acessibilidade e visual da tela de evolução), #237 (rafa-app com a
  Lia, mesma aparência para distância e pace na tela de um treino) e #74 (vault do Graphify, quando o Theo pedir o grafo).
  Não entram na Meta 6; o lugar natural das duas do app é a candidata "tela dos esforços" (abaixo).
- **Aprendido na Meta 5:** premissa marcada como pendente até a resposta do Angelo evitou retrabalho; o oráculo tem de dizer
  a referência que supõe (no banco com histórico, o mesmo pedal dá outro resultado); um único ponto de detecção manteve
  importação, upload e comando iguais; a regra "a API formata, o app mostra" escala, mas o formato pronto decide a
  aparência (#237); a meta cresceu pelas paralelas e o roteiro ficou defasado durante a semana (achado da Bia): a situação
  do dia a dia fica no GitHub, e o roteiro guarda plano, ordem e resultado.
- **Quem:** caio-ciencia (ADR, regras, oráculo, série, gráfico, conferência), duda-dados (banco, comandos, API,
  multiesporte), rafa-app (telas), lia-design (spec da tela de um treino), nina-docs, bia-qa, Theo (ADRs 0008 e 0009 e os
  adendos da 0004).
- **Fora:** calibração pela lista de recordes pessoais (os recordes chegam ao banco na Meta 6, #174); esforço por tempo
  na corrida; potência no ciclismo; esforços na natação; tela dos esforços e dos treinos de transição no app; evolução
  por faixa de distância na tela.

### Meta 6: carga de treino (feita)
- **Objetivo:** a primeira métrica derivada de carga: a carga de cada atividade (rTSS pelo pace, hrTSS pela FC) e, dia a dia,
  condicionamento (CTL), fadiga (ATL) e forma (TSB), sempre mostrados como estimativa.
- **Entrega visível:** `GET /atletas/{atleta_id}/carga` (série diária de CTL, ATL e TSB, com a carga de cada dia e quantas
  atividades ficaram sem carga), a carga de cada atividade no `GET` da atividade, o gráfico de carga em `entregas/` e a
  conferência com a carga calculada pelo Garmin.
- **Critério de pronto:**
  - ADR 0010 da carga aprovada pelo Theo: tabelas dos dados de saúde e da carga, fórmula por modalidade, versão do
    cálculo e o que fazer sem FC, sem pace ou sem limiar;
  - os dados de saúde e métricas da exportação Garmin lidos e guardados no banco local, de forma idempotente e com
    vigência (limiar, zonas, FC máxima e de repouso, recordes, carga do Garmin);
  - cada métrica (rTSS, hrTSS, CTL/ATL/TSB) com nota em `docs/metricas/` e teste com valor calculado à mão a partir de
    fixtures sintéticas (oráculo);
  - o cálculo é idempotente e versionado: rodar de novo não duplica, e mudar a versão ou o limiar recalcula;
  - atividade sem dado suficiente fica "sem carga", com o motivo, nunca com carga inventada; **atleta sem os dados de saúde
    importados fica "sem carga", sem estimar o limiar**; a série diária diz quantas ficaram de fora;
  - as atividades com subtipo `multiesporte_pai` e `troca` não entram na carga (nem contam em dobro com as partes);
  - conferência com a carga do Garmin com fixtures e, localmente, com o histórico real (números só em `entregas/`);
  - endpoint declarado no OpenAPI e cliente regerado; QA com fixtures sintéticas, num clone limpo, seguindo só o guia.
- **Decisões de produto (04/11):** o limiar vem dos dados de saúde da exportação Garmin, onde há limiar por FC e por
  velocidade com histórico, zonas de FC, recordes pessoais e a carga aguda/crônica do Garmin. Nada de estimar o limiar.
  Pode guardar todos esses dados (só no banco local). A carga é conferida com o histórico real localmente.
- **Decisões de 07/11 e 08/11:** as sete propostas da ADR 0010 (Angelo, "sim" para todas), o modelo de dados e as regras do
  leitor, dos recordes, da API e da conferência (Theo), `tiros_1km@6` (#243) e `carga@2` (#255) (Angelo). Lista completa em
  [[produto/metas/meta-6-carga-treino]], "Decisões"; ver [[diario/2026-11-07]] e [[diario/2026-11-08]].
- **Resultado:** feita. Com fixtures sintéticas, a Bia conferiu o critério de pronto com `tests/test_e2e_meta6.py` e seguiu o
  [[produto/meta-6-como-rodar]] de ponta a ponta, passos 1 a 9 iguais ao guia, sem bug (#146 / PR #258). A conferência com o
  histórico real foi local (#144), com os números só em `entregas/`. Não verificados: o que depende do dado real; a carga não
  tem tela. Resultado completo em [[produto/metas/meta-6-carga-treino]].
- **Conferido no código antes das issues (03/11):** só existe FC média (da atividade e de cada volta). Não há limiar, zonas
  nem tabela de métrica derivada, e `segmento.zona` nunca é preenchida. O leitor FIT não lê a série por segundo, então a
  primeira versão calcula **por volta**, sem ajuste de subida. `tipo_treino` só tem `intervalado`. Natação sem FC fica
  "sem carga". Ciclismo sem potência usa o hrTSS.
- **Aviso da Meta 5 para a ADR 0010 (#134):**
  - **A carga ignora os subtipos `multiesporte_pai` e `troca`** (decisão do Theo na #230). O pai agrupa as partes, que já
    são atividades com carga própria; contar o pai somaria a mesma carga duas vezes. A troca entra como `outra`. A ADR diz
    como os dois aparecem na série (fora da conta ou com um motivo próprio) e o teste cobre o caso com as fixtures de
    `tests/fixtures/multiesporte/`.
  - O "conferido no código" acima é de 03/11. O main de agora tem `bloco_atividade` (migração 0006), `rotulo_transicao`
    (0007), os subtipos novos e `worker.reclassificar_subtipo`; a próxima migração é a 0008. A ADR confere contra o main
    atual e diz se a carga usa as voltas (como planejado) ou os blocos da detecção.
  - Cada parte de um treino de transição tem a sua carga; o grupo não soma nada além das partes.
  - A conferir na ADR: esteira (distância do sensor) no rTSS e pedal `virtual` no hrTSS.
- **Issues e ordem:**

  | # | Issue | Dono | Depende de | Situação |
  |---|---|---|---|---|
  | #134 | ADR 0010, carga de treino | caio-ciencia com duda-dados (aprovação do Theo) | nenhuma | feita (PR #241) |
  | #135 | Formato dos dados de saúde da exportação Garmin e fixtures sintéticas | duda-dados | nenhuma | feita (PR #242) |
  | #136 | Leitor dos dados de saúde e métricas | duda-dados | #135 | feita (PR #244) |
  | #137 | Fixtures de algumas semanas e oráculo da carga | caio-ciencia | #134, #135 | feita (PR #245) |
  | #138 | rTSS e hrTSS por volta (função pura) | caio-ciencia | #134 (oráculo #137) | feita (PR #249) |
  | #139 | CTL, ATL e TSB diários (função pura) | caio-ciencia | #134 (oráculo #137) | feita (PR #248) |
  | #140 | Limiar e zonas no banco, importação idempotente | duda-dados | #134, #136, #132 | feita (PR #246) |
  | #174 | Recordes pessoais e carga do Garmin no banco | duda-dados | #134, #136 | feita (PR #247) |
  | #141 | Carga por atividade no banco e `worker.calcular_carga` | duda-dados | #138, #140 | feita (PR #251) |
  | #142 | Endpoint da carga, carga no `GET` da atividade e cliente regerado | duda-dados | #139, #141 | feita (PR #253) |
  | #143 | Gráfico de carga em `entregas/` | caio-ciencia | #139, #141 | feita (PR #252) |
  | #144 | Conferência da nossa carga com a carga do Garmin (fixtures e histórico real local) | caio-ciencia | #174, #141 | feita (PR #254; relatório só em `entregas/`) |
  | #145 | Documentação, guia `meta-6-como-rodar` e diário | nina-docs | #142, #143, #144 | feita (PR #257) |
  | #146 | QA de ponta a ponta com fixtures | bia-qa | #145 | feita (PR #258) |
  | #147 | Resultado da meta e roteiro | paulo-planejador | #146 | esta |

  A coluna "Situação" só muda para "feita" no fechamento da meta; o andamento do dia a dia fica no GitHub (aprendido na
  Meta 5). Funcionou: a tabela não ficou defasada durante a meta.

  **Ordem:**
  1. **Largada, em paralelo:** #134 (Caio, com a Duda) e #135 (Duda). Nenhuma das duas depende de outra.
  2. **Dados de saúde:** #135 → #136 (o leitor pode começar pelo limiar antes do merge da ADR).
  3. **Fórmulas, depois da ADR:** #137 (oráculo; precisa também do formato da #135) → #138 e #139 em paralelo.
  4. **Banco, depois da ADR e do leitor:** #140 e #174 (uma migração combinada entre as duas, a partir da 0008).
  5. **Carga gravada:** #141 (precisa da #138 e da #140). É o ponto onde os dois caminhos se encontram.
  6. **Saídas, em paralelo:** #142 (API; #139, #141), #143 (gráfico; #139, #141) e #144 (conferência com o Garmin; #174,
     #141).
  7. **Fechamento:** #145 → #146 → #147.

  Caminho crítico: #135 → #136 → #140 → #141 → #142 / #144 → #145 → #146 → #147, com a #134 liberando a #140 e a #174.
  Enquanto a ADR não entra, a Duda faz a #135 e a #136, e o Caio adianta o oráculo à mão sobre o formato da #135.
- **Paralelas na Meta 6:** #243, `tiros_1km@6` (PR #250, fora do critério de pronto), e #255, `carga@2` (PR #256).
- **Pendências fora da meta:** as duas observações da Bia sobre o guia viram paralela pequena da Meta 7 (nina-docs); tela
  da carga no app, #213, #237 e #74 ficam em "Candidatas sem número" ([[produto/metas/meta-6-carga-treino]]) e não entram na
  Meta 7. A paralela virou a #273.
- **Aprendido na Meta 6:** propostas de produto numa lista "A confirmar" da ADR deixaram o Angelo responder todas de uma vez;
  a regra do dado fisiológico (só banco local, nunca log nem API, comando para apagar) escrita na ADR evitou discussão em cada
  PR; duas trilhas com um único ponto de encontro (#141) fecharam a meta em três dias; um caso de origem fora do oráculo
  (volta sem FC) virou `carga@2` sem migração, graças à versão na linha; teste de comportamento compara com a constante
  `VERSAO`, não com o texto `carga@1` (três testes quebraram o CI no #256); o QA pode escrever o e2e antes do guia, mas o
  fechamento só vale com o guia seguido.
- **Quem:** caio-ciencia (fórmulas, oráculo, gráfico, conferência), duda-dados (dados de saúde, banco, comando, API),
  nina-docs, bia-qa, Theo (ADR).
- **Fora:** linha de base pessoal (Meta 7); estimar o limiar do histórico; NGP e ajuste de subida; leitura da série por
  segundo; TSS por potência; sTSS e carga por PSE na natação (o check-in é a Meta 8); ajuste por calor com o clima da
  Meta 4; tela de carga no app; motor de explicação.

### Meta 7: linha de base pessoal e semana-padrão (feita)
- **Objetivo:** cada treino comparado com o normal do próprio atleta, **só na mesma modalidade e no mesmo tipo de treino**:
  uma linha de base móvel (mediana da janela) e uma medida robusta de quanto a sessão fugiu do normal. O tipo de treino vem
  da **semana-padrão** que o atleta ou o treinador definem (para cada dia da semana, uma ou mais modalidades com o tipo); a
  regra automática (`leve`/`longo` na corrida) fica só como reserva para dia sem plano. É a camada 2 do
  [[produto/plano-mvp-execucao]] (seção 4.2), com os passos 1 e 2 da seção 3.1, e a base do motor de explicação e do
  feedback (Meta 9).
- **Entrega visível:** a tela da semana-padrão no app (web), sobre `GET` e `PUT /atletas/{atleta_id}/semana-padrao`; o tipo
  de cada atividade com a origem (`professor`, `trainingpeaks`, `semana_padrao`, `sugestao`) e a divergência quando o formato
  contradiz o plano; o objeto `linha_base` (`linha_base@2`) em `GET /atletas/{atleta_id}/atividades/{atividade_id}`, com
  valor, mediana, desvio, `z`, quantos treinos entraram, estado e texto pronto.
- **Critério de pronto (como ficou, com o adendo 2 da ADR 0011):**
  - ADR 0011 aprovada pelo Theo antes de qualquer migração (semana-padrão com `vigente_desde` e `definido_por`, precedência,
    encaixe, divergência, regra de reserva, medida robusta, limite "fora do normal", métricas por modalidade, versões
    `tipo_treino@1` e `linha_base@2`, migração 0011), com a seção "A confirmar" respondida pelo Angelo;
  - nota em `docs/metricas/` para a linha de base e para o tipo de treino, com teste de valor à mão (oráculo sobre fixtures
    sintéticas de 12 semanas, com uma semana-padrão que muda de vigência);
  - a semana-padrão é gravada e lida pela API e pela tela; mudar a semana-padrão não reescreve o tipo de atividades
    anteriores a `vigente_desde`;
  - o tipo nunca sobrescreve um tipo confirmado, do professor ou do TrainingPeaks; a semana-padrão vence a regra; dia sem
    plano cai na regra; divergência só como dado; idempotente e versionado; a série de tiros continua igual (regressão);
  - "ainda aprendendo" abaixo de **8 treinos do mesmo tipo nas últimas 12 semanas**; tipos e modalidades diferentes nunca se
    misturam; atividade sem tipo fica sem linha de base, com o motivo; a sessão nunca entra na própria linha de base;
  - endpoints no OpenAPI, adendos da ADR 0004 e cliente regerado; tela com teste e revisão da Lia; QA com fixtures num clone
    limpo, seguindo só o guia;
  - conferência local com o histórico real, números só em `entregas/`.
- **Decisões de 09/11 (Angelo):** as cinco perguntas da #147 (a quarta mudou o rumo para a semana-padrão); "ok para as
  sete" da seção "A confirmar" da ADR 0011; "ok para as quatro" do adendo 2 (`linha_base@2`: janela de 12 semanas com mínimo
  de 8; a parte de treino de transição com base própria; carga por hora no lugar da carga absoluta; no `intervalado` sem série
  de 1 km, FC média e carga por hora, com o esforço curto de fora). Lista completa em [[diario/2026-11-09]] e em
  [[produto/metas/meta-7-linha-de-base-semana-padrao]].
- **Decisões do Theo (09/11):** modelo de dados da ADR 0011 (semana-padrão por atleta com vigência, `tipo_versao` e
  `tipo_divergencia` em `atividade`); o `PUT` reaplica o tipo só de `vigente_desde` em diante; linha de base calculada na
  leitura e nunca gravada; textos prontos na API.
- **Issues e ordem:**

  | # | Issue | Dono | Depende de | Situação |
  |---|---|---|---|---|
  | #274 | Roteiro com a Meta 7 replanejada | paulo-planejador | nenhuma | feita (PR #275) |
  | #260 | ADR 0011: linha de base, semana-padrão e tipo de treino | caio-ciencia com duda-dados (aprovação do Theo) | nenhuma | feita (PR #277) |
  | #261 | Fixtures de 12 semanas com semana-padrão e oráculo | caio-ciencia | #260 | feita (PR #278) |
  | #262 | `tipo_treino@1`: encaixe na semana-padrão e regra de reserva | caio-ciencia | #260, #261 | feita (PR #280) |
  | #263 | `linha_base@1`: linha de base e desvio robusto | caio-ciencia | #260, #261 | feita (PR #281) |
  | #264 | Semana-padrão no banco (migração 0011), `GET`/`PUT`, cliente regerado | duda-dados | #260 | feita (PR #282) |
  | #265 | `classificar_atividades` com a semana-padrão e a precedência | duda-dados | #262, #264 | feita (PR #284) |
  | #266 | `linha_base`, tipo e divergência no `GET` da atividade | duda-dados | #263, #265 | feita (PR #286) |
  | #267 | Desenho da tela da semana-padrão | lia-design | #260 | feita (PR #279) |
  | #268 | Tela da semana-padrão no app | rafa-app (revisão da Lia) | #267, #264 | feita (PR #285) |
  | #288 | `linha_base@2` (adendo 2 da ADR 0011) | caio-ciencia | #266 | feita (PR #289) |
  | #269 | Conferência local com o histórico real | caio-ciencia com duda-dados | #265, #266 e a semana-padrão do Angelo | feita (só local; números em `entregas/`) |
  | #270 | Documentação, guia `meta-7-como-rodar` e diário | nina-docs | #266, #268, #269 | feita (PR #290) |
  | #271 | QA de ponta a ponta com fixtures | bia-qa | #270 | feita (PR #291) |
  | #272 | Resultado da meta e roteiro | paulo-planejador | #271 | esta |

  Paralelas: #273 (guia da Meta 6, PR #276), glossário (PR #283) e ícones em [[design/tokens]] (PR #287).
- **Resultado:** feita. Com fixtures sintéticas, a Bia conferiu o critério de pronto com `tests/test_e2e_meta7.py` (42
  testes) e seguiu o [[produto/meta-7-como-rodar]] do zero, passos 1 a 10 iguais ao guia, sem bug (#271 / PR #291). A
  conferência com o histórico real foi local (#269), com os números só em `entregas/`. Não verificados: o app em celular
  (só a web) e o que depende do dado real. Resultado completo em [[produto/metas/meta-7-linha-de-base-semana-padrao]].
- **Aprendido na Meta 7:** uma resposta do Angelo que muda o rumo antes da largada custa pouco se o roteiro é refeito no
  mesmo dia, antes de qualquer issue de código; a seção "A confirmar" funcionou de novo (sete respostas de uma vez, e mais
  quatro no adendo); a linha de base calculada na leitura deixou a `linha_base@2` sair sem migração; quando um adendo muda um
  número do critério de pronto, o PR do adendo atualiza também o roteiro (a QA achou o roteiro com 8 semanas e `linha_base@1`);
  fixtures sem voltas não servem para o `worker.reclassificar`, que refaz os blocos pelas voltas (o guia usa um segundo atleta
  com FIT sintéticos).
- **Quem:** caio-ciencia, duda-dados, lia-design, rafa-app, nina-docs, bia-qa, Theo (ADR 0011 e adendos da ADR 0004), Angelo
  (a semana-padrão dele no banco local).
- **Fora:** semana-padrão por grupo; login de professor e vínculo; confirmação em lote e a caixa das divergências (Meta 10);
  treino planejado com duração, zona ou equipamento; TrainingPeaks; motor de explicação; início frio com valores da
  literatura; tela da linha de base no app; `moderado` e `fartlek` pela regra; linha de base de CTL/ATL/TSB e da semana. As
  pendências da meta estão em "Candidatas sem número".

### Meta 8: check-in pós-treino (feita)
- **Objetivo:** o atleta registra, em **3 toques**, como foi o treino: PSE (esforço percebido), sensação e observação, com
  "nada a relatar" como resposta válida. É o "check-in é o produto" do [[produto/plano-mvp-execucao]] (seções 3.1 e 6) e o
  dado que falta para o motor de explicação (trabalho, estresse, dor) e para o feedback (Meta 9).
- **Entrega visível:**
  - a tela de check-in no app (web e celular), aberta a partir da tela de um treino, com no máximo uma pergunta por vez;
  - a lista dos treinos recentes sem check-in, para o atleta não perder nenhum;
  - `PUT`, `GET` e `DELETE` do check-in de uma atividade na API, e o check-in no `GET` da atividade;
  - a carga pela PSE (`carga_pse@1`, PSE × minutos) de cada atividade com check-in, separada da `carga@2` e sem série
    diária, o que dá uma carga também à natação.
- **Critério de pronto:**
  - ADR 0012 aprovada pelo Theo antes da migração: tabela do check-in (um por atividade), escalas, observação, "nada a
    relatar", edição e prazo, regra de dado sensível, versão da `carga_pse@1`; propostas de produto em "A confirmar";
  - check-in completo em 3 toques (teste de componente que conta os toques); "nada a relatar" válido; editar e apagar
    funcionam; uma atividade nunca tem dois check-ins;
  - a observação segue a regra do dado de saúde da Meta 6: só no banco local, nunca em log, devolvida só ao próprio atleta,
    com comando para apagar;
  - nota em `docs/metricas/` e teste de valor à mão para a `carga_pse@1`;
  - endpoints no OpenAPI, adendo da ADR 0004 e cliente regerado; tela com teste e revisão da Lia; aberta pelo menos uma vez
    num celular pelo Angelo, no fim da meta; QA com fixtures num clone limpo, seguindo só o guia.
- **Decisões de 09/11 (Angelo, "ok para as cinco"):** abrir as issues e começar; 3 toques com PSE de 0 a 10 (CR-10), sensação
  em 5 níveis e observação por atalhos com texto livre opcional e "nada a relatar"; `carga_pse@1` por atividade, sem série
  diária; ele abre a tela de check-in no celular uma vez no fim da meta; a observação segue a regra dos dados de saúde da
  Meta 6 (só no banco local, nunca em log, devolvida só ao próprio atleta, comando para apagar).
- **Decisões de 10/11 (Angelo, "ok para as cinco" do "A confirmar" da ADR 0012):** prazo de 7 dias para registrar, editar e
  apagar sem prazo; toda atividade pede check-in, menos o registro geral ("pai") do multiesporte e as trocas, com um check-in
  por parte; PSE, sensação e observação obrigatórias; nome "Carga pela PSE", em UA; check-in sem login enquanto é piloto local
  (identidade na Meta 10). A ADR 0012 passou a **aceita** (PR #305).
- **Decisões do Theo (09/11):** modelo de dados da ADR 0012 (`checkin_treino`, um por atividade, `CHECK` nas escalas e na
  coerência de "nada a relatar"); `carga_pse@1` calculada na leitura; `checkin_aberto` e `pse_sugerida` no `GET` da atividade;
  caminho mínimo em 3 toques e 4 com atalho ou texto; edição em tela única.
- **Issues e ordem:**

  | # | Issue | Dono | Depende de | Situação |
  |---|---|---|---|---|
  | #293 | ADR 0012, check-in pós-treino (modelo, escalas, prazo, dado sensível, `carga_pse@1`) | caio-ciencia com duda-dados (aprovação do Theo) | nenhuma | feita (PR #305, aceita em 10/11) |
  | #294 | Fixtures sintéticas de check-in e oráculo (inclui `carga_pse@1`) | caio-ciencia | #293 (adianta à mão) | feita (PR #307) |
  | #295 | Desenho da tela de check-in e da lista de treinos sem check-in | lia-design | #293 (pode rascunhar pelo plano) | feita (PR #309) |
  | #296 | Check-in no banco (migração 0012), `PUT`/`GET`/`DELETE`, comando para apagar, cliente regerado | duda-dados | #293 | feita (PR #310) |
  | #297 | `carga_pse@1`, carga pela PSE por atividade | caio-ciencia | #293 (oráculo #294) | feita (PR #308) |
  | #298 | Check-in no `GET` da atividade e lista de treinos sem check-in | duda-dados | #296 (fixtures #294) | feita (PR #311) |
  | #299 | Tela de check-in no app | rafa-app (revisão da Lia) | #295, #296, #298 | feita (PR #313) |
  | #300 | Documentação, guia `meta-8-como-rodar` e diário | nina-docs | #298, #297, #299 | feita (PR #315) |
  | #301 | QA de ponta a ponta com fixtures e o celular (o Angelo abre a tela uma vez) | bia-qa | #300 | feita (PR #317; celular não verificado) |
  | #302 | Resultado da meta e roteiro | paulo-planejador | #301 | esta |

  Entraram durante a meta: #306 (fixture do app depois do cliente regerado, PR #312) e #316 (texto da carga pela PSE em
  minutos e segundos, achado do guia, PR #318). Paralelas: #303 (hífen sem quebra, PR #304) e glossário com o
  [[00-inicio]] (PR #314).
- **Resultado:** feita. Com fixtures sintéticas, a Bia conferiu o critério de pronto com `tests/test_e2e_meta8.py` (15
  testes) e seguiu o [[produto/meta-8-como-rodar]] do zero, passos 1 a 14 iguais ao guia, inclusive os 12 estados forçados
  da API falsa na tela, sem bug no código (#301 / PR #317). `uv run pytest` com 1705 verdes e 2 pulados; `npm test` com 225.
  **Não verificado:** a tela num celular de verdade (o Angelo pelo Expo Go), que segue pendente. Resultado completo em
  [[produto/metas/meta-8-check-in]].
- **Aprendido na Meta 8:** modelo de dados aprovado e ADR aceita são etapas diferentes: o código andou com o modelo aprovado,
  mas a ADR ficou fora do `main` a meta toda e os links não resolviam (próxima vez: ADR no `main` como `proposta` logo depois
  da aprovação do modelo); a seção "A confirmar" com padrões funcionou pela terceira vez, sem mudar código, porque os padrões
  ficaram num só lugar; rodar o guia achou a conta da carga pela PSE que não fechava à mão (#316); dúvidas de desenho
  respondidas antes da tela viraram campos da API e tiraram regra do app; o passo que depende do Angelo (celular) ficou para
  o fim e ficou pendente: marcar junto da QA.
- **Quem:** caio-ciencia (ADR, escalas, carga pela PSE, oráculo), duda-dados (banco, API, cliente, comando para apagar),
  lia-design (desenho), rafa-app (tela), nina-docs, bia-qa, Theo (ADR 0012 e adendo 8 da ADR 0004), Angelo (respostas; o
  celular segue pendente).
- **Fora:** lembrete por WhatsApp ou e-mail (conta ou serviço novo, "PRECISA DO ANGELO" quando chegar a vez); check-in
  semanal; motivo de falta para o treino planejado que não aconteceu (candidata); equipamento e zona no check-in; série
  diária e CTL/ATL pela PSE; o check-in no motor de explicação e no feedback (Meta 9); o professor vendo o check-in (Meta 10).

### Meta 9: feedback automático por treino (feita)
> **Feita em 12/11, com três itens não verificados** (o cartão na tela rodando, o celular do Angelo e a revisão da Lia sobre a tela
> pronta). O Angelo deu "ok" às oito decisões em 10/11 (ver "PRECISA DO ANGELO"), com um esclarecimento no item 6: o feedback é
> **texto escrito**, sem áudio. Issues #322 a #335 e as que entraram durante a meta; resultado completo em
> [[produto/metas/meta-9-feedback-automatico]].

- **Objetivo:** depois do check-in, o atleta lê **3 a 5 linhas** sobre o treino: como foi em relação ao normal dele naquele
  tipo de treino, o que o check-in e o contexto (clima, carga) dizem, e uma observação positiva. É a camada 4 do
  [[produto/plano-mvp-execucao]] (seção 4.4) e a primeira linha da cadência da seção 4.6. **Quem calcula é o código; a IA só
  redige** a partir de um **pacote de fatos** (`fatos_treino@1`) montado com o que já existe: tipo de treino e linha de base
  (`linha_base@2`), clima, `carga@2`, `carga_pse@1`, esforços e o check-in.
- **Entrega visível:**
  - o cartão "Feedback" na tela de um treino no app (web e celular), abaixo do check-in;
  - o `feedback` no `GET` da atividade (texto, versão do pacote, de onde veio o texto e o motivo quando não há feedback);
  - `worker.gerar_feedback` para gerar ou refazer o feedback de um atleta, e o feedback apagado junto com o check-in.
- **Critério de pronto:**
  - ADR 0013 aprovada pelo Theo antes da migração: pacote de fatos e versão, onde o feedback fica guardado, quando é gerado
    e quando fica desatualizado, camada de LLM, checagens, o que vai e o que nunca vai ao provedor, regra do dado de saúde;
    as oito decisões do Angelo de 10/11 registradas; o que sobrar em "A confirmar"; o Angelo lê os 5 exemplos sintéticos
    (tom do texto) antes do código do feedback (#327);
  - `fatos_treino@1` como função pura, com nota em `docs/metricas/` e oráculo sobre fixtures sintéticas; o pacote só tem
    números que o código já calcula (nenhum número novo inventado) e não afirma causa;
  - checagens automáticas: **todo número do texto está no pacote** e **nenhum termo da lista de linguagem proibida**
    (diagnóstico médico, culpa, promessa, causa afirmada); texto reprovado é descartado e nunca chega ao app, com teste sobre
    textos ruins sintéticos;
  - LLM só pela **camada trocável** (LiteLLM, `LLM_PROVIDER` e `LLM_MODEL` do `.env`); testes e CI com um **provedor falso**,
    sem rede; nada do pacote nem do texto em log;
  - o texto livre da observação do check-in **nunca** vai ao provedor; o feedback segue a regra do dado de saúde da Meta 6 e
    é apagado com o check-in;
  - endpoints no OpenAPI, adendo da ADR 0004 e cliente regerado; cartão com teste e revisão da Lia;
  - QA com fixtures num clone limpo, seguindo só o guia, com o provedor falso; uma rodada com o provedor de verdade só com
    fixtures sintéticas (decisão 3); o Angelo abre no celular, **na mesma sessão**, o check-in (pendente da Meta 8) e o
    cartão de feedback.
- **Issues e ordem** (cada uma até 1 dia; abertas em 10/11; o critério curto de cada uma está na própria issue):

  | Proposta | Issue | Título | Dono | Depende de | Situação |
  |---|---|---|---|---|---|
  | P1 | #322 | ADR 0013: feedback automático por treino | caio-ciencia com duda-dados (aprovação do Theo) | nenhuma | feita (PR #340 como proposta, PR #345 aceita em 10/11) |
  | P2 | #323 | Fixtures sintéticas e oráculo do pacote de fatos, com textos bons e ruins | caio-ciencia | #322 | feita (PRs #341 e #346) |
  | P3 | #324 | `fatos_treino@1`: pacote de fatos como função pura | caio-ciencia | #322, #323 | feita (PR #347) |
  | P4 | #325 | Checagens: números do texto contra o pacote e linguagem proibida | caio-ciencia | #322, #323 | feita (PR #349; `checagens_feedback@2` no PR #360) |
  | P5 | #326 | Camada de LLM trocável (LiteLLM), provedor falso, tempo limite, sem log de conteúdo | duda-dados | #322 | feita (PR #343) |
  | P6 | #327 | Feedback no banco (migração 0013) e `worker.gerar_feedback` | duda-dados | #324, #325, #326 | feita (PR #348) |
  | P7 | #328 | `feedback` no `GET` da atividade, adendo da ADR 0004, cliente regerado | duda-dados | #327 | feita (PR #350, adendo 10) |
  | P8 | #329 | Desenho do cartão de feedback na tela do treino | lia-design | #322 | feita (PR #338) |
  | P9 | #330 | Cartão de feedback no app | rafa-app (revisão da Lia) | #328, #329 | feita (PR #352, design-ok sobre capturas) |
  | P10 | #331 | Documentação, guia `meta-9-como-rodar` e diário | nina-docs | #328, #330 | feita (PR #353) |
  | P11 | #332 | QA de ponta a ponta com fixtures, e o celular com o Angelo | bia-qa | #331 | feita (PR #362; tela e celular **não verificados**) |
  | P12 | #333 | Resultado da meta e roteiro | paulo-planejador | #332 | esta |
  | P13 | #334 | Capturas do check-in no tema escuro e nos estados de erro (paralela) | rafa-app (revisão da Lia) | nenhuma | feita (PR #351) |
  | P14 | #335 | Piloto local: buscar a atividade do dia no Garmin Connect, `worker.buscar_garmin` (paralela) | duda-dados | nenhuma | feita (PR #339) |

  Entraram durante a meta, todas feitas: #342 (o `buscar_garmin` não baixa de novo o que já importou, PR #344); #355
  (`feedback_prompt@2` e `checagens_feedback@2`, depois da primeira rodada com o provedor de verdade sobre fixtures, a pedido do
  Angelo; PRs #356 e #360); #357 (`LLM_INTERVALO_S`, parada no limite do provedor, `--refazer` que mantém o texto pronto; PR #358);
  #354 (o `.env` é sempre o da raiz do repositório, PR #359); #361 (texto do provedor falso reprovado pela checagem nova, achado da
  QA; PR #363). Em aberto, fora do critério: #364 (nina-docs, alinhar glossário, [[00-inicio]], guia, notas e diário depois da QA).

  **Ordem:** #322 na largada (Caio, com a Duda no modelo); #323 e #329 adiantam em paralelo; #326 começa assim que o Theo
  aprovar a parte da camada de LLM. Depois da ADR, #324 e #325 (Caio) em paralelo com #326 (Duda); #327 é o encontro do
  backend; #328 depois da #327; #330 precisa da #328 e da #329. Caminho crítico: #322 → #324 → #327 → #328 → #330 → #331 →
  #332 → #333. A QA usa só fixtures; o feedback dos treinos reais do Angelo no provedor foi autorizado por ele em 10/11, mas
  roda só localmente (por ele ou pelo Theo) e nada do resultado entra no repositório (ver "PRECISA DO ANGELO").
- **Paralelas (fora do critério de pronto, sem dependência):**
  - **P13 (#334):** capturas do check-in no tema escuro e nos estados de erro (item 4 da revisão da Lia no #313; rafa-app),
    já que o Rafa mexe na tela do treino nesta meta.
  - **P14 (#335), pedido do Angelo em 10/11:** o piloto local busca a atividade do dia direto da conta Garmin Connect dele,
    sem subir um FIT à mão. `worker.buscar_garmin` entra na conta com credenciais do `.env` local, lista as atividades de um
    intervalo de datas (padrão: hoje), baixa o FIT original de cada uma que ainda não está no banco e passa pelo **mesmo
    caminho do upload de FIT da Meta 3** (identidade, esforços, clima, carga, tipo). Usa a biblioteca Python `garminconnect`
    (não oficial), testada localmente pelo Theo em 10/11: login, lista por data e FIT original funcionam. Sem mudança no
    modelo de dados (se precisar, volta para o Theo). Critério curto: idempotente; sem rede nos testes e no CI (cliente
    Garmin falso); credenciais e token só no `.env` ou em pasta local fora do git, nunca em log; uma tentativa de login por
    execução e erro do Garmin como mensagem clara; limitação registrada (biblioteca não oficial, pode quebrar quando o Garmin
    mudar o login; a API oficial continua sendo o caminho de produção e depende do CNPJ); nota do módulo e guia
    atualizados. Dona: duda-dados. Só local e só na conta do Angelo (decidido por ele em 10/11; ver "PRECISA DO ANGELO").
- **Quem:** caio-ciencia (ADR, pacote de fatos, checagens, oráculo, exemplos de tom), duda-dados (camada de LLM, banco,
  worker, API, cliente; a P14), lia-design (cartão), rafa-app (tela), nina-docs, bia-qa, Theo (ADR 0013 e adendo da ADR
  0004), Angelo (leitura dos exemplos de tom e o celular).
- **Fora:** motor de explicação com estimativa de quanto cada fator pesa (seção 4.3, passo 3: o pacote só põe os fatos lado a
  lado, sem afirmar causa); resumos semanal, quinzenal e mensal; envio em nome do professor e revisão de amostra pelo
  professor (Meta 10); aviso ou envio por WhatsApp ou e-mail; agente com pergunta livre (Meta 11); feedback sem check-in
  (decisão 5); feedback em áudio (o feedback é texto, decisão 6); sono, VFC, estado de treino, prontidão e treinos planejados
  do Garmin Connect (candidata sem número).
- **Resultado:** feita, com três itens não verificados. Com fixtures sintéticas e o provedor falso, a Bia conferiu o critério de pronto
  com `tests/test_e2e_meta9.py` (23 testes, um por item) e seguiu o [[produto/meta-9-como-rodar]] do zero com um Postgres descartável
  (#332 / PR #362). O bug achado (#361, texto do provedor falso reprovado pela `checagens_feedback@2`) foi corrigido no PR #363. A rodada
  com o provedor de verdade, só com fixtures e 40 s de pausa, gerou 4 textos, sem reprovação nem recusa por limite. `uv run pytest` com
  2374 verdes e 2 pulados; `npm test` com 249. **Não verificados:** o cartão na tela do app rodando (ninguém viu a tela; a extensão do
  navegador não estava conectada), o celular do Angelo (check-in da Meta 8 e cartão da Meta 9; a sessão não aconteceu) e a revisão da
  Lia sobre a tela pronta (o design-ok foi sobre capturas). Resultado completo em [[produto/metas/meta-9-feedback-automatico]].
- **Pendências que seguem:** a conferência do cartão e do check-in na tela rodando virou a P1 da Meta 10 (#369), no Chrome em tamanho
  de celular; o celular de verdade virou pendência conhecida, sem data (decisão do Angelo em 12/11); #364 (docs, Nina) fecha à parte.
- **Aprendido na Meta 9:** versão nova de checagem confere também o texto do provedor falso (os testes do worker injetavam uma checagem
  própria e não pegaram o #361; o e2e pegou); o `.env` é lido da raiz do repositório, e numa worktree ou em outro clone essa raiz muda
  (#354); o plano gratuito do provedor recusa por limite por minuto, daí `LLM_INTERVALO_S` e a parada no primeiro limite (#357); mudar a
  versão do prompt ou das checagens não desatualiza o que já está pronto (só com `--refazer`), e isso foi escrito antes de subir a
  versão; a rodada pequena com o provedor de verdade sobre fixtures achou a forma do texto que as fixtures não achavam, e deve vir logo
  depois da camada e do prompt; "A confirmar" com padrões funcionou pela quarta vez; passo que depende de pessoa (celular) ou de
  ferramenta (extensão do navegador) não pode ficar para a QA: vira issue própria na largada, com data marcada.

### Meta 10: sono, VFC e FC de repouso no contexto do treino (feita)
> **Feita em 16/11, com o celular de verdade não verificado:** código, QA (#378, PR #413), conferência local (#379, PR #411) e conferência
> visual no Chrome em 390 px com a Lia, sem bloqueantes (#369, PR #416, [[design/telas/conferencia-369]]). Proposta do Paulo na #333; o Angelo respondeu "ok para as nove" em 12/11, com uma
> mudança na pergunta 6 (celular). Issues #369 a #380; roteiro na #368. Paralela fora do critério: #367. Resultado completo em
> [[produto/metas/meta-10-recuperacao]].

- **Decisões do Angelo (12/11, "ok para as nove"):**
  1. tema da Meta 10 = recuperação (sono, VFC e FC de repouso no contexto do treino);
  2. guardar a recuperação diária da conta dele no banco local, **só** duração do sono, VFC noturna e FC de repouso, com a regra do dado
     de saúde da Meta 6 (só banco local, nunca em log, comando para apagar);
  3. fonte = a mesma biblioteca não oficial do `worker.buscar_garmin`, só no piloto local; a API oficial segue como caminho de produção;
  4. ao provedor de LLM vai só a comparação da noite anterior com o normal dele, nunca a série diária;
  5. no feedback, a recuperação fica lado a lado com o resultado, sem causa e sem conselho;
  6. **mudou:** ele **não** fará a sessão do celular agora e pediu que o Theo abra o app no Chrome simulando o celular. A P2 (sessão do
     celular) **saiu** do critério de pronto; a conferência visual no Chrome em tamanho de celular entrou na P1 (#369). O Theo adiantou a
     simulação em 12/11, e o resultado vai anexado na #369. O celular de verdade é pendência conhecida, sem data;
  7. caixa do professor = Meta 11 (esboço), levantando antes login, vínculo professor-atleta e consentimento;
  8. #213, #237 e #74 fora da Meta 10;
  9. treinos planejados do Garmin fora da Meta 10.
- **Por que esta e não outra** (como proposto na #333). O plano pede no feedback de cada treino "o que pesou (sono, calor, carga)" (seção 4.6) e põe sono, VFC e
  FC de repouso entre os fatores do motor de explicação (seção 4.3); a Garmin é a fonte principal justamente por trazer sono e VFC (seção
  3.1). Calor e carga já estão no pacote de fatos; sono e recuperação são o fator que falta. O Angelo mostrou interesse em 10/11, e o
  caminho até a conta dele já existe (`worker.buscar_garmin`, P14 da Meta 9). Fica no piloto local, com um atleta, sem conta nem serviço
  novo. As outras candidatas e por que vêm depois:
  - **Caixa do dia do professor** (o esboço antigo da Meta 10): pede login, vínculo professor-atleta e dado de outros atletas (LGPD,
    consentimento de cada um), decisões que são do Angelo e ainda não foram levantadas. Proposta: Meta 11, com essas perguntas feitas
    antes.
  - **Telas da carga, da linha de base e dos esforços**, com #213 e #237: úteis, mas não mudam o que o atleta aprende do treino; viram uma
    meta de telas depois.
  - **Treinos planejados do Garmin:** alimentam a semana-padrão e o motivo de falta; pedem outro modelo de dados. Candidata.
- **Objetivo:** o pacote de fatos ganha a recuperação da noite anterior ao treino (duração do sono, VFC noturna e FC de repouso),
  comparada com o normal do próprio atleta, e o feedback passa a pôr esse fato **lado a lado** com o resultado, sem afirmar causa.
- **Entrega visível:** o cartão "Feedback" com uma linha sobre a recuperação quando há dado ("Você dormiu 5 h 40 min, abaixo do seu
  normal de 7 h 10 min.", exemplo sintético); o comando que busca e grava a recuperação diária; e o cartão e o check-in conferidos na
  tela rodando, no Chrome em tamanho de celular.
- **Critério de pronto:**
  - conferência visual do cartão e do check-in no Chrome com tamanho de tela de celular, com a API real e o provedor falso, e revisão da
    Lia sobre a tela rodando; registrado que a simulação não é celular de verdade;
  - ADR 0014 aprovada pelo Theo antes da migração: o que se guarda, de onde vem, um registro por dia com versão, idempotência, regra do
    dado de saúde da Meta 6 (só banco local, nunca log, comando para apagar), o que entra no pacote e o que vai ao provedor; "A confirmar"
    com padrões;
  - a comparação com o normal (`recuperacao@1`) como função pura, com nota em `docs/metricas/` e oráculo sobre fixtures sintéticas
    escritas à mão (nunca resposta real gravada);
  - `fatos_treino@2` com a recuperação; prompt e checagens com versão nova e textos bons e ruins novos; a checagem real roda sobre o texto
    do provedor falso (aprendido na Meta 9);
  - testes e CI sem rede (cliente Garmin falso, provedor falso); a falta de dado de sono num dia nunca vira número inventado;
  - QA com fixtures num clone limpo, seguindo só o guia; conferência local com a conta do Angelo, com nada no repositório.
- **Issues e ordem** (cada uma até 1 dia; abertas em 12/11; o critério curto de cada uma está na própria issue):

  | Proposta | Issue | Título | Dono | Depende de | Situação |
  |---|---|---|---|---|---|
  | P1 | #369 | Conferência visual do check-in e do cartão de feedback no Chrome em tamanho de celular, com revisão da Lia (simulação adiantada pelo Theo em 12/11) | bia-qa com lia-design | nenhuma | feita (Lia, 16/11, sem bloqueantes; PR #416, [[design/telas/conferencia-369]]) |
  | P2 | (sem issue) | Sessão do celular com o Angelo: **saiu da meta** (decisão 6); celular de verdade é pendência conhecida, sem data | | | fora |
  | P3 | #370 | ADR 0014: recuperação diária (sono, VFC, FC de repouso) no contexto do treino | caio-ciencia com duda-dados (aprovação do Theo) | nenhuma | feita (PR #383, aceita em 12/11) |
  | P4 | #371 | Formato da recuperação, fixtures sintéticas e oráculo | duda-dados (formato) e caio-ciencia (oráculo) | #370 (adianta à mão) | feita (PR #385) |
  | P5 | #372 | Recuperação no banco (migração 0014), busca pelo Garmin Connect e comando para apagar | duda-dados | #370, #371 | feita (PR #388) |
  | P6 | #373 | `recuperacao@1`: noite anterior ao treino comparada com o normal do atleta | caio-ciencia | #370, #371 | feita (PR #387) |
  | P7 | #374 | `fatos_treino@2` com a recuperação e o adaptador do banco | caio-ciencia com duda-dados | #372, #373 | feita (PR #390) |
  | P8 | #375 | Prompt e checagens com a recuperação (`feedback_prompt@5`, `checagens_feedback@4`; a `@3` foi do #384 e o `feedback_prompt@4` é da #374) | caio-ciencia | #374 | feita (PR #391) |
  | P9 | #376 | Rodada pequena com o provedor de verdade, só fixtures | caio-ciencia (rodada local pelo Theo) | #375 | feita (PR #393) |
  | P10 | #377 | Documentação, guia `meta-10-como-rodar` e diário | nina-docs | #372, #375 | feita (PRs #389 e #392) |
  | P11 | #378 | QA de ponta a ponta com fixtures | bia-qa | #377 | feita (PR #413) |
  | P12 | #379 | Conferência local da recuperação com a conta do Angelo (nada no repositório) | caio-ciencia com duda-dados | #372, #374 | feita (PR #411) |
  | P13 | #380 | Resultado da meta e roteiro | paulo-planejador | #378 (e #369, #379) | esta |

  Entraram durante a meta, todas feitas: #386 (429 das rotas de dados do Garmin vira limite, PR #388); #394 (`feedback_prompt@6`,
  recuperação em duas linhas, decisão do Angelo de 13/11; PR #398); #395 (teto de saída e esforço de raciocínio pelo `.env`, teste de
  tamanho fiel; PR #399); #397 (`buscar_recuperacao --fixtures`, PR #400); #396 (mensagem própria do desatualizado pela noite, PR #401);
  #403 (frase do "aprendendo" e concordância de "FC", `@7`/`@5`; PR #404); #405 (estado do clima no texto, `@8`/`@6`; PR #406); #407
  (`--refazer` reconfere o texto mantido, PR #408); #409 (clima que chega depois desatualiza, migração 0015; PR #410); PRs #412 (diário de
  16/11) e #414 (guias sem head fixo). Em aberto, fora do caminho: #402 (frase quando só a versão do pacote desatualiza); #382 foi feita no PR #432 (botão
  Salvar do check-in).

  **Ordem:** #369 e #370 na largada, em paralelo; #371 adianta à mão enquanto a ADR não entra. Depois da ADR, #372 (Duda) e #373 (Caio)
  em paralelo; #374 é o encontro; #375 e #376 em sequência; #379 depois da #374; #377 e #378 fecham. Caminho crítico: #370 → #372 →
  #374 → #375 → #377 → #378 → #380. Sem tela nova: a recuperação aparece só no texto do cartão que já existe.
- **Paralela (fora do critério de pronto):** #367, pedida pelo Angelo: espaços no fim da linha e PSE sem rótulo repetida ("esforço 6
  (6)") no texto do feedback (caio-ciencia). Se mudar prompt ou checagens antes da #375, a #375 parte da versão dela.
- **Candidata, fora do critério de pronto (feita no PR #432, 16/11):** #382 (app, rafa-app com a Lia): no check-in, o botão Salvar sobe quando a dica some e
  "Nada a relatar" fica onde ele estava. Achada na simulação no Chrome em tamanho de celular; o resultado da simulação está em
  comentário na #369. Entra na Meta 10 só se a #369 pedir o ajuste.
- **Quem:** caio-ciencia (ADR, métrica, pacote, prompt, checagens; a #367), duda-dados (formato, banco, busca, adaptador), bia-qa
  (conferência visual, QA), lia-design (revisão da tela rodando), nina-docs, Theo (ADR 0014, a simulação no Chrome e a rodada local),
  Angelo (respostas e a conferência local). O rafa-app só entra se a #369 achar um ajuste na tela.
- **Fora:** sessão no celular de verdade (decisão 6); tela própria da recuperação; estágios do sono, estresse, prontidão e estado de treino do Garmin (métricas proprietárias, sem
  fórmula aberta); motor de explicação com o peso de cada fator ("provável", "possível"); treinos planejados do Garmin; a exportação
  Garmin como segunda fonte da recuperação, salvo se a ADR mostrar que sai de graça; alerta de recuperação baixa; outros atletas.
- **Resultado:** feita (16/11), com o celular de verdade não verificado. Com fixtures sintéticas, a Bia conferiu o critério com `tests/test_e2e_meta10.py` (23 testes, um por
  item) e seguiu o [[produto/meta-10-como-rodar]] do zero com um Postgres descartável (#378, PR #413); a única diferença do guia (head da
  migração) foi corrigida no PR #414. Conferência local feita (#379, PR #411): regras da `recuperacao@1` mantidas, três limitações
  genéricas em [[metricas/recuperacao]]. Versões no fechamento: `fatos_treino@2`, `recuperacao@1`, `feedback_prompt@8`,
  `checagens_feedback@6`; migrações até 0015. `uv run pytest` no `main` em `4773722`: 2682 verdes e 2 pulados. **#369: feita** (Lia, 16/11):
  conferência no Chrome sem bloqueantes, 34 capturas sintéticas ([[design/telas/conferencia-369]]); cobriu o passo do navegador da QA (cartão `pronto` com a linha
  da recuperação, texto de teste rotulado) e confirmou a #382, pior em 390 px. Limites: 390 px dentro de um iframe (altura 690), contraste só
  olhado; a simulação não é celular de verdade. **Não verificados:** celular de verdade (decisão 6, terceira meta seguida) e
  leitor de tela real. Resultado completo em [[produto/metas/meta-10-recuperacao]].
- **Pendências que seguem:** #402 como paralela da Meta 11 (a #382, confirmada na #369, foi feita no PR #432); celular de verdade (pergunta 10 da Meta
  11).
- **Aprendido na Meta 10:** cada dado que chega depois do feedback (check-in, noite, clima, versão do pacote) precisa de regra de
  desatualizado e de mensagem própria, decididas na ADR; cada versão nova do prompt pede a sua rodada com o provedor de verdade; o uso
  local com o dado real, antes da QA, achou defeitos de forma que o sintético não achou (#403, #405); o `--refazer` só pode manter texto
  que passe nas checagens de hoje (#407); teste e guia não fixam o head da migração (#414); o limite do plano gratuito do provedor (por
  minuto e por dia) é parte do desenho (teto de saída, pausa de 65 s; #395); conferência visual que depende da extensão do navegador
  ficou para o fim pela terceira meta (na Meta 10 a Lia a fez no fechamento), e a próxima tela precisa de capturas que rodem sem ela.

### Meta 11: caixa do dia do professor (feita)
> **Feita em 17/11, com quatro itens não verificados** (celular de verdade, leitor de tela real, login e aluno real; todos fora por decisão
> do Angelo). Proposta do Paulo na #380; o Angelo respondeu **"ok para as 10"** em 16/11, todas com a recomendação (inclusive a P1, com a
> dependência só de desenvolvimento, e o "sim" da pergunta 5, que trouxe a P14). Issues #418 a #431; roteiro na #417. Resultado completo em
> [[produto/metas/meta-11-caixa-do-dia]].

- **Decisões do Angelo (16/11, "ok para as 10"):**
  1. abrir as issues e começar a Meta 11 (P1 a P14; paralelas #382 e #402);
  2. **sem login** nesta meta: o professor do piloto local é fixo por configuração, como o atleta fixo da Meta 2; login, contas e controle
     de acesso vêm com a meta de deploy;
  3. **só atletas sintéticos** (fictícios, escritos à mão); nenhum dado de outro aluno real até o termo de consentimento, o contrato com a
     assessoria e a consulta de LGPD;
  4. atleta sem vínculo com o professor, ou com vínculo sem consentimento registrado, **nunca** aparece na caixa nem nos treinos dele; o
     texto do termo fica para a consulta jurídica;
  5. a conta dele ligada a um professor de teste **só no banco local**, para conferir os motivos, com nada no repositório (#431);
  6. `atencao@1` com **quatro motivos**: divergência da semana-padrão, fora do normal na linha de base, atalho "dor" no check-in, treino sem
     check-in perto do fim do prazo de 7 dias; recuperação abaixo do normal e motivo de falta ficam fora;
  7. o professor vê tipo, PSE, sensação, atalhos, feedback e a observação livre; a observação **nunca** vai ao provedor de LLM; rever na
     consulta de LGPD antes do primeiro aluno real;
  8. a correção do professor **vence** a sugestão e a semana-padrão e **não é desfeita** pela reimportação nem por versão nova da regra;
     confirmar sem mudar só marca o tipo como confirmado;
  9. fora: rascunho de devolutiva, revisão de amostra do feedback, feedback com o nome do professor, semana-padrão por grupo, ficha
     completa do aluno;
  10. **celular de verdade amarrado ao ensaio** com professor e atletas (plano, seção 9); sai da lista de cada meta. Até lá valem a
      conferência no Chrome em tamanho de celular e as capturas da #418.

- **Por que esta e não outra.** O MVP é vendido pela assessoria com o professor no meio (plano, seção 1), e a hipótese a validar é que o
  professor gasta menos tempo por aluno com o contexto pronto. Até aqui tudo é do atleta; a semana-padrão (Meta 7), o check-in (Meta 8),
  o feedback (Meta 9) e a recuperação (Meta 10) já produzem os motivos de "precisa de atenção" e o tipo sugerido que a caixa do dia
  (plano, seção 5.1) mostra. O banco já tem `professor`, `vinculo_professor_atleta` com `consentimento_em` e a origem `professor` no tipo
  (ADR 0001, ADR 0011). As outras candidatas:
  - **Telas da carga, da linha de base e dos esforços**, com #213 e #237: úteis, mas seguem sendo só do atleta; meta de telas depois.
  - **Login e deploy:** pedem conta e serviço novo (banco gerenciado, autenticação), dinheiro e a consulta LGPD; viram meta própria quando o
    Angelo decidir (pergunta 2).
  - **Resumo semanal:** precisa do planejado; segue candidata.
- **Objetivo:** o professor abre a **caixa do dia** e vê os seus alunos ordenados por "precisa de atenção", com o motivo em uma linha, e os
  treinos novos com o tipo sugerido, que ele **confirma ou corrige em lote**. No piloto local: sem login (professor fixo por configuração,
  como o atleta fixo da Meta 2), só atletas sintéticos com vínculo e consentimento registrados, e o Angelo só se ele quiser, no banco local.
- **Entrega visível:**
  - a tela "Caixa do dia" no app web (Expo web), com a lista de atenção e a confirmação em lote;
  - `GET` da caixa do dia de um professor e o `PUT` em lote do tipo, no OpenAPI, com o cliente regerado;
  - capturas da tela em 390x844 e em largura de computador, claro e escuro, geradas por um comando, sem a extensão do navegador.
- **Critério de pronto:**
  - ADR 0015 aprovada pelo Theo antes de qualquer migração: identidade do professor no piloto local, vínculo e consentimento como filtro,
    regra de atenção com versão, confirmação em lote (o que vence o quê), o que o professor vê, o que nunca sai do banco local; "A
    confirmar" com padrões; uma tabela de "o que muda a caixa e quando" (aprendido na Meta 10);
  - `atencao@1` como função pura, com nota em `docs/metricas/` e oráculo sobre fixtures sintéticas escritas à mão; cada motivo usa só o que
    o código já calcula (nenhum número novo) e não afirma causa;
  - atleta sem vínculo com o professor, ou com vínculo sem `consentimento_em`, **nunca** aparece na caixa nem nos treinos dele, com teste;
  - a correção do professor vence a sugestão e a semana-padrão e não é desfeita pela reimportação nem por versão nova da regra, com teste;
  - endpoints no OpenAPI, adendo da ADR 0004 e cliente regerado; tela com teste e revisão da Lia **sobre as capturas do comando e sobre a
    tela rodando**;
  - testes e CI sem rede; nada de dado de saúde em log;
  - QA com fixtures num clone limpo, seguindo só o guia; registrado que nada disso é login de verdade nem celular de verdade.
- **Issues e ordem** (cada uma até 1 dia; abertas em 16/11; o critério curto de cada uma está na própria issue):

  | Proposta | Issue | Título | Dono | Depende de | Situação |
  |---|---|---|---|---|---|
  | P1 | #418 | Capturas da tela web por comando (navegador sem janela, 390x844 e largura de computador, claro e escuro), sem depender da extensão; dependência só de desenvolvimento, sem conta (aprovação do Theo) | rafa-app com bia-qa | nenhuma | feita (PR #434) |
  | P2 | #419 | ADR 0015: caixa do dia do professor no piloto local | caio-ciencia com duda-dados (aprovação do Theo) | nenhuma | feita (PR #435, aceita em 16/11) |
  | P3 | #420 | Desenho da caixa do dia (lista de atenção, motivo em uma linha, confirmação em lote, estados vazio e de erro) | lia-design | #419 (adianta) | feita (PRs #437, #443, #446) |
  | P4 | #421 | Fixtures sintéticas (um professor, cerca de 6 atletas fictícios, um sem consentimento e um de outro professor) e oráculo de `atencao@1` à mão | caio-ciencia | #419 (adianta à mão) | feita (PR #438) |
  | P5 | #422 | `atencao@1`: motivos de "precisa de atenção" como função pura, com nota | caio-ciencia | #419, #421 | feita (PR #441; `atencao@2` no PR #457) |
  | P6 | #423 | Professor do piloto por configuração e filtro de vínculo e consentimento na API (migração só se a ADR pedir) | duda-dados | #419 | feita (PR #436, migração 0016) |
  | P7 | #424 | `GET` da caixa do dia, adendo da ADR 0004, cliente regerado | duda-dados | #422, #423 | feita (PRs #442, #445) |
  | P8 | #425 | `PUT` em lote do tipo de treino pelo professor (origem `professor`, não desfeita pela reimportação) | duda-dados | #423 | feita (PR #440) |
  | P9 | #426 | Tela da caixa do dia: lista de atenção | rafa-app (revisão da Lia) | #418, #420, #424 | feita (PR #444) |
  | P10 | #427 | Tela da caixa do dia: confirmação e correção em lote | rafa-app (revisão da Lia) | #425, #426 | feita (PR #447) |
  | P11 | #428 | Documentação, guia `meta-11-como-rodar` e diário | nina-docs | #424, #427 | feita (PR #448) |
  | P12 | #429 | QA de ponta a ponta com fixtures, com as capturas da P1 e a revisão da Lia na tela rodando | bia-qa com lia-design | #428 | feita (PR #450) |
  | P13 | #430 | Resultado da meta e roteiro | paulo-planejador | #429 (e #431) | esta |
  | P14 | #431 | Conferência local da caixa do dia com a conta do Angelo (nada no repositório; decisão 5) | caio-ciencia com duda-dados | #424 | feita (PR #456) |

  **Ordem:** #418 e #419 na largada, em paralelo (a #418 tira a conferência visual do fim da meta, aprendido nas Metas 8 a 10); #420 e
  #421 adiantam enquanto a ADR não entra. Depois da ADR, #422 (Caio) em paralelo com #423 e #425 (Duda); #424 é o encontro; #426 e #427 em
  sequência; #431 depois da #424, só no banco local. Caminho crítico: #419 → #423 → #424 → #426 → #427 → #428 → #429 → #430.

  Entraram durante a meta, todas feitas: #449 (`CORS_ORIGENS` no passo 7 do guia, achado da QA; PR #451); #452 (ajustes da revisão da Lia
  na tela rodando; PR #453); #454 (`atencao@2`: aviso de check-in numa linha por aluno, sem a modalidade `outra`, achado da conferência
  local; PR #457); #458 (o "hoje" e o prazo do check-in pela data local, com teste nas viradas do dia; PR #459); PR #439 (diário e
  [[00-inicio]] de 16/11). Em aberto, fora do fechamento: #455 (investigação da `linha_base`, perguntas ao Angelo) e #402.
- **Paralelas (fora do critério, sem dependência):** #382 (feita em 16/11, PR #432) e #402 (caio-ciencia; só a
  `mensagem`, sem estado novo).
- **Quem:** caio-ciencia (ADR, regra de atenção, oráculo; #402), duda-dados (identidade, filtro, API, lote), lia-design (desenho e revisão),
  rafa-app (capturas e tela; #382), nina-docs, bia-qa, Theo (ADR 0015, adendo da ADR 0004, a dependência da #418), Angelo (conferência
  local da #431).
- **Fora:** login e contas de verdade, deploy e banco gerenciado; dado de outro aluno real; ficha completa do aluno; rascunho de devolutiva
  e roteiros do manual; revisão de amostra do feedback pelo professor e feedback com o nome dele; semana-padrão por grupo; aviso por
  WhatsApp ou e-mail; painel da coordenação; alerta de recuperação baixa (Meta 10); motivo de falta; celular de verdade (decisão 10).
- **Resultado:** feita (17/11), com quatro itens não verificados. Com fixtures sintéticas, a Bia conferiu o critério com
  `tests/test_e2e_meta11.py` (24 testes, um por item; tirar a condição de consentimento derruba 9) e seguiu o [[produto/meta-11-como-rodar]]
  do zero (#429, PR #450); a única diferença do guia (`CORS_ORIGENS`) foi corrigida no PR #451. A Lia deu design-ok sobre a tela rodando,
  com um ajuste pequeno (PR #453). Conferência local feita (#431, PR #456): dois achados resolvidos na `atencao@2` (#454), um em
  investigação (#455). Fuso do "hoje" corrigido (#458). `uv run pytest` no `main` em `5074d20`: 2819 verdes e 2 pulados; `npm test` com 333.
  **Não verificados:** celular de verdade (amarrado ao ensaio, decisão 10), leitor de tela real, login (o `PROFESSOR_ID` não é
  autenticação) e aluno real. Resultado completo em [[produto/metas/meta-11-caixa-do-dia]].
- **Pendências que seguem:** #455 (respondida em 17/11; vira a `linha_base@3` na #462, Meta 12); #402 (paralela da Meta 12);
  `atencao@1` ainda em `apps/mobile/__fixtures__/caixaDoDia.ts` e `apps/mobile/scripts/api-falsa.mjs` (paralela da Meta 12, #471; as notas
  foram corrigidas na #430); comando para carregar os treinos sintéticos da Meta 11 (candidata).
- **Aprendido na Meta 11:** capturas por comando tiraram a conferência visual do fim da meta (a Lia revisou a tela rodando dentro da QA,
  pela primeira vez desde a Meta 8); um consumidor novo de uma métrica antiga mostra os pontos fracos dela (o "fora do normal" da
  `linha_base@2`, visível na caixa, levou à #455), então antes de mostrar uma métrica a um público novo vale conferi-la com o dado real;
  datas "de hoje" são do fuso do atleta e o teste fixa o relógio nas viradas (#458); versão nova de regra procura a string antiga também
  nas fixtures do app e na API falsa; quem escreve o guia roda o passo da tela (#449); "A confirmar" com padrões funcionou pela sexta meta.

### Meta 12: o treino inteiro na tela do atleta (feita)
> **Feita em 17/11, com cinco itens não verificados** (celular de verdade, leitor de tela real, login, aluno real e o feedback dos treinos
> reais ainda não refeito com a `@3`). Resultado completo em [[produto/metas/meta-12-treino-inteiro]]. As quatro perguntas do meio
> da meta (A a D) foram respondidas em 17/11 ("ok para as quatro", todas com a recomendação); a C virou a #510, paralela da Meta 13.
>
> Aberta em 17/11. Proposta do Paulo na #430; o Angelo respondeu **"ok para as seis"** em 17/11, todas com a recomendação, e
> respondeu às perguntas da #455 (respostas só no relatório local em `entregas/`). Issues #462 a #472 e #237; roteiro na #461. Nada na meta
> precisa de conta, serviço pago ou dado de outro aluno real.

- **Decisões do Angelo (17/11, "ok para as seis"):**
  1. abrir as issues e começar a Meta 12 (P1 a P10; paralelas `atencao@2` no app, #402 e a comparação para a Meta 13);
  2. **`linha_base@3` antes de o atleta ver o "fora do normal"** (respostas da #455): piso de dispersão por métrica (FC média 4 bpm, pace
     3%, carga por hora 5%), mínimo de 8 amostras do tipo, oráculo e testes com exemplo **sintético**; conferência local só em `entregas/`.
     A seção do normal usa a `@3`;
  3. **carga do treino e forma do dia** (condicionamento, fadiga e forma: CTL, ATL e TSB) **em números**, sempre como estimativa, com
     "aprendendo" quando faltar histórico; **sem gráfico** da série;
  4. **rótulo de transição corrigível pelo atleta** na tela, com a rota que já existe; a correção dele vence a sugestão (decisão de 06/11);
     o professor continua vendo o tipo pela caixa;
  5. **login e deploy do piloto = Meta 13**; durante a Meta 12, a Duda e o Theo comparam opções de hospedagem, login e custo só com
     documentação e preços públicos, **sem criar conta nem gastar** (#472); provedor, teto de custo, CNPJ e LGPD ficam com o Angelo;
  6. **agente do atleta = Meta 14**.

- **Por que esta e não outra.** O `GET` da atividade já devolve a linha de base (Meta 7), a carga (Meta 6) e os esforços e o rótulo de
  transição (Meta 5), mas a tela de um treino mostra só o check-in, a carga pela PSE e o feedback: o atleta não vê o que o app já calcula.
  O plano põe "o aluno tem que ganhar algo ao preencher" entre os princípios (seção 5.2) e a carga e o normal dele entre o que ele recebe
  (seção 1). É trabalho quase todo de tela, sem conta nem modelo de dados novo, e fecha a #237. As outras candidatas:
  - **Login e deploy do piloto:** é o que falta para o ensaio com professor e atletas (plano, seção 9, semana 11), mas pede conta, serviço
    pago, a consulta de LGPD e o CNPJ, decisões do Angelo. Meta 13 (decisão 5), com a comparação de opções preparada na Meta 12 (#472).
  - **`linha_base@3`** (#455): sozinha é pequena para uma meta; entra como a primeira issue desta (#462, decisão 2). A Meta 11 mostrou que
    mostrar uma métrica a um público novo expõe os pontos fracos dela: o atleta só vê o "fora do normal" depois da revisão.
  - **Agente do atleta:** depende do app no ar para o ensaio valer; Meta 14 (decisão 6).
  - **Resumo semanal:** precisa do planejado; segue candidata.
- **Objetivo:** na tela de um treino, o atleta vê, além do check-in e do feedback, **como o treino ficou em relação ao normal dele** (linha
  de base), **a carga do treino e a forma do dia** (como estimativa) e **os esforços** detectados, com o rótulo de transição que ele pode
  corrigir. O app não calcula nada: lê o que a API já devolve.
- **Entrega visível:** a tela do treino com três seções novas (normal, carga, esforços) no app web e no Expo, em 390 px e no computador,
  claro e escuro, com capturas pelo `npm run capturas`; distância e pace com a mesma aparência (#237).
- **Critério de pronto:**
  - spec da Lia antes da tela: o que cada seção mostra em cada estado (`aprendendo`, sem dado, fora do normal, sem carga, sem esforço),
    palavras sem alarme nem diagnóstico, carga como **estimativa**;
  - `linha_base@3` (piso por métrica e mínimo de 8 amostras) com nota, oráculo e testes sintéticos, e conferência local só em `entregas/`,
    antes de a seção da linha de base mostrar o "fora do normal" (decisão 2);
  - carga do treino e CTL, ATL e TSB em números, sem gráfico (decisão 3);
  - o app não calcula: só textos e números do `GET`; mudança de contrato, se houver, com adendo da ADR 0004 e cliente regerado;
  - cada seção com teste por estado e revisão da Lia sobre as capturas do comando e sobre a tela rodando, dentro da meta;
  - o rótulo de transição corrigido pelo atleta na tela usa a rota que já existe e vence a sugestão (decisão de 06/11);
  - QA com fixtures num clone limpo, seguindo só o guia; testes e CI sem rede.
- **Issues e ordem** (cada uma até 1 dia; abertas em 17/11; o critério curto de cada uma está na própria issue):

  | Proposta | Issue | Título | Dono | Depende de | Situação |
  |---|---|---|---|---|---|
  | P1 | #462 | `linha_base@3` com piso por métrica e mínimo de 8 amostras, nota, oráculo sintético e conferência local (o PR fecha a #455) | caio-ciencia | nenhuma (respostas da #455 dadas) | feita (PR #479; conferência local só em `entregas/`) |
  | P2 | #463 | Desenho da tela do treino com as seções normal, carga e esforços, e a decisão da #237 | lia-design | nenhuma | feita (PR #476) |
  | P3 | #464 | Contrato do `GET` da atividade para as três seções (textos prontos, estados, arredondamento da carga); adendo da ADR 0004 só se mudar | duda-dados (Theo no adendo) | #463 | feita (PR #480, adendo 12) |
  | P4 | #465 | Tela do treino: seção "comparado com o seu normal" | rafa-app (revisão da Lia) | #462, #463, #464 | feita (PR #485) |
  | P5 | #466 | Tela do treino: carga do treino e forma do dia, como estimativa | rafa-app (revisão da Lia) | #463, #464 | feita (PR #483) |
  | P6 | #467 | Tela do treino: esforços e rótulo de transição corrigível pelo atleta | rafa-app (revisão da Lia) | #463, #464 | feita (PR #484) |
  | P7 | #237 | Mesma aparência para distância e pace na tela do treino (issue existente) | rafa-app (revisão da Lia) | #463 (e #464 se o contrato mudar) | feita (PR #477) |
  | P8 | #468 | Documentação, guia `meta-12-como-rodar` e diário (quem escreve roda o passo da tela) | nina-docs | #465, #466, #467, #237 | feita (PR #486) |
  | P9 | #469 | QA de ponta a ponta com fixtures, capturas e revisão da Lia na tela rodando | bia-qa com lia-design | #468 | feita (PR #492) |
  | P10 | #470 | Resultado da meta e roteiro | paulo-planejador | #469 | esta |

  **Ordem:** na largada, em paralelo: #462 (Caio), #463 (Lia), #461 (este roteiro) e as paralelas #471 (Rafa, enquanto a spec não sai) e
  #472 (Duda, enquanto a spec não sai). #464 assim que a spec disser os campos; #237 pode adiantar com a spec. Depois o Rafa em sequência:
  #466, #467 e #465 (a do normal por último, para dar tempo à #462). Caminho crítico: #463 → #464 → #466 → #467 → #468 → #469 → #470;
  a #465 entra no caminho se a #462 atrasar.
- **Paralelas (fora do critério, sem dependência):** #471 (`atencao@2` nas fixtures do app e na API falsa; rafa-app; resto da #454); #402
  (caio-ciencia; só a `mensagem`); #472 (**comparação de opções de hospedagem, login e custo para a Meta 13**; duda-dados com o Theo; só
  leitura de documentação e preços públicos, **sem criar conta nem gastar**; decisão 5).
- **Quem:** lia-design (spec e revisão), rafa-app (telas, #237; #471), duda-dados (contrato; comparação para a Meta 13, #472),
  caio-ciencia (`linha_base@3`; #402), nina-docs, bia-qa, Theo (contrato e adendo, se houver; #472), Angelo (conferência local da #462, se
  ele quiser ver).
- **Fora:** gráfico da série de carga (CTL, ATL e TSB ao longo do tempo); tela da evolução e #213; motivo de falta; resumos; login e deploy
  (Meta 13); agente (Meta 14); alerta de qualquer tipo; celular de verdade (amarrado ao ensaio).
- **Entraram durante a meta, todas feitas:** #487 (textos da FC e de "aprendendo"; PRs #488, #489, #490; a #491 era duplicada); #471 e
  #402 (paralelas; PRs #474, #475 e #482); PRs #478 e #481 (grafo, diário e nota da Meta 11). Em aberto, fora do fechamento: #472.
- **Decisões do Theo na meta:** contrato do `GET` (PRs #476 e #480: textos prontos da carga, 1 casa com vírgula, TSB com U+2212,
  `transicao.editavel` e `forma_do_dia`); `409` no `PUT` e no `DELETE` da transição quando o treino não tem rótulo; `feedback_prompt@9` (só os
  números dos exemplos G02 e G04); pisos da `@3` também em `fc_melhor_tiro` e `melhor_pace`.
- **Resultado:** feita (17/11), com cinco itens não verificados. Com fixtures sintéticas, a Bia conferiu o critério com
  `tests/test_e2e_meta12.py` (16 testes) e seguiu o [[produto/meta-12-como-rodar]] do zero, com a **tela viva contra a API de um banco
  limpo** (#469, PR #492); a única correção do guia foi abrir a tela por `localhost`. A Lia deu design-ok na tela rodando. **Não
  verificados:** celular de verdade, leitor de tela real, login, aluno real e o feedback dos treinos reais refeito com a `@3`. Resultado
  completo em [[produto/metas/meta-12-treino-inteiro]].
- **Pendências que seguem:** #472 (comparação para a Meta 13; passou à meta-13 como entrada da P8, #504); perguntas A a D
  respondidas em 17/11 (A, B e D como já estão no `main`; a C na #510); sugestão da revisão de mostrar
  o esforço de 1000 m como "1 km" em vez de "1 · 1000 m" (a Duda decide); a seção "Não rodado" do guia, que ainda cita a tela viva como
  não rodada (a Nina acerta junto com este fechamento).
- **Aprendido na Meta 12:** spec com a lista de campos antes do contrato evitou retrabalho; a tela viva contra a API na QA pega o que a API
  falsa não pega (CORS, texto do backend) e fica como padrão; versão nova de métrica mexe em textos aprovados de outro módulo (exemplos do
  feedback), então quem sobe a versão procura também ali; texto pronto da API precisa de revisão de português como a tela tem revisão
  visual; perguntas do meio da meta seguem "a confirmar" com a recomendação valendo e não param o time.

### Meta 13: login e deploy do piloto (pausada)
> **Pausada.** Em 18/11 o Angelo pôs a UX antes do deploy; em 28/11 decidiu que **nada vai para servidor por enquanto** (sem gasto) e que
> o app segue local. A meta fica pausada inteira, inclusive a preparação local do servidor. No `main`: ADR 0016, contas e sessão, controle de
> acesso, consentimento, telas de entrar, sair e consentimento, backup e exclusão locais. Abertas: #497 (ADR em `proposta`), #504 a #509.

> **Aberta em 17/11.** Proposta do Paulo na #470; o Angelo respondeu **"ok para as nove"** em 17/11, todas com a recomendação, menos a
> pergunta 6 (conta do provedor na pessoa física ou no CNPJ), que não tinha recomendação e **segue em aberto** (o Theo está perguntando).
> Issues #497 a #509 (P1 a P13), paralela #510 (pergunta C da Meta 12), #472 como entrada do provedor; roteiro na #496. Diferente das
> metas anteriores, esta **pede conta nova e gasto mensal**: a conta é criada pelo Angelo, nunca pelo time, e acima do teto o time para.

- **Decisões do Angelo (17/11, "ok para as nove"):**
  1. abrir as issues e começar a Meta 13 com P1 a P13;
  2. provedor **DigitalOcean**, com região e teto de custo mensal pela #472; **a conta é criada pelo Angelo**, nunca pelo time; acima do
     teto, o time para e pergunta;
  3. **e-mail e senha na própria API** (senha com hash, sem serviço novo);
  4. **sem domínio próprio** (endereço do provedor, com HTTPS) e **sem e-mail transacional** no piloto;
  5. CNPJ e consulta de LGPD são condição para o **primeiro aluno real**, não para pôr no ar: no ar só dado sintético e o do Angelo; o texto
     do termo de consentimento fica **provisório e marcado**;
  6. **em aberto:** conta do provedor na pessoa física ou no CNPJ (sem recomendação; o código não muda);
  7. o histórico real do Angelo no servidor **só depois do backup com restauração testada** (P9), na região escolhida, nada no repositório;
  8. **celular de verdade na QA** (Expo Go apontando para o piloto, dado sintético);
  9. o **ensaio com professor e atletas reais** fica para a meta seguinte.
- **Decisões da Meta 12 que entram aqui ("ok para as quatro", 17/11):** B, com o login **só o atleta dono corrige a transição** (P4); C, corrigir
  a transição deixa o feedback `desatualizado` pelo caminho do check-in editado (#510, paralela). A e D já valem no `main`.
- **Por que esta e não outra.** O ensaio com professor e atletas (plano, seção 9, semana 11) precisa do app no ar, com login e cada
  professor vendo só os próprios alunos. Três perguntas abertas (B, quem corrige sem login; o celular de verdade, amarrado ao ensaio; o
  aluno real) só fecham com isso. O agente (Meta 14) vale mais com o app no ar.
- **Objetivo:** o app no ar para o ensaio (1 professor e 10 atletas), com login de atleta e de professor, cada um vendo só o que é seu,
  consentimento registrado pelo próprio atleta, e o Angelo usando o app no celular dele contra o servidor.
- **Entrega visível:** endereço do piloto no provedor, com HTTPS; telas de entrar e sair; o atleta registra o consentimento para um
  professor; o professor vê só os seus alunos; o app no celular (Expo Go) apontando para o servidor; guia de implantação e de restauração
  do backup.
- **Critério de pronto:**
  - ADR 0016 aceita pelo Theo antes de qualquer migração ou conta: identidade e sessão por e-mail e senha, papéis, quem corrige o quê,
    consentimento pelo atleta, o que sai do `ATLETA_ID` e do `PROFESSOR_ID`, redefinição de senha sem e-mail, segredos, logs, backup e
    exclusão; "A confirmar" com padrões;
  - cada rota com teste de acesso: sem sessão = 401; recurso de outro atleta ou de aluno sem consentimento = 404, como na Meta 11; um teste
    que percorre o OpenAPI pega rota nova sem proteção;
  - nenhum dado de saúde em log no servidor; segredos só no provedor, fora do git;
  - deploy reproduzível a partir do repositório, com limite de 10 MB do upload no proxy e backup diário com uma restauração testada;
  - só dado sintético e o do Angelo no servidor (o dele depois da restauração testada); nenhum outro aluno real antes da consulta de LGPD;
  - QA no endereço do piloto seguindo só o guia, **com o celular de verdade** (Expo Go, dado sintético) e um leitor de tela uma vez.
- **Issues e ordem** (cada uma até 1 dia; abertas em 17/11; o critério curto de cada uma está na própria issue):

  | Proposta | Issue | Título | Dono | Depende de | Situação |
  |---|---|---|---|---|---|
  | P1 | #497 | ADR 0016: login, papéis, consentimento pelo atleta e deploy do piloto | duda-dados com caio-ciencia (aprovação do Theo) | nenhuma (região e preço pela #472, sem esperar) | aberta |
  | P2 | #498 | Desenho das telas de entrar, sair, consentimento e erro de sessão, com a lista de campos | lia-design | #497 (adianta) | aberta |
  | P3 | #499 | Contas e sessão na API, migração, no lugar do `ATLETA_ID` e do `PROFESSOR_ID`; comando do operador para conta e senha | duda-dados | #497 | aberta |
  | P4 | #500 | Controle de acesso em todas as rotas (401 e 404); transição só pelo atleta dono | duda-dados | #499 | aberta |
  | P5 | #501 | Consentimento registrado pelo atleta (termo provisório marcado) | duda-dados | #499 | aberta |
  | P6 | #502 | App: telas de entrar e sair, sessão guardada | rafa-app (revisão da Lia) | #498, #499 | aberta |
  | P7 | #503 | App: tela do consentimento | rafa-app (revisão da Lia) | #498, #501 | aberta |
  | P8 | #504 | Deploy reproduzível na DigitalOcean: imagens, banco gerenciado, HTTPS, segredos, upload de 10 MB, logs sem dado de saúde | duda-dados com o Theo | #497, #472; a subida, da conta criada pelo Angelo | aberta |
  | P9 | #505 | Backup diário com restauração testada; exclusão de conta | duda-dados | #504 (script e restauração local adiantam com a #499) | aberta |
  | P10 | #506 | Professor e atletas sintéticos no piloto; histórico do Angelo só depois da #505 | duda-dados | #504, #500 (e #505 para o dado real) | aberta |
  | P11 | #507 | Documentação: guia de implantação, `meta-13-como-rodar`, diário | nina-docs | #502, #503, #505 | aberta |
  | P12 | #508 | QA no endereço do piloto, com celular de verdade e leitor de tela | bia-qa com lia-design | #507, #506 | aberta |
  | P13 | #509 | Resultado da meta e roteiro | paulo-planejador | #508 | aberta |

  **Ordem:** na largada, em paralelo: #497 (Duda com o Caio), #498 (Lia, adianta com a ADR em revisão), #472 (Duda, região e preço para o
  teto do Angelo), #496 (este roteiro) e a paralela #510 (Duda, enquanto o Theo revisa a ADR; o Caio revisa o pacote de fatos). Depois da
  ADR: #499; em seguida #500 e #501; a preparação local da #504 (imagens, proxy, ensaio no Docker) e o script da #505 adiantam sem conta.
  O Rafa entra na #502 com a spec e a #499, depois a #503. **Caminho crítico:** #497 → #499 → #500 → #506 → #508 → #509, e pelo lado do
  servidor #497 → #504 → #505 → #506. **Risco:** a subida da #504 depende da conta criada pelo Angelo (e da pergunta 6, se ele quiser
  decidir o titular antes de criar). Se a conta não vier, P1 a P7 e a preparação da P8 e da P9 entram mesmo assim, e a meta fecha com
  "login local", sem o endereço, registrado como não verificado.
  **Carga da Duda:** ela é dona de P1, P3, P4, P5, P8, P9, P10, #472 e #510; é o gargalo da meta. Se atrasar, a #510 sai primeiro (é
  paralela) e o Theo pode assumir a preparação da P8.
- **Paralelas (fora do critério):** #510 (pergunta C da Meta 12; duda-dados, revisão do Caio no pacote de fatos); "1 km" no rótulo do
  esforço de 1000 m, se a Duda decidir mudar (sem issue).
- **Quem:** duda-dados (ADR, API, deploy, backup; #472, #510), caio-ciencia (ADR; revisão da #510), lia-design (spec e revisão),
  rafa-app (telas), nina-docs, bia-qa, Theo (ADR, deploy, segredos, `.github/`), Angelo (conta, teto, pergunta 6, celular na QA).
- **Fora:** aluno real além do Angelo e o ensaio com professor e atletas reais (decisão 9, meta seguinte); domínio próprio e e-mail
  transacional (decisão 4), portanto sem "esqueci a senha" por e-mail; link mágico e login social; API oficial da Garmin (depende do
  CNPJ); painel da coordenação; agente (Meta 14).

### Meta 14: chat do atleta, perguntas sobre os próprios treinos (fechada em 29/11)
> **Aberta até a reconferência da L01 no Groq real** (decisão 1 do Angelo, 29/11). Resultado em [[produto/metas/meta-14-chat-do-atleta]]
> (#604). Rodada de 29/11 (Theo, com o sim do Angelo na hora; `prompt_chat@3`, só fixtures): **F01, C04, R01 e K02 passaram; L01 falhou**
> com `ferramenta_erro` porque a fixture não tinha `listar_atividades`, que o modelo usou para achar o último treino (limitação da
> fixture, não do modelo). O Theo abre uma issue para corrigir a fixture e reconferir só a L01; a #604 fecha depois. O resto está feito: todas as
> issues fechadas menos a #604 e a #607 (ADR 0018, aceita em 29/11, que virou a P2 da Meta 15); QA da Bia na #603 (PR #651) com 28 e2e com
> login de verdade, todos verdes, e a tela viva contra a API. Antes do `prompt_chat@3`, 18 de 25.

> **Aberta em 28/11.** Proposta do Paulo ao Theo; o Angelo respondeu às 8 perguntas em 28/11 (abaixo). Issues #590 a #607 (P1 a P17;
> a P15, #605, foi fechada como duplicada da #589, que a Lia já tinha aberto). Substitui a antiga "Meta 14: agente do atleta, primeiras
> perguntas": os atalhos viram perguntas prontas no mesmo chat, e o chat não fica preso ao catálogo.

- **Decisões do Angelo (28/11):**
  1. ordem: Meta 14 (chat), Meta 15 (conexões e Início v5), Meta 16 (professor); o desenho do professor e do Início começa já;
  2. **provedor Groq, inclusive com o dado real dele**: o Angelo disse que o dado dele não é tão sensível e **aceita o risco**. Fecha a
     pendência 2 de "PRECISA DO ANGELO" (termos do provedor sobre treinar modelos) **para o uso com o dado dele**; aluno real segue
     dependendo da consulta de LGPD;
  3. **sem "ainda não sei"**: o chat responde qualquer pergunta que faça sentido sobre os treinos do atleta e recusa com educação só o que
     não é sobre treino. A IA chama **ferramentas de consulta** (atividades, check-ins, séries, carga); **os números vêm do código** e as
     checagens do feedback continuam valendo;
  4. as conversas ficam guardadas;
  5. conexão por **código de convite** gerado pelo professor; o aceite do atleta vale também como consentimento;
  6. um papel por conta (ADR 0016);
  7. o professor vê **tudo, menos a Evolução e as conversas do atleta com o chat**, e terá o próprio chat sobre cada aluno (Meta 16):
     **a ferramenta do chat respeita quem pergunta** desde a Meta 14. Contexto, nas palavras do Angelo: o professor passa o treino em
     outra plataforma e aqui só fazemos o check-in; por isso, sem restrições ao professor. O termo de consentimento muda (Meta 15, com a Nina);
  8. o Início já melhorou e ele quer mais opções: a Lia traz as direções (#589, PR #601).
- **Objetivo:** o atleta pergunta, em texto livre ou por um atalho, qualquer coisa sobre os próprios treinos e recebe uma resposta com
  números do código, links para o treino e a Evolução, ou uma recusa educada quando a pergunta não é sobre treino. É a seção 4.5 do
  [[produto/plano-mvp-execucao]], com ferramentas no lugar do catálogo fixo.
- **Entrega visível:** a tela do chat no app (web), com atalhos e a lista de conversas; as rotas do chat no OpenAPI; o guia
  `meta-14-como-rodar`.
- **Critério de pronto:**
  - ADR 0017 aceita pelo Theo antes da migração: ferramentas, escopo por sessão, laço e limites, checagens, o que vai ao provedor,
    modelo de dados das conversas;
  - toda ferramenta recebe o atleta da **sessão**, nunca de argumento do modelo; teste de que pedir dado de outro atleta não devolve nada;
  - `checagens_chat@1`: todo número do texto está nos resultados das ferramentas daquela pergunta; linguagem proibida; texto reprovado
    nunca chega ao app; teste sobre as respostas boas e ruins das fixtures;
  - pedido de mudar o treino é encaminhado ao professor, e pergunta fora do tema recebe a recusa fixa;
  - LLM só pela camada trocável; testes e CI com provedor falso, sem rede; nada da pergunta, dos resultados ou da resposta em log;
  - conversas no banco, apagadas com a conta;
  - tela com design-ok da Lia; QA num clone limpo seguindo só o guia, com o provedor falso e uma rodada com o Groq só com fixtures.
- **Issues e ordem** (cada uma até 1 dia; abertas em 28/11; o critério curto de cada uma está na própria issue):

  | Proposta | Issue | Título | Dono | Depende de | Situação |
  |---|---|---|---|---|---|
  | P1 | #590 | Roteiro da meta e decisões do Angelo de 28/11 | paulo-planejador | nenhuma | fechada |
  | P2 | #591 | ADR 0017: chat do atleta com ferramentas de consulta | caio-ciencia com duda-dados (aprovação do Theo) | nenhuma | fechada |
  | P3 | #592 | Fixtures sintéticas do chat (perguntas, ferramentas esperadas, respostas boas e ruins) | caio-ciencia | #591 | fechada |
  | P4 | #593 | Ferramentas: atividades e check-ins (registro e escopo por sessão) | duda-dados | #591 | fechada |
  | P5 | #594 | Ferramentas: séries da Evolução, carga, forma e linha de base | caio-ciencia | #591, #593 | fechada |
  | P6 | #595 | `checagens_chat@1` | caio-ciencia | #591, #592 | fechada |
  | P7 | #596 | Laço com chamada de ferramentas pela camada trocável e provedor falso | duda-dados | #593, #595 | fechada |
  | P8 | #597 | Conversas no banco (migração) e apagadas com a conta | duda-dados | #591 | fechada |
  | P9 | #598 | Rotas do chat, adendo da ADR 0004, cliente regerado | duda-dados | #596, #597 | fechada |
  | P10 | #599 | Desenho da tela do chat | lia-design | #591 (adianta) | fechada |
  | P11 | #600 | Tela do chat no app | rafa-app (revisão da Lia) | #598, #599 | fechada |
  | P12 | #602 | Documentação, `meta-14-como-rodar`, diário | nina-docs | #598, #600 | fechada |
  | P13 | #603 | QA de ponta a ponta | bia-qa | #602 | fechada |
  | P14 | #604 | Resultado da meta e roteiro | paulo-planejador | #603 | este PR |
  | P15 | #589 | Direções do Início v5 (paralela; a #605 foi fechada como duplicada) | lia-design | nenhuma | fechada (PR #601) |
  | P16 | #606 | Desenho da área do professor e das conexões por convite (paralela) | lia-design | nenhuma | fechada (PR #645) |
  | P17 | #607 | ADR 0018: conexões por código de convite (paralela, só documento) | duda-dados (aprovação do Theo) | depois da #597 | aberta (`proposta`, PR #646; aceite antes da Meta 15) |

  **Ordem:** na largada, #591 (Caio com a Duda), #599 e #606 (Lia, adiantam com a ADR em revisão) e a #589 em revisão. Depois da ADR:
  #592 e #593 em paralelo, então #594, #595 e #597; #596 junta as ferramentas e as checagens; #598 depois da #596 e da #597; o Rafa entra
  na #600 com a spec e as rotas. **Caminho crítico:** #591 → #593 → #596 → #598 → #600 → #602 → #603 → #604. A Duda tem #593, #596,
  #597, #598 e #607: a #607 só começa depois da #597, e o Caio ficou com a #594 para dividir a carga.
- **Paralelas (fora do critério):** #589 (Início v5, direções), #606 (desenho do professor e das conexões), #607 (ADR 0018), #586 e #521
  (ajustes de app, se o Rafa tiver folga antes da #600).
- **Quem:** caio-ciencia (ADR, fixtures, ferramentas de métricas, checagens), duda-dados (ADR, ferramentas, laço, banco, rotas; ADR 0018),
  lia-design (tela do chat; Início v5; professor), rafa-app, nina-docs, bia-qa, Theo (ADR 0017, migração, adendo da ADR 0004), Angelo
  (rodada local com o dado dele, se quiser, sem nada no repositório).
- **Fora:** o chat do professor (Meta 16; a ferramenta já respeita quem pergunta); gráfico dentro da resposta (a v1 leva para a
  Evolução; a spec da Lia pode propor); resumos semanal, quinzenal e mensal; a IA mudar o plano ou prescrever treino; conversa sobre temas
  fora de treino; servidor e deploy (Meta 13 pausada).

### Meta 15: conexões por convite, Início v5 com "Seu professor" e `termo@1` (fechada em 29/11)
> **Fechada em 29/11.** Resultado em [[produto/metas/meta-15-conexoes-por-convite]] (#671). Todas as issues do critério fechadas (#607 e
> #657 a #670); QA da Bia na #669 (PR #690): `tests/test_e2e_meta15.py` com 24 testes, login de verdade, verdes no SQLite e no Postgres,
> guia seguido numa worktree limpa e tela viva contra a API; **design-ok da Lia na tela rodando**, com os ajustes no PR #697 e os textos
> curtos da linha "Seu professor" na #691 (spec no PR #696; API no PR #695, em revisão, fora do critério). Fora da meta: #680 (eslint) e
> #687 (`tsc` no CI). Não verificados: celular, leitor de tela real, aluno real, o passo 10 do guia (o banco do Angelo segue na `0020`) e o
> Groq. Sobra sem issue: "Sem treino nos últimos 14 dias" quebra em duas linhas na lista de Alunos (texto da API; entra na P4 da Meta 16).

> **Aberta em 29/11.** Proposta do Paulo (#604); o Angelo respondeu às perguntas 1 a 7 em 29/11 (comentário do Theo no PR #655) e disse
> "pode criar" às issues (pergunta 3). Issues **#657 a #671** e a **#607** (P2). Abre em paralelo ao fechamento da Meta 14, que espera só a
> rodada no Groq. Entradas: ADR 0018 **aceita** (#607, PR #656), a spec [[design/telas/professor-e-conexoes]] (#606, PR #645) e a linha
> "Seu professor" da [[design/telas/inicio-v5-direcoes]] (item 5 da #631). Toca **consentimento e dados de alunos**: segue só com dado
> sintético e o do Angelo, sem aluno real.

- **Decisões do Angelo (29/11) que valem para esta meta:**
  4. ADR 0018 aceita: libera a migração `0021` (#659);
  5. a ficha do aluno e as rotas de leitura do professor ficam na **Meta 16**; aqui o professor ganha as abas, a lista de alunos e o convite
     e continua lendo o aluno só pela caixa do dia;
  6. vários professores no Início do atleta = **uma linha resumida** ("Carlos e mais 1…"); tocar abre a lista de conexões (#663 e #665);
  7. `termo@1` **provisório e marcado** até a consulta de LGPD; o vínculo de teste do Angelo cai para "sem consentimento" e ele reconecta
     por código (#658 e #662).

- **Por que esta e não outra.** É a ordem decidida pelo Angelo em 28/11 (decisão 1 da Meta 14). A Meta 16 (ficha do aluno e chat do
  professor) só tem aluno para mostrar depois que existe a conexão por convite com o consentimento no `termo@1`.
- **Objetivo:** o professor gera um código de convite no app e manda por fora; o atleta digita, vê quem convidou e o termo, e aceita, o que
  cria a conexão e o consentimento de uma vez; os dois veem as conexões e qualquer um desfaz, e a conexão some dos dois lados; o Início do
  atleta mostra "Seu professor" ou o convite para digitar o código.
- **Entrega visível:** no app do atleta, **Conta → Conexões** (lista, "Tenho um código", digitar, quem convidou e termo, aceitar,
  desfazer), no lugar da tela `/consentimento`, e a linha **"Seu professor"** no Início; no app do professor, as **3 abas** (Caixa do dia,
  Alunos, Conta), a lista de **Alunos** com os convites abertos e a tela **Convidar aluno** (gerar, copiar, compartilhar com "Pulso",
  etiqueta opcional, cancelar); as rotas novas no OpenAPI; o texto do `termo@1`; o guia `meta-15-como-rodar`.
- **Critério de pronto:**
  - ADR 0018 **aceita** antes da migração `0021`;
  - código de 8 caracteres do alfabeto sem `0 O 1 I L`, válido por 48 horas, de uso único, **só o hash no banco**; o código nunca aparece
    em log, caminho ou query string (teste com código sintético);
  - o aceite cria a conexão e o consentimento **na mesma transação**; dois aceites do mesmo código ao mesmo tempo: só um ganha (teste);
  - código inexistente, vencido, usado ou cancelado dá o **mesmo `404`** (`convite_invalido`, mesmos bytes); 5 falhas em 15 minutos dão
    `429` por conta, até com o código certo; papel errado dá o `404` de sempre;
  - desfazer pelos **dois lados**: na leitura seguinte o professor não vê mais o atleta e nenhuma resposta o traz nem muda uma contagem
    (o teste da #501 estendido); a conexão some das duas listas; só o `consentimento_evento` guarda quem desfez;
  - `termo@1` com o texto da Nina e o `escopo` (`ve[]` e `nao_ve[]`) no `GET` do termo e na consulta do código, na mesma constante; **segue
    provisório e marcado** até a consulta de LGPD; os vínculos na `@0` passam a "sem consentimento" até o novo aceite;
  - a exclusão de conta apaga os convites e as tentativas (o teste que percorre as tabelas com `atleta_id` cobre a tabela nova);
  - telas do atleta e do professor e a linha "Seu professor" com teste por estado e **design-ok da Lia na tela rodando**;
  - QA num clone limpo seguindo só o guia, com um professor e dois atletas sintéticos em sessões separadas, sem rede.
- **Issues e ordem** (cada uma até 1 dia; abertas em 29/11; o critério curto de cada uma está na própria issue):

  | Proposta | Issue | Título | Dono | Depende de | Situação |
  |---|---|---|---|---|---|
  | P1 | #657 | Roteiro da Meta 15 com as respostas do Angelo | paulo-planejador | nenhuma | PR #655 |
  | P2 | #607 | ADR 0018 aceita; a ADR 0016 aponta os itens 7 e 9 para a 0018; a ADR 0017 passa a citar o `prompt_chat@3` | duda-dados com nina-docs (aceite do Theo) | nenhuma | aceita em 29/11; PR #656 |
  | P3 | #658 | Texto do `termo@1` e do `escopo` (`ve[]`, `nao_ve[]`): os sete pontos do item 6 da ADR 0018, o aviso "A sua pergunta vai a um serviço de IA" e a observação livre no chat; provisório e marcado (decisão 7) | nina-docs (revisão do Caio no que vai à IA e do Theo) | #607 (adianta com o PR #656) | aberta |
  | P4 | #659 | API: migração `0021` e convites do professor (gerar, listar, cancelar; limites de 20 abertos e 10 por hora; hash; nada em log) | duda-dados | #607 | aberta |
  | P5 | #660 | API: consulta e aceite do código (transação única, `404` uniforme, `429` por conta, `ja_conectado`, `termo_desatualizado`) | duda-dados | #659 | aberta |
  | P6 | #661 | API: desfazer pelos dois lados, `GET /professores/{id}/alunos`, `GET /atletas/{id}/professores` com `estado`, o `DELETE .../consentimento` antigo como apelido, exclusão da conta com convites e tentativas; sem rotas de leitura do aluno (decisão 5) | duda-dados (o Theo assume se a Duda atrasar) | #659 (adianta com a #660) | aberta |
  | P7 | #662 | API: `termo@1` no código (`TERMO_TEXTO`, `escopo` no `GET` do termo e na consulta, derruba a `@0`); adendo da ADR 0004 com as rotas da P4 a P6 e cliente regerado | duda-dados (o adendo e o cliente podem ir com o Theo) | #658, #660, #661 | aberta |
  | P8 | #663 | Desenho: o que falta na spec: linha resumida para vários professores (decisão 6), campo "Nome do aluno (opcional)" na tela de gerar, texto de compartilhar com "Pulso", estados que faltam | lia-design | nenhuma | aberta |
  | P9 | #664 | App do atleta: Conta → Conexões, "Tenho um código", digitar, quem convidou e termo, aceitar (substitui `/consentimento`) | rafa-app (revisão da Lia) | #663; contra a API falsa com o contrato do item 8 da ADR 0018; liga na real com a #660 e a #662 | aberta |
  | P10 | #665 | App do atleta: lista de conexões, "O que ele vê", desfazer; linha "Seu professor" no Início v5, resumida com vários professores (item 5; fecha a #631) | rafa-app (revisão da Lia) | #661, #664 | aberta |
  | P11 | #666 | App do professor: 3 abas (Caixa do dia, Alunos, Conta) e a lista de Alunos com convites abertos, cancelar e desfazer; sem ficha do aluno (decisão 5) | rafa-app (revisão da Lia) | #663; liga na real com a #659 e a #661 | aberta |
  | P12 | #667 | App do professor: Convidar aluno (gerar, código uma vez, copiar, compartilhar, etiqueta, 48 h, `409` do limite) | rafa-app (revisão da Lia) | #666; liga na real com a #659 | aberta |
  | P13 | #668 | Documentação: `meta-15-como-rodar`, [[modulos/api]], [[modulos/banco]], [[modulos/mobile]], glossário, diário | nina-docs | #662, #665, #667 | aberta |
  | P14 | #669 | QA de ponta a ponta: professor e dois atletas sintéticos, código usado, vencido e cancelado, `429`, corrida no aceite, desfazer pelos dois lados, `@0` derrubada, linha resumida com dois professores, tela viva contra a API e design-ok da Lia | bia-qa com lia-design | #668 | aberta |
  | P15 | #670 | Tirar o `vincular` do operador (decisão 10 do Theo na ADR 0018) e trocar os guias que o usam pelo convite | duda-dados | #669 | feita (PR #698) |
  | P16 | #671 | Resultado da meta e roteiro | paulo-planejador | #669, #670 | em revisão |

  Situação no fechamento (29/11): P1 a P15 feitas (PRs #655, #656, #676 a #690 e #698). Vindas da QA: #692 (PR #697) e #693 (PR #694),
  feitas; #691 (spec no PR #696, feita; API no PR #695, em revisão).

  **Ordem:** na largada, em paralelo: #657 (este roteiro), #607 (PR #656 do aceite), #658 (Nina), #663 (Lia) e as paralelas. Com o aceite:
  #659; em seguida #660 e #661 juntas; #662 junta o termo e as rotas. O Rafa **não espera a API**: começa a #664 e a #666 contra a API
  falsa com o contrato do item 8 da ADR 0018 (como na Meta 12), e liga na real quando a #660 e a #661 entram. **Caminho crítico:** #607 →
  #659 → #660 → #662 → #665 → #668 → #669 → #671.
  **Risco:** a Duda tem P4 a P7 e P15 (cinco dias seguidos): é o gargalo, como na Meta 13. Se atrasar, o Theo assume a P6 ou o adendo e o
  cliente da P7. **Risco 2:** o Rafa tem quatro telas (P9 a P12); se a semana apertar, a P12 sai com o código e o copiar, e o compartilhar
  vira ajuste.
- **Paralelas (fora do critério):** #521 e #586 (ajustes de app, se o Rafa tiver folga). A reconferência da L01 no Groq **não** é paralela desta
  meta: é o que falta para fechar a Meta 14 (decisão 1 de 29/11), com a issue do Theo da fixture.
- **Quem:** duda-dados (ADR, migração, rotas, termo no código), nina-docs (termo, guia), lia-design (spec e revisão), rafa-app (telas),
  bia-qa, caio-ciencia (revisão do termo no que vai à IA), Theo (aceite da ADR, migração, adendo), Angelo (reconectar o vínculo de teste
  por código depois da #662, localmente).
- **Fora:** a ficha do aluno e as rotas de leitura do professor em `/professores/{id}/alunos/{atleta_id}/...`, a caixa do dia v3 e o chat
  do professor (Meta 16, decisão 5 de 29/11); o feedback escrito pelo professor e o rascunho da IA (decididos em 29/11, Meta 16); e-mail
  ou link de convite; aviso por push; aluno real e a revisão jurídica do termo (consulta de LGPD); servidor e deploy (Meta 13 pausada).

### Meta 16: leitura do professor, ficha do aluno, caixa do dia v3 e chat do professor (fechada em 04/12)
> **Fechada em 04/12.** Resultado em [[produto/metas/meta-16-leitura-do-professor]] (#713). Todas as issues do critério fechadas (#701 a
> #712, mais #723, #727 e #740, abertas no meio da meta); QA da Bia na #711 (PR #741): `tests/test_e2e_meta16.py` com 28 testes, login de
> verdade, SQLite e Postgres, guia seguido numa worktree própria e tela viva contra a API; **design-ok da Lia na tela rodando** depois do
> PR #743. Rodada no Groq (#712) com o sim do Angelo, só fixtures: 34 de 38, e 36 de 38 com a repetição (SC06 e NM01 são lacuna da
> fixture, #750). Fora da meta: #745, #750, #725 (código no `main`), #680 e #687. Não verificados: a tela num celular de verdade, a
> consulta de LGPD sobre o `termo@1` e a exclusão de conta pelo comando à mão.
> **Proposta do Paulo (29/11, #671), aprovada pelo Angelo em 29/11** (respostas 1A a 5A no PR #699, comentário do Theo). **Issues
> #700 a #713**, abertas em 29/11 depois do merge do PR #699 (o Angelo aprovou abrir). Pela resposta 1A, a área do professor foi dividida em duas metas sem cortar nada: esta leva a
> leitura (ficha, rotas, caixa v3) e o chat do professor; a **Meta 17** leva o feedback escrito pelo professor, o semanal e o quinzenal.
> A ADR do feedback (P3) e a spec dele (P4) andam **aqui, em paralelo**, para a Meta 17 abrir sem espera. Toca **dados de alunos** e o
> que vai à IA: segue só com dado sintético e o do Angelo, sem aluno real, com o `termo@1` provisório.

- **Decisões do Angelo (29/11) que valem para as Metas 16 e 17:**
  - a ficha do aluno e as rotas de leitura do professor em `/professores/{id}/alunos/{atleta_id}/...` (item 6 da ADR 0018) ficam aqui; o
    professor vê tudo menos a Evolução (a tela e as séries ao longo do tempo) e as conversas do atleta com o chat;
  - o **chat do professor** sobre cada aluno usa as ferramentas da Meta 14 no escopo do professor (sem `ler_serie` nem
    `comparar_periodos`); a `conversa` do professor guarda o `atleta_id` e é apagada quando a conexão acaba;
  - o **professor escreve o feedback** de cada treino; a IA aprende com ele **sem treinar modelo** (os feedbacks dele vão como exemplos
    no pedido), com os exemplos vindos dos feedbacks para **todos** os alunos dele; ao desconectar, os do aluno **saem** dos exemplos;
  - **sem filtro de nomes**: aviso curto na tela do professor ("O seu texto vai à IA como exemplo; evite nomes"); ele aceita o risco;
  - o professor pode pegar o **rascunho da IA**, revisar e enviar **no nome dele**; **nada sai sem o toque dele**;
  - o aluno vê os dois: o do professor **em cima**; o da IA só quando o aluno toca **"Gerar feedback da IA"**, marcado "da IA"; o botão
    aparece mesmo quando o professor já escreveu;
  - isso **acaba com o feedback automático por check-in** da ADR 0013: ADR nova que substitui esse item;
  - feedbacks **semanal e quinzenal** com a mesma regra do feedback por treino; o mensal continua fora.
- **Respostas do Angelo à proposta (29/11, PR #699):**
  1. **A, dividir:** Meta 16 = ficha do aluno, caixa do dia v3 e chat do professor, com a ADR do feedback e a spec em paralelo; Meta 17 =
     feedback do professor por treino, semanal e quinzenal. Nada cortado.
  2. **A:** os feedbacks automáticos já gerados ficam guardados e só aparecem no toque de "Gerar feedback da IA", marcados "da IA", sem
     nova chamada ao provedor; o worker para de gerar sozinho; o atleta sem professor também ganha o botão (Meta 17).
  3. **B:** os exemplos de estilo são os **10 últimos** feedbacks do professor, **de qualquer tipo**, sem os de alunos desconectados
     (condição do Caio). O teto de tamanho por exemplo e por pedido fica para a ADR 0019 propor (os 600 caracteres eram da opção A).
  4. **A:** semana fechada de segunda a domingo; quinzena = duas semanas fechadas; o resumo compara com a semana-padrão e com o normal do
     atleta, mais carga e forma; o professor escreve quando quiser, pela ficha; sem push (Meta 17).
  5. **A:** uma rodada no Groq no fim, só com fixtures, com o sim do Angelo na hora; a meta só fecha depois dela. Vale para a Meta 16
     (chat do professor) e para a Meta 17 (rascunho), uma rodada em cada.

- **Por que esta e não outra.** É a ordem decidida em 28/11 (decisão 1 da Meta 14). Com a Meta 15 o professor já tem aluno conectado com
  consentimento, mas só o lê pela caixa do dia; a ficha e o chat vêm primeiro porque o feedback da Meta 17 é escrito **de dentro da ficha**.
- **Objetivo:** o professor abre a **ficha** de cada aluno conectado (resumo dos últimos 14 dias, treinos, check-ins com a observação
  livre, feedback, carga, linha de base, recuperação, clima e semana-padrão; sem a Evolução e sem o chat do atleta), pergunta ao **chat do
  professor** sobre aquele aluno, e a caixa do dia passa à v3, com o nome do aluno levando à ficha.
- **Entrega visível:** no app do professor, a **ficha** (`/alunos/<atleta_id>`: Resumo, Treinos, Semana), a **caixa do dia v3** e a tela
  **"Sobre <aluno>"** (chat); as rotas novas no OpenAPI; o adendo da ADR 0017; o guia `meta-16-como-rodar`. Em paralelo, como entrada da
  Meta 17: a ADR 0019 aceita e a spec do feedback. Spec da ficha, da caixa v3 e do chat do professor em [[design/telas/professor-e-conexoes]].
- **Critério de pronto:**
  - adendo da ADR 0017 (chat do professor) **aceito** antes da migração `0022`;
  - toda rota de leitura do professor fica em `/professores/{id}/alunos/{atleta_id}/...`, passa por `atleta_visivel` com o `professor_id`
    da **sessão** e reusa os serviços do atleta (mesmos textos de dado); **nenhuma** rota `/atletas/{id}/...` aceita o professor (o teste
    de cobertura da ADR 0016 segue valendo); aluno desconectado, sem consentimento ou de outro professor dá o mesmo `404`, inclusive para
    quem estava dentro da ficha;
  - nenhuma rota nem ferramenta do professor devolve a Evolução (tela e séries) nem as conversas do atleta; o chat do professor não tem
    `ler_serie` nem `comparar_periodos`; pedir dado de outro aluno não devolve nada (teste com o provedor de roteiro);
  - ao desconectar, as conversas do chat do professor sobre aquele aluno são apagadas (teste); a exclusão da conta também as apaga;
  - o texto das ferramentas do professor passa nas `checagens_chat` quando o modelo o copia (aprendizado da Meta 14); texto reprovado não
    chega ao app nem ao banco; nada da pergunta, dos resultados ou da resposta em log;
  - toda frase pronta nova da API tem tamanho máximo na spec e teste de comprimento (aprendizado da Meta 15), incluindo "Sem treino nos
    últimos 14 dias" na lista de Alunos;
  - telas com teste por estado e **design-ok da Lia na tela rodando**; QA num clone limpo seguindo só o guia, com um professor e dois
    atletas sintéticos, provedor falso, sem rede;
  - **uma rodada no Groq só com fixtures** do chat do professor, com o sim do Angelo na hora (resposta 5A);
  - entrada da Meta 17 pronta: ADR 0019 aceita (com as respostas 2A, 3B e 4A) e a spec do feedback com design-ok da Lia.
- **Issues** (cada uma até 1 dia; abertas em 29/11, #700 a #713; o critério curto de cada uma está na própria issue):

  | Proposta | Issue | Título | Dono | Depende de |
  |---|---|---|---|---|
  | P1 | #700 | Roteiro das Metas 16 e 17 com as respostas do Angelo | paulo-planejador | nenhuma (este roteiro, PR #699) |
  | P2 | #701 | Adendo da ADR 0017: chat do professor (escopo pela sessão e pelo `atleta_visivel`, ferramentas sem `ler_serie` e `comparar_periodos`, `conversa` com `atleta_id`, apagada ao desconectar, `prompt_chat_professor@1`) | duda-dados com caio-ciencia (aceite do Theo) | nenhuma |
  | P3 | #702 | ADR 0019 (paralela, entrada da Meta 17): feedback escrito pelo professor e rascunho da IA, por treino, semanal e quinzenal; substitui o item do feedback automático da ADR 0013 (quem aciona, os 10 exemplos, saída ao desconectar, teto de tamanho, o que vai ao provedor, checagens, marca "da IA", os antigos só no toque, o período fechado) | caio-ciencia com duda-dados (aceite do Theo) | nenhuma |
  | P4 | #703 | Spec (paralela, entrada da Meta 17): escrever feedback (treino, semana, quinzena) com rascunho e o aviso de nomes; vista do aluno (professor em cima, "Gerar feedback da IA", "da IA"); e o tamanho máximo das frases prontas da ficha e da lista de Alunos | lia-design | nenhuma (usa a #702 em rascunho) |
  | P5 | #704 | API: rotas de leitura da ficha (resumo de 14 dias, treinos, um treino, semana-padrão) em `/professores/{id}/alunos/{atleta_id}/...`; teste de cobertura e `404` depois de desfazer; adendo 21 da ADR 0004 e cliente regerado | duda-dados | nenhuma (ADR 0018, item 6, já aceita) |
  | P6 | #705 | Migração `0022`: `conversa` do professor com `atleta_id`, apagada ao desconectar e com a conta | duda-dados (aprovação do Theo) | #701 |
  | P7 | #706 | API: chat do professor (ferramentas no escopo do professor, rotas das conversas, apagar ao desconectar) | duda-dados com caio-ciencia | #701, #704, #705 |
  | P8 | #707 | Fixtures sintéticas e oráculo do chat do professor, com todas as ferramentas plausíveis em cada caso (aprendizado da L01) | caio-ciencia | #701 |
  | P9 | #708 | App do professor: ficha do aluno (Resumo, Treinos, Semana) e caixa do dia v3 com o nome como link | rafa-app (revisão da Lia) | contra a API falsa; liga na real com a #704 |
  | P10 | #709 | App do professor: "Sobre <aluno>", o chat do professor | rafa-app (revisão da Lia) | #708; liga na real com a #706 |
  | P11 | #710 | Documentação: `meta-16-como-rodar`, [[modulos/api]], [[modulos/banco]], [[modulos/mobile]], [[modulos/chat]], glossário, diário | nina-docs | #706, #709 |
  | P12 | #711 | QA de ponta a ponta: ficha, `404` dentro da ficha depois de desfazer, escopo do chat do professor, conversas apagadas ao desconectar e com a conta; tela viva e design-ok da Lia | bia-qa com lia-design | #710 |
  | P13 | #712 | Rodada no Groq só com fixtures do chat do professor, com o sim do Angelo na hora | Theo | #706, #707 |
  | P14 | #713 | Resultado da meta e roteiro | paulo-planejador | #711, #712 |

  **Ordem:** na largada, em paralelo: P2, P3, P4, P5 e P8; o Rafa começa a P9 contra a API falsa no primeiro dia. Com o aceite do adendo:
  P6, depois P7 e P10. **Caminho crítico:** P2 → P6 → P7 → P10 → P11 → P12 → P13 → P14.
  **Risco:** o Caio está em P2, P3, P7 e P8, e a P3 é a mais longa; se apertar, a P3 fecha no começo da Meta 17 (atrasa a Meta 17, não
  esta). **Risco 2:** a rodada no Groq depende do sim na hora e da cota cheia; planejar pelo número de perguntas.
- **Quem:** caio-ciencia, duda-dados, lia-design, rafa-app, nina-docs, bia-qa, Theo (aceites, migração, adendo, rodada no Groq), Angelo
  (sim da rodada no Groq; o passo 10 da Meta 15 antes de ver a ficha com o vínculo dele).
- **Fora:** o feedback escrito pelo professor, o rascunho da IA, o semanal e o quinzenal (Meta 17); o feedback mensal; filtro de nomes;
  a IA mudar o plano ou prescrever treino; aviso por push; e-mail ou link de convite; aluno real e a revisão jurídica do termo; servidor e
  deploy (Meta 13 pausada).

### Meta 17: feedback escrito pelo professor por treino, rascunho e botão da IA (fechada em 14/12)
> **Fechada em 14/12.** Resultado em [[produto/metas/meta-17-feedback-do-professor]] (#764). Todas as issues do critério fechadas
> (#752 a #755, #757 a #763; a #756 foi para a Meta 18 em 07/12). QA da Bia na #762 (PR #801, [[produto/qa-meta-17]]):
> `tests/test_e2e_meta17.py` com 26 testes, sem data fixa, SQLite e Postgres, guia seguido num clone limpo, sem bug de código; **design-ok
> da Lia** sobre as capturas com a API falsa (PRs #806 e #807). Rodada no Groq (#763, PR #845) com o sim do Angelo, só fixtures: 12
> chamadas, 11 aprovadas, 1 reprovada (`forma_sem_verbo`, botão, caso com dor). Paralelas: busca diária do Garmin (#778, #783) feita;
> #786 com as subtarefas P14 a P18 feitas e a conferência da escala nos FITs reais pendente. Não verificados: celular e leitor de tela
> reais, a tela contra a API real, `npm run gerar` com Node (cliente ajustado à mão nos PRs #808 e #840), a repetição do caso de dor e a
> consulta de LGPD do `termo@2`.
> **Aprovada pelo Angelo em 29/11** (resposta 1A no PR #699); **meta atual desde o fechamento da Meta 16 (04/12)**. Revisada pelo Paulo na
> #713 com o resultado da Meta 16 ([[produto/metas/meta-16-leitura-do-professor]]) e as respostas do Angelo de 30/11. A ADR 0019 está
> **aceita** (Theo, 30/11) e o contrato fino é o **adendo 25 da ADR 0004** (aceito em 07/12, PR #770). A spec
> [[design/telas/feedback-professor]] foi **reescrita em 07/12** (PR #765, alinhada à ADR 0019, `em-uso`); o design-ok dos PRs #717 e
> #728 era da versão anterior, e a Lia confere a versão nova na tela rodando (#758, #759 e QA). **Issues #752 a #764**, abertas em 07/12
> com o sim do Angelo. Toca **dados de alunos** e o que vai à IA: segue só com dado sintético e o do Angelo, sem aluno real; o `termo@2`
> fica provisório e marcado até a consulta de LGPD.
>
> **Mudança de 07/12** (decisão do Angelo, "sim" à recomendação do item 14 de "PRECISA DO ANGELO", registrada pelo Theo): os **resumos
> semanal e quinzenal saem desta meta e vão para a Meta 18** (#756 e as partes de período da #758 e da #759, que viraram #773 e #774). A
> Meta 17 fecha com o feedback do professor por treino, o rascunho da IA, o botão da IA e o `termo@2`. O contrato não muda.
>
> **Também em 07/12** (decisões do Angelo, itens 17 e 18 de "PRECISA DO ANGELO", encaixadas pelo Paulo na #776): a **busca diária
> automática do Garmin** (treinos e recuperação) com a conta dele entra como **paralela desta meta**, fora do critério de pronto (seção
> "Busca diária do Garmin" abaixo); a **decisão sobre sono, VFC e FC de repouso nos resumos** vai para a Meta 18, antes da #756, mas
> pesa no texto do `termo@2` desta meta (Risco 5).
>
> **08/12** (item 18 (b), registrado pelo Theo na #760): **sim de princípio**, a recuperação entra nos resumos. O `termo@2` já diz isso,
> em vez de "sem sono", e o Caio ajusta por adendo o que a ADR 0019 diz do período **antes** de a Nina fechar o texto (Risco 5). A busca
> diária do Garmin tem a G1 aberta como #778.
>
> **14/12** (ordem direta do Angelo na sessão de 14/12, resposta ao item 19 de "PRECISA DO ANGELO", encaixada pelo Paulo no PR #788):
> o **esforço percebido e a sensação do Garmin no check-in (#786)** entram **nesta meta, como paralela**, e não depois da Meta 18. Ficam
> fora do critério de pronto e do caminho crítico (seção "Esforço percebido e sensação do Garmin no check-in" abaixo, P14 a P18). Com a
> meta na reta final (P10 a P13, #761 a #764), a #786 **não segura o resultado da meta**: a P13 (#764) pode fechar sem ela, e ela segue
> como paralela até acabar.

- **Decisões do Angelo que valem aqui** (detalhe na seção "Meta 16" do [[produto/roadmap-arquivo]] e na
  [[decisoes/0019-feedback-escrito-pelo-professor]]):
  - **29/11:** o professor escreve o feedback de cada treino; a IA aprende com os **10 últimos** feedbacks dele, de qualquer tipo, de
    todos os alunos conectados, **só como exemplos no pedido**, sem treinar modelo; os de aluno desconectado **saem** dos exemplos; **sem
    filtro de nomes**, com o aviso "O seu texto vai à IA como exemplo; evite nomes"; o rascunho da IA só sai **revisado e enviado pelo
    professor**, no nome dele; o aluno vê o do professor **em cima** e o da IA só ao tocar **"Gerar feedback da IA"**, marcado "da IA";
    o feedback automático por check-in **acaba** (os já gerados ficam e só aparecem no toque, sem nova chamada; o worker para; o atleta
    sem professor também ganha o botão); uma rodada no Groq só com fixtures, com o sim na hora (5A). Semanal e quinzenal com a mesma
    regra: **na Meta 18** (07/12).
  - **30/11 (PR #719 e #728):** o professor **edita sempre**, e o aluno vê "editado em dd/mm"; o professor vê na ficha o feedback da IA
    que o aluno gerou, marcado "da IA"; o botão da IA do atleta **não usa o estilo do professor**; o botão e o rascunho existem também em
    **treino sem check-in**; depois de desconectar, o feedback do professor segue visível ao aluno até a exclusão da conta; **`termo@2`
    com novo aceite nesta meta**. O cartão do resumo no Início e Conta → Resumos vão para a Meta 18 (desde 14/12, Meta 19: item 20).
  - **07/12 (adendo 25 da ADR 0004):** escrita à mão em `multiesporte_pai` e `troca`, sem rascunho; a caixa do dia do professor e o
    cartão do último treino do atleta mostram o feedback (com os dois, só o do professor); a aba Alunos basta como "menu de atletas";
    depois de reconectar, o professor volta a ver e editar o que escreveu.
- **Por que esta e não outra.** É a segunda metade da área do professor (resposta 1A). A ficha da Meta 16 é de onde o professor escreve.
- **Objetivo:** o professor escreve, de dentro da ficha, o **feedback de cada treino**, podendo começar de um **rascunho da IA** que usa
  os 10 últimos feedbacks dele como exemplos; o aluno vê o do professor em cima e o da IA só ao tocar "Gerar feedback da IA", marcado
  "da IA". O feedback automático por check-in acaba. O `termo@2` pede o novo aceite.
- **Entrega visível:** no app do professor, a tela de **escrever o feedback de um treino** com "Usar rascunho da IA", o aviso de nomes,
  a edição e o apagar depois de enviar; na ficha e na caixa do dia, o feedback da IA que o aluno gerou, marcado "da IA". No app do
  atleta, o **feedback do professor** no treino (com "editado em dd/mm") e o botão **"Gerar feedback da IA"** em todo treino elegível,
  até sem check-in e sem professor. O **`termo@2`** com novo aceite. As rotas novas de treino no OpenAPI; o guia `meta-17-como-rodar`.
  **Sem** entradas de semana ou quinzena no app.
- **Critério de pronto:**
  - migração `0023` com os itens 11 e 12 de "A confirmar" da ADR 0019 resolvidos e aprovada pelo Theo (**feito**, PR #769);
  - **condição 1 do Caio:** o feedback do professor para aluno desconectado **sai do conjunto de exemplos**, **com teste** (oráculo que
    reprova se o texto chegar ao `completar`); os exemplos são os 10 últimos do professor, de qualquer tipo, de todos os alunos conectados;
  - **condição 2 do Caio:** a tela de escrever mostra o aviso de nomes (teste por estado e design-ok da Lia);
  - nada sai em nome do professor sem o toque dele: o rascunho só vira feedback quando ele envia; o da IA só no toque do botão, marcado "da
    IA"; o worker **não gera mais sozinho**; os automáticos já gerados aparecem só no toque, **sem nova chamada ao provedor** (teste);
  - o botão da IA do atleta não leva texto do professor ao provedor (teste com o oráculo); o feedback do professor de aluno desconectado
    continua visível ao aluno e some com a exclusão da conta;
  - rascunho e feedback da IA passam pelas checagens da ADR 0019 (`checagens_feedback@7`, `checagens_rascunho@1`); texto reprovado não
    chega ao app nem ao banco; nada do texto do professor, dos exemplos ou da resposta em log; os tetos da ADR 0019 (500 caracteres por
    exemplo, 3.500 no pacote, 14.000 no pedido) com teste;
  - **`termo@2`** no código e no texto, na mesma constante, com o `escopo` novo; vínculos na `@1` caem para "sem consentimento" até o
    novo aceite (como na Meta 15); provisório e marcado até a consulta de LGPD; a Nina e o Caio conferem o texto contra o código no fim;
    o `@2` **já fala dos resumos** (item 3 de "Consequências" da ADR 0019; resposta (a) do Angelo ao item 16, 07/12), um aceite só, e
    diz que eles ainda vão chegar (proposta do Theo para a Nina);
  - **com a API real, nenhuma entrada de semana ou quinzena aparece** no app do professor nem no do atleta (teste; o código de período
    dos PRs #766 e #767 fica escondido ou sai do PR, escolha do Rafa com o Theo);
  - **teste por papel no app** (aprendizado da Meta 16): nenhuma tela do professor com segunda pessoa nos textos fixos; toda frase pronta nova com tamanho máximo na spec e teste de comprimento;
  - **e2e sem data fixa** (aprendizado da Meta 16): datas relativas ao dia do treino ou da carga;
  - telas com teste por estado e design-ok da Lia na tela rodando; QA num clone limpo seguindo só o guia, provedor falso, sem rede;
  - **uma rodada no Groq só com fixtures** do rascunho de treino e do botão da IA, com o sim do Angelo na hora (5A), assim que a P3 e a
    P4 entrarem, com uma rodada curta de ensaio das fixtures antes (aprendizado da Meta 16).
- **Issues** (cada uma até 1 dia; abertas em 07/12, #752 a #764; o critério curto de cada uma está na própria issue; escopo revisto
  em 07/12 com um comentário em cada):

  | Proposta | Issue | Título | Dono | Depende de |
  |---|---|---|---|---|
  | P1 | #752 | Roteiro da Meta 17 com os números das issues; spec de "rascunho" para "em-uso" (**fechada**, PR #765) | paulo-planejador com lia-design | PR da #713 |
  | P2 | #753 | Migração `0023` (**fechada**, PR #769) | duda-dados (aprovação do Theo) | nenhuma |
  | P3 | #754 | API: feedback do professor por treino (escrever, editar, apagar, "editado em") e o rascunho de treino com os 10 exemplos (sem aluno desconectado, com teste; tetos da ADR); em revisão no PR #771 | caio-ciencia com duda-dados | P2 |
  | P4 | #755 | API: "Gerar feedback da IA" de treino sob pedido do atleta (sem o estilo do professor, também sem check-in e sem professor), os antigos só no toque sem chamada; o worker para de gerar sozinho; o professor vê o da IA na ficha e na caixa do dia (**fechada**, PR #772) | duda-dados com caio-ciencia | P2 |
  | ~~P5~~ | #756 | **Foi para a Meta 18** (P1 de lá): API dos resumos semanal e quinzenal | caio-ciencia com duda-dados | P3, P4 |
  | P6 | #757 | Fixtures sintéticas e oráculo do rascunho e do botão da IA (no `main`, PR #768; as de período ficam lá para a Meta 18); falta o ensaio curto no Groq só com as de treino, antes da P12 | caio-ciencia | nenhuma |
  | P7 | #758 | App do professor: escrever o feedback de treino, "Usar rascunho da IA", aviso de nomes, editar e apagar, o da IA na ficha; sem entrada de período (a parte de período é a #773) | rafa-app (revisão da Lia) | spec; contra a API falsa (PR #767); liga na real com a P3 e a P4 |
  | P8 | #759 | App do atleta: feedback do professor em cima com "editado em", "Gerar feedback da IA" em todo treino, marca "da IA"; sem cartão do resumo nem Conta → Resumos (são a #774) | rafa-app (revisão da Lia) | spec; contra a API falsa (PR #766); liga na real com a P4 |
  | P9 | #760 | `termo@2`: texto (Nina), revisão do que vai à IA (Caio), constante e `escopo` no código, vínculos na `@1` sem consentimento até o novo aceite; já fala dos resumos, que ainda vão chegar (item 16, resposta (a)), **com sono, VFC e FC de repouso** neles (item 18, 08/12) | nina-docs com caio-ciencia e duda-dados | P3, P4; adendo do Caio à ADR 0019 sobre o período (Risco 5) antes de fechar o texto |
  | P10 | #761 | Documentação: `meta-17-como-rodar` (sem resumos), módulos, glossário, diário | nina-docs | P3, P4, P7, P8 |
  | P11 | #762 | QA de ponta a ponta: escrever, editar e enviar, rascunho, exemplos sem desconectado, aviso, botão da IA com e sem professor e sem check-in, antigos só no toque, nenhuma entrada de período, `termo@2`; tela viva e design-ok | bia-qa com lia-design | P9, P10 |
  | P12 | #763 | Rodada no Groq só com fixtures do rascunho de treino e do botão da IA, com o sim do Angelo na hora | Theo | P3, P4, P6 |
  | P13 | #764 | Resultado da meta e roteiro; Meta 18 passa a atual | paulo-planejador | P11, P12 |

  **Ordem:** feitos P1, P2 e as fixtures da P6; P7 e P8 contra a API falsa (PRs #767 e #766) e P3 e P4 (PRs #771 e #772) em revisão.
  Agora: P3 e P4 entram; P7 e P8 ligam na API real e escondem o período; P9 começa; o ensaio da P6 e a P12 rodam assim que a P3 e a P4
  entram, sem esperar a QA. **Caminho crítico:** P3 e P4 → P7 e P8 na API real → P10 → P11 → P13; a P9 corre ao lado e também trava a
  P11. **Risco 1:** o fim do automático mexe no worker, no treino, na caixa do dia e no Início do atleta (P4). **Risco 2:** o código de
  período já escrito nos PRs #766 e #767 pode aparecer no app sem a API de período; o critério pede o teste. **Risco 3:** o `termo@2`
  descreve os resumos antes de eles existirem (resposta (a) do item 16); o texto precisa dizer que eles ainda vão chegar. **Risco 4:** a P3 e a P4 mexem nos mesmos arquivos (`rotas/feedback_objetos.py`, `main.py` e três notas) e o cliente precisa ser
  regerado por quem entrar por último (PR #771 e #772). **Risco 5 (#776, revisto em 08/12):** a ADR 0019 diz que os resumos vão à
  IA **"sem sono"** (item 3 de "Consequências" e "Fora") e o item 16 de "PRECISA DO ANGELO" fechou em **um aceite só, sem `termo@3`**.
  Com o **sim de princípio** do Angelo (item 18, 08/12), o `termo@2` (P9) já diz que os resumos levam também **sono, VFC e FC de
  repouso**, e que ainda vão chegar. Para o termo bater com a decisão escrita, o **Caio ajusta por adendo** o que a ADR 0019 diz do
  período (só o princípio: a recuperação entra no pacote do período; o **como** fica na P0 da Meta 18) **antes** de a Nina fechar o
  texto. **Plano em volta:** o adendo é curto e o Caio já é par da P9; se ele atrasar, o texto da P9 **espera** e não sai com "sem sono"
  (sair com "sem sono" traria o `termo@3` que o item 16 quis evitar). O adendo pode ir na própria #760 ou em issue própria, a critério
  do Theo.
- **Paralelas (fora do critério):** #750 (fixtures SC06 e NM01, Caio; entra junto da P6), #745 (decidir a `checagens_chat@3`, Caio),
  #725 (fechar, Theo), #680 e #687 (eslint e `tsc` no CI); a **busca diária do Garmin** (abaixo); o **esforço percebido e a sensação
  do Garmin no check-in** (#786, abaixo).
- **Busca diária do Garmin (paralela, aprovada pelo Angelo em 07/12, item 17 de "PRECISA DO ANGELO"; fora do critério da Meta 17).**
  - *Por quê:* a busca de treinos (`worker.buscar_garmin`) e a de recuperação (`worker.buscar_recuperacao`) são manuais, e dia esquecido
    vira buraco de treinos e de noites, o que tira dado da carga e da comparação da recuperação. Não toca o feedback nem a API: fica fora
    do caminho crítico.
  - *Objetivo:* na máquina do Angelo, uma vez por dia e sem ele presente, buscar os treinos e a recuperação dos últimos dias da conta
    Garmin dele, como no piloto local da #335 (biblioteca não oficial; credenciais e token só no `.env` ou em pasta local fora do git).
  - *Entrega visível:* um comando único da busca diária e o guia para agendá-lo no Agendador de Tarefas do Windows.
  - *Critério de pronto:* o comando roda em sequência a busca de treinos (janela curta, de 7 dias, com `--desde`) e depois a de
    recuperação; rodar duas vezes seguidas não duplica nada; banco desligado ou falha do Garmin dão código de saída e mensagem claros;
    duas execuções nunca rodam ao mesmo tempo (trava; o token é o mesmo); com MFA, login recusado ou limite de pedidos (429), para sem
    repetir; o registro guarda só a hora da execução, contagens e códigos, **sem credenciais e sem dado de saúde**; testes com cliente
    falso, sem rede (`pytest` no worker); guia do agendamento e notas [[modulos/ingestao-garmin]] e [[modulos/worker]] atualizadas, com o
    aviso de que a busca de clima envia a posição arredondada ao Open-Meteo (ou o uso de `--sem-clima`). Nada da conta dele no repositório.
  - *Tarefas* (G1 aberta em 08/12 como **#778**; G2 aberta como **#783**; as duas **fechadas**, PRs #782 e #784):

    | Proposta | Issue | Título | Dono | Depende de |
    |---|---|---|---|---|
    | G1 | #778 | Busca diária: comando único (treinos e depois recuperação), trava, paradas em MFA, login recusado e 429, códigos de saída, registro sem dado de saúde; testes com cliente falso, sem rede, incluindo rodar duas vezes (**fechada**, PR #782) | duda-dados | começa depois do PR #771 (P3) |
    | G2 | #783 | Busca diária: guia do Agendador de Tarefas do Windows e notas `ingestao-garmin` e `worker` (aviso do Open-Meteo) (**fechada**, PR #784) | nina-docs com duda-dados | G1 |

  - *Ordem:* a Duda pega a G1 depois que o PR #771 (P3) entrar, nas folgas da P9; se a P9 apertar, a G1 espera (não trava nada da meta)
    e pode passar para a Meta 18 como paralela. A G2 sai com a Nina depois da P10, ou junto dela se sobrar espaço.
  - *Quem:* duda-dados, nina-docs; Angelo (cadastrar a tarefa na máquina dele seguindo o guia; não entra no critério).
  - *Fora:* API oficial da Garmin (depende do CNPJ, item 1 de "Em aberto"); busca em servidor ou nuvem (Meta 13 pausada); vários
    atletas; gerar feedback na busca; preencher buracos antigos, de antes da janela de 7 dias (se fizer falta, uma busca manual com
    `--desde`, fora das issues).
- **Esforço percebido e sensação do Garmin no check-in (#786) (paralela, decisão do Angelo de 14/12, item 19 de "PRECISA DO ANGELO";
  fora do critério e do caminho crítico da Meta 17).**
  - *Por quê:* o atleta que já respondeu esforço e sensação no relógio repete a resposta no check-in. A importação **só pré-preenche**:
    nada é gravado sem o atleta confirmar, e "Nada a relatar", atalhos e texto continuam sendo resposta dele. Como só parte das
    atividades traz os dois campos no Garmin, o **check-in manual continua sendo o caminho normal**; a sugestão é um atalho quando existe.
    Enquanto a busca do Garmin for o piloto local da #335 (biblioteca não oficial, só a conta do Angelo), a sugestão só existe para ele;
    para alunos, depende da API oficial (item 1 de "Em aberto").
  - *Objetivo:* a busca do Garmin lê o esforço percebido e a sensação das atividades importadas e o check-in abre com essa sugestão,
    gravando só quando o atleta confirma.
  - *Entrega visível:* no app do atleta, o check-in de um treino vindo do Garmin abre com a PSE e a sensação sugeridas, marcadas como
    "do Garmin", e só grava ao confirmar.
  - *Critério de pronto (próprio, o da #786; não entra no da Meta 17):* decisão da P14 aceita pelo Theo em `docs/decisoes/`; testes com
    cliente falso e valores **inventados** (campos presentes, ausentes e fora da escala), sem rede; rodar a busca duas vezes não altera
    um check-in já respondido; a tela mostra a sugestão marcada "do Garmin" e só grava ao confirmar (teste por estado e design-ok da Lia
    na tela rodando); contrato por adendo à ADR 0004 e cliente regerado; notas [[modulos/ingestao-garmin]] e [[modulos/checkin]]
    atualizadas. Sem dado real no repositório.
  - *Tarefas* (cada uma até 1 dia; numeração na sequência da tabela da Meta 17; a P14, **#789**, aberta e **fechada** em 14/12 com o
    aceite do Theo no PR #790, que fixou a P15b como condicional, regra de modelo de dados do AGENTS.md; a P15 a P18 **abertas em 14/12
    como #791 a #795**, a P15 **dividida em duas** por passar de 1 dia: P15.1, migração e modelo, e P15.2, leitor de FIT e gravação;
    a P15b **não abre**: o Angelo respondeu em 14/12/2026 que o esforço do relógio vale só quando o FIT trouxer, e que sem ele o atleta preenche no check-in; roteiro atualizado na #796):

    | Proposta | Issue | Título | Dono | Depende de |
    |---|---|---|---|---|
    | P14 (E0) | #789 (fechada) | Decisão sem código: onde guardar a sugestão (mudança no modelo, aprovação do Theo, adendo à ADR 0012 ou ADR nova); prioridade em relação à `pse_sugerida` do multiesporte (adendo 9 da ADR 0004); conversão das duas escalas conferida com a documentação e amostras **sintéticas**; atividades vindas de upload de FIT (casar com a do Garmin ou ficar sem sugestão); custo de uma chamada a mais por atividade no limite de pedidos; conferência contra o `termo@2` e a exclusão da conta | caio-ciencia com duda-dados (aceite do Theo) | nenhuma; corre já, sem código |
    | P15.1 (E1) | #791 | Tabela `checkin_sugestao_garmin`: migração `0024`, modelo, `CHECK`s e `UNIQUE`, cascata; entra em `TABELAS_APAGADAS`, `excluir_atleta` e `worker.apagar_checkin`; testes de migração nos dois bancos | duda-dados | aceite do Theo na P14 (feito em 14/12, adendo 2 da ADR 0012, PR #790); #778 (já no `main`). **Feita:** PR #799 |
    | P15.2 (E1) | #792 | Leitor de FIT lê `workout_rpe` e `workout_feel`; conversão `esforco_garmin@1` como função pura; `importar_fit` grava a sugestão (nunca em multiesporte, nunca com check-in); testes com cliente falso e valores inventados, sem rede, duas execuções | duda-dados (conversão com o Caio) | #791. **Feita:** PR #803 |
    | P15b (E1, só se for preciso) | (não aberta) | Complemento por `get_activity`: até 10 pedidos por execução, depois da recuperação, parada no 429, conferência local da escala do servidor (só contagens) | duda-dados | **Não abre.** O Angelo decidiu em 14/12/2026: o esforço do relógio vale só quando o FIT trouxer; sem ele o atleta preenche no check-in |
    | P16 (E2) | #793 | API: a sugestão no `GET` da atividade (contrato por adendo à ADR 0004) e cliente regerado | duda-dados | #792. **Feita:** PR #808 |
    | P17 (E3) | #794 | App do atleta: check-in pré-preenchido, marcado "do Garmin", grava só ao confirmar; spec de [[design/telas/checkin]] atualizada pela Lia antes | rafa-app (revisão da Lia) | #793; P7 e P8 (#758 e #759) já fechadas. **Em revisão:** PR #809 (spec no #805; ajustes da spec no PR #810) |
    | P18 (E4) | #795 | Notas `ingestao-garmin`, check-in, glossário e diário | nina-docs | #792, #794; depois da P10 (#761). **Em revisão:** guia [[produto/meta-17-esforco-garmin-como-conferir]] |

  - *Ordem:* a P14 corre já (Caio e Duda, sem código), sem tirar ninguém do caminho crítico (P10 a P13). Com o aceite do Theo, o Paulo
    abre a P15 a P18 (a P15b não abre, decisão do Angelo de 14/12/2026) com os números citados aqui (**feito em 14/12: #791 a #795**). A P15.1, a P15.2 e a P16 são da Duda, nas folgas; a P17 só depois que o Rafa e a Lia fecharem a
    P7 e a P8; a P18 depois da P10. **A #786 não segura o resultado da Meta 17 (P13, #764):** a meta pode fechar sem ela, e ela segue
    como paralela até acabar, também depois que a Meta 18 passar a atual, **sem entrar no critério da Meta 18**.
  - *Risco:* a P17 disputa o Rafa e a Lia com a #773 da Meta 18 (a #774 foi para a Meta 19 em 14/12). **Plano em volta:** a Meta 18 tem prioridade; a P17 entra
    nas folgas deles e, se não couber, espera sem travar nada. A P14 (PR #790) concluiu que o `termo@2` e a exclusão da conta cobrem esse
    dado; se isso mudar, a P15 a P18 **não abrem** e o ponto volta ao Angelo ("PRECISA DO ANGELO").
  - *Quem:* caio-ciencia, duda-dados, rafa-app, lia-design, nina-docs, Theo (aceite da P14).
  - *Fora:* gravar sem o atleta confirmar; outros campos do Garmin no check-in (dor, sono, observação); vários atletas e a API oficial
    (item 1 de "Em aberto"); busca em servidor (Meta 13 pausada); dado real no repositório.
- **Quem:** caio-ciencia (também o adendo de período à ADR 0019, Risco 5, e a P14 da #786), duda-dados (também a P14 a P16 da #786),
  lia-design, rafa-app (também a P17 da #786, nas folgas), nina-docs (também a P18 da #786), bia-qa, Theo (aceites, rodada no Groq,
  aceite da P14), Angelo (sim da rodada no Groq; aceitar o `termo@2` no vínculo de teste dele, localmente).
- **Fora:** os **resumos semanal e quinzenal** (Meta 18); **como** a recuperação entra nos resumos (Meta 18, P0) e a implementação dela
  (meta depois da 18); a **#786 no critério de pronto** (é paralela, com critério próprio; o resultado da meta, #764, fecha sem ela);
  o feedback mensal;
  filtro de nomes; comparação com um **plano por data** (hoje o planejado é só a semana-padrão); aviso por push; aluno real e a revisão
  jurídica do termo; servidor e deploy (Meta 13 pausada).

### Meta 18: o professor escreve o feedback de semana e quinzena, com rascunho da IA (entregue em 15/12; fechada em 23/12)
> **Fechada em 23/12** (resultado da Meta 19, #837): a #828 rodou em 23/12 (PR #872, 8 chamadas, 6 aprovadas) depois da troca da frase
> do `termo@2` (#869, PR #870); a #863 fechou no PR #864 e a #756 com a #825; a #829 fecha com o PR da #837. Atualização em
> [[produto/metas/meta-18-resumos-semanal-quinzenal]].
>
> **Entregue em 15/12 do lado do professor, com a rodada no Groq (#828) aberta.** Resultado em
> [[produto/metas/meta-18-resumos-semanal-quinzenal]] (#829, PR com "Refs #829"). Fechadas: #812 a #820, #823, #826, #827, #833, #773 e
> as achadas #847, #856, #858 e #860 (PRs #831, #832, #838, #840 a #844, #846, #848, #849, #851 a #855, #857, #859, #861 e #862). QA da
> Bia na #827 (PR #861, [[produto/meta-18-qa]]): `tests/test_e2e_meta18.py` com 31 testes, sem data fixa, só no SQLite, guia seguido num
> clone limpo, sem bug de código. **Design-ok da Lia na tela viva** contra a API real (comentário na #829), com 3 ajustes. **Abertas com
> `meta-18` em 15/12** (`gh issue list --label meta-18 --state open`): **#828** (rodada no Groq do rascunho de período; espera a troca
> da frase do `termo@2`, item 23, e o sim do Angelo, item 15), **#863** (os 3 ajustes da Lia, Rafa; o 1 antes de a #774 reusar o
> diálogo), **#756** (guarda-chuva das Metas 18 e 19, fecha com a #825) e a **#829** (fecha com a #828 ou com o "sim" do Angelo ao item
> 24). Não verificados: o Groq (`rascunho_prompt@2` nunca rodou com provedor real), celular e leitor de tela, o Postgres no e2e.
>
> Nasce do "sim" do Angelo (07/12) ao item 14 de "PRECISA DO ANGELO": o que saiu da Meta 17. **Dividida em 14/12** (item 20, resposta
> **(b)** do Angelo): esta meta fica com o **lado do professor** (escrever semana e quinzena, com rascunho da IA); o **lado do atleta**
> (cartão no Início, Conta → Resumos, o "visto" e o botão "Gerar feedback da IA" de período) vai para a **Meta 19**. O atleta só vê o
> resumo do professor na Meta 19. O contrato já está pronto e **não muda**: a [[decisoes/0019-feedback-escrito-pelo-professor]] (item
> 6, `fatos_periodo@1`, `checagens_periodo@1`) e o adendo 25 da ADR 0004 (rotas de período, resumos do atleta, regras da ciência, ordem
> das entregas). As fixtures de período já estão no `main` (PR #768). **Atual desde o fechamento da Meta 17 em 14/12** (#764,
> [[produto/metas/meta-17-feedback-do-professor]]). O
> termo não muda nesta meta: o `termo@2` da Meta 17 já fala dos resumos (item 16, resposta (a)) e da recuperação neles (item 18, 08/12).
> Só dado sintético e o do Angelo.
>
> **Também em 07/12** (item 18 de "PRECISA DO ANGELO", encaixado na #776): o Angelo aceitou uma **decisão sem código** sobre sono, VFC
> e FC de repouso nos resumos, **nesta meta e antes do pacote** (P0). A ADR 0019 deixou a recuperação fora do pacote do período, e o
> feedback por treino só olha a noite anterior: uma mudança de semanas não aparece em lugar nenhum. Decidir antes da P1.4 evita refazer
> o pacote e as fixtures. **Em 08/12 veio o "sim" de princípio** (item 18 (b)): a recuperação **entra** nos resumos. A P0 decide
> **como** (medidas, mínimo de noites, comparação, frases), não **se**. A implementação fica numa meta **depois da 19**; nas Metas 18 e
> 19, os resumos saem sem recuperação, com a P1.4 desenhada para receber o campo sem refazer. O princípio já está na ADR 0019 pelo
> adendo 2 (PR #781); a P0 detalha em cima dele.
>
> **Onde ficou cada issue na divisão (14/12).** Na fronteira, o critério foi: fica na 18 o que o professor precisa para escrever e
> rascunhar; vai para a 19 o que só o atleta usa.
> - **Prompt de período da #821 (P1.8) vai para a 19.** O rascunho do professor **não** usa esse prompt: usa o `rascunho_prompt@1`,
>   com os exemplos dele (ADR 0019, "Quem gera"); o prompt de período é o do "Gerar feedback da IA" do atleta, sem exemplos. O que o
>   rascunho divide com o botão do atleta é o **pacote** (P1.4 e P1.6) e as **checagens** (P1.3), e esses ficam na 18.
> - **Contrato completo e cliente regerado (#825, P1.12) vão para a 19**, porque conferem também as rotas do atleta (#822, #824) e
>   fecham a #756. Para a #773 ligar na API real **ainda na 18**, abriu-se a **#833 (P1.12a)**: o teste de contrato e o cliente só das
>   rotas do professor; a #825 estende o mesmo teste com as do atleta.
> - **O "da IA" do aluno na tela do professor:** o campo vem na P1.7b (#820), mas na Meta 18 ninguém gera esse texto (o botão é da
>   #822). A #773 testa esse estado com a API falsa e com a linha gravada pelo teste; na API real, quem confere é a QA da Meta 19.
> - **#756** fica aberta como guarda-chuva das duas metas (labels `meta-18` e `meta-19`) e fecha com a #825.
>
> **Revisão com o resultado da Meta 17 (14/12, #764).** Feitas: a P0 (#812, adendo 3 da ADR 0019 aceito pelo Theo, PR #831) e a P1.1 a
> P1.7a (#813 a #819, PRs #838, #832, #842, #841, #843, #844 e #840). Achada no meio e feita: a **#847** (frase da forma na quinzena, Caio, PR
> #848), que a spec de período da #773 (PR #846, no `main`) já consome. O que a Meta 17 ensinou e passa a valer aqui:
> - **API falsa conferida contra o OpenAPI** no PR que liga a #773 na API real: na Meta 17 a falsa devolvia objeto onde a real devolvia
>   lista, e os testes do app passaram sem pegar.
> - **Cliente pelo gerador:** a #833 roda `npm run gerar` em contêiner `node:22` e confere a diferença, inclusive o `schema.d.ts`
>   ajustado à mão nos PRs #808 e #840.
> - **Uma branch por PR:** nunca mesclar a branch de outro PR aberto (PRs #766 e #767); quando dois PRs tocam os mesmos arquivos, a issue
>   diz quem entra primeiro. Aqui: a P1.7b, a P1.10 e a P1.12a, nessa ordem, em `rotas/feedback_professor.py` e no cliente (Risco 4).
> - **Uma rota de captura por estado da spec** já no PR da #773, para o design-ok não levar três rodadas.
> - **Falhas só do Windows:** a lista está na nota da Meta 17 ("Achados e o que se aprendeu"); falha fora dela é nova.
> - **Na rodada da P6 (#828)**, se o Angelo der o sim, a repetição do F05 do botão de treino (3 a 4 chamadas) pode ir junto; não entra no
>   critério desta meta.
> - **A observação 1 do Caio no adendo 3** (frase explícita de que o professor também pode pedir o rascunho de um resumo) é ajuste de
>   redação do `termo@2` antes de ir ao ar, sem `termo@3`: a Nina propõe o texto na P4 (#826) e o Caio confere, com o aceite do Theo.
>   Mudar o conteúdo seria `termo@3` e volta ao Angelo.

- **Objetivo:** o professor escreve, de dentro da ficha, os resumos **semanal e quinzenal** do aluno, podendo começar de um rascunho da
  IA no estilo dele.
- **Entrega visível:** no app do professor, semana e quinzena na tela de escrever (escolha do período, textos antigos, as frases do
  período, rascunho, limite de 1.000, editar e apagar); as rotas de período do professor no OpenAPI e no cliente; o guia
  `meta-18-como-rodar`. O atleta ainda não vê nada (Meta 19).
- **Critério de pronto:**
  - período fechado (segunda a domingo; quinzena = duas semanas fechadas) com a semana-padrão, o normal, a carga e a forma, **sem datas,
    sem a observação e sem sono, VFC e FC de repouso** no que o rascunho leva ao provedor (teste com o oráculo); os casos do item 6 da
    ADR 0019 (semana com buraco, sem semana-padrão, mudança de vigência, quinzena que cruza mês e ano, horário de verão, semana em
    curso) com valores calculados à mão;
  - `checagens_periodo@1` e o ramo de período da `checagens_rascunho` com as regras do adendo 25 (sem elogio; a frase de dor; CTL, ATL
    e TSB só com a forma `ok`); rascunho reprovado não chega ao app nem ao banco; nada em log; tetos (1.000 na escrita, 3.500 no
    pacote, 14.000 no pedido) com teste;
  - **condição 1 do Caio** no rascunho de período (aluno desconectado fora dos exemplos, com o oráculo);
  - contrato das rotas do professor conferido contra o adendo 25 e cliente regerado (#833);
  - tela do professor com teste por estado e por papel (sem segunda pessoa nos textos fixos), frases prontas com tamanho máximo e teste
    de comprimento, ligada na API real, design-ok da Lia na tela rodando; e2e sem data fixa; QA num clone limpo seguindo só o guia,
    provedor falso, sem rede;
  - uma rodada no Groq **do rascunho de período**, só com fixtures de período, com o sim do Angelo na hora;
  - sem termo novo: o que o rascunho de período leva à IA está dentro do que o `termo@2` já diz (a Nina e o Caio conferem na QA);
  - **P0 fechada:** o adendo de **como** a recuperação entra nos resumos aceito pelo Theo, antes de a P1.4 começar o pacote, com a
    lista das issues de implementação para a meta da recuperação.
- **Issues** (largada em 14/12, PR #830; divisão em 14/12, PR desta divisão, "Refs #756"). Cada uma até 1 dia; o critério de cada uma
  está na própria issue. Em todas as da API: período fechado de segunda a domingo e quinzena = duas semanas fechadas (P1.2); ao provedor
  **nunca** vão datas, a observação do check-in nem sono, VFC e FC de repouso (teste com o provedor falso que grava os pedidos); a regra
  de CTL, ATL e TSB (só com a forma `ok`) vale **também no rascunho de período** (P1.3); sem migração (a `0023` basta; faltou coluna,
  para e pede o Theo).

  | Proposta | Issue | Título | Dono | Depende de |
  |---|---|---|---|---|
  | P0 | #812 | Decisão sem código: **como** sono, VFC e FC de repouso entram nos resumos (adendo 3 da ADR 0019: medidas, mínimo de noites, comparação, frases, atleta sem professor; exemplos sintéticos; conferência contra o `termo@2`; lista das issues da meta da recuperação; registrar o aceite do adendo 2, que o arquivo ainda dá como pendente) | caio-ciencia (aceite do Theo) | nenhuma. **Feita:** PR #831 |
  | P1 | #756 | API dos resumos: **guarda-chuva das Metas 18 e 19**; fecha com a P1.12 (#825, Meta 19) | caio-ciencia com duda-dados | P1.1 a P1.12 |
  | P1.1 | #813 | Fixtures de período: ajustes 1 a 4 do adendo 25 (diferenças de ATL e TSB, `forma.estado`, TSB com sinal, carga `null` e `treinos_sem_carga`), valores à mão | caio-ciencia | nenhuma. **Feita:** PR #838 |
  | P1.2 | #814 | Período fechado (segunda a domingo, `domingo < hoje`; quinzena pelo fim), janela de 12 semanas, chave na segunda, horário de verão, `periodo_texto` com o ano | duda-dados (revisão do Caio) | nenhuma. **Feita:** PR #832 |
  | P1.3 | #815 | `checagens_periodo@1` (3 a 6 linhas, 900; sem elogio; frase de dor; CTL, ATL e TSB só com forma `ok`, TSB com sinal) e o ramo de período da `checagens_rascunho` | caio-ciencia | P1.1. **Feita:** PR #842 |
  | P1.4 | #816 | `fatos_periodo@1`, função pura, sem datas, sem observação e sem recuperação, pronta para receber o bloco da P0 depois sem refazer | caio-ciencia | P0, P1.1. **Feita:** PR #841 |
  | P1.5 | #817 | `resumo_periodo.frases` (até 90, sem segunda pessoa) | caio-ciencia | P1.4. **Feita:** PR #843 |
  | P1.6 | #818 | Pacote a partir do banco (atividades pela data local, semana-padrão vigente na segunda, linha de base, carga, série, contagens de check-in, nunca a observação) | duda-dados (revisão do Caio) | P1.2, P1.4. **Feita:** PR #844 |
  | P1.7a | #819 | Professor: `PUT` e `DELETE` de período (1.000; janela só no primeiro texto; reconexão) e `periodos_enviados` | duda-dados | P1.2. **Feita:** PR #840 |
  | P1.7b | #820 | Professor: `GET` da tela de período (`periodos[]`, `resumo_periodo`, `rascunho_disponivel`, o "da IA" do aluno) | duda-dados | P1.5, P1.6, P1.7a |
  | P1.10 | #823 | Rascunho de período do professor (exemplos de qualquer escopo, **condição 1 com o oráculo**, tetos) | duda-dados com caio-ciencia | P1.3, P1.6, P1.7b |
  | achado | #847 | Frase da forma na quinzena: "do domingo anterior à quinzena" (nota do Theo na #756); a semana não muda. **Feita:** PR #848 | caio-ciencia | P1.5 (#817) |
  | P1.12a | **#833** | **Nova (14/12):** contrato das rotas de período do professor contra o adendo 25, cliente regerado, notas da API (meio dia); não fecha a #756 | duda-dados | P1.7a, P1.7b, P1.10 |
  | P2 | #773 | App do professor: escrever o feedback de semana e quinzena, na API real | rafa-app (revisão da Lia) | P1.7b (escrita e leitura), P1.10 (rascunho), P1.12a (fim); #758 (fechada) |
  | P4 | #826 | Documentação: `meta-18-como-rodar` (só o professor), módulos, métricas, glossário, diário; `termo@2` conferido com o Caio | nina-docs | P1.12a, P2 |
  | P5 | #827 | QA de ponta a ponta do professor (o que o rascunho leva à IA, condição 1, `termo@2`); tela viva e design-ok | bia-qa com lia-design | P4 |
  | P6 | #828 | Rodada no Groq **do rascunho de período**, só com fixtures, com o sim do Angelo na hora | Theo | P1.10 |
  | P7 | #829 | Resultado da meta e roteiro; Meta 19 passa a atual | paulo-planejador | P5, P6 |

  **Ordem e paralelo.** Começam **já** (`pronto-para-fazer`): P0 e P1.1 (Caio) e P1.2 (Duda). Depois, em duas trilhas:
  - *Caio:* P0 e P1.1 → P1.4 (assim que o Theo aceitar a P0) → P1.3 e P1.5 → apoio na P1.10 (checagens e oráculo da condição 1). A P1.3
    não depende da P0 e entra antes da P1.4 se o aceite demorar.
  - *Duda:* P1.2 → P1.7a → P1.6 (quando a P1.4 entrar) → P1.7b → P1.10 → P1.12a.
  - *Rafa e Lia:* a #773 pode reatar já o código guardado na branch `rafa/773-semana-quinzena-rascunho` à **API falsa**, no formato do
    adendo 25, e fechar com a Lia as pendências de design de período (spec no `main`, PR #846); liga na API real quando a P1.7b e a
    P1.10 entrarem e fecha com a P1.12a. A #774 (Meta 19) **não** entra agora (a P17 da #786 já fechou, PR #809).
  - *Theo:* P6 assim que a P1.10 entrar, sem esperar a QA, com o sim do Angelo na hora.

  **Caminho crítico:** P0 → P1.4 → P1.6 → P1.7b → P1.10 → P1.12a → P2 na API real → P4 → P5 → P7. **Risco 1 (tamanho):** a trilha da
  Duda soma cerca de 5,5 dias; com o app na API real, a documentação e a QA, a meta fica em **cerca de 6 a 7 dias úteis**, ainda um
  pouco acima de 1 semana (era 8 a 9 com o atleta). **Plano em volta:** a Nina começa o guia pelos passos da API assim que a P1.10
  entrar, sem esperar a #773, e a Bia prepara o e2e na API falsa; se ainda passar, o que escorrega é a P4 e a P5, não o escopo. **Risco
  2:** a P0 vem antes da P1.4; se o aceite atrasar, o Caio adianta a P1.3 e a Duda a P1.7a, e só o pacote espera (ordem do item 18).
  **Risco 3 (termo):** se a P0 concluir que a recuperação precisa ir à IA de um jeito que o `termo@2` não cobre, vem um `termo@3`; volta
  ao Angelo antes de a P0 fechar, e a P1.4 segue sem a recuperação. **Risco 4:** a P1.7a, a P1.7b e a P1.10 mexem em
  `rotas/feedback_professor.py` e no cliente; cada PR regera o cliente e a P1.12a confere o conjunto do professor. **Risco 5 (revisto
  em 14/12):** a Meta 17 fechou; a paralela #786 segue aberta só pela conferência da escala nos FITs reais (passo manual do Theo ou do
  Angelo, só contagens, [[produto/meta-17-esforco-garmin-como-conferir]]) e **não entra no critério nem disputa ninguém** desta meta.
- **Quem:** caio-ciencia, duda-dados, rafa-app, lia-design, nina-docs, bia-qa, Theo (aceite da P0, rodada no Groq), Angelo (sim da
  rodada).
- **Fora:** **tudo o que o atleta vê** (Meta 19: cartão no Início, Conta → Resumos, o "visto", o botão "Gerar feedback da IA" de
  período, o prompt de período do atleta, o contrato completo e o fechamento da #756); o feedback mensal; plano por data; aviso por push;
  **implementar** a recuperação no pacote de período (só o **como**, P0); aluno real.

### Meta 19: o atleta vê os resumos semanal e quinzenal (atual de 15/12 a 23/12; fechada em 23/12)
> **Fechada em 23/12.** Resultado em [[produto/metas/meta-19-resumos-do-atleta]] (#837). Fechadas: #821, #822, #824, #825, #774,
> #834, #835, #836 e as achadas #868, #878, #886, #887 e #888; a #756 (guarda-chuva das Metas 18 e 19) fechou com a #825. PRs #866,
> #867, #871, #874 a #877, #879, #882, #883, #885, #889 e #890 (e, da Meta 18 na mesma sessão, #870 e #872), todos em 23/12. QA da Bia na
> #835 (PR #885, [[produto/meta-19-qa]]): `tests/test_e2e_meta19.py` com 26 testes, sem data fixa, **SQLite e Postgres**, guia seguido
> num clone limpo, sem bug de código. **Design-ok da Lia na tela viva** (comentário no PR #885), sem ajuste novo. Rodada no Groq do
> botão de período (#836): 8 chamadas, 6 aprovadas, 2 `forma_sem_verbo` no R06; o `feedback_periodo_prompt@2` (#879) e a #880 não
> rodaram no Groq. `termo@2` com a redação de 23/12 (#888, "sim para as 3"). Abertas fora do critério: #880, #873, #884 e a #786.
> Não verificados: celular, `fontScale` real e leitor de tela; vazio, erro e carregando da lista só em fixtures.
>
> Nasce da resposta **(b)** do Angelo ao item 20 de "PRECISA DO ANGELO" (14/12): a segunda metade da antiga Meta 18. Mesmo contrato (ADR
> 0019, item 6; adendo 25 da ADR 0004), sem mudança; sem termo novo (`termo@2`); só dado sintético e o do Angelo. As issues já existem
> (labels `meta-19`). **Atual desde 15/12**, com o resultado da Meta 18 (#829, [[produto/metas/meta-18-resumos-semanal-quinzenal]]):
> o lado do professor está entregue e verificado; só a rodada no Groq do rascunho de período (#828) ficou aberta, e **nenhuma issue
> desta meta depende dela**. Se o Angelo responder "não" ao item 24, a #828 roda assim que ele der os itens 23 e 15 e a #829 fecha
> depois; a Meta 19 não para.
>
> **Revisão com o resultado da Meta 18 (15/12, #829).** O que a Meta 18 ensinou e passa a valer aqui:
> - **Antes da #774 usar diálogos:** a Rafa faz a **#863** primeiro (ajuste 1 da Lia: botões do `DialogoConfirmar` empilhados com fonte
>   grande, a 360), porque a tela do atleta reusa o diálogo. Os ajustes 2 e 3 vão no mesmo PR.
> - **O termo antes do Groq e antes do ar.** A frase do `termo@2` sobre os resumos (item 23) tem de estar trocada **antes da #836**. A
>   frase da proposta "Hoje o aplicativo ainda não mostra esses resumos a você" **saiu** em 23/12/2026, com a decisão do Angelo ("sim para as 3", #888): a redação
>   da #834 entrou no PR da #888. Sem a resposta, a #836 espera e o resto segue.
> - **Teste contra a API real sem nome nem dado fixo** (#858): a integração da #774 acha o aluno e o período pela própria API.
> - **Corpo ilegível dá `400`, nunca `500`** (#856): as rotas novas do atleta (#822, #824) entram com o mesmo teste.
> - **Postgres no e2e:** a QA da 18 só rodou no SQLite. A #835 roda o e2e também no Postgres (banco vazio e próprio, nunca a 5433), por
>   causa da reserva de `uso_ia` com `FOR UPDATE`, que o botão de período também usa.
> - **Tela viva como na 18:** Expo web em contêiner `node:22` contra a API do guia, uma rota de captura por estado da spec já no PR da
>   #774, e a Lia vê a 360 com fonte a 2x (onde a 18 apertou).
> - **Guia conferido contra o último PR de código** antes da QA (quatro dos sete achados da #860 vieram de PRs que entraram junto do
>   guia).
> - **Pergunta ao Angelo na largada:** o sim da #836 depende do item 23; os itens 23, 15 (#828), 21 (F05) e 24 vão juntos agora, para que
>   as três rodadas (#828, F05 e #836) possam sair numa sessão só quando a #822 entrar.
> - **Estimativa:** a 18 foi estimada em 6 a 7 dias e o código saiu em dois; o que segurou foi a decisão. A estimativa de 4 a 5 dias
>   desta meta fica, e o risco principal passa a ser o item 23, não o tamanho.
> - **"Atleta" como primeiro nome nas fixtures** faz o rodapé do professor soar como o papel; a Lia sugere "Iara Fixture Chat A". Decisão
>   da Duda (`worker/carregar_chat`), sem issue; se mudar, as capturas da #774 já usam o nome novo.

- **Objetivo:** o aluno vê o resumo semanal e quinzenal do professor em cima e o da IA só ao tocar "Gerar feedback da IA", marcado "da
  IA", num **cartão no Início** quando há resumo novo e na lista em **Conta → Resumos**.
- **Entrega visível:** no app do atleta, o cartão do resumo no Início, Conta → Resumos e a tela de um resumo com o botão da IA; no app do
  professor, o "da IA" do período que o aluno gerou; as rotas do atleta no OpenAPI e o contrato de período completo; o guia
  `meta-19-como-rodar`.
- **Critério de pronto:**
  - "Gerar feedback da IA" de período com o prompt de período (sem exemplos do professor), `checagens_periodo@1` e uma nova tentativa;
    ao provedor **sem datas, sem a observação, sem sono, VFC e FC de repouso, sem texto de professor** (teste com o oráculo); texto
    reprovado não chega ao app nem ao banco; desatualizado quando o pacote muda; nada em log;
  - `resumo_novo`, o "visto" (com a exceção do cartão com botão) e o pedido que falhou registrado (`sem_feedback` com `tentativas = 0`
    no `429`), com teste;
  - contrato de período completo contra o adendo 25, cliente regerado, **#756 fechada** (#825);
  - telas do atleta com teste por estado, frases prontas com tamanho máximo e teste de comprimento, ligadas na API real, design-ok da
    Lia na tela rodando; e2e sem data fixa; QA num clone limpo seguindo só o guia, provedor falso, sem rede;
  - uma rodada no Groq **do botão da IA de período**, só com fixtures de período, com o sim do Angelo na hora;
  - sem termo novo: o que o botão leva à IA está dentro do `termo@2` (a Nina e o Caio conferem na QA), **com a frase dos resumos já
    trocada** (item 23) antes da #836 e sem o "ainda não mostra esses resumos a você" (saiu em 23/12/2026, #888);
  - as rotas novas do atleta com o teste do corpo ilegível (`400`, #856) e o e2e verde também no Postgres.
- **Issues** (labels `meta-19`; abertas ou movidas em 14/12; revistas em 15/12, #829):

  | Proposta | Issue | Título | Dono | Depende de |
  |---|---|---|---|---|
  | P1.8 | #821 | Prompt de período do atleta e geração do "da IA" do período (`feedback_ia_periodo`, `pacote_visto`, desatualizado, nada em log) | caio-ciencia (revisão da Duda) | P1.3, P1.4 (Meta 18) |
  | P1.9 | #822 | `POST /feedback-ia` de período (guardado sem chamar; linha `sem_feedback` com `tentativas = 0` no `429`) | caio-ciencia com duda-dados | P1.6 (Meta 18), P1.8 |
  | P1.11 | #824 | Atleta: `GET /resumos` (`itens`, `resumo_novo`), `GET` de um período, `PUT .../visto` | duda-dados | P1.6 (Meta 18), P1.8 |
  | P1.12 | #825 | Contrato de período completo (estende o teste da #833 com as rotas do atleta), cliente regerado, notas da API; **fecha a #756** | duda-dados | P1.9, P1.11, P1.12a (Meta 18) |
  | P3 | #774 | App do atleta: cartão do resumo no Início, Conta → Resumos e a tela de um resumo, na API real | rafa-app (revisão da Lia) | **#863** (diálogo, antes de reusar), P1.11 (lista, cartão, visto), P1.9 (botão da IA), P1.12 (fim); #759 (fechada) |
  | P4 | #834 | Documentação: `meta-19-como-rodar`, módulos, glossário ("resumo novo", "visto"), diário; `termo@2` conferido com o Caio | nina-docs | P1.12, P3 |
  | P5 | #835 | QA de ponta a ponta da vista do atleta (e o "da IA" do aluno na tela do professor, na API real); tela viva e design-ok | bia-qa com lia-design | P4 |
  | P6 | #836 | Rodada no Groq **do botão da IA de período**, só com fixtures, com o sim do Angelo na hora | Theo | P1.9; item 23 (frase do `termo@2`) e o sim na hora |
  | P7 | #837 | Resultado da meta e roteiro; a Meta 20 (recuperação nos resumos, lista R1 a R8) passa a atual | paulo-planejador | P5, P6 |

  **Ordem:** *Caio:* P1.8 → P1.9. *Duda:* P1.11 (depois da P1.8) → P1.12. *Rafa e Lia:* a **#863 primeiro** (meio dia, sem
  depender de ninguém); depois a #774 reata a branch `rafa/774-resumos-rascunho` à API falsa e liga na real quando a P1.11 e a P1.9 entrarem. *Theo:* P6 assim que a P1.9
  entrar e o item 23 estiver respondido, junto da #828 e do F05 (item 21) se o Angelo der o sim aos três de uma vez. **Caminho crítico:** P1.8 → P1.11 → P1.12 → P3 na API real → P4 → P5 → P7, cerca de **4 a 5 dias úteis**. **Risco:** a
  Duda espera a P1.8 no primeiro dia; ela usa o dia para revisar a P1.8 e preparar os testes da P1.11 contra as fixtures.
- **Quem:** caio-ciencia, duda-dados, rafa-app, lia-design, nina-docs, bia-qa, Theo (rodada no Groq; troca do termo com o Angelo),
  Angelo (item 23 e o sim da rodada).
- **Fora:** o feedback mensal; plano por data; aviso por push; a recuperação nos resumos (Meta 20); aluno real.

### Meta 20: sono, VFC e FC de repouso nos resumos semanal e quinzenal (atual de 23/12 a 24/12; concluída com ressalvas em 24/12)
> **Concluída com ressalvas em 24/12.** Resultado em [[produto/metas/meta-20-recuperacao-nos-resumos]] (#902). Fechadas: #892 a #899,
> #901, a #880 (P2) e as achadas #916, #917 e #924; a #900 (QA) registrada como concluída no resultado. PRs #904 a #925 (23 e 24/12), sem
> migração. QA da Bia (PR #919, [[produto/meta-20-qa]]): `tests/test_e2e_meta20.py` com 30 testes, **SQLite e Postgres**, um bug baixo
> (#917, PR #921); **design-ok da Lia na tela viva do professor** (comentário no PR #919). Rodadas no Groq: 1ª (#901, PR #915) 12 chamadas, 4 aprovadas; 2ª (#923) 11 chamadas, 6 aprovadas (botão 4 de 4,
> rascunho 2 de 4 com a nova tentativa). **Ressalvas:** as `checagens_periodo@5` e `checagens_rascunho@4` (#925) sem rodada no modelo real
> (a 3ª depende do sim do Angelo, item 26); a tela do atleta com o "da IA" que cita a recuperação e o `desatualizado` na tela não vistos;
> celular e consulta de LGPD com o Angelo. Abertas relacionadas, fora do critério: #920, #873, #884.
>
> Nasce do "sim" de princípio do Angelo (08/12, item 18 (b)) e do adendo 3 da [[decisoes/0019-feedback-escrito-pelo-professor]] (aceito
> pelo Theo em 14/12), com a lista R1 a R8. O `fatos_periodo@1` já saiu pronto para receber o bloco (`fatos_periodo@2`); o banco já tem a
> `recuperacao_dia` (**sem migração**). O `termo@2` (redação de 23/12, #888) dizia "Mais adiante o resumo também poderá incluir o
> sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período"; a P8 (#898, PR #904) a trocou por uma frase
> no presente, sem números (o conteúdo cabe: adendo 3, seção 6), antes de a recuperação ir ao pedido. **Atual desde 23/12**, com o resultado da Meta 19 (#837,
> [[produto/metas/meta-19-resumos-do-atleta]]).
>
> **Revisão com o que as Metas 18 e 19 ensinaram (23/12, #837):**
> - **O termo antes do ar, no mesmo passo.** Nas duas metas a frase do termo ficou falsa por causa de um PR de código. Aqui a troca do
>   "mais adiante poderá incluir" (P8) entra **antes** do PR que liga a recuperação ao pedido a partir do banco (P4); a P4 só entra no
>   `main` depois da P8. A resposta veio em 23/12 (item 25); a P4 ainda espera o merge da P8.
> - **A pergunta e a sessão do Groq na largada.** A 18 e a 19 esperaram 8 dias por respostas e entraram num dia de PRs. O item 25 saiu
>   e foi respondido em 23/12 ("sim para as duas"), com as duas perguntas juntas, e o Theo marca com o Angelo a sessão da rodada (P11) para quando a P7 entrar.
> - **A rodada confirma o que ficou sem Groq.** O `feedback_periodo_prompt@2` (#879) e a #880 não rodaram; a P7 sobe os prompts de
>   período de novo, e a P11 roda as versões novas (que já trazem o `@2`) e, se a P2 mudar a lista de verbos, 3 a 4 chamadas do F05 do
>   botão de treino (#873). Um sim só.
> - **Checagem antes do prompt.** A reprovação do R06 era da lista de verbos, não do modelo (#878). Antes de escrever a seção de
>   recuperação do prompt (P7), o Caio passa as frases candidatas pelas `checagens_periodo@2` em memória; a P11 guarda o trecho reprovado
>   só em memória, para ler sem gravar.
> - **Desatualizado pela noite que chega depois.** A noite sincronizada depois do fim da semana muda o pacote: o "da IA" do atleta fica
>   `desatualizado` (o `pacote_visto` já faz isso; a P4 testa com a noite chegando).
> - **Integração sem dado fixo, `400` de corpo ilegível, e2e no Postgres** (`127.0.0.1`, banco vazio e próprio), **guia conferido contra
>   o último PR de código** e **tela viva** com a Lia a 360 com fonte a 2x valem como nas Metas 18 e 19. Esta meta não cria rota nova; se
>   alguma surgir, entra com o teste do `400`.
> - **Estimativa:** cerca de **5 dias úteis**; a trilha do Caio é o caminho crítico (P1, P3, P5 e P7, mais meio dia da P2). Para
>   aliviar, a P6 (frases da tela) vai para a Duda com revisão do Caio, ao contrário da lista R1 a R8. Com o item 25 respondido, o risco
>   principal passa a ser a trilha do Caio.

- **Objetivo:** os resumos semanal e quinzenal passam a levar o sono, a VFC e a FC de repouso **do período**: a mediana das noites,
  comparada com o normal do próprio atleta (as 28 noites antes), com mínimo de noites, sem causa, sem conselho e sem julgamento. Vale para
  o rascunho do professor, o "da IA" do atleta e as frases da tela do professor.
- **Entrega visível:** na tela do professor, o cartão "Resumo do período" com uma linha por medida com dado ("Sono: 7 h 3 min por noite,
  dentro do normal."); o rascunho do professor e o "da IA" do atleta citando a recuperação do período (valor, normal, direção, contagem de
  noites), a frase fixa abaixo do mínimo e nada quando não há dado; `recuperacao_periodo@1` com nota em `docs/metricas/`;
  `fatos_periodo@2`; `checagens_periodo@2` e `checagens_rascunho@2`; prompts de período em versão nova; o `termo@2` com a frase no
  presente; o guia `meta-20-como-rodar`.
- **Critério de pronto:**
  - `recuperacao_periodo@1` pura, com oráculo à mão: os exemplos 1 a 6 do adendo 3 e as bordas (4 de 7, 8 de 14, `z` exatamente 2,0,
    número par e ímpar de noites, período antes da primeira noite gravada);
  - `fatos_periodo@2` com o bloco `recuperacao` depois de `checkins`; teste com o provedor falso que grava o pedido: **nenhuma** data, dia
    da semana, noite individual, mediana numérica, MAD, `z`, estágio do sono nem observação; pacote dentro de 3.500 (corta os tipos de
    treino, nunca a recuperação);
  - pacote a partir do banco (as 28 noites antes e as 7 ou 14 do período, pela data de acordar), sem migração, com o oráculo; a noite que
    chega depois deixa o "da IA" `desatualizado`;
  - `checagens_periodo@2` e `checagens_rascunho@2` com as sete regras da seção 4 do adendo 3, fixtures de textos bons e ruins, sem quebrar
    os textos aprovados de hoje; a decisão da **#880** registrada (ampliar ou não `VERBOS`) e aplicada;
  - frases da tela do professor até 90 caracteres, sem segunda pessoa, com teste de comprimento; prompts de período dentro de 4.000;
  - o `termo@2` com a frase da recuperação no presente **antes** de a recuperação ir ao pedido, sem `termo@3` (com a resposta do Angelo,
    item 25), conferido frase a frase pela Nina e pelo Caio contra o pedido;
  - e2e sem data fixa, verde no **SQLite e no Postgres**; QA num clone limpo seguindo só o guia, provedor falso, sem rede; design-ok da
    Lia na **tela viva** (professor com as linhas novas; atleta com o "da IA" que cita a recuperação), a 360 com fonte a 2x;
  - uma rodada no Groq só com fixtures de período com recuperação, rascunho e botão, com o sim do Angelo na hora (P11).
- **Issues** (label `meta-20`, abertas pelo Paulo em 23/12 depois do merge do PR #891; cada uma até 1 dia; a #880 foi movida para a meta como P2):

  | Proposta | Issue | O quê (lista do adendo) | Dono | Depende de |
  |---|---|---|---|---|
  | P0 | (sem issue) | Item 25 de "PRECISA DO ANGELO": **respondido em 23/12, "sim para as duas"** | Angelo | (feito) |
  | P1 | #892 | (R1) `recuperacao_periodo@1`: função pura em `app/metricas/`, nota em `docs/metricas/`, oráculo à mão com os exemplos 1 a 6 e as bordas | caio-ciencia | adendo 3 (aceito) |
  | P2 | #880 | Lista de verbos da `forma_sem_verbo`: decidir com o Theo (ampliar `VERBOS` com "há", "existe", "consta"... ou manter); registrar em [[modulos/camada-llm]]; se ampliar, nova versão da checagem de treino com frases de ausência e o oráculo revisto, sem quebrar as aprovadas | caio-ciencia (com o Theo) | (nenhuma) |
  | P3 | #893 | (R2) `fatos_periodo@2` com o bloco `recuperacao` (função pura); provedor falso: nenhum pedido leva data, dia, noite individual nem observação; tamanho do bloco medido contra os 3.500 | caio-ciencia | #892 |
  | P4 | #895 | (R5) Pacote a partir do banco: `recuperacao_dia` das 28 noites antes e das 7 ou 14 do período, sem migração; fixtures de banco com noites sintéticas; a noite que chega depois deixa o "da IA" `desatualizado` | duda-dados (revisão do Caio) | #892, #893; **entra no `main` só depois da #898** |
  | P5 | #894 | (R3) `checagens_periodo@2` e `checagens_rascunho@2` (período): as sete regras da seção 4 e as de forma e mistura da `recuperacao@1`; fixtures de textos bons e ruins com valores à mão | caio-ciencia | #893, #880 |
  | P6 | #896 | (R4) `resumo_periodo.frases` com a linha de cada medida (até 90 caracteres, sem segunda pessoa), teste de comprimento e a rota de captura da tela do professor com as linhas novas | duda-dados (revisão do Caio; captura com a Rafa) | #893 |
  | P7 | #897 | (R6) Prompts de período (rascunho e botão da IA) com a seção de recuperação, versão nova de cada um, dentro de 4.000; frases candidatas passadas nas checagens em memória antes | caio-ciencia (revisão da Duda) | #894 |
  | P8 | #898 | `termo@2`: a frase da recuperação no presente e os arquivos que mudam juntos (`consentimento.py`, [[produto/termo-2-texto]], teste de consentimento, e2e das Metas 18 e 19, glossário) | nina-docs (revisão do Caio, aceite do Theo) | (resposta do Angelo veio em 23/12) |
  | P9 | #899 | (R8, docs) Guia `meta-20-como-rodar`, notas de módulo, glossário, diário; números conferidos contra o último PR de código antes da QA | nina-docs | #895, #896, #897, #898 |
  | P10 | #900 | (R8, QA) QA de ponta a ponta: e2e da Meta 20 (SQLite e Postgres), o que vai ao provedor, o termo contra o pedido, a noite que chega depois; tela viva e design-ok | bia-qa com lia-design | #899 |
  | P11 | #901 | (R7) Rodada no Groq: fixtures de período com recuperação, rascunho e botão (versões da P7), mais 3 a 4 do F05 de treino se a P2 mudar a lista; trecho reprovado só em memória; só contagens | Theo | #897, #898 (sim do Angelo dado em 23/12) |
  | P12 | #902 | Resultado da meta e roteiro | paulo-planejador | #900, #901 |

  **Ordem:** *Caio:* P1 → P3 → P5 → P7, com a P2 no primeiro dia junto da P1 (meio dia). *Duda:* prepara as fixtures de banco enquanto a
  P1 sai, depois P4 (pronta na branch até a P8) e P6. *Nina:* P8 (#898) já, depois P9. *Theo:* a P2 com o Caio; P11 na
  sessão marcada, quando a P7 entrar. **Caminho crítico:** P1 → P3 → P5 → P7 → P9 → P10 → P12, cerca de **5 dias úteis**. **Risco 1
  (termo):** respondido em 23/12; a P4 (#895) ainda espera a P8 (#898) para o merge. **Risco 2 (tamanho do pacote):** o bloco foi
  estimado em ~500 caracteres; a P3 mede, e se estourar os 3.500 corta os tipos de treino (`tipos_omitidos`), nunca a recuperação.
  **Risco 3 (Caio):** a trilha dele tem 4,5 dias; se escorregar, a P6 e as fixtures de texto da P5 passam para a Duda.
- **Paralelas, fora do critério:** **#884** (Rafa, com a Lia: "Pergunte ao seu treino", Conversas e números grandes do Início com fonte
  grande; a Rafa não tem código nesta meta); **#873** (fecha com a P2 e a P11 se a rodada confirmar); **#786** (escala do esforço do
  Garmin nos FITs reais, item 22).
- **Quem:** caio-ciencia, duda-dados, nina-docs, bia-qa, lia-design, rafa-app (só a captura da P6 e a paralela #884), Theo (P2 com o
  Caio, aceite da P8, rodada), Angelo (item 25, respondido em 23/12).
- **Fora:** comparação com o período anterior (volta ao Angelo como mudança do pacote); estágios do sono, prontidão e outras métricas
  proprietárias do Garmin; a série das noites no pedido; o feedback mensal; plano por data; aviso por push; aluno real.

### Meta 21: checagem de forma menos heurística e limites `|z|` (atual de 24/12 a 25/12; concluída com ressalvas em 25/12)
> **Concluída com ressalvas em 25/12.** Resultado em [[produto/metas/meta-21-checagem-de-forma-e-limites]] (#939). Fechadas: #928 a
> #933, #935 a #937 e a achada #952; a #873 e a #920 fecharam com a P6 e a P4. PRs #940 a #945, #948 a #950, #953 e #954 (24 e 25/12), sem
> migração (`0024`), prompts e termo sem mudança. QA da Bia (PR #953, [[produto/meta-21-qa]]): `tests/test_e2e_meta21.py` com 54 testes, **SQLite e Postgres**,
> 9.372 casos de folga sem erro, 44 textos próprios e **um** falso reprovado novo (#952, corrigido no PR #954: `checagens_feedback@11`,
> `checagens_periodo@7`, `forma_campos@2`, corpus de 108 casos). Regressão sem Groq ([[metricas/regressao-forma]]): 1.774 mutantes, 199
> congelados. **Adiadas, abertas:** a P7 (#934) e a P11 (#938, 3ª rodada no Groq, sem o sim do Angelo). **Aberta nova:** a #951.
> **Ressalvas:** nada rodou no modelo real; o provedor falso com os textos do corpus de ponta a ponta não foi visto.
>
> Abaixo, a seção como estava no roteiro antes do fechamento (versões já com o #954).

Plano completo em [[produto/metas/meta-21-checagem-de-forma-e-limites]]. O Angelo disse "pode seguir" sem escolher (24/12); o Theo
pediu o plano da candidata que não muda produto, termo, prompt nem dado. **Ok do Angelo ao tema: item 26.** Versões vigentes hoje: `checagens_feedback@11`, `checagens_periodo@7`, `checagens_rascunho@4`, `forma_campos@2`, `linha_base@4`, `recuperacao@2`, `atencao@4`; prompts e termo **não mudaram**. A P7 (#934) foi **adiada para a meta seguinte** (a `checagens_periodo@7` de hoje veio do #954, não da P7; a `checagens_rascunho@5` não existe).
- **Objetivo:** a forma do texto da IA lida como **campos** (rótulo, medida, valor, contagem, direção, comparação) conferidos contra o
  pacote, no lugar da frase fixa palavra por palavra e da lista de verbos; e os limites `|z|` da `linha_base`, da `recuperacao` e da
  `atencao` obedecendo à regra na conta exata (#920).
- **Entrega visível:** corpus de forma escrito à mão com contagens antes e depois; adendo da ADR 0013; leitor de campos;
  `checagens_feedback@10` e as versões seguintes de `checagens_periodo` e `checagens_rascunho` (números indicativos); `linha_base@4` e
  `recuperacao@2` com o caso exato no oráculo; QA nos dois bancos.
- **Critério de pronto:** 0 falsos reprovados nas famílias de forma do corpus e nenhum falso aprovado novo; 0 textos aprovados de hoje
  que viram reprovados; prompts sem mudança; os 272 casos da #920 como na conta exata, sem migração; e2e verde no SQLite e no Postgres;
  notas e adendos com `docs-ok`; #873 e #920 fechadas. A 3ª rodada no Groq (P11) fica **fora do critério**, opcional, só com o sim na hora.
- **Quem:** caio-ciencia (P1, P2, P5, P6, P7, caminho crítico), duda-dados (P3, P4, P8), bia-qa (P9), nina-docs (P10), Theo (aceite
  dos adendos; P11 se houver o sim), paulo (#927, P12).
- **Fora:** resumo mensal (frase nova no termo), gráfico da carga, qualquer prompt novo, `fatos_periodo@3`, mudança de limite, piso ou
  janela, dado real, Groq sem o sim.
- **Issues** (label `meta-21`, abertas pelo Paulo em 24/12; cada uma até 1 dia; cerca de 5 dias úteis):

  | Proposta | Issue | O quê | Dono | Depende de |
  |---|---|---|---|---|
  | P0 | (item 26) | Ok do Angelo ao tema | Angelo | (aguarda) |
  | plano | #927 | Plano, roteiro e issues | paulo | (nenhuma) |
  | P1 | #928 | Corpus de forma à mão e contagens das versões de hoje | caio-ciencia | (nenhuma) |
  | P2 | #929 | Adendo da ADR 0013: leitura por campos | caio-ciencia (aceite do Theo) | #928 |
  | P3 | #930 | Mapa do impacto da troca de versão (#920), sem migração | duda-dados | (nenhuma) |
  | P4 | #931 | Folga no limite `|z|` (`linha_base@4`, `recuperacao@2`, `atencao`); fecha a #920 | duda-dados (revisão do Caio) | #930 |
  | P5 | #932 | Leitor de campos, puro, sem ligar | caio-ciencia | #928, #929 |
  | P6 | #933 | `forma_sem_verbo` por campos; F05; fecha a #873 | caio-ciencia | #932 |
  | P7 | #934 | **Adiada** para a meta seguinte: recuperação do período por campos | caio-ciencia | #932, #933 |
  | P8 | #935 | Regressão sem Groq | duda-dados | #933, #934 |
  | P9 | #936 | QA de ponta a ponta | bia-qa | #931, #935 |
  | P10 | #937 | Documentação | nina-docs | #931 |
  | P11 | #938 | **Opcional:** 3ª rodada no Groq | Theo com caio-ciencia | #935 e o sim do Angelo |
  | P12 | #939 | Resultado e roteiro | paulo | #936, #937 |

---

## Candidatas resolvidas (tiradas do roteiro em 23/12, #837)
Itens da lista "Candidatas sem número" que já estavam feitos ou viraram meta; o texto é o do roteiro até 23/12.
- **Hífen sem quebra no estado vazio da tela da semana-padrão** (rafa-app): feita na #303 (PR #304), paralela da Meta 8.
- **Cartão de feedback na tela rodando** (bia-qa, com a Lia): feita na #369 da Meta 10 (PR #416), no Chrome em 390 px.
- **Capturas do check-in no tema escuro e nos estados de erro:** feita na Meta 9 (#334, PR #351).
- **Sono, VFC e FC de repouso do Garmin Connect:** viraram a Meta 10 (feita). (Estado de treino, prontidão, estágios do sono, estresse e
  treinos planejados do Garmin seguem como candidata no roteiro.)
- **Feedback: gatilho depois do `PUT` do check-in** (duda-dados): saiu com a Meta 17, que acabou com o feedback automático (ADR 0019).
- **Login, contas e deploy** (duda-dados, com o Theo): virou a Meta 13 (decisão 5 da Meta 12).

Tiradas do roteiro em 25/12 (#939):
- **Checagem de forma menos heurística** (caio-ciencia): virou a Meta 21 (concluída com ressalvas). O que sobrou é a #951 e a #934,
  candidatas à Meta 22.
- **Limite `|z|` em ponto flutuante na `linha_base@3` e na `recuperacao@1`** (#920): feito na P4 da Meta 21 (PR #944; `linha_base@4`,
  `recuperacao@2`, `atencao@4`).
- **3ª rodada no Groq da Meta 20** (só a da Meta 20): juntou-se à P11 da Meta 21 (#938); segue candidata à Meta 22, com o sim do Angelo.

---

## PRECISA DO ANGELO fechados de 23/12 a 25/12 (histórico, tirado do roteiro pela #939)

> Itens que o roteiro guardava "até o fechamento da Meta 21". O texto é o do roteiro antes de 25/12. O item 26 fechou com o resultado da
> Meta 21: (a) o "pode seguir" do Angelo e a largada do Theo; (b) o sim da 3ª rodada não veio e passou ao item 27 (b) do roteiro.

**Fechados em 23/12:** o **item 23** (a frase do `termo@2` sobre os resumos da Meta 18, aceita como redação, #869, PR #870), o **item 24**
(fechar a Meta 18 com a #828 aberta: perdeu o objeto, porque a #828 rodou, PR #872, e a #829 fecha com o PR da #837), o **sim da #836**
(rodada do botão de período, PR #876: 6 de 8), o **item 15** (a #828: 6 de 8) e o **item 21** (o F05 repetido: 2 de 3, virou a #873). Também
em 23/12, o **"sim para as 3"** à redação da Meta 19 (#888, PR #890): sem `termo@3`; o professor vê o "da IA" de semana e quinzena; o
atleta sem professor fica para a consulta de LGPD.

**Respondido em 23/12, depois do resultado da Meta 19 (fechado com a Meta 20 em 24/12):** o **item 25** (Meta 20, na largada), **"sim para as duas"**: (1) a frase "Mais adiante o resumo também poderá incluir o sono..." do `termo@2` passa ao presente, como **redação**, sem `termo@3` e sem novo aceite (#898); (2) sim na hora para **uma** rodada no Groq da Meta 20, **até 12 chamadas numa sessão só** (#901), que confirma também o prompt de período e a #880.

**Fechado em 23/12:** o **item 22** (a escala do esforço do Garmin nos FITs reais, conferida pelo Theo a pedido do Angelo, só contagens:
`fora` = 0 nos dois campos; a #786 fechou).

**Item 26, como estava no roteiro em 24/12:**
- **Item 26 (novo, 24/12, resultado da Meta 20).** **Atualização de 24/12: o Angelo disse "pode seguir" sem escolher; o Theo pediu o
  plano da checagem de forma menos heurística e limites `|z|`, que está como PROPOSTA na seção "Meta 21" (#927 a #939), aguarda ok do
  Angelo.** As outras candidatas seguem valendo; se ele escolher outra, as issues `meta-21` são fechadas como "não planejado". Sem o ok, o
  Theo decide se larga a P1 (#928) e a P3 (#930), que não mudam código de produção. **(a) Escolher a Meta 21** entre as três candidatas da seção "Meta 21" acima (resumo
  mensal, checagem de forma menos heurística, gráfico da carga) ou outra. Sem a escolha, o time não abre meta nova. Nota de planejamento,
  sem recomendação fechada: a checagem de forma é a que não mexe no produto nem no termo; o resumo mensal pede uma frase nova no termo; o
  gráfico da carga não usa IA. **(b) "Sim" para a 3ª rodada no Groq da Meta 20** (até 12 chamadas numa sessão, só fixtures, só
  contagens, processo aberto para ler o reprovado só na memória): confirma as `checagens_periodo@5` e `checagens_rascunho@4` (#925). Sem
  o sim, nada trava: o rascunho reprovado vira "indisponível" e o professor escreve sem ele. Se a escolhida for a checagem de forma ou o
  mensal, a rodada pode ir junto da rodada da Meta 21 (um sim só). Na proposta, é a P11 (#938), opcional e fora do critério de pronto.

---

## PRECISA DO ANGELO até 23/12 (histórico, tirado do roteiro pela #837)

> Cópia da seção do [[produto/roadmap]] como estava no `main` antes do resultado da Meta 19. **Fechados em 23/12:** o item 15 (a #828
> rodou, PR #872), o 21 (o F05 repetido: 2 de 3, virou a #873), o 23 (frase do `termo@2` da Meta 18, #869, PR #870), o 24 (perdeu o
> objeto com a #828 feita) e o sim da #836 (PR #876); e a redação da Meta 19 ("sim para as 3", #888, PR #890). Os itens ainda abertos
> (1, 3, 4, 5, 6, 10, 11, 13, 17 no passo do Agendador, 22 e o "Em aberto") seguem no roteiro, com o mesmo número.
Bloqueios e decisões que o time não toma sozinho. O time segue planejando em volta deles.

Resolvidos na Meta 1: exportação da Garmin em `dados-teste/garmin/`, Docker instalado, conferência do resultado
real, esteira fora do gráfico (#51) e as decisões da Meta 2 (sem deploy, atleta fixo por configuração, 5 bpm na FC,
stack Expo). A chave do provedor de LLM foi entregue e está no `.env` (fora do git).
- **Histórico público:** resolvido (Angelo, 03/11).
- **Atividades do resumo sem arquivo FIT: resolvido (Angelo, 03/11).** Não faltam arquivos. Ver [[modulos/ingestao-garmin]].
- **Open-Meteo:** o Angelo indicou a API gratuita para o desenvolvimento; o plano comercial continua em aberto para produção.
- **Meta 3: resolvido (Angelo, 03/11).** Guardar o FIT localmente; sem login, só local; 10 MB; qualquer
  modalidade, só corrida na série. Registrado na [[decisoes/0006-upload-de-fit]].
- **Meta 4: resolvido (Angelo, 03/11).** Posição de início arredondada a ~1 km, sem trajeto; ao Open-Meteo só posição
  arredondada e horário; passado relendo os arquivos locais; investigação da série de tiros em paralelo; "pode criar" para
  as issues da Meta 4 e para as propostas da Meta 3 (#118, #119, #120). Registrado na [[decisoes/0007-clima-da-atividade]].

- **Decisões de 04/11: resolvidas.**
  - **Clima do histórico real:** sim, nesta ordem: primeiro o `importar_garmin` sem rede por padrão (#132, feita: clima só com `--com-clima`), depois
    `--so-posicao` (local) e então uma rodada pequena de clima. A execução é local; os números ficam só em `entregas/`.
  - **Série de tiros:** sessões com 2 tiros entram; num treino misto, os tiros de 1 km do bloco principal contam; o valor
    principal é o melhor pace de tiro e o painel de FC mostra a FC do melhor tiro; treino de transição vira um rótulo
    sugerido e corrigível (Meta 5).
  - **Detecção de esforços** antes da carga, com a renumeração das metas; corrida por distância e ciclismo por tempo.
  - **Carga (Meta 6):** o limiar vem dos dados de saúde da exportação Garmin, sem estimar; atleta sem esses dados fica
    "sem carga" com motivo; pode guardar todos os dados de saúde (só no banco local); conferir a carga com o histórico real
    localmente, com os números só em `entregas/`.
  - **"Pode criar"** para as issues das Metas 5 e 6 e para as propostas da Meta 4.

- **Decisões de 06/11: resolvidas.** Parada de 15 s ou mais na corrida (30 s no ciclismo) corta a sequência do
  treino-chave (#165, ADR 0008 item 6); "ok para todas" as recomendações do treino de transição (ADR 0009). Ver
  [[diario/2026-11-06]].

- **Decisões de 07/11 e 08/11: resolvidas.** "Sim" às sete propostas da ADR 0010; `tiros_1km@6`, mínimo de 2 tiros mantido e
  velocidade habitual do ciclismo confirmada (#243); `carga@2` (#255). Ver [[diario/2026-11-07]], [[diario/2026-11-08]] e
  [[produto/metas/meta-6-carga-treino]].
- **Decisões da conferência local da Meta 5 (#169): todas respondidas em 07/11** (#243 e o multiesporte). Nenhuma pendente.

- **Meta 7: respondida em 09/11.** As cinco perguntas da #147:
  1. abrir as issues e começar: ok (abertas #260 a #273);
  2. início frio só com "ainda aprendendo", sem valores da literatura: ok;
  3. janela de 8 semanas, mínimo de 8 treinos do mesmo tipo: ok (no adendo 2 a janela virou 12 semanas, `linha_base@2`);
  4. **mudou:** "tudo bem o app sugerir", mas o tipo de treino vem do atleta ou do treinador, apontando os tipos por dia da
     semana (ex. genérico do plano: "terça intervalado, quinta fartlek, sábado longo", natação sem tipo). Virou a
     semana-padrão da Meta 7, com a regra (`leve`/`longo` na corrida) só como reserva para dia sem plano;
  5. limite "fora do normal" proposto na ADR 0011 e trazido para aprovação: ok.

- **Meta 7, seção "A confirmar" e adendo 2 da ADR 0011: resolvidos em 09/11.** "Ok para as sete" e "ok para as quatro"
  (`linha_base@2`); a semana-padrão do Angelo foi cadastrada no banco local para a conferência (#269). Ver
  [[diario/2026-11-09]].

- **Meta 8: respondida em 09/11 ("ok para as cinco").** Abrir e começar (issues #293 a #303); 3 toques com CR-10, sensação
  em 5 níveis, atalhos com texto livre e "nada a relatar"; `carga_pse@1` por atividade, sem série diária; o Angelo abre a
  tela de check-in no celular uma vez no fim da meta (#301); a observação segue a regra dos dados de saúde da Meta 6.

- **Meta 8, "A confirmar" da ADR 0012: resolvido em 10/11 ("ok para as cinco").** Prazo de 7 dias para registrar, editar e
  apagar sem prazo; toda atividade pede check-in, menos o pai e as trocas do multiesporte, um por parte; PSE, sensação e
  observação obrigatórias; "Carga pela PSE" em UA; sem login no piloto local. ADR aceita (PR #305). Ver
  [[diario/2026-11-10]] e [[produto/metas/meta-8-check-in]].

- **Meta 9 (feedback automático por treino): respondida em 10/11.** "Ok" aos oito padrões abaixo, sem mudança; no item 6 o
  Angelo esclareceu que o feedback é **por texto**, sem áudio (o título antigo do item dava a entender áudio; o item virou "Tom do texto").
  Issues #322 a #335. Os padrões aceitos:
   1. **Abrir as issues e começar a Meta 9** com a lista P1 a P13 acima (mais a P14, pedido dele). Feito: #322 a #335.
   2. **O que vai ao provedor de LLM** (serviço externo; a chave já está no `.env`). *Padrão:* só o pacote de fatos
      (números, unidades, estados e rótulos do tipo, do clima e da carga; PSE, sensação e os atalhos marcados); **nunca** o
      texto livre da observação, nome, data real, posição ou qualquer identificador; nada disso em log.
   3. **Dado real no provedor.** *Padrão:* na Meta 9, só fixtures sintéticas vão ao provedor de verdade, numa rodada pequena e
      local; gerar o feedback dos treinos reais do Angelo fica para um "sim" explícito dele, rodado localmente, sem nada no
      repositório. **O "sim" veio em 10/11** (item abaixo, com os limites).
   4. **Custo.** *Padrão:* só o plano gratuito do provedor atual (Groq), sem cartão, com limite de chamadas por execução do
      `worker.gerar_feedback`; qualquer plano pago ou provedor novo volta para ele.
   5. **Quando o feedback aparece.** *Padrão:* só depois do check-in (o feedback usa PSE e sensação, e isso dá motivo para
      fazer o check-in); treino sem check-in mostra "Faça o check-in para ver o feedback"; editar o check-in marca o feedback
      como desatualizado e ele é refeito.
   6. **Tom do texto.** O feedback é texto escrito, sem áudio (esclarecimento do Angelo em 10/11). *Padrão:* quem fala no
      texto é o app, sem o nome do professor até existir professor de verdade (Meta 10); frases curtas, em segunda pessoa, sem
      diagnóstico, culpa, promessa nem causa afirmada; o Angelo lê os 5 exemplos sintéticos da ADR 0013 antes do código.
   7. **Atalho "dor" no feedback.** *Padrão:* o feedback automático não comenta dor além de uma frase neutra ("Você registrou
      dor neste treino."), sem conselho; alerta sensível é do professor (plano, seção 4.4) e fica para a Meta 10.
   8. **Texto reprovado nas checagens.** *Padrão:* sem feedback naquele treino, com o motivo na API ("ainda não foi possível
      gerar o feedback"), e uma nova tentativa no próximo `worker.gerar_feedback`; nenhum texto de reserva escrito por regra
      nesta meta.
- **Meta 8, o celular (#301): decidido em 10/11.** O Angelo abre a tela de check-in no celular dele (Expo Go, rede de casa,
  dado sintético) na QA da Meta 9 (#332), junto com o cartão de feedback, numa só sessão. Informação, sem decisão: o caminho
  mínimo do check-in fecha em 3 toques; com atalho ou texto são 4 (Theo, 09/11).
- **Meta 9, os dois itens novos: respondidos em 10/11 ("sim para as duas").**
  1. **P14 (#335), buscar a atividade do dia no Garmin Connect: sim.** Paralela da Meta 9, fora do critério de pronto, **só no
     piloto local e só na conta dele**; credenciais e token só no `.env` ou em pasta local fora do git; biblioteca não oficial
     (`garminconnect`), aceita como limitação do piloto; a API oficial continua sendo o caminho de produção (depende do CNPJ,
     item 1 de "Em aberto"). Nada da conta dele entra no repositório.
  2. **Feedback dos treinos reais dele no provedor de LLM: sim, explícito** (responde à decisão 3 para os treinos reais). Os
     limites continuam valendo: rodado **só localmente**, por ele ou pelo Theo; ao provedor vai só o pacote de fatos (nunca o
     texto livre da observação, nome, data real, posição ou identificador); **nada do pacote, do texto gerado ou do resultado**
     entra no repositório, em issue, PR ou log; só o plano gratuito do Groq, com limite de chamadas por execução. A QA da meta
     (#332) não muda: fixtures sintéticas e provedor falso, mais a rodada pequena com fixtures no provedor de verdade.
- **Meta 10: respondida em 12/11 ("ok para as nove").** As nove perguntas da #333 valeram com as recomendações, menos a 6: o Angelo
  não fará a sessão do celular agora e pediu a simulação no Chrome pelo Theo (#369). Lista completa em "Meta 10", "Decisões do
  Angelo". Issues #368 a #380; paralela #367, aberta a pedido dele. "A confirmar" da ADR 0014: "ok para as cinco" (12/11); recuperação
  em duas linhas (13/11, #394).

- **Meta 11 (caixa do dia do professor): respondida em 16/11 ("ok para as 10").** As dez perguntas da #380 valeram com as recomendações,
  sem mudança; na 5 (sim) entrou a P14 (#431). Issues #417 a #431. Resumo em "Meta 11", "Decisões do Angelo"; as perguntas, como foram
  feitas:
   1. **Abrir as issues e começar a Meta 11** com a lista P1 a P13 da seção "Meta 11" (paralelas #382 e #402). *Recomendação:* sim. Alternativa: uma
      meta de telas do atleta (carga, linha de base, esforços, com #213 e #237).
   2. **Login.** *Recomendação:* sem login nesta meta; o professor do piloto local é fixo por configuração, como o atleta fixo da Meta 2.
      Login, contas e controle de acesso de verdade vêm com a meta de deploy, que pede conta e serviço novos e volta para você.
   3. **Dado de outros alunos.** *Recomendação:* na Meta 11, só atletas sintéticos (fictícios, escritos à mão). Nenhum dado de outro aluno
      real até existirem o termo de consentimento, o contrato com a assessoria e a consulta de LGPD (plano, seção 8).
   4. **Consentimento no código.** *Recomendação:* atleta sem vínculo com o professor, ou com vínculo sem consentimento registrado, nunca
      aparece na caixa nem nos treinos dele (o campo já existe no banco). O texto do termo fica para a consulta jurídica.
   5. **Você na caixa, só no banco local.** *Recomendação:* sim: vincular a sua conta a um professor de teste só no banco local, para
      conferir os motivos com treinos reais, com nada no repositório (como a #379). Se "não", a meta usa só os atletas sintéticos.
   6. **Motivos de "precisa de atenção" (`atencao@1`).** *Recomendação:* quatro, todos com o que o código já calcula: treino que diverge
      da semana-padrão; treino fora do normal na linha de base; atalho "dor" marcado no check-in; treino sem check-in perto do fim do prazo
      de 7 dias. **Fora:** recuperação abaixo do normal (não é alerta, Meta 10) e treino planejado que não aconteceu (motivo de falta,
      candidata).
   7. **O que o professor vê de cada treino.** *Recomendação:* o tipo, a PSE, a sensação, os atalhos, o feedback e a observação livre do
      check-in (o aluno escreve para o professor; enquanto só houver atletas sintéticos e você, não há terceiro exposto). A observação
      continua nunca indo ao provedor de LLM. Rever na consulta de LGPD, antes do primeiro aluno real.
   8. **Confirmação em lote.** *Recomendação:* a correção do professor vence a sugestão e a semana-padrão e não é desfeita pela
      reimportação nem por versão nova da regra; confirmar sem mudar só marca o tipo como confirmado.
   9. **Fora da Meta 11.** *Recomendação:* rascunho de devolutiva, revisão de amostra do feedback, feedback com o nome do professor,
      semana-padrão por grupo e ficha completa do aluno ficam para depois (a semana-padrão por aluno basta com poucos atletas).
   10. **Celular de verdade.** Três metas seguidas com o item aberto. *Recomendação:* tirar da lista de cada meta e amarrar ao ensaio com
       professor e atletas (plano, seção 9, semana 11), que precisa do app no aparelho; até lá vale a conferência no Chrome em tamanho de
       celular e as capturas da P1. Alternativa: marcar 15 minutos (Expo Go, rede de casa, dado sintético) numa data dentro da Meta 11.

- **Meta 11, "A confirmar" da ADR 0015: resolvido em 16/11 ("ok para as 7").**

- **Meta 12 (o treino inteiro na tela do atleta): respondida em 17/11 ("ok para as seis").** As seis perguntas da #430 valeram com as
  recomendações, sem mudança; a #455 também foi respondida ("sim para as quatro"; respostas só no relatório local, vira a #462). Issues #461
  a #472 e #237. Resumo em "Meta 12", "Decisões do Angelo"; as perguntas, como foram feitas:
   1. **Abrir as issues e começar a Meta 12** com a lista P1 a P10 da seção "Meta 12" (paralelas: `atencao@2` no app, #402 e a comparação
      para a Meta 13). *Recomendação:* sim. Alternativas: login e deploy agora (pede as decisões da pergunta 5 antes) ou o agente do atleta.
   2. **`linha_base@3` antes de o atleta ver o "fora do normal".** As perguntas da #455. *Recomendação:* responder na largada; com o "sim", a P1 entra e a seção do normal usa a
      `@3`; sem resposta, a P1 e a P4 saem da meta e o atleta não vê o "fora do normal" ainda (melhor do que mostrar uma leitura que a
      conferência local já mostrou frágil).
   3. **Carga na tela do atleta.** *Recomendação:* a carga do treino e a forma do dia (condicionamento, fadiga e forma, os nomes em
      português de CTL, ATL e TSB) em números, sempre como **estimativa**, com "aprendendo" quando faltar histórico; sem gráfico da série
      nesta meta. Alternativa: só a carga do treino.
   4. **Rótulo de transição corrigível pelo atleta na tela.** *Recomendação:* sim, com a rota que já existe; a correção do atleta vence a
      sugestão (decisão de 06/11); o professor continua vendo o tipo pela caixa.
   5. **Login e deploy como Meta 13.** *Recomendação:* sim; durante a Meta 12, a Duda e o Theo preparam uma comparação de opções de
      hospedagem, login e custo mensal só com documentação e preços públicos, **sem criar conta nem gastar**. Antes de planejar a Meta 13
      ficam com você: o provedor, o teto de custo mensal, o CNPJ e a consulta de LGPD (termo de consentimento e contrato com a assessoria).
   6. **Agente do atleta passa a Meta 14.** *Recomendação:* sim: o ensaio precisa do app no ar antes de o agente valer para mais alguém.

- **Meta 12, quatro perguntas do meio da meta: respondidas em 17/11 ("ok para as quatro").** Todas com a recomendação: A, B e D como já
  estão no `main` (B até o login; com o login, só o atleta dono corrige, #500); a C virou a #510, paralela da Meta 13. Detalhes em [[produto/metas/meta-12-treino-inteiro]].
   - **A. Forma do dia em "aprendendo".** *Recomendação:* esconder CTL, ATL e TSB e mostrar só o aviso. Alternativa: os números com o selo
     "ainda aprendendo".
   - **B. Quem corrige a transição sem login.** *Recomendação:* aceitar até a Meta 13; com o login, só o atleta dono do treino corrige.
   - **C. Feedback depois de corrigir a transição.** *Recomendação:* o feedback já gerado fica `desatualizado` e é refeito, como no
     check-in editado. Não implementado; com o "sim", issue pequena (paralela da Meta 13).
   - **D. Manter a `linha_base@3` ou buscar uma regra nova.** A conferência local mostrou redução pequena do "fora do normal" (números só
     em `entregas/`). *Recomendação:* manter até haver uso real para calibrar e rever depois do ensaio. Alternativa: investigar agora.

- **Meta 13 (login e deploy do piloto): respondida em 17/11 ("ok para as nove"), menos a 6, que segue em aberto.** As perguntas 1 a 5
  e 7 a 9 valeram com a recomendação; issues #496 a #510, #472 como entrada do provedor. Resumo em "Meta 13", "Decisões do Angelo". As
  perguntas, como foram feitas (nada criado nem contratado pelo time). A comparação da #472 é a entrada das perguntas 2 a 4. "Ok para todas" vale como "sim" a cada uma.
   1. **Abrir as issues e começar a Meta 13** com a lista P1 a P13 da seção "Meta 13". *Recomendação:* sim. Alternativa: uma meta curta
      sem conta (tela da evolução com a #213, ou a série da carga) enquanto as perguntas 2 a 5 amadurecem.
   2. **Provedor e teto de custo mensal.** Você cria a conta e cadastra o pagamento; o time nunca cria. *Recomendação:* a DigitalOcean
      (já é a produção prevista no AGENTS.md), com região e preço confirmados pela #472, e um teto mensal que você define; acima do teto, o
      time para e pergunta.
   3. **Como o atleta e o professor entram.** *Recomendação:* e-mail e senha na própria API (senha com hash, sem serviço novo). Link mágico
      ou login social pedem serviço de e-mail ou conta de terceiro, e voltam para você.
   4. **Domínio e e-mail.** *Recomendação:* sem domínio próprio no piloto (o endereço do provedor basta) e sem e-mail transacional; se
      quiser domínio, é custo anual seu.
   5. **CNPJ e LGPD antes do ar.** *Recomendação:* pôr no ar só com dado sintético e o seu; a consulta de LGPD (termo de consentimento,
      contrato com a assessoria, onde ficam os dados) e o CNPJ ficam como condição para o **primeiro aluno real**, não para o deploy. O
      texto do termo no app fica provisório e marcado até a consulta.
   6. **Conta no nome de quem.** A conta do provedor na pessoa física ou no CNPJ, quando houver. *Recomendação:* decisão sua; o código não
      muda.
   7. **O seu histórico real no servidor.** *Recomendação:* sim, só depois do backup testado (P9), na região escolhida, com nada no
      repositório; se "não", o servidor tem só dado sintético e você usa o celular com eles.
   8. **Celular de verdade na QA da Meta 13.** *Recomendação:* sim: 15 minutos com o Expo Go apontando para o piloto, dado sintético
      (fecha o item amarrado ao ensaio desde a Meta 11).
   9. **Ensaio com professor e atletas reais.** *Recomendação:* fica fora da Meta 13; vira a meta seguinte, depois do "sim" da pergunta 5
      (consulta de LGPD feita).

- **Meta 14 e proposta da Meta 15: respondidas em 29/11** (comentário do Theo no PR #655).
   1. **Fechar a Meta 14 com a reconferência no Groq pendente:** **não**. A meta fica aberta até a rodada no Groq real (F01, C04, L01, R01
      e K02).
   2. **Quando rodar a reconferência:** **hoje (29/11)**, uma rodada, com o sim do Angelo na hora da chamada; roda o Theo. No repositório,
      só a contagem. Feita em 29/11: 4 de 5 (L01 falhou pela fixture); a reconferência só da L01 pede outro sim na hora.
   3. **Abrir as issues da Meta 15:** **sim** ("pode criar"). Abertas: #657 a #671, com a #607 como P2.
   4. **ADR 0018:** **aceita**; libera a migração `0021` (#659). Aceite registrado no PR #656.
   5. **Ficha do aluno e rotas de leitura do professor:** **Meta 16**.
   6. **Vários professores no Início:** **uma linha resumida** ("Carlos e mais 1…"); tocar abre a lista (#663, #665).
   7. **`termo@1` provisório até a consulta de LGPD:** **sim**; o vínculo de teste do Angelo cai e ele reconecta por código (#662).

Pendentes com o Angelo (o time segue em volta delas):
1. **Celular de verdade** (Expo Go, iOS ou Android): na QA da Meta 13 (#508, decisão 8), cerca de 15 minutos com o Expo Go apontando
   para o piloto, dado sintético, quando a QA chegar.
2. ~~Antes de gerar o feedback dos treinos reais dele: ler os termos do provedor sobre o uso dos dados para treinar modelos.~~
   **Fechada em 28/11 para o uso com o dado dele** (decisão 2 da Meta 14): o Angelo aceita o risco e usa o Groq com o dado dele no
   feedback e no chat. Para aluno real, segue valendo a consulta de LGPD (item 6).
3. **Meta 13 (pausada em 28/11), pergunta 6 (em aberto):** a conta do provedor na pessoa física ou no CNPJ. Sem recomendação do time; o código não muda.
   O time segue com P1 a P7 e a preparação local da P8 e da P9.
4. **Meta 13 (pausada em 28/11: nada vai para servidor por enquanto), criar a conta na DigitalOcean e definir o teto mensal:** depois da #472 (região e preço). Só você cria a conta e cadastra
   o pagamento; é o que libera a subida da P8 (#504). Sem a conta, a meta fecha com "login local", sem o endereço.
5. **Feedback dos treinos reais com a `linha_base@3`:** refazer localmente quando você quiser (nada no repositório).
6. **Antes do primeiro aluno real:** termo de consentimento (o do app fica provisório e marcado até lá), contrato com a assessoria,
   consulta de LGPD e CNPJ (decisões 3, 4 e 7 da Meta 11; decisão 5 da Meta 13); login e deploy na Meta 13.
7. **Devolutivas e o papel do professor: decidido em 29/11 (por treino, semanal e quinzenal, todos na Meta 16).** Nasceu da frase "o professor é quem vai gerar o
   feedback". O Angelo respondeu em 28/11:
   - **sempre existe a devolutiva automática** de cada treino com check-in (o feedback de hoje, Meta 9, ADR 0013);
   - ele quer também **devolutivas semanais e quinzenais**;
   - para o professor, **duas opções em aberto**: (1) os dois fazem devolutiva, a IA e o professor; (2) a IA aprende a persona do
     professor e passa a dar as devolutivas no estilo dele;
   - ele quer **reler a proposta original** do [[produto/plano-mvp-execucao]]: as linhas 11 e 12 (os dois canais, feedback automático e
     feedback do professor), 137 (regras de envio por canal), 172 e 173 (semanal e quinzenal na tabela da cadência) e 208 (rascunho de
     devolutiva na tela do professor).

   **Ponto para discutir, não para decidir:** a opção (2) esbarra na regra da linha 137 do plano (as mensagens em nome do professor só
   saem com a aprovação dele; só o feedback automático e as respostas do agente vão direto ao aluno, porque se baseiam em fatos calculados)
   e no princípio de que **o modelo nunca fala em nome do professor sem aprovação**. Uma IA "no estilo do professor" enviando sozinha
   seria uma mensagem em nome dele; caberia discutir se ela vai assinada como automática, se passa pela aprovação dele ou se a regra muda.
   Também é preciso lembrar que o semanal do plano compara com o planejado, que hoje vem só da semana-padrão.

   **Decidido em 29/11 para o feedback por treino** (detalhe na seção "Meta 16"): o professor escreve; a IA aprende com os últimos
   feedbacks dele como exemplos no pedido, sem treinar modelo; o rascunho da IA só sai revisado e enviado pelo professor, no nome dele; o
   aluno vê o do professor em cima e o da IA só ao tocar "Gerar feedback da IA", marcado "da IA". Isso responde ao ponto da linha 137:
   nada sai em nome do professor sem o toque dele. **Acaba o feedback automático por check-in** da ADR 0013 (ADR nova na Meta 16). Até a
   Meta 16, o feedback automático segue como está. **Semanal e quinzenal (29/11):** mesma regra do feedback por treino, também na Meta 16.
8. ~~Pergunta aberta (Meta 14): a observação livre do check-in no chat.~~ **Respondida em 28/11** (ADR 0017, item 6): ela **pode** ir ao
   Groq no chat; no feedback automático continua fora. O `termo@1` (Meta 15) precisa dizer isso.
9. ~~Reconferência no Groq com o `prompt_chat@3` (Meta 14).~~ **Feita em 29/11:** a L01 passou com o `prompt_chat@4` (#672, PR #674),
   depois da correção da fixture; a Meta 14 fechou.
10. **Meta 15, banco local para a `0021`** (passo 10 de [[produto/meta-15-como-rodar]]): o seu banco está na `0020`; o Theo não mexeu
    nele. Na volta: `git pull` na `main`, `alembic upgrade head` e reiniciar a API e o Expo nas suas portas.
11. **Meta 15, reconectar o vínculo de teste por código** (também passo 10): com o `termo@1`, o vínculo antigo caiu para "sem
    consentimento"; gere um código como professor e aceite como atleta. Até lá, o professor de teste não vê os seus treinos.
12. ~~Meta 16, aprovar a proposta.~~ **Respondida em 29/11** (comentário do Theo no PR #699): 1A (dividir em Meta 16, leitura e chat do
    professor, e Meta 17, feedback do professor, semanal e quinzenal), 2A (feedbacks automáticos antigos só no toque, worker para, botão
    também sem professor), 3B (10 últimos feedbacks do professor, de qualquer tipo, sem os de alunos desconectados), 4A (semana fechada
    de segunda a domingo; quinzena = duas semanas fechadas) e 5A (rodada no Groq no fim, só fixtures, com o sim na hora). Detalhe nas
    seções "Meta 16" ([[produto/roadmap-arquivo]]) e "Meta 17". Issues da Meta 16 abertas em 29/11 (#700 a #713); **Meta 16 fechada em
    04/12** ([[produto/metas/meta-16-leitura-do-professor]]), com a rodada no Groq (#712) feita com o sim dele. Issues da Meta 17 abertas em 07/12 (#752 a #764).
13. **Meta 17, `termo@2` com novo aceite (decidido em 30/11):** a P9 entrou (PR #785): o vínculo de teste dele cai para "sem
    consentimento" até ele aceitar o `@2` localmente (junto do passo 10 da Meta 15, ainda pendente, itens 10 e 11). Para aluno real, segue
    a consulta de LGPD (item 6), agora sobre o `@2`, com as duas observações do Caio no adendo 3 da ADR 0019 (o rascunho de um resumo
    pedido pelo professor; o atleta sem professor, que não aceita termo nenhum).
14. ~~Meta 17, só se a semana apertar: levar o semanal e o quinzenal para uma Meta 18.~~ **Respondida em 07/12 ("sim" à recomendação,
    registrada pelo Theo):** os resumos semanal e quinzenal saem da Meta 17 e vão para a **Meta 18** (#756, #773 e #774); a Meta 17 fecha
    com o feedback do professor por treino, o rascunho da IA, o botão da IA e o `termo@2`. O contrato (ADR 0019 e adendo 25 da ADR 0004)
    não muda.
15. ~~Meta 17, rodada no Groq (resposta 5A).~~ **Feita em 14/12** com o sim dele (#763, PR #845): 12 chamadas, 11 aprovadas, 1
    reprovada no caso de dor do botão (a repetição é o item 21). Os resumos ganham a sua rodada na Meta 18, com outro sim na hora (desde 14/12, item 20: **duas**
    rodadas, a do rascunho de período na Meta 18, #828, e a do botão da IA de período na Meta 19, #836, cada uma com o seu sim). **A #828
    ainda não rodou (15/12):** espera antes o item 23 (a frase do `termo@2`).
16. ~~Meta 17, o `termo@2` e os resumos.~~ **Respondida em 07/12 (resposta (a), registrada pelo Theo):** o `termo@2` **já fala dos
    resumos** semanal e quinzenal (item 3 de "Consequências" da ADR 0019), com **um aceite só**, sem `termo@3`. A pergunta era: com os
    resumos na Meta 18, (a) o `@2` já descreve os resumos, ou (b) sai sem eles e a Meta 18 traz um `termo@3` com mais um aceite.
    **Proposta do Theo para a Nina** (na #760): o texto diz que os resumos **ainda vão chegar**, para não prometer o que ainda não existe.
    **Atualizado em 08/12 (item 18):** com o "sim" de princípio, o `@2` diz que os resumos levam também sono, VFC e FC de repouso, em
    vez de "sem sono", e que ainda vão chegar; antes de a Nina fechar o texto, o Caio ajusta por adendo o que a ADR 0019 diz do período
    (Risco 5 da Meta 17). Continua um aceite só, sem `termo@3`.
17. ~~Busca diária automática do Garmin.~~ **Respondida em 07/12:** "Sim, aprovo e pode entrar paralelo na meta 17". Aprova a busca
    agendada de treinos e recuperação com a sua conta Garmin (login e token só na sua máquina, fora do git, rodando sem você presente),
    como **paralela da Meta 17**, fora do critério de pronto (G1 #778 e G2 #783, as duas fechadas). Os limites da #335 continuam:
    biblioteca não oficial, só no piloto local e só na sua conta; nada dela no repositório. **Seu passo depois da G2:** cadastrar a tarefa
    no Agendador de Tarefas seguindo o guia.
18. ~~Sono, VFC e FC de repouso nos resumos semanal e quinzenal (P0 da Meta 18).~~ (a) ~~Aceita a decisão, sem código, antes da
    #756?~~ **"Aceito" em 07/12**, na Meta 18. (b) ~~Inclui ou não a recuperação nos resumos?~~ **"Sim" de princípio em 08/12**
    (registrado pelo Theo na #760). A P0 da Meta 18 decide **como** entram (medidas, mínimo de noites, comparação, frases), não **se**; a
    implementação fica numa meta depois da 18. O `termo@2` (#760) já diz isso, em vez de "sem sono", avisando que os resumos ainda vão
    chegar; antes, o Caio ajusta por adendo o que a ADR 0019 diz do período (Risco 5 da Meta 17). Se a P0 pedir algo que o `@2` não
    cobre, volta para você antes de fechar (seria `termo@3`).
19. ~~Esforço percebido e sensação do Garmin no check-in (#786): quando entra.~~ **Respondida em 14/12** (ordem direta sua na sessão
    de 14/12, registrada pelo Paulo no PR #788): **entra na Meta 17, paralela**, sem esperar a Meta 18 (a recomendação era depois da
    Meta 18). Fica fora do critério de pronto e do caminho crítico da Meta 17, com critério próprio (seção "Meta 17" do
    [[produto/roadmap-arquivo]], P14 a P18); o
    resultado da Meta 17 (#764) fecha sem ela, e ela segue como paralela até acabar, fora do critério da Meta 18. A P14 (decisão sem
    código, **#789**) foi decidida no adendo 2 da ADR 0012 (PR #790) e aceita pelo Theo em 14/12; a P15 a P18 foram abertas em 14/12 como #791 a #795 (a P15b **não abre**: você decidiu em 14/12/2026 que o esforço do relógio vale só quando o FIT trouxer, e que sem ele o atleta preenche no check-in). Enquanto a busca for o piloto local da #335
    (biblioteca não oficial), a sugestão só existe para a sua conta; para alunos, depende da API oficial (item 1 de "Em aberto"). A P14 concluiu que o `termo@2` e a exclusão da conta cobrem esse dado de saúde vindo do Garmin, então **nada mais bloqueia
    você**; só volta para você se isso mudar, e aí o código não abre antes da sua resposta. O que o time decide sem você: onde guardar (Theo), a conversão das escalas e a
    prioridade sobre a `pse_sugerida` (Caio, na P14). **Em 14/12, a P15.1 a P18 fecharam** (PRs #799, #803, #808, #809 e #811, com
    design-ok da Lia); a #786 segue aberta só pela conferência da escala nos FITs reais (item 22).
20. ~~Meta 18 passa de 1 semana: manter uma meta só ou dividir?~~ **Respondida em 14/12/2026: opção (b), dividir** (registrada pelo
    Paulo no PR da divisão, "Refs #756"). **Meta 18** = o professor escreve o feedback de semana e quinzena, com rascunho da IA (#812 a
    #820, #823, a nova #833, #773 e #826 a #829); **Meta 19** = o atleta vê os resumos (cartão no Início, Conta → Resumos, o "visto" e o
    botão "Gerar feedback da IA" de período: #821, #822, #824, #825, #774 e as novas #834 a #837). A #756 fica como guarda-chuva das
    duas e fecha com a #825. Consequências: **duas rodadas no Groq** (#828, do rascunho de período, e #836, do botão de período), **cada
    uma com o seu sim na hora da chamada**, só com fixtures sintéticas; duas QAs (#827 e #835), dois guias (`meta-18-como-rodar` e
    `meta-19-como-rodar`) e dois resultados de meta (#829 e #837). O atleta só vê o resumo do professor na Meta 19. A pergunta era: (a)
    uma meta só, de cerca de 2 semanas, ou (b) dividir; a recomendação era (b). Detalhe da fronteira nas seções "Meta 18" (no [[produto/roadmap-arquivo]]) e "Meta 19".
21. **Repetir só o caso de dor do botão no Groq (resultado da Meta 17, #764):** na rodada da Meta 17, a única reprovação foi o F05 do
    botão (`forma_sem_verbo`, 1 em 6), o mesmo tipo das rodadas #403 e #405; com uma ocorrência e sem o texto guardado, não dá para dizer
    se é o prompt ou o modelo. **Pergunta:** dá o sim na hora para 3 a 4 chamadas só do F05 (fixture sintética)? *Recomendação:* sim,
    junto da rodada da Meta 18 (#828), para não pedir dois momentos. Se reprovar de novo, a mudança é de redação do prompt e fica com o
    Theo. **Sem resposta, nada trava:** o botão trata a reprovação como `texto_reprovado` (sem texto, nova tentativa a pedido do aluno).
22. **Conferir a escala do esforço do Garmin nos FITs reais (#786):** passo manual, na sua máquina ou na do Theo, seguindo
    [[produto/meta-17-esforco-garmin-como-conferir]]; o comando imprime **só contagens** (`distintos` e `fora` por campo) e só esses
    números vão para a #795 ou o diário, sem valores nem nomes de arquivo. É o que falta para fechar a #786. Se `fora` passar de zero, a
    regra sobe para `esforco_garmin@2` por nova decisão do Theo. **Sem a conferência, nada trava:** valor fora da escala não vira
    sugestão e o check-in fica o de sempre.
23. **A frase do `termo@2` sobre os resumos e as 3 decisões da proposta (resultado da Meta 18, #829):** o `@2` diz que os resumos "ainda
    não existem e nada deles é enviado hoje", e o rascunho de período já existe (achado 1 da QA #827). O Caio conferiu que o conteúdo
    que vai à IA **cabe** no `@2`; é a frase que ficou falsa. A redação recomendada e a lista de arquivos que mudam juntos estão em
    [[produto/termo-2-texto]], "Proposta de redação da Meta 18". **Perguntas:** (1) aceita a troca como **redação**, sem `termo@3`?
    *Recomendação:* sim (Caio e Paulo). (2) Para a recuperação, "**mais adiante** o resumo também poderá incluir" (recomendação do Caio,
    separa o que vai hoje do que poderá ir) ou o "pode incluir" de hoje? *Recomendação:* "mais adiante poderá incluir". (3) A modalidade e
    o tipo do treino que acompanham cada exemplo **entram** no texto do termo, numa linha do item "Feedback do professor como exemplo",
    ou ficam de fora de forma explícita? *Recomendação do Paulo:* entram; é pouco e o termo passa a dizer tudo o que vai. **Precisa sair
    antes da #828 e de qualquer professor real.** Com o sim, o texto muda num PR à parte (Nina, revisão do Caio, aceite do Theo); a frase
    "Hoje o aplicativo ainda não mostra esses resumos a você" saiu em 23/12/2026, com a Meta 19 no ar (#888). **Sem resposta:** nada sai ao Groq
    com o rascunho de período (sem chave, ele responde `provedor_nao_configurado`); a #828 e a #836 esperam; o código da Meta 19 segue.
24. **Fechar a Meta 18 com a #828 aberta? (resultado da Meta 18, #829)** O lado do professor está entregue e verificado (QA da Bia sem
    bug de código, 31 e2e, design-ok da Lia na tela viva com 3 ajustes, #863); só falta a rodada no Groq, que espera os itens 23 e 15.
    Na Meta 14 a resposta para o caso parecido foi "não" (a meta ficou aberta até o Groq). **Pergunta:** (a) fechar a Meta 18 agora, com
    a #828 como paralela da Meta 19 e rodando na mesma sessão da #836 e do F05 (item 21), com um sim só; ou (b) manter a Meta 18 aberta
    até a #828. *Recomendação:* (a), porque a #828 depende de uma decisão sua e não de trabalho do time. **Até a resposta:** a #829 fica
    aberta (o PR do resultado entrou com "Refs #829"), a Meta 18 aparece como "entregue, com a #828 aberta" e a Meta 19 já é a atual
    (nenhuma issue dela depende da #828). Com (b), nada muda no trabalho; só a #829 espera a #828.

Em aberto:
1. **Próximas metas, sem pressa:** CNPJ e pedido da API da Garmin; pedido da API do TrainingPeaks com a assessoria;
   plano comercial do Open-Meteo para produção; limite de tamanho do upload no proxy, obrigatório na meta de deploy.
