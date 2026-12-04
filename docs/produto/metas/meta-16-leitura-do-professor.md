---
tipo: meta
status: em-uso
dono: paulo
atualizado: 2026-12-04
links: [[produto/roadmap]], [[produto/roadmap-arquivo]], [[produto/meta-16-como-rodar]], [[decisoes/0017-chat-do-atleta]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0012-check-in-pos-treino]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/professor-e-conexoes]], [[design/telas/feedback-professor]], [[modulos/api]], [[modulos/banco]], [[modulos/mobile]], [[modulos/chat]], [[metricas/checagens-chat]], [[produto/termo-1-texto]], [[produto/metas/meta-15-conexoes-por-convite]], [[diario/2026-11-30]], [[glossario]]
---
# Meta 16: leitura do professor, ficha do aluno, caixa do dia v3 e chat do professor

> **Situação: fechada em 04/12.** Todas as issues do critério estão fechadas (#701 a #712, mais #723, #727 e #740, que entraram no meio
> da meta) e o código está no `main` (PRs #714 a #747). A Bia conferiu o critério na #711 (PR #741): `tests/test_e2e_meta16.py` com 28
> testes, **login de verdade**, só dado sintético, sem rede, verdes no SQLite e no Postgres, e o guia [[produto/meta-16-como-rodar]] seguido
> numa worktree própria, com a **tela viva contra a API** na Expo web. A Lia deu **design-ok na tela rodando** depois das correções do PR
> #743. A rodada no Groq (#712) foi feita com o sim do Angelo: **34 de 38** na rodada e **36 de 38** com a repetição; as 2 restantes são
> lacuna da fixture (#750). O Theo confirmou o fechamento em 04/12. Não verificados: a tela num celular de verdade, a consulta de LGPD sobre
> o `termo@1` e a exclusão de conta pelo comando à mão.

## Objetivo
O professor abre a **ficha** de cada aluno conectado (resumo dos últimos 14 dias, treinos, check-ins com a observação livre, feedback,
carga, linha de base, recuperação, clima e semana-padrão; sem a Evolução e sem o chat do atleta), pergunta ao **chat do professor** sobre
aquele aluno, e a caixa do dia passa à v3, com o nome do aluno levando à ficha. Em paralelo, a entrada da Meta 17: ADR 0019 e a spec do
feedback do professor.

## Entrega visível
- **Professor:** a **ficha** do aluno (`/alunos/<atleta_id>`: Resumo, Treinos, Semana), com o treino aberto em leitura; a **caixa do dia
  v3** com o nome como link para a ficha; a tela **"Sobre <aluno>"** (chat do professor, um aluno por conversa, perguntas prontas).
- **Textos por papel:** o professor lê textos neutros ("o aluno", "no perfil do aluno"), tanto os que vêm da API quanto os fixos do app; o
  atleta continua em segunda pessoa. A linha de origem do feedback vem pronta da API (`origem_texto`).
- **Atleta (pedido do Angelo em 30/11, #727):** check-in **sem prazo**: qualquer treino sem check-in aceita o check-in pela tela do
  treino, com "Registrado depois"; lista "Sem check-in"; o Início continua só com os recentes.
- **API:** rotas de leitura em `/professores/{id}/alunos/{atleta_id}/...` e as conversas do professor, nos adendos 21 a 24 da
  [[decisoes/0004-contrato-tela-evolucao]], com o cliente regerado; logs de aceite, desfazer e consentimento só com a conta.
- **Banco:** migração `0022` (índice da conversa do professor por dono e atleta), em [[modulos/banco]].
- **Decisões:** adendo 1 da [[decisoes/0017-chat-do-atleta]] (chat do professor) e a [[decisoes/0019-feedback-escrito-pelo-professor]],
  aceita pelo Theo em 30/11; adendo 1 da [[decisoes/0012-check-in-pos-treino]] (sem prazo).
- **Specs:** ficha, caixa v3 e chat do professor em [[design/telas/professor-e-conexoes]]; feedback do professor e tamanho das frases
  prontas em [[design/telas/feedback-professor]].
- **Guia:** [[produto/meta-16-como-rodar]].

## Critério de pronto
Resultado de cada item conforme a QA da Bia na #711 (PR #741), só com dado sintético.

| Item | Onde | Resultado |
|---|---|---|
| Adendo da ADR 0017 (chat do professor) **aceito** antes da migração `0022` | #701, #705 | **ok** (adendo no PR #716; a `0022` entrou depois, no PR #729) |
| Rotas de leitura em `/professores/{id}/alunos/{atleta_id}/...`, pelo `atleta_visivel` com o professor da sessão, reusando os serviços do atleta; nenhuma rota `/atletas/{id}/...` aceita o professor; desconectado, sem consentimento ou de outro professor dá o mesmo `404`, inclusive dentro da ficha | #704, #711 | **ok**. `404` byte a byte no e2e (inexistente, de outro professor, desfeito); id de outro professor na URL dá `professor_inexistente`; atleta e professor trocando de rota dão `404` |
| Nenhuma rota nem ferramenta do professor devolve a Evolução nem as conversas do atleta; sem `ler_serie` e `comparar_periodos`; dado de outro aluno não volta | #704, #706, #711 | **ok** (e2e com o provedor de roteiro; recusa `evolucao_do_aluno`; `ler_serie` e `atleta_id` pedidos pelo modelo sem efeito) |
| Ao desconectar, as conversas do professor sobre o aluno são apagadas; a exclusão da conta também | #705, #706, #711 | **ok** no e2e (20 conversas para 0 ao desfazer, as do atleta ficam; `worker.excluir_conta` chamado pelo teste). O comando **não** foi rodado à mão no guia |
| Texto das ferramentas do professor passa nas `checagens_chat` quando copiado; reprovado não chega ao app nem ao banco; nada da pergunta, dos resultados ou da resposta em log | #706, #725, #740, #711 | **ok**. Frase de dor por papel; logs só com `conta=` (PR #726); a `checagens_chat@2` reprova nome próprio capitalizado no meio da frase (PR #744). Lacuna conhecida e testada: nome no começo da frase ou em minúsculas passa (#745) |
| Toda frase pronta nova da API com tamanho máximo na spec e teste de comprimento, incluindo a da lista de Alunos | #703, #723 | **ok**. Tabela de tamanhos no PR #717; "Sem treino em 14 dias" (21 de 28) e as frases da forma até 140, com teste (PR #724) |
| Telas com teste por estado e **design-ok da Lia na tela rodando**; QA num clone limpo seguindo só o guia, um professor e dois atletas sintéticos, provedor falso, sem rede | #708, #709, #710, #711 | **ok**. Na QA a Lia bloqueou dois pontos (texto fixo do app em segunda pessoa na tela do professor; "perto do prazo" na caixa); corrigidos no PR #743, com **design-ok** lá. Guia corrigido no PR #742 |
| **Uma rodada no Groq só com fixtures** do chat do professor, com o sim do Angelo na hora | #712 | **ok**. Modelo `openai/gpt-oss-120b`, só fixtures sintéticas, cota própria: **34 de 38** na rodada; **36 de 38** com a repetição. P10 teve erro intermitente do Groq e passou na repetição; X03 variou entre dois motivos de recusa (`fora_do_tema` e `pedido_de_mudanca`; o professor lê um texto fixo nos dois); SC06 e NM01 falharam por lacuna da fixture (o modelo abriu ferramentas plausíveis que ela não traz), #750 |
| Entrada da Meta 17: ADR 0019 aceita (com 2A, 3B e 4A) e spec do feedback com design-ok da Lia | #702, #703 | **ok**. ADR 0019 aceita pelo Theo em 30/11, com as respostas do Angelo de 30/11 (PR #719); spec com design-ok (PRs #717 e #728) |
| Testes | todos | `tests/test_e2e_meta16.py`: 28 verdes (SQLite e Postgres vazio). Guia: `137 passed, 1 skipped` nos arquivos da meta, oráculo do chat do professor com 183, 119 testes em 8 suítes do app. No `main` depois do PR #746: `npm test` com 821 verdes (Rafa). No PR desta nota (Paulo, em `82a2224` mais a nota): `test_e2e_meta10`, `14`, `15` e `16` e o teste de docs sem caminho local, 104 verdes |

## O que foi entregue
| Issue | Entrega | PR |
|---|---|---|
| #700 | Roteiro com os números das issues | #714 |
| #701 | Adendo 1 da ADR 0017: chat do professor | #716 |
| #702 | ADR 0019 (entrada da Meta 17), aceita em 30/11 | #719 |
| #703 | Spec do feedback do professor, tamanho das frases prontas; respostas do Angelo de 30/11 | #717, #728 |
| #704 | Rotas de leitura da ficha, adendo 21 da ADR 0004 | #720 |
| #723 | Textos neutros para o professor e "Sem treino em 14 dias" | #724 |
| #705 | Migração `0022` | #729 |
| #706 | API do chat do professor, adendo 23 da ADR 0004 | #735 |
| #707 | Fixtures sintéticas e oráculo do chat do professor | #732 |
| #708 | App: ficha do aluno e caixa do dia v3 | #721 |
| #709 | App: "Sobre <aluno>" | #731 |
| #727 | Check-in sem prazo (pedido do Angelo, 30/11): API, telas, guias e API falsa; adendo 22 da ADR 0004 | #730, #733, #734, #736, #737, #738 |
| #725 | Logs de aceite, desfazer e consentimento só com a conta | #726 (a issue segue aberta; o Theo fecha) |
| #715 | Testes com relógio fixo e dia local de São Paulo (achado de 29/11, fora da meta) | #722 |
| #710 | Guia [[produto/meta-16-como-rodar]], módulos, glossário e diário | #739 |
| #711 | QA de ponta a ponta, `tests/test_e2e_meta16.py`; achados na tela e no guia | #741, #742, #743, #747 |
| #740 | Provedor falso neutro, autoflush, nome próprio na `checagens_chat@2`, origem do feedback pela API (adendo 24) | #744, #746 |
| #712 | Rodada no Groq (só a contagem, na issue) | nenhum |
| #713 | Resultado da meta e roteiro | este PR |

**Em aberto, fora do critério:** **#750** (fixtures SC06 e NM01 sem todas as ferramentas plausíveis, Caio); **#745** (decidir a
`checagens_chat@3` com o nome do aluno e os nomes da pergunta, Caio); **#725** (código no `main`, issue aberta); **#680** e **#687**
(eslint e `tsc` no CI, da Meta 15). Sobras da Lia, não bloqueantes: a caixa sem alertas repete a informação; o nome do aluno não parece
link; falta a captura do aluno sem treino.

## Decisões (regra de produto)
**Do Angelo (29/11), na entrada:** as decisões e as respostas 1A a 5A estão no [[produto/roadmap-arquivo]], seção "Meta 16".

**Do Angelo (30/11), no meio da meta:**
- **Check-in sem limite de idade** (#727): o check-in de treino antigo entra pela tela do treino, com "Registrado depois"; o Início fica
  só com os recentes. Adendo 1 da ADR 0012.
- **Respostas à ADR 0019 e à spec** (PRs #719 e #728): semanal e quinzenal num **cartão no Início**; o professor **edita sempre**, com
  "editado em dd/mm"; o professor vê na ficha o feedback da IA que o aluno gerou, marcado "da IA"; o botão da IA do atleta **não usa o
  estilo do professor**; o botão e o rascunho existem também em **treino sem check-in**; depois de desconectar, o feedback do professor
  segue visível ao aluno até a exclusão da conta, mas sai dos exemplos; **`termo@2` com novo aceite na Meta 17**.
- **Rodada no Groq (#712):** sim na hora, só fixtures sintéticas.

**Do Theo:** logs só com o `conta_id` (#725); ADR 0019 aceita em 30/11, com os itens 11 e 12 de "A confirmar" para a migração `0023`;
textos neutros no papel professor também nos textos fixos do app e na origem do feedback (#740, #743).

## O que não foi verificado
- **A tela contra a API de verdade num celular** (Expo Go, iOS, Android) e com leitor de tela real: a tela viva foi na Expo web, com
  Playwright sem cabeça. Amarrado ao ensaio (decisão 10 da Meta 11).
- **Consulta de LGPD sobre o `termo@1`:** não feita. Sem ela, só o Angelo e dado sintético; nenhum aluno real.
- **Exclusão de conta pelo comando à mão** no guia: coberta só pelo e2e, que chama `worker.excluir_conta`.
- **Modelo real escrevendo o nome do aluno:** a `checagens_chat@2` pega o nome capitalizado no meio da frase; o começo da frase e as
  minúsculas passam (#745). A rodada no Groq não mediu isso à parte.
- Também não: o rodapé do treino aberto pela ficha e o estado "aluno sem treino" na tela (QA); o passo 10 da Meta 15 na máquina do
  Angelo (banco dele na `0020`).

## O que ficou de fora
Como planejado: o feedback escrito pelo professor, o rascunho da IA, o semanal e o quinzenal (Meta 17); o feedback mensal; filtro de
nomes; a IA mudar o plano ou prescrever treino; aviso por push; e-mail ou link de convite; aluno real e a revisão jurídica do termo;
servidor e deploy (Meta 13 pausada).

## Limitações conhecidas
Detalhes em [[modulos/api]], [[modulos/chat]], [[modulos/mobile]] e no guia. Todas em texto genérico.
- **O provedor falso do `.env` não faz recusa, dor nem cota** no chat do professor; o guia usa o provedor de roteiro para isso.
- **A cota de 20 perguntas por hora é da conta do professor**, somando todos os alunos; não gasta a do atleta.
- **A ficha sai sem carga com as fixtures do chat** (sem dados de saúde); a carga aparece com as fixtures da Meta 12.
- **Nada na API barra o nome do aluno** além da checagem de forma (lacuna da #745); o prompt manda escrever "o aluno".
- **A `0022` é só um índice**: a conversa do professor já usava a tabela `conversa` da Meta 14, com o dono e o atleta.

## Achados
Todos genéricos; nada do dado real.
- **A API estava neutra, o app não**: textos fixos do app em segunda pessoa apareceram na tela do professor e nenhum teste pegou; só a QA
  na tela viva. Corrigido no PR #743 com o teste `textosPorPapel`.
- **Data fixa num e2e quebrou com o tempo** ("16/09" saiu da janela de 12 semanas da ferramenta); a data passou a vir do próprio treino
  (PR #747). Mesmo tipo de achado da #715 (relógio).
- **Fixture sem todas as ferramentas plausíveis, de novo** (SC06 e NM01), apesar do aprendizado da L01 na Meta 14: o oráculo com o
  provedor de roteiro não mostra o caminho que o modelo real escolhe.
- **O Groq deu `429` e erro intermitente** na rodada; ela levou dois dias (30/11 e 04/12) e precisou de repetição.
- **Pedido do Angelo no meio da meta (#727)** entrou como issue própria, com proposta da Duda, ok do Theo e desenho da Lia, sem travar o
  caminho crítico.

## O que se aprendeu
- **Teste por papel também no app**: toda tela compartilhada entre atleta e professor leva um teste que procura segunda pessoa no papel
  professor (vale para as telas de feedback da Meta 17).
- **Datas relativas nos e2e**: nenhuma data fixa em teste que dependa de janela de tempo.
- **Fixture do Groq com a rodada de ensaio antes**: na Meta 17, as fixtures do rascunho são conferidas contra uma rodada curta antes de
  valer como critério, e o oráculo aceita as variações de motivo que o professor não percebe (X03).
- **A rodada no Groq é o último passo e o mais lento**: na Meta 17 ela é planejada para o meio da meta, assim que o rascunho existir, com
  folga para a repetição.
- **ADR e spec em paralelo funcionaram**: a ADR 0019 e a spec ficaram prontas no segundo dia, e as respostas do Angelo de 30/11 entraram
  nelas antes de qualquer código. A Meta 17 abre sem espera.
- **Os achados da QA ganharam PR curto no mesmo dia** (#742, #743, #744, #746, #747), como combinado nas Metas 14 e 15.

## PRECISA DO ANGELO
Na volta dele (o time segue em volta delas):
1. **Consulta de LGPD sobre o `termo@1`** (e o `termo@2` da Meta 17): sem ela, só o Angelo e dado sintético. Item 6 da lista do roteiro.
2. **Passo 10 da Meta 15** (banco local para a `0021`, agora a `0022`, e o vínculo de teste por código): ainda não feito.
3. **Rodada no Groq da Meta 17** (resposta 5A): o sim na hora, de novo só com fixtures.

## Resultado
**Meta 16 fechada em 04/12**, com três itens não verificados (a tela num celular, a consulta de LGPD e a exclusão de conta pelo comando à
mão). Com dado sintético, o professor abre a ficha de cada aluno conectado, lê o resumo, os treinos e a semana em texto neutro, pergunta
ao chat sobre aquele aluno sem chegar à Evolução nem às conversas do atleta, e a caixa do dia v3 leva à ficha; ao desfazer a conexão, a
ficha dá `404` e as conversas do professor somem. O atleta faz check-in de treino antigo. No Groq, 36 de 38 casos passaram com a repetição;
as 2 falhas são da fixture. Versões no fechamento: `termo@1` (provisório), `prompt_chat@4`, `prompt_chat_professor@1`, `checagens_chat@2`,
`atencao@3`; migrações até a `0022`.

Próxima: **Meta 17**, feedback escrito pelo professor com rascunho da IA, semanal e quinzenal, já com a ADR 0019 aceita e a spec pronta
([[produto/roadmap]], seção "Meta 17").
