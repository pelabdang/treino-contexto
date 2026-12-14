---
tipo: guia
status: em-uso
dono: nina
atualizado: 2026-12-14
links: [[produto/meta-16-como-rodar]], [[produto/meta-15-como-rodar]], [[produto/meta-17-busca-diaria-agendador]], [[produto/roadmap]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0013-feedback-automatico]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[design/telas/feedback-professor]], [[produto/termo-2-texto]], [[metricas/checagens-rascunho]], [[metricas/feedback-professor-oraculo]], [[modulos/api]], [[modulos/banco]], [[modulos/mobile]], [[modulos/worker]], [[modulos/camada-llm]], [[glossario]]
---
# Meta 17: como rodar o feedback escrito pelo professor, o rascunho e o botão da IA

Passo a passo com **dado sintético**, **sem rede** e **sem Groq**: o professor escreve, edita e apaga o feedback de um treino; o rascunho da IA com o provedor falso; os 10 exemplos de estilo sem aluno desconectado; o aviso de nomes; o atleta vendo o feedback do professor em cima e o botão "Gerar feedback da IA" (com professor, sem professor e sem check-in); os feedbacks automáticos antigos só no toque; o worker que não gera mais sozinho; e o `termo@2`. Decisões: [[decisoes/0019-feedback-escrito-pelo-professor]] (a parte do treino) e o adendo 25 da [[decisoes/0004-contrato-tela-evolucao]]. Spec das telas: [[design/telas/feedback-professor]]. Texto do termo: [[produto/termo-2-texto]].

**Fora deste guia: os resumos semanal e quinzenal.** Eles foram para a **Meta 18** (decisão do Angelo de 07/12; #756, #773 e #774). Hoje a API responde `422` `alvo_invalido` para `escopo` `semana` ou `quinzena`, e o app não tem a tela. A busca diária do Garmin (paralela desta meta) tem guia próprio: [[produto/meta-17-busca-diaria-agendador]].

**Repositório público:** só valores inventados aqui (`@exemplo.com`, `Carlos Fixture`, `Atleta Fixture ...`, textos de feedback sintéticos). **Nunca** ponha código de convite, e-mail, nome, treino ou feedback reais num arquivo do repositório, numa issue, num PR ou numa captura. Os códigos de convite não aparecem aqui (cada rodada gera os seus).

**Situação da verificação (#761, Nina, 14/12):** os passos 1 a 13 foram rodados de verdade numa worktree do `main` (`ad06dc1`), com o banco `treino-meta17` (Postgres na 5487, API na 8097) e o provedor falso. **Nada usou a rede e o Groq não foi chamado.** As portas 5433, 8001 e 8082 (do Angelo) não foram tocadas. As datas andam com o dia em que se roda (rodei em 14/12). Banco e API foram derrubados no fim.
**Não rodado nesta revisão:**
- **o Groq** (rascunho e botão com o texto de um modelo de verdade; as checagens contra texto real só valem na rodada do Theo, com o sim do Angelo na hora);
- **o celular de verdade e o leitor de tela**;
- **a tela contra a API de verdade** (Expo web na API deste guia): o passo 12 roda os testes do app, que usam a API falsa do app; a ligação está descrita lá, não rodada por mim;
- **o rascunho de treino `multiesporte_pai` e `troca`** (o `422 atividade_sem_rascunho`) e o **limite de 10 pedidos do botão do atleta** (o `429` do botão): só pelos testes (passo 11);
- **o agendamento** de qualquer rotina (não existe mais agendamento do feedback).

## Antes de começar
- Comandos na **raiz** do repositório (onde não disser o contrário), pasta de trabalho fora do git (abaixo, `/caminho/saida`), `uv`, Docker, `curl` e `python3`. Para os testes do app: `node` com `npm` (ou a imagem `node:22` do Docker, ver o passo 12).
- **Não use o banco do seu dia a dia** (porta 5433) nem as portas 8000, 8001, 8081 e 8082. Rode com `-p treino-meta17`. Abaixo: 5487 (Postgres) e 8097 (API).
- **Numa worktree não existe `.env`.** O guia põe `DATABASE_URL` e `LLM_PROVIDER` no ambiente do comando. O aviso do `uv` sobre `VIRTUAL_ENV` é só aviso (`unset VIRTUAL_ENV` some com ele).
- **Toda rota exige sessão** (ADR 0016): sem ela, `401`. O guia cria contas (passo 3) e entra com `POST /sessao`. Abaixo, `HP` é `Authorization: Bearer <token>` do professor Carlos (`professor1@exemplo.com`, `professor_id` 1), `HM` o da Marina (`professor2@exemplo.com`, id 2) e `H1`, `H2`, `H3` os dos atletas 1, 2 e 3.
- **Os treinos são relativos a hoje** (o `carregar_chat` desloca as datas). O atleta 1 tem os treinos de id 1 a 11 e o atleta 2, de 12 a 16, **se o banco estiver vazio** (use os ids que o `GET /atletas/{id}/atividades` trouxer).
- **O provedor falso do `.env` responde sempre o mesmo texto** (`ProvedorFalso.TEXTO_BOM`, três linhas, "Este é um texto de teste do provedor falso..."): serve para ver o fluxo, não o estilo. O estilo dos exemplos só se vê no Groq (não rodado).

## Passo a passo
1. **Subir o Postgres.** Salve `/caminho/saida/porta.yml` com
   ```
   services:
     postgres:
       ports: !override
         - "5487:5432"
   ```
   e rode:
   ```
   docker compose -p treino-meta17 -f infra/docker-compose.yml -f /caminho/saida/porta.yml up -d
   export DATABASE_URL="postgresql+psycopg://treino:treino@localhost:5487/treino"
   ```
   Esperado: `treino-meta17-postgres-1` `healthy`.
2. **Instalar e migrar:**
   ```
   uv sync
   (cd services/api && uv run alembic upgrade head && uv run alembic current)
   ```
   Esperado: 24 linhas `Running upgrade` e `0024 (head)`. A `0024` cria `checkin_sugestao_garmin` (sugestão do Garmin no check-in; a exclusão da conta a apaga junto, `servicos/exclusao.py`). A `0023` cria `feedback_professor`, `feedback_ia_periodo`, `resumo_visto` e `uso_ia` e muda `feedback_treino` ([[modulos/banco]]).
3. **Dois professores, três atletas fictícios e contas.**
   - Salve `/caminho/saida/fx/identidade.json`:
     ```json
     {
       "assessoria": "Assessoria Fixture Meta 17",
       "professores": [{"nome": "Carlos Fixture"}, {"nome": "Marina Fixture"}],
       "professor_do_piloto": "Carlos Fixture",
       "atletas": []
     }
     ```
     e rode `uv run python -m worker.carregar_professor --fixtures /caminho/saida/fx`. Esperado: `professores=2 atletas=0 vinculos=0`.
   - Os atletas **com treino** são os das fixtures do chat: `(cd services/api && uv run python -m worker.carregar_chat)`. Esperado: `atletas=2 treinos=16` e `atleta_a=1  atleta_b=2` (`Atleta Fixture Chat A`, 11 treinos com check-in; `Chat B`, 5 treinos).
   - Um atleta **sem treino**: troque o `"atletas": []` por `"atletas": [{"nome": "Atleta Fixture Sem Treino", "vinculos": []}]` e rode o `carregar_professor` de novo. Esperado: `professores=2 atletas=1 vinculos=0`; ele fica com o id 3.
   - As contas (senha sintética, só para esta máquina):
     ```
     printf 'senha-sintetica-17' | uv run python -m worker.conta criar --email professor1@exemplo.com --professor 1 --senha-stdin
     ```
     e do mesmo jeito `professor2` (`--professor 2`), `atleta1`, `atleta2` e `atleta3` (`--atleta 1`, `2`, `3`). Esperado: `conta criada` nas cinco.
4. **Subir a API com o provedor falso e entrar:**
   ```
   (cd services/api && LLM_PROVIDER=falso uv run uvicorn app.main:app --port 8097)
   ```
   Esperado: `curl -s -o /dev/null -w '%{http_code}\n' localhost:8097/openapi.json` dá `200`. Entre com cada conta (`POST /sessao`, corpo `{"email":"professor1@exemplo.com","senha":"senha-sintetica-17"}`) e guarde os tokens.
5. **Conectar os três atletas ao Carlos, já no `termo@2`** (convites: [[produto/meta-15-como-rodar]]). Para cada atleta:
   - `POST /professores/1/convites` com `HP` e `{"etiqueta":"Chat A"}` dá `201` com `codigo` (**só aparece nesta resposta**).
   - `POST /atletas/{n}/convites/consulta` com o token do atleta e `{"codigo":"<COD>"}` dá `200` com `professor.nome` `Carlos Fixture` e o termo, versão **`termo@2`**.
   - `POST /atletas/{n}/conexoes` com `{"codigo":"<COD>","termo_versao":"termo@2"}` dá `201`.
   Esperado: os três com `termo_versao` `termo@2`. (`GET /termo-de-consentimento` também pede sessão: sem o cabeçalho `Authorization` dá `401`; com o token de qualquer conta dá `versao` `termo@2` e `provisorio` `true`.)
6. **O professor escreve, edita e apaga o feedback de um treino, e o aviso de nomes.** Rota `/professores/1/alunos/1/feedbacks` com `HP` (o treino é o `atividade_id` 1 da atleta 1; todas as respostas trazem `Cache-Control: no-store`):
   - **A tela de escrever** (`GET ?escopo=treino&atividade_id=1`): `200` com `aluno_nome` `Atleta Fixture Chat A`, `alvo_texto` ("Corrida · sáb, 12/12"), **`aviso_nomes` "O seu texto vai à IA como exemplo; evite nomes."** (o texto exato da ADR 0019, item 7), `limite_caracteres` `700`, `rascunho_disponivel` `true`, `feedback_professor` `[]`, `periodos` e `periodos_enviados` vazios, `resumo_periodo` `null`. Sem nenhum feedback antes, `sem_exemplos_texto` é "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo."
   - **Antes de enviar, o atleta não vê nada** (`GET /atletas/1/atividades/1` com `H1`): `feedback_professor` `[]`, `feedback_ia.estado` `nao_pedido` e `feedback` `null` (o antigo campo nunca mais traz texto).
   - **Enviar** (`PUT` com `{"escopo":"treino","atividade_id":1,"texto":"  Bom treino leve, ritmo constante (texto sintético).  "}`): `200`; o texto volta **sem as pontas** (aparado), com `origem_texto` `professor`, `autor_texto` "Carlos Fixture · 14/12", `enviado_texto` "Você enviou este feedback em 14/12." e `editado_texto` `null`. O atleta passa a ver o mesmo em `feedback_professor`, **sem** o `enviado_texto` (só o professor autor o recebe).
   - **O mesmo texto de novo** não muda nada (`editado_texto` segue `null` e `enviado_em` é o mesmo).
   - **Editar** (outro texto no `PUT`): `200`, `editado_texto` "editado em 14/12"; `enviado_em` não muda. O atleta vê "editado em 14/12".
   - **Erros, sempre sem eco do que foi enviado:** texto só com espaços dá `422` `texto_vazio`; 701 caracteres, `422` `texto_longo`; `escopo` `semana` (ou `quinzena`), `422` `alvo_invalido` (Meta 18); treino que não é do aluno (`atividade_id` 999999), `404` "atividade não encontrada"; sem sessão, `401`; a Marina na rota do Carlos com o aluno dele (`/professores/2/alunos/1/...` com `HM`), `404` `atleta_nao_encontrado`; o token da Marina na rota do Carlos (`/professores/1/...` com `HM`) e o atleta na rota do professor, `404` `professor_inexistente`.
   - **Apagar** (`DELETE ?escopo=treino&atividade_id=1`): `204`; de novo, também `204`. O atleta volta a `feedback_professor` `[]`.
7. **O rascunho da IA, com o provedor falso** (`POST /professores/1/alunos/1/feedbacks/rascunho`, corpo `{"escopo":"treino","atividade_id":1}`, `HP`; [[metricas/checagens-rascunho]]):
   - Esperado: `200` com `texto` igual ao texto fixo do provedor falso, `mensagem` e `motivo` `null`. **Nada é gravado nem enviado**: o atleta continua sem feedback do professor (`GET /atletas/1/atividades/1`). Só vira feedback quando o professor envia (passo 6).
   - **Limite:** 10 rascunhos por hora por conta do professor. A **11ª** chamada dá `429` com `detail` "Você pediu 10 rascunhos na última hora.", `espere_s`, `espere_texto` ("Tente de novo em N minutos.") e `Retry-After`. Na rodada, o `429` veio na 9ª chamada do laço porque já havia 2 pedidos antes. **Faça este caso por último** (depois do `429` o Carlos não pede rascunho por até uma hora). Conferência no banco: `select count(*) from uso_ia where tipo='rascunho'` dá 10.
   - O provedor falso não ensaia o estilo, o `texto_reprovado` nem o `provedor_erro`; isso está nos testes (passo 11).
8. **Os 10 exemplos de estilo, sem aluno desconectado** (ADR 0019, item 3, regras 1 a 5):
   - **Antes, `sem_exemplos_texto`** é a frase do passo 6. Envie **12** feedbacks do Carlos: 7 em treinos do atleta 1 (ids 1 a 7) e 5 em treinos do atleta 2 (12 a 16), com textos como "Feedback sintetico N do aluno X." (cada um com `PUT`, `200`). Depois, `sem_exemplos_texto` fica `null` na tela e no rascunho.
   - **Os exemplos** não têm rota: veja com um script curto, de `services/api`, que chama o seletor do rascunho sobre o mesmo banco:
     ```python
     from datetime import datetime, timezone
     from app.db.session import SessionLocal
     from app.servicos import rascunho

     with SessionLocal() as s:
         ex = rascunho.selecionar_exemplos(s, 1, datetime.now(timezone.utc))
         print(len(ex), [e.texto for e in ex])
     ```
     `uv run python /caminho/saida/ex.py`. Esperado: **10** exemplos, do mais antigo ao mais novo (os 2 primeiros enviados ficam de fora).
   - **Desconectar o atleta 2** (`DELETE /professores/1/alunos/2` com `HP`, `204`) e rodar o script de novo. Esperado: **7** exemplos, **todos do atleta 1**: o feedback de aluno desconectado sai dos exemplos (condição 1 do Caio, regra 4 da ADR). Mas o atleta 2 **continua vendo** o que o Carlos escreveu a ele (`GET /atletas/2/atividades/12` com `H2` traz `feedback_professor`), até a exclusão da conta (resposta 6 do Angelo, 30/11). O professor não vê mais a ficha dele (`404`).
   - **Reconectar** o atleta 2 (convite novo e aceite, como no passo 5, `201`): o professor volta a ver e editar o que escreveu a ele (`GET .../alunos/2/feedbacks?...atividade_id=12` traz o texto antigo; o `PUT` edita, "editado em 14/12"), mas o texto antigo **não volta aos exemplos**: o seletor segue com **7**. Só entram feedbacks enviados **depois do consentimento vigente** (`enviado_em >= consentimento_em`, regra 3 da ADR; vale também para quem reaceita no passo 13). O texto da IA que o atleta gerou **não** entra nos exemplos.
9. **O atleta vê o do professor em cima e o botão "Gerar feedback da IA"** (`POST /atletas/{n}/feedback-ia`, corpo `{"escopo":"treino","atividade_id":N}`, token do atleta; `Cache-Control: no-store`):
   - **Com professor** (atleta 1, treino 1): primeiro o Carlos envia um feedback (passo 6). `GET /atletas/1/atividades/1` traz `feedback_professor` com o texto e `feedback_ia.estado` `nao_pedido` (o app mostra o bloco "Do seu professor" e, embaixo, o botão). Depois do toque (`POST`): `200`, `estado` `pronto`, `origem_texto` **`ia`** (a marca "da IA" no app) e `rodape_texto` ("Texto de teste, gerado sem o provedor de verdade. Não é um feedback de verdade.": o rodapé do provedor falso; com o Groq o rodapé é outro). O `GET` seguinte já traz o `pronto`.
   - **Sem professor** (atleta 2, treino 12): o passo 8 termina com ele reconectado, então desconecte de novo antes (`DELETE /professores/1/alunos/2` com `HP`, `204`). Com ele sem professor, o `POST` dá `200` do mesmo jeito. O botão não depende de professor.
   - **Sem check-in** (atleta 1: `DELETE /atletas/1/atividades/5/checkin` com `H1`, `204`; o treino 5 volta com `checkin` `null`): o `POST` dá `200`, `pronto`, `origem_texto` `ia`. O botão e o rascunho funcionam também sem check-in (resposta 5 do Angelo, 30/11).
   - **O professor vê o da IA que o aluno gerou, marcado** (`GET .../feedbacks?...atividade_id=1` e `GET /professores/1/alunos/1/treinos/1` com `HP`): `feedback_ia` `pronto`, `origem_texto` `ia` e o rodapé. Antes do toque do aluno, `feedback_ia` é `null` na tela do professor. O professor só vê o próprio texto e, da IA, o `pronto` em dia e já mostrado ao aluno.
   - **Limite:** 10 pedidos à IA por hora por conta (o guardado em dia não conta). A frase do `429` é "Você fez 10 pedidos à IA na última hora." (não rodado; `tests/rotas/test_feedback_ia.py`).
10. **Os feedbacks automáticos antigos só no toque, e o worker que não gera mais sozinho** ([[modulos/worker]]; ADR 0019, item 2):
    - **Sem `--operador` nada é gerado:** `uv run python -m worker.gerar_feedback --atleta "Atleta Fixture Chat A"` imprime "feedback: nada gerado. A geracao automatica acabou (ADR 0019); o atleta pede no app. Operador: use --operador." (sem acento, como no código) e sai `0`, sem abrir o banco nem chamar o provedor. Um agendamento antigo que sobrou na máquina não gera mais nada.
    - **O operador, à mão, gera texto que o atleta ainda não vê:** `LLM_PROVIDER=falso uv run python -m worker.gerar_feedback --atleta "Atleta Fixture Chat A" --operador --limite 3`. Esperado, **na ordem escrita** (o passo 9 já tocou treinos do atleta 1): `gerados=3 sem_feedback=0 ignorados=1 adiados=6 erros=0`. Rodando este passo **antes** do 9, sai `ignorados=0 adiados=8`. No banco (`select atividade_id, estado, exibido_em is not null from feedback_treino`): as 3 linhas geradas pelo operador (treinos 2, 3 e 4) ficam `pronto`, com `exibido_em` **nulo**.
    - **O texto antigo só sai no toque, sem nova chamada ao provedor:** `GET /atletas/1/atividades/1` (e 2, 3, 4) traz `feedback` `null` e `feedback_ia.estado` `nao_pedido`, sem texto. O `POST /atletas/1/feedback-ia` no treino 1 devolve o `pronto` guardado **sem** subir `uso_ia` (`select count(*) from uso_ia` igual antes e depois); num treino sem texto guardado (por exemplo o 6; o 4 já tem, o operador o gerou), o `POST` gera na hora e `uso_ia` sobe 1.
    - **Nenhuma rotina chama o comando.** O que existia da Meta 9 (`worker.gerar_feedback` em lote) ficou só para o operador; a busca diária do Garmin não gera feedback.
11. **Os testes da API (SQLite em memória, sem rede):**
    ```
    uv run pytest services/api/tests/rotas/test_feedback_professor.py services/api/tests/rotas/test_feedback_ia.py services/api/tests/rotas/test_atividade_feedback.py \
      services/api/tests/rotas/test_consentimento.py services/api/tests/rotas/test_feedback_transicao.py services/api/tests/servicos/test_rascunho_pedido.py \
      services/api/tests/servicos/test_feedback_0019_dados.py services/api/tests/explicacao/test_checagens_rascunho.py \
      services/api/tests/explicacao/test_oraculo_feedback_professor.py services/worker/tests/test_gerar_feedback.py -q
    ```
    Esperado: `482 passed, 3 skipped` (o oráculo é [[metricas/feedback-professor-oraculo]]). A suíte inteira (`uv run pytest -q` na raiz) está na seção "Resultado".
12. **O app (testes sem Node instalado, com a imagem `node:22`).** Em `apps/mobile`, `npm ci` na primeira vez e `npx jest`. Sem Node na máquina, num clone em LF: `docker run --rm -v <pasta do clone>:/w -w /w/apps/mobile node:22 sh -c "npm ci && npx jest"` (no Git Bash do Windows, ponha `MSYS_NO_PATHCONV=1` antes do `docker`; o clone precisa ter `docs/`, ver o `tema.test.tsx` em "Resultado"). Esperado, só nas suítes da meta (`npx jest TelaEscreverFeedback feedbackNaFicha feedbackAluno CartaoFeedback`): 4 suítes, `97 passed`. A pasta inteira (`npx jest`) deu 876 passed e 5 falhas fora da meta (veja "Resultado"). As telas desta meta são a do professor (`TelaEscreverFeedback`, rota `/alunos/<id>/treino/<id>/feedback`) e o bloco do atleta (`CartaoFeedbackAluno`): testes `TelaEscreverFeedback`, `feedbackNaFicha`, `feedbackAluno` e `CartaoFeedback` ([[modulos/mobile]]). **Usam a API falsa do app** (`scripts/api-falsa-feedback-professor.js` e `scripts/api-falsa-feedback.mjs`), não o banco deste guia.
    **Ver a tela contra a API deste guia (opcional, não rodado por mim).** Suba a API com `CORS_ORIGENS=http://localhost:8087` e o Expo com `(cd apps/mobile && CI=1 EXPO_PUBLIC_API_URL=http://localhost:8097 npx expo start --web --port 8087)`; abra `http://localhost:8087` e entre com `professor1@exemplo.com`. **Não use a 8081 nem a 8082.**
13. **O `termo@2`: vínculo na `@1` cai para "sem consentimento" até o reaceite** ([[produto/termo-2-texto]], [[glossario]], "`termo_desatualizado`"). A API só aceita a versão vigente, então para simular um vínculo velho altere o banco da rodada (só o seu, sintético):
    ```
    docker exec treino-meta17-postgres-1 psql -U treino -d treino -c "update vinculo_professor_atleta set termo_versao='termo@1' where atleta_id=3"
    ```
    - **O atleta 3** (`GET /atletas/3/professores` com `H3`): o vínculo vem com `consentimento` `false`, `termo_versao` `termo@1`, `termo_desatualizado` `true` e `estado` `termo_desatualizado`; `termo_vigente` é `termo@2`.
    - **O professor não o vê:** `GET /professores/1/alunos` não traz o atleta 3; `GET /professores/1/alunos/3/resumo` e a tela de escrever do aluno 3 dão o `404` único (`atleta_nao_encontrado`).
    - **Aceitar a versão velha** (`PUT /atletas/3/professores/1/consentimento` com `{"termo_versao":"termo@1"}`): `409`.
    - **Reaceitar** (`PUT` com `{"termo_versao":"termo@2"}`): `200`, `consentimento` `true`, `termo_desatualizado` `false`, `estado` `ativo`. O professor volta a ver o aluno (`resumo` `200`) e o histórico dele (o vínculo e os dados não foram apagados).
14. **Limpar.** pare a API (Ctrl+C) e derrube o banco: `docker compose -p treino-meta17 -f infra/docker-compose.yml -f /caminho/saida/porta.yml down -v`. Isso apaga só o volume `treino-meta17_pgdata`; o banco do dia a dia não é tocado.

## Resultado da rodada de 14/12
- **Passos 1 a 10 e 13 (API, banco e worker de verdade):** todos deram o esperado descrito. Números que saíram na rodada (então com o `main` na `0023`): 23 migrações, `0023 (head)` (hoje o passo 2 dá 24 e `0024 (head)`); `atletas=2 treinos=16`; 12 feedbacks enviados, 10 exemplos e depois 7; `gerados=3 ... ignorados=1 adiados=6` na ordem escrita (`ignorados=0 adiados=8` com o passo 10 antes do 9); o `429` do rascunho na 11ª chamada da hora; `uso_ia` 2, 2 e 3 nos toques do passo 10.
- **Testes da meta (passo 11):** `482 passed, 3 skipped` em 67 s.
- **Suíte inteira da API e do worker, no Windows:** `4423 passed, 6 failed, 6 skipped` em 11 min. As 6 falhas **não são da Meta 17 e são do sistema, não do código**: 4 testes que comparam bytes de fixtures versionadas (o `git` do Windows trocou fim de linha, `core.autocrlf=true`: `test_carga_oraculo::test_zips_versionados_sao_os_do_gerador`, `test_fixtures_clima`, `test_fixtures_garmin`, `test_fixtures_saude`), um que espera permissão de arquivo `0600` (`test_buscar_garmin::test_arquivo_de_ids_tem_so_o_par_e_permissao_0600`; o Windows dá `0666`) e um que compara caminho com `/` (`test_e2e_meta3::test_3_nome_guardado_e_atleta_id_sha256`; o Windows usa `\`). Num clone em LF no Linux (o CI) elas passam; não rodei esse clone.
- **Testes do app (Node 22 no Docker, `npm ci` em cópia LF de `apps/mobile` e `packages`):** as 4 suítes da meta deram `97 passed`. A pasta inteira deu `65 suítes passaram, 6 falharam` (`876 passed, 5 failed`). As falhas são `BotaoEnviarFit`, `TelaCheckin`, `TelaInicio`, `TelaTrocarSenha` e `index` (estouro de tempo de 5 s e 20 s: o disco do Docker no Windows é lento, os testes levaram 65 s) e `tema.test.tsx` (lê `docs/design/tokens.md`, que a cópia não trazia). Nenhuma toca o feedback; **não** rodei de novo num ambiente rápido nem com `docs/` na cópia.

## O que é novo na Meta 17
- **Feedback do professor por treino** (#754, PR #771): `GET`, `PUT`, `DELETE` e `POST .../rascunho` sob `/professores/{id}/alunos/{atleta_id}/feedbacks`; texto até 700 caracteres, aparado, nunca reescrito nem checado; edição com "editado em dd/mm" ([[modulos/api]]).
- **Migração `0023`** (#753): `feedback_professor`, `feedback_ia_periodo`, `resumo_visto` e `uso_ia`; `feedback_treino` passa a ser um por atividade, com ou sem check-in ([[modulos/banco]]).
- **Botão "Gerar feedback da IA" e fim do automático** (#755, PR #772): `POST /atletas/{id}/feedback-ia`; `feedback_professor` e `feedback_ia` no `GET` da atividade; o campo `feedback` fica sempre `null`; `worker.gerar_feedback` só com `--operador`.
- **App do professor** (#758, PR #767) e **do atleta** (#759, PR #766), só treino ([[modulos/mobile]]).
- **`termo@2`** (#760, PR #785): novo aceite; vínculo na `@1` vale como sem consentimento.
- **Busca diária do Garmin** (#778, paralela): [[produto/meta-17-busca-diaria-agendador]].

## Achados do guia
- **O guia do professor rodou sobre o `main`, sem ver divergência de contrato entre o código e as notas de [[modulos/api]], [[modulos/banco]] e [[modulos/mobile]]**: rotas, `operationId`, `422` sem eco, `no-store`, 10 por hora, `exibido_em`, `feedback` sempre `null` e a visão do professor (só o dele e o da IA já pedida) batem.
- **Divergência de texto achada e corrigida: a ADR 0013 ainda se dizia "proposta" da 0019.** O cabeçalho e o adendo 6 diziam que o item 2 só deixaria de valer "quando a 0019 for aceita". A 0019 foi aceita em 30/11 e a #755 pôs o fim do automático no ar; os dois trechos agora dizem isso e apontam para este guia.
- **O texto do `worker.gerar_feedback` sem `--operador` não tem acento** ("A geracao automatica acabou"); a nota do worker escrevia só "nada gerado". Não é erro, só vale não procurar a frase com acento.
- **O provedor falso gera o mesmo texto para tudo** (rascunho, botão e operador): o estilo dos exemplos, o `texto_reprovado` e o `provedor_erro` só se veem nos testes ou no Groq. O rodapé que ele escreve ("Texto de teste ... Não é um feedback de verdade.") **vem na resposta** e o app o mostra; com o Groq o rodapé é outro.
- **Reaceitar ou reconectar zera os exemplos antigos daquele aluno** (regra 3 da ADR 0019): o professor volta a ver e editar o que escreveu, mas o texto antigo não volta a ser exemplo. É o previsto; vale avisar o Angelo se ele esperar o contrário.
- **A cota de rascunhos é da conta do professor** (todos os alunos juntos), como a do chat; deixe o `429` para o fim, senão não dá para fazer o passo 8 na mesma hora.
- **Lacuna de rodada:** o `422 atividade_sem_rascunho` (`multiesporte_pai`, `troca`) não foi rodado porque as fixtures do chat não têm esses treinos; só pelos testes.
- **Teste de tela não é teste de tela viva:** as 4 suítes do app passam contra a API falsa do app, não contra a API deste guia. A QA da meta e o `design-ok` da Lia (spec reescrita em 07/12) seguem pendentes.

Pendente fora deste guia: os resumos semanal e quinzenal (Meta 18), a rodada no Groq e a QA da meta.
