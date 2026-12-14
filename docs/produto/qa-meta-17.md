---
tipo: guia
status: em-uso
dono: bia
atualizado: 2026-12-14
links: [[produto/meta-17-como-rodar]], [[produto/roadmap]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/feedback-professor]], [[produto/termo-2-texto]], [[metricas/feedback-professor-oraculo]], [[metricas/checagens-rascunho]], [[modulos/api]], [[modulos/mobile]], [[modulos/worker]], [[glossario]]
---
# QA da Meta 17: o feedback escrito pelo professor, o rascunho e o botão da IA

Relatório da issue #762 (Bia). Rodada de **14/12/2026** num clone limpo do `main` (`09bed21`), seguindo **só** [[produto/meta-17-como-rodar]]. Dado **sintético**, **sem rede**, **sem Groq**, provedor falso (`LLM_PROVIDER=falso`). Postgres próprio (`treino-qa17`, porta 5497), API própria (porta 8107). As portas 5433, 8001 e 8082 não foram tocadas. Banco e API foram derrubados no fim.

**Fora desta QA:** semana, quinzena e resumos (Meta 18, decisão do Angelo de 07/12); a rodada no Groq (#763, do Theo, com o sim do Angelo).

## Resultado em uma frase
O critério de pronto da Meta 17 **foi atendido na API, no banco e no worker de verdade**: nenhum bug de código achado. Há 4 divergências **de texto do guia** (baixas) e **cinco coisas que não rodaram** (abaixo, com franqueza). O `design-ok` da Lia na tela viva **segue pendente**.

## O que foi rodado
| Item do critério | Como foi conferido | Resultado |
|---|---|---|
| Escrever, editar, apagar | `PUT`, `PUT` de outro texto, `DELETE` duas vezes, na API real (Postgres) e no e2e | ok: aparado, `editado em dd/mm`, `enviado_em` igual, mesmo texto não muda, `204` duas vezes |
| Erros sem eco | `texto_vazio`, `texto_longo` (701), `alvo_invalido`, `404`, `401`, a Marina e o atleta na rota errada | ok: nenhum corpo repete o texto enviado |
| Rascunho (provedor falso) | `POST .../rascunho`, nada gravado, atleta não vê, 10 por hora, `429` com `Retry-After` | ok (o `429` veio na 8ª chamada, já havia 3 pedidos) |
| `atividade_sem_rascunho` (lacuna do guia) | e2e: muda o subtipo de um treino para `multiesporte_pai` e `troca` | ok: `422`, e não gasta cota |
| Exemplos sem aluno desconectado | script do guia (`selecionar_exemplos`) e e2e: 10, depois 7 (todos do atleta 1), depois do reaceite 7; teste do oráculo | ok |
| Aviso de nomes | `aviso_nomes` na tela de escrever | ok, texto exato da ADR 0019 |
| Botão com professor, sem professor, sem check-in | `POST /atletas/{id}/feedback-ia` nos três casos; o professor só vê o da IA depois do toque | ok: `pronto`, `origem_texto` `ia`, rodapé do provedor falso |
| Limite do botão (lacuna do guia) | 11 toques, treinos sem texto guardado | ok: 10 passam, o 11º dá `429` ("Você fez 10 pedidos à IA na última hora."); o guardado em dia não conta |
| Antigos só no toque, sem nova chamada | operador gera 3; o `GET` não traz texto; o toque devolve o guardado | ok: `uso_ia` e `tentado_em` iguais; o treino sem texto gera na hora e `uso_ia` sobe 1 |
| O worker não gera sozinho | `worker.gerar_feedback` sem `--operador`; varredura de `.github/`, `infra/` e `services/worker/` | ok: "nada gerado", exit 0, nada no banco; nenhum arquivo chama o comando |
| `termo@2` | vínculo trocado para `termo@1`: `termo_desatualizado`, o professor não vê (`404` único), aceite da `@1` dá `409`, reaceite dá `ativo` | ok |
| Exclusão da conta | comando `worker.excluir_conta` no atleta 2: apagou 5 `feedback_professor`, o `uso_ia` e o `feedback_treino` dele; o atleta 1 ficou intacto; o login do excluído dá `401` | ok |
| Sem entrada de período na API real | varredura dos corpos da ficha e do atleta; `422 alvo_invalido` para `semana` e `quinzena`; sem rota de período no OpenAPI | ok |
| Log sem texto | o log da API e o do e2e não trazem nenhum texto de feedback | ok |

**Teste novo:** `tests/test_e2e_meta17.py`, 26 testes, **sem data fixa** (as datas saem do dia da execução), provedor falso, guarda de rede no processo e nos subprocessos. Roda em SQLite (padrão) e no Postgres com `E2E_META17_DATABASE_URL` (um banco **vazio e próprio**, nunca o do dia a dia). Rodou os dois: `26 passed` em 18 s (SQLite) e 20 s (Postgres).

**Testes da API do passo 11 do guia:** `482 passed, 3 skipped` em 67 s (o oráculo está entre eles).

**Testes do app (Node 22 no Docker, cópia em LF de `apps/mobile` e `packages`, `npm ci`):** ver a seção do app abaixo.

## Achados
Nenhum bug de código. Severidade: **baixa** = o guia engana por um instante, nada quebra.

| # | Severidade | Achado | Onde |
|---|---|---|---|
| 1 | baixa (guia) | O passo 5 manda conferir `GET /termo-de-consentimento` sem dizer que ele **também pede sessão** (sem token dá `401`). Vale a frase geral "toda rota exige sessão", mas o passo está escrito sem o cabeçalho. | passo 5 |
| 2 | baixa (guia) | A ordem **9, 10** muda os números do passo 10. O guia diz `gerados=3 ... ignorados=0 adiados=8` e manda rodar o operador **antes** de o atleta tocar nos treinos; mas o passo 9 já fez toques. Seguindo a ordem escrita, saiu `gerados=3 sem_feedback=0 ignorados=1 adiados=6 erros=0`. O comportamento está certo; o texto precisa dizer "rode o passo 10 antes do 9" ou aceitar números diferentes. | passos 9 e 10 |
| 3 | baixa (guia) | O passo 9 diz "atleta 2, **já desconectado** no passo 8", mas o passo 8 termina com o atleta 2 **reconectado**. É preciso desconectar de novo (`DELETE /professores/1/alunos/2`) antes do "sem professor". | passos 8 e 9 |
| 4 | baixa (guia) | "A Marina no aluno do Carlos" não diz a rota. Em `/professores/2/alunos/1/...` o erro é o `404` `atleta_nao_encontrado` (o do guia). Com o token da Marina em `/professores/1/...` o erro é `professor_inexistente`. Os dois estão certos; o guia mistura. | passo 6 |
| 5 | informativa | O passo 10 diz que no treino 4 "o `POST` gera na hora". Com a ordem 9, 10 o operador gera para 2, 3 e 4 e o treino 4 já tem texto; o que gera na hora é um treino sem texto guardado (usei o 6). Mesma causa do achado 2. | passo 10 |
| 6 | informativa (ambiente) | No Windows, `git archive` entregou `docs/design/tokens.md` com fim de linha CRLF e o `tema.test.tsx` (que corta o texto em `\n## Cores\n`) falha com `TypeError ... 'split'`. Com o arquivo em LF passa. Não é do código; o guia já pede cópia em LF. | passo 12 |

As 4 divergências de texto do guia foram abertas como **uma** issue para a Nina (#800, label `documentation`).

## O app (testes) e o que não rodou
**Testes do app:** `npm ci` e `npx jest` na imagem `node:22`, em cópia em LF. Com o tempo padrão (5 s) a pasta inteira deu `65 suítes passaram, 6 falharam` (`876 passed, 5 failed`): as falhas são **estouro de tempo** (`BotaoEnviarFit`, `TelaCheckin`, `TelaInicio`, `TelaTrocarSenha`, `index`; o disco do Docker no Windows é lento) e o `tema` (achado 6). Nenhuma toca o feedback. As 4 suítes da meta (`TelaEscreverFeedback`, `feedbackNaFicha`, `feedbackAluno`, `CartaoFeedback`) passaram. Reexecutando as suítes que falhavam com `--testTimeout=90000` e o `tokens.md` em LF, todas passaram (`230 passed` nas 10 suítes). Resultado da pasta inteira com o tempo maior: ver a linha "Pasta inteira" no fim desta seção.

**O que NÃO rodou (franqueza):**
1. **A tela contra a API de verdade.** Os testes do app usam a API falsa do app (`scripts/api-falsa-feedback-professor.js` e `scripts/api-falsa-feedback.mjs`), não a API desta rodada. Não subi o Expo web contra a API (o guia deixa como opcional e a máquina não tem Node fora do Docker).
2. **O `design-ok` da Lia na tela viva.** Sem tela rodando, **a revisão visual da Lia fica pendente**. A lista de telas a revisar está num comentário na #762 (a Lia é acionada pelo Theo).
3. **O celular de verdade e o leitor de tela** (TalkBack, VoiceOver).
4. **O Groq.** O texto de um modelo de verdade e as checagens contra ele são da #763. O provedor falso devolve sempre o mesmo texto: o estilo dos exemplos, o `texto_reprovado` e o `provedor_erro` ficam nos testes unitários.
5. **A sugestão do Garmin na exclusão da conta.** A tabela `checkin_sugestao_garmin` (migração `0024`, #791, PR #799) **ainda não está no `main`** (o `main` termina na `0023`). O e2e já percorre **toda tabela com `atleta_id` ou `atividade_id`** depois da exclusão, então ele cobre a tabela nova sozinho quando ela entrar; mas **não foi provado nesta rodada**. Refazer depois do merge do #799.

Pasta inteira do app com `--testTimeout=90000`: `70 suítes passaram, 1 falhou` (`889 passed, 1 failed`). A que falhou foi `TelaChat` (fora da meta), **uma vez**, na pasta inteira sob carga; rodada sozinha com o mesmo tempo passou (`28 passed`). Não capturei a causa da falha da pasta inteira; trato como instabilidade de tempo no Docker lento, sem prova. Nenhuma suíte do feedback falhou em nenhuma rodada.

## Como repetir
- E2E (SQLite): `uv run pytest tests/test_e2e_meta17.py -q`.
- E2E (Postgres, banco vazio e próprio): `E2E_META17_DATABASE_URL=postgresql+psycopg://treino:treino@localhost:<porta>/<banco_vazio> uv run pytest tests/test_e2e_meta17.py -q`. Nunca a 5433.
- O passo a passo manual está em [[produto/meta-17-como-rodar]].

## Pendências desta QA
- `design-ok` da Lia (tela viva): depende de alguém subir o Expo web contra a API do guia.
- Repetir a exclusão da conta quando a `0024` estiver no `main`.
- A rodada no Groq (#763) e o celular com leitor de tela.
