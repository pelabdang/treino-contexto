---
tipo: guia
status: em-uso
dono: bia
atualizado: 2026-12-15
links: [[produto/meta-18-como-rodar]], [[produto/qa-meta-17]], [[produto/roadmap]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/feedback-professor]], [[produto/termo-2-texto]], [[metricas/fatos-periodo]], [[metricas/checagens-rascunho]], [[modulos/api]], [[modulos/mobile]], [[glossario]]
---
# QA da Meta 18: o professor escrevendo o feedback de semana e quinzena

Relatório da issue #827 (Bia). Rodada de **15/12/2026** (terça) numa worktree limpa do `main` (`b84f006`, com o guia #855 e o 400 do #857), seguindo **só** [[produto/meta-18-como-rodar]]. Dado **sintético**, **sem rede**, **sem Groq**, provedor falso. SQLite descartável, API própria na porta 8118. As portas 5433, 8001 e 8082 não foram tocadas e nenhum banco subiu. API e pasta de trabalho foram apagadas no fim.

**Fora desta QA:** o atleta vendo o resumo e o "Gerar feedback da IA" de período (Meta 19, #835); a rodada no Groq (#828, do Theo, com o sim do Angelo); o resultado da meta (#829).

## Resultado em uma frase
O critério de pronto da Meta 18, **lado do professor, foi atendido na API, no banco e no worker de verdade**: nenhum bug de código achado. Há **uma divergência de produto já registrada** (o `termo@2` diz que os resumos "não existem e nada deles é enviado", e o rascunho de período existe), **sete divergências de texto do guia** (baixas) e **cinco coisas que não rodaram** (abaixo, com franqueza). O `design-ok` da Lia na tela viva **segue pendente**, e a integração do app contra a API só fica verde com o PR #859 (ainda não mesclado).

## O que foi rodado
| Item do critério | Como foi conferido | Resultado |
|---|---|---|
| Escolher semana e quinzena | API de pé (guia, passo 7) e e2e: último período fechado, 12 semanas e 11 quinzenas, `limite_caracteres` 1000, `alvo_texto`, a mais antiga no limite | ok |
| Frases do período | API de pé e e2e: até 90 caracteres, a primeira no formato "N treinos, N min e N km.", a quinzena traz "Semana 1" e "Semana 2" | ok |
| "Sem treinos nesta semana." | API de pé e e2e: `frases` `[]`, `rascunho_disponivel` `false`, o campo segue livre (`PUT` e `DELETE` na semana vazia dão `200` e `204`) | ok |
| 1.000 e 1.001 caracteres | API de pé (letras `a`) e e2e: 1.000 de `a`, de `é` (2.000 bytes) e de emoji dão `200`; 1.001 dá `422` `texto_longo`; só espaços, `texto_vazio`; o `422` não repete texto nem data | ok (limite conta caracteres, não bytes) |
| Escrever, editar, apagar | API de pé e e2e: aparado, `editado em dd/mm`, `enviado_em` igual, mesmo texto não muda, `204` duas vezes, semana em curso `422` até no `DELETE`; semana e quinzena são textos separados | ok |
| Ordem das checagens do `PUT` | e2e: vínculo (404), `alvo_invalido`, `periodo_invalido`, `texto_vazio`, `texto_longo`; quinzena com a primeira semana no limite vale | ok |
| Texto antigo por `periodos_enviados` | API de pé e e2e: o texto movido para a semana `VELHA`; `GET` `200` com `rascunho_disponivel` `false`, lista só em `periodos_enviados`, editar `200`, rascunho `422`, a Marina `404`, apagar e depois nem `GET` nem `PUT` | ok |
| Rascunho de período (provedor falso) | `POST .../rascunho` de semana e quinzena: o texto do provedor falso, nada gravado, o atleta não vê | ok |
| Sem treino e inválido no rascunho | `periodo_sem_treino` e `periodo_invalido` (terça, em curso, fora das 12 semanas) | ok, **sem gastar** a cota |
| Rascunho recusado | e2e: o `Redator` sem provedor (o `.env` sem chave): `texto` `null`, `provedor_nao_configurado`, a mensagem pronta, `uso_ia` não sobe, a tela segue com `rascunho_disponivel` `true`. Na API de pé, a API subiu com a configuração padrão (sem chave nem modelo) e o teste de integração do app aceita o rascunho aprovado ou recusado | ok |
| O que vai à IA | provedor falso que **grava o pedido**: sem datas, sem a observação do check-in (a marca existe no banco), sem sono, VFC e FC de repouso (as noites existem no banco), sem nome, sem id, sem mês nem dia da semana; `fatos` igual ao pacote da camada; prompt `rascunho_prompt@2`; pedido e pacote dentro dos tetos | ok |
| Aluno desconectado fora dos exemplos | e2e e guia: 13 textos de qualquer escopo -> 10 exemplos -> desconectar o atleta 2 -> 7, todos do atleta 1, e **nenhum texto dele no pedido gravado**; o atleta 2 segue vendo o que recebeu; reconectar volta a edição e a semana, não os exemplos; um texto novo depois da reconexão entra | ok |
| `termo@2` contra o que vai à IA | e2e: cada bloco do pacote (`periodo`, `semana_padrao`, `normal`, `carga`, `forma`, `checkins`) tem a sua frase no texto do termo e nenhum bloco fica sem frase; 10 últimos, 500 caracteres, "depois da sua conexão atual" e "nunca os de aluno desconectado" estão no termo e batem com o pedido | ok, **com a divergência abaixo** |
| `429` compartilhado | API de pé e e2e: treino e período somam 10 por hora; o `429` vem com `detail`, `espere_s`, `espere_texto` e `Retry-After`, no treino e no período; o `429` não gasta; escrever segue livre; a conta da Marina não é afetada | ok |
| 400 do corpo ilegível (#857) | API de pé (byte cp1252 do `curl` do Git Bash) e e2e (`PUT` e `POST .../rascunho` com bytes inválidos, JSON malformado e corpo vazio): `400`/`422`, nunca `500`; sem eco; `no-store`; nenhum "erro inesperado" no log | ok |
| Teste por papel | o atleta: `GET /atletas/1/resumos` dá `404` (também com o token do outro atleta), nenhuma rota de resumo do atleta no OpenAPI, `POST /atletas/1/feedback-ia` com `semana` dá `422`, **nenhuma** resposta do atleta (lista, treinos 1 a 11, Início, professores, carga, semana-padrão, conversas) traz o texto de semana ou quinzena escrito pelo professor, e `feedback_professor` dos treinos segue `[]`. O professor: a Marina e o atleta na rota do Carlos dão `404`; sem sessão, `401` com `no-store` | ok |
| Sem segunda pessoa nas telas do professor | e2e: as frases do resumo, `alvo_texto`, `periodo_texto` e "Sem treinos nesta semana." não têm "você/seu/sua/ele/ela/dele/dela"; no app, os textos fixos de `CartaoResumoPeriodo`, `FolhaPeriodo`, `TelaFeedbackPeriodo`, `periodo.ts` e `RotaFeedbackPeriodo` não usam pronome de terceiro, e a segunda pessoa só aparece nos textos que a spec lista como herdados da Parte 1 | ok |
| Exclusão da conta | e2e: o comando `worker.excluir_conta` apaga os textos de semana e quinzena do atleta 2 (toda tabela com `atleta_id` ou `atividade_id` fica sem linha dele, inclusive `checkin_sugestao_garmin`, que a `0024` trouxe: era a pendência da QA da Meta 17) e não mexe no atleta 1 | ok |
| Log sem texto | o log da API de pé e o do e2e não trazem texto de feedback, observação nem marca | ok |

**Teste novo:** `tests/test_e2e_meta18.py`, 31 testes, **sem data fixa** (as semanas saem do dia da execução, no fuso do atleta, e a semana vazia é achada pela própria API), provedor falso que grava o pedido, guarda de rede no processo e nos subprocessos, nenhuma chave de provedor no ambiente. Roda em SQLite (padrão) e no Postgres com `E2E_META18_DATABASE_URL` (um banco **vazio e próprio**). **Só rodei no SQLite.** `31 passed` em 14 s. O arquivo fica em `tests/` (como os e2e das Metas 1 a 17, que o `conftest.py` da raiz trata), e não em `services/api/tests/` como a issue escreveu.

**Testes da API do passo 13 do guia:** `690 passed, 1 skipped` em 146 s (o guia diz 684).

**Testes do app (Node 22 no Docker, cópia em LF de `apps/mobile`, `packages` e `docs/design/tokens.md`, `npm ci`, `--testTimeout=90000`):** as 4 suítes do guia e `capturas`: `5 passed`, `169 passed`. **Integração contra a API do guia** (`integracaoApiRealPeriodo`, API de pé na 8118, banco sem texto, sem chave): **no `main` `b84f006`, `3 passed, 3 failed`** (o nome "Ana" e o "só a semana mais recente tem treino": a mesma causa do guia, issue #858). **Com o teste do PR #859 (Rafa), copiado para a minha cópia do app, `6 passed`.** O PR #859 ainda não está no `main`: **sem ele a integração não roda verde contra a API do guia.**

## Achados
Severidade: **baixa** = o guia engana por um instante, nada quebra. **Média** = decisão antes do Groq ou de gente de verdade.

| # | Severidade | Achado | Onde |
|---|---|---|---|
| 1 | **média** (produto, já registrado) | O `termo@2` diz "esses resumos ainda não existem e nada deles é enviado hoje". Com o rascunho de período no ar, é falso. O e2e **prova o pedido** e mantém o termo como está; ele passa com a frase velha **só enquanto** a nota `termo-2-texto.md` trouxer a "Proposta de redação da Meta 18", e passa a exigir a redação nova quando a troca entrar. Decisão: Theo e Angelo, **antes da #828 e de qualquer professor real**. Mais um ponto aberto da proposta: o pedido leva, com cada exemplo de treino, a **modalidade e o tipo** do treino do outro aluno; o termo não diz isso (decisão 3 da proposta). | `consentimento.py` (`TERMO_TEXTO`), `termo-2-texto.md` |
| 2 | baixa (guia) | O passo 12 diz "6 skipped": só aparece se a `integracaoApiRealPeriodo` entrar no filtro do `jest`; com os filtros escritos, `169 passed` e nenhum pulado. | passo 12 |
| 3 | baixa (guia) | O passo 12 manda a integração rodar contra a API do guia e diz que 4 de 6 passam; hoje são **3 de 6** (a API do guia, depois dos passos 1 a 5, sem texto) e só fecha em 6 com o PR #859. Vale trocar por "ver o PR #859" quando ele entrar. | passo 12 |
| 4 | baixa (guia) | "Acento em `curl` no Git Bash": o guia diz `500` "erro ao processar o pedido" e, nos "Achados do guia", que **nenhum teste cobre**. Desde o #857 (`69dfe13`, antes do guia) a resposta é `400` "There was an error parsing the body", e o `test_feedback_professor.py` o cobre. Texto do guia a ajustar; a recomendação (gravar o JSON em UTF-8) segue valendo. | "Antes de começar", "Achados do guia" 1 |
| 5 | baixa (guia) | A lista de "semanas sem treino do atleta 1" inclui **14/09**, que é a `VELHA`: está **fora** das 12 semanas e dá `periodo_invalido`, não `periodo_sem_treino`. Neste banco, as semanas vazias dentro da janela são 02/11, 19/10, 05/10 e 21/09 (terça, 15/12). | passo 6 |
| 6 | baixa (guia) | Os números do passo 10 saem diferentes: a quinzena do `LIMITE` (passo 8, `200`) **fica no banco** e conta como texto enviado. Seguindo o guia saem **14** textos, **10** exemplos (os 4 mais antigos ficam de fora, não 3) e **8** depois de desconectar (não 7). Para bater, apague a quinzena do `LIMITE` no passo 8 ou diga 14/8. O e2e apaga tudo antes de contar. | passos 8 e 10 |
| 7 | baixa (guia) | "Marina na rota do Carlos (`HM`), `404`": com o token dela em `/professores/1/...` o erro é `professor_inexistente`; em `/professores/2/alunos/1/...` é `atleta_nao_encontrado`. Os dois estão certos; o guia não diz qual rota. (Mesmo achado 4 da QA da Meta 17.) | passos 7 e 8 |
| 8 | baixa (guia) | O passo 13 diz `684 passed, 1 skipped`; no `b84f006` são `690 passed, 1 skipped` (o #857 acrescentou casos). | passo 13 |
| 9 | informativa | O `429` do rascunho de período dá "Tente de novo em 60 minutos." para `espere_s` 3562 (59,4 min arredondados para cima). Não é erro; só o professor lê "60" com a espera um pouco menor. | `espere_texto` |

As divergências de texto do guia (achados 2 a 8) foram abertas como **uma** issue para a Nina (#860, label `documentation`).

## O que NÃO rodou (franqueza)
1. **A tela viva.** Não subi o Expo web contra a API do guia (o guia deixa como opcional e esta máquina só tem Node no Docker). Os testes do app usam a API falsa do app e, na integração, a API de pé **sem** a tela num navegador. **O `design-ok` da Lia fica pendente** (lista abaixo).
2. **O Groq.** O texto de um modelo de verdade, o `texto_reprovado` contra texto real e o `provedor_erro` são da #828. O provedor falso devolve sempre o mesmo texto e **nunca é reprovado** (a frase da dor é opcional): o `texto_reprovado` fica nos testes unitários.
3. **O celular de verdade e o leitor de tela** (TalkBack, VoiceOver).
4. **O Postgres.** O e2e roda no Postgres com `E2E_META18_DATABASE_URL`, mas **só rodei no SQLite**. O `SELECT ... FOR UPDATE` da reserva de `uso_ia` só trava de verdade no Postgres.
5. **O rascunho recusado na API de pé com `LLM_PROVIDER=groq` do guia.** O ambiente de execução recusou o comando (por conter o nome do provedor real). Cobri o caso de outro jeito: o e2e usa o `Redator` sem provedor (o que o `criar_redator` monta sem chave), e a API subiu com a configuração padrão (sem `LLM_PROVIDER` no ambiente, sem chave nem modelo) para a integração do app. Nenhuma chamada saiu da máquina.
6. **O `periodo_invalido` por horário de verão, a quinzena que cruza o ano e a semana com buraco** com a API de pé: só pelos testes do guia (`test_periodo.py`, oráculo), como o guia já diz. O e2e não os repete (as fixtures do chat são relativas a hoje, e esses casos pedem datas fixas).
7. **A pasta inteira do app** (`npm test`): só as 5 suítes do guia e a integração.

## O que a Lia deve olhar na tela viva (para o `design-ok`)
Depende de alguém subir a API do guia e o Expo web (guia, passo 12, `CORS_ORIGENS=http://localhost:8087`, porta 8087, nunca 8081 nem 8082). A lista vem da Parte 4 de [[design/telas/feedback-professor]]:
- a tela "Feedback da semana" e "Feedback da quinzena", o botão do período e a folha "Escolher período" (seção "Já enviados" acima dos recentes; o texto antigo fora da janela, com a linha "Período com mais de 12 semanas...");
- o cartão "Resumo do período" (linhas de lista, frase de 90 caracteres inteira, sem corte) e o "Sem treinos nesta semana." sem o botão de rascunho, com o campo livre;
- o aviso de nomes sempre visível, o contador (900 e 1.000 com ícone, "1.020/1.000" e "Passou do limite em 20 caracteres"), "Enviar" desligado acima do limite;
- "Usar rascunho da IA" (a linha "Rascunho da IA: revise antes de enviar." e o diálogo "Substituir o que você escreveu...", com "Manter o meu" em foco), a recusa e o `429` ("Muitos rascunhos agora.");
- editar ("Salvar alterações"), apagar (diálogo, "Feedback apagado.") e os diálogos "Sair sem enviar?" e "Trocar de período sem enviar?";
- a quinzena que **cruza o ano**, a 390 e a 360, tema claro e escuro, fonte a 2x sem rolagem horizontal;
- o rodapé "<Primeiro nome> lê este texto no resumo da semana." (sem pronome). Com o aluno "Atleta Fixture Chat A" o primeiro nome sai "Atleta": a Lia pode preferir outro nome nas fixtures para a captura.
Quem pede a revisão à Lia é o Theo.

## Como repetir
- E2E (SQLite): `uv run pytest tests/test_e2e_meta18.py -q`.
- E2E (Postgres, banco vazio e próprio): `E2E_META18_DATABASE_URL=postgresql+psycopg://treino:treino@localhost:<porta>/<banco_vazio> uv run pytest tests/test_e2e_meta18.py -q`. Nunca a 5433.
- O passo a passo manual: [[produto/meta-18-como-rodar]]. A QA anterior, que este relatório segue: [[produto/qa-meta-17]].

## Pendências desta QA
- `design-ok` da Lia (tela viva), pelo Theo.
- A integração contra a API real só fica verde com o PR #859: repetir depois do merge dele.
- A decisão do `termo@2` (achado 1) antes da #828.
- A rodada no Groq (#828), o celular com leitor de tela e o Postgres.
