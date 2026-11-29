---
tipo: guia
status: em-uso
dono: nina
atualizado: 2026-11-29
links: [[produto/meta-14-como-rodar]], [[produto/meta-11-como-rodar]], [[produto/roadmap]], [[produto/termo-1-texto]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0016-login-e-deploy-do-piloto]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/professor-e-conexoes]], [[design/telas/inicio-v5-direcoes]], [[modulos/api]], [[modulos/banco]], [[modulos/mobile]], [[glossario]]
---
# Meta 15: como rodar as conexões por código de convite

Passo a passo com **dado sintético** e **sem rede**: um professor gera um código, o atleta consulta e aceita, os dois lados veem a lista e qualquer um desfaz. Mostra também o que o código **não** deixa passar (código vencido, usado ou cancelado, 5 falhas) e o que acontece com um vínculo antigo no `termo@0`. Decisão: [[decisoes/0018-conexoes-professor-atleta-por-convite]]. Texto do termo: [[produto/termo-1-texto]]. Telas: [[design/telas/professor-e-conexoes]].
**Repositório público:** só valores inventados aqui (`@exemplo.com`, `Carlos Fixture`, `Atleta Fixture ...`). **Nunca** ponha código de convite, e-mail, nome ou treino reais num arquivo do repositório, numa issue, num PR ou numa captura. Os códigos que aparecem abaixo são de uma rodada local e já não valem.

**Situação da verificação (#668, Nina, 29/11):** os passos 1 a 9, 11 e 12 foram rodados de verdade numa worktree do `main` (`c966e58`), com o banco `treino-meta15` (Postgres na 5483, API na 8093) e o provedor falso. **Nada usou a rede e o Groq não foi chamado.** Os números e as respostas abaixo são os que saíram; os códigos mudam a cada rodada. Banco e API foram derrubados no fim.
**Não rodado nesta revisão:**
- **a tela contra a API de verdade:** o passo 12 usa a API falsa do app (capturas); a ligação da tela à API deste guia (passo 12) está descrita, não rodada por mim. O Expo web contra o banco deste guia fica para a QA da Bia;
- **o celular de verdade e o leitor de tela;**
- **o passo do Angelo (passo 10):** está descrito para a máquina dele, **não foi executado** por mim (é o banco e a API dele).

## Antes de começar
- Comandos na **raiz** do repositório (onde não disser o contrário), pasta de trabalho fora do git (abaixo, `/caminho/saida`), `uv`, Docker, `curl`, `python3` e, para os testes e as capturas do app, `node` com `npm`.
- **Não use o banco do seu dia a dia** (porta 5433) nem as portas 8000, 8001, 8081 e 8082. Rode com `-p treino-meta15`. Abaixo: 5483 (Postgres) e 8093 (API).
- **Numa worktree não existe `.env`.** O guia põe `DATABASE_URL` e `LLM_PROVIDER` no ambiente do comando. O aviso do `uv` sobre `VIRTUAL_ENV` é só aviso.
- **Toda rota exige sessão** (ADR 0016): sem ela, `401`. Por isso o guia cria contas (passo 3) e entra com `POST /sessao`.
- Três papéis nos comandos: `HP` é o cabeçalho `Authorization: Bearer <token>` do professor Carlos (conta `professor1@exemplo.com`, `professor_id` 1); `HM` o da Marina (`professor2@exemplo.com`, id 2); `H1` a `H4` os dos atletas 1 a 4. Cada `POST /sessao` devolve um `token`.

## Passo a passo
1. **Subir o Postgres.** Salve `/caminho/saida/porta.yml` com
   ```
   services:
     postgres:
       ports: !override
         - "5483:5432"
   ```
   e rode:
   ```
   docker compose -p treino-meta15 -f infra/docker-compose.yml -f /caminho/saida/porta.yml up -d
   export DATABASE_URL="postgresql+psycopg://treino:treino@localhost:5483/treino"
   ```
   Esperado: `treino-meta15-postgres-1` `healthy`.
2. **Instalar e migrar:**
   ```
   uv sync
   (cd services/api && uv run alembic upgrade head && uv run alembic current)
   ```
   Esperado: 21 linhas `Running upgrade` e `0021 (head)`. A nova é a `0021` (`convite`, `tentativa_convite`, `vinculo.convite_id`, `consentimento_evento.convite_id`), em [[modulos/banco]].
3. **Um professor, dois professores e quatro atletas fictícios, com contas.**
   - Salve `/caminho/saida/fx/identidade.json`:
     ```json
     {
       "assessoria": "Assessoria Fixture Meta 15",
       "professores": [{"nome": "Carlos Fixture"}, {"nome": "Marina Fixture"}],
       "professor_do_piloto": "Carlos Fixture",
       "atletas": [
         {"nome": "Atleta Fixture Ana", "vinculos": []},
         {"nome": "Atleta Fixture Bruno", "vinculos": []},
         {"nome": "Atleta Fixture Davi", "vinculos": []},
         {"nome": "Atleta Fixture Velho", "vinculos": [{"professor": "Carlos Fixture", "consentimento_em": "2025-11-10T12:00:00+00:00"}]}
       ]
     }
     ```
     O `Velho` é o atleta com um **vínculo antigo** (do operador, antes dos convites): serve ao passo 8. Os outros três nascem sem vínculo.
   - Carregue: `uv run python -m worker.carregar_professor --fixtures /caminho/saida/fx`. Esperado: `professores=2 atletas=4 vinculos=1` e `PROFESSOR_ID=1`. Ids: professores 1 (Carlos) e 2 (Marina); atletas 1 Ana, 2 Bruno, 3 Davi, 4 Velho.
   - As contas (senha sintética, só para esta máquina):
     ```
     printf 'senha-sintetica-15' | uv run python -m worker.conta criar --email professor1@exemplo.com --professor 1 --senha-stdin
     printf 'senha-sintetica-15' | uv run python -m worker.conta criar --email professor2@exemplo.com --professor 2 --senha-stdin
     printf 'senha-sintetica-15' | uv run python -m worker.conta criar --email atleta1@exemplo.com --atleta 1 --senha-stdin
     ```
     e do mesmo jeito `atleta2` (`--atleta 2`), `atleta3` (`--atleta 3`) e `atleta4` (`--atleta 4`). Esperado: `conta criada` nas seis.
   - **Para o passo 8**, o vínculo do `Velho` precisa estar na versão antiga do termo. O carregador grava a versão vigente; volte a `termo@0-provisorio` no banco:
     ```
     docker exec treino-meta15-postgres-1 psql -U treino -d treino -c "update vinculo_professor_atleta set termo_versao='termo@0-provisorio' where atleta_id=4"
     ```
     Esperado: `UPDATE 1`.
4. **Subir a API com o provedor falso e entrar:**
   ```
   (cd services/api && LLM_PROVIDER=falso uv run uvicorn app.main:app --port 8093)
   ```
   Esperado: `curl -s -o /dev/null -w '%{http_code}\n' localhost:8093/openapi.json` dá `200`. Entre com cada conta (`POST /sessao`, corpo `{"email":"professor1@exemplo.com","senha":"senha-sintetica-15"}`) e guarde os tokens. Esperado para o professor: `papel` `professor`, `professor_id` 1, `troca_de_senha_obrigatoria` `false`.
   - O termo: `curl -s -H "$H1" localhost:8093/termo-de-consentimento` dá `versao` `termo@1`, `provisorio` `true`, o `texto` e `escopo` com 7 itens em `ve` e 4 em `nao_ve` ([[produto/termo-1-texto]]).
5. **O professor gera o código; o atleta consulta e aceita.**
   - **Gerar** (a etiqueta é opcional, até 40 caracteres, só o professor a vê):
     ```
     curl -s -X POST -H "$HP" localhost:8093/professores/1/convites -H 'content-type: application/json' -d '{"etiqueta":"Ana"}' -w ' [%{http_code}]\n'
     ```
     Esperado: `201` com `convite_id`, `codigo` (formato `XXXX-XXXX`, 8 caracteres sem `0 O 1 I L`), `expira_em` (48 h) e `expira_texto` ("Vale até 01/12, 18:04", horário de São Paulo). **O código só aparece nesta resposta**: guarde-o (`COD`). A lista (`GET /professores/1/convites`, que devolve uma **lista pura**, sem envelope) mostra o convite `aberto` com a etiqueta e **sem** o código.
   - **Papel errado e sem sessão:** o atleta que tenta gerar (`POST /professores/1/convites` com `H1`) recebe `404` `professor_inexistente`; sem cabeçalho, `401`.
   - **Consultar** (não cria nem gasta nada): `POST /atletas/1/convites/consulta` com `H1` e `{"codigo":"<COD>"}`. Esperado: `200` com `professor.nome` `Carlos Fixture` e `termo` (`versao` `termo@1`, `provisorio` `true`, `texto`, `escopo`). O código vale em **minúsculas e sem hífen** (`k86jeh3c`). O professor que consulta recebe `404` `atleta não encontrado`. Depois da consulta o convite **segue `aberto`**.
   - **Aceitar com o termo velho:** `POST /atletas/1/conexoes` com `{"codigo":"<COD>","termo_versao":"termo@0-provisorio"}` dá `409` `termo_desatualizado` ("o termo mudou: leia a versão atual") e **não gasta o código**.
   - **Aceitar:** o mesmo corpo com `"termo_versao":"termo@1"` dá `201` com `professor_id`, `nome`, `consentimento_em` e `termo_versao` `termo@1`. Aceitar **é** consentir: o vínculo e o consentimento nascem na mesma operação.
   - **Usar de novo:** o mesmo código por outro atleta (`POST /atletas/2/conexoes` com `H2`) dá `404` `convite_invalido`. O convite agora é `usado` (e a etiqueta some da lista).
6. **As duas listas e o segundo professor.**
   - **Lista da Ana** (`GET /atletas/1/professores`): `professores` com Carlos, `estado` `ativo`, `conectado_texto` "Conectado desde 29/11/26", e `seu_professor` pronto (`texto` "Carlos vê seus treinos e check-ins", `quantidade` 1, `rotulo_falado` "Carlos Fixture vê seus treinos e check-ins. Abre suas conexões.").
   - **Lista do Carlos** (`GET /professores/1/alunos`, também **lista pura**, sem envelope `{...}`: o primeiro caractere da resposta é `[`): a Ana, com `conectado_texto` e `ultimo_treino_texto` "Sem treino nos últimos 14 dias" (a Ana não tem treino). O `Velho` **não** aparece (passo 8).
   - **Vários professores:** a Marina gera um convite (`POST /professores/2/convites` com `HM`) e a Ana aceita. A lista da Ana passa a ter Carlos e Marina, em ordem de nome, e o `seu_professor` vira uma linha só: `texto` "Carlos e mais 1 veem seus treinos", `quantidade` 2, com o `rotulo_falado` completo ("Carlos Fixture e Marina Fixture veem seus treinos e check-ins. Abre suas conexões.").
   - **Já conectado:** o Carlos gera outro convite e a Ana tenta aceitar. Esperado: `409` `ja_conectado` ("você já está conectado a este professor") e o convite **continua `aberto`** (o código não foi gasto). Conta de professor que tenta aceitar recebe `404` `atleta não encontrado`.
7. **O que não vale (404 sempre igual) e o limite de falhas.**
   - **Quatro casos, uma resposta.** Com o Bruno (`H2`), consulte quatro códigos: um **cancelado** (`DELETE /professores/1/convites/<id>` dá `204`; cancelar de novo dá `409` `convite_nao_aberto`), um **vencido** (force no banco: `update convite set expira_em = now() - interval '1 hour' where id = <id>`), um **usado** (o do passo 5) e um que **nunca existiu** (`ZZZZ-ZZZZ`). Esperado: os quatro dão o **mesmo** `404`, byte a byte: `{"detail":[{"loc":["body","codigo"],"msg":"código inválido","type":"convite_invalido"}]}`. A lista do professor mostra os estados `vencido`, `cancelado` e `usado`. O app não consegue distinguir os casos, de propósito.
   - **Atenção, o Bruno fica travado:** o passo 5 (o Bruno tenta o código já usado) conta **1 falha** e estes quatro códigos contam **4**: são **5 falhas em 15 minutos** na conta dele. A quinta ainda dá `404`, mas a partir daí **qualquer** consulta ou aceite do Bruno dá `429` por 15 minutos, até com código certo. Se for usar o Bruno de novo, espere a janela passar, ou use outro atleta (o guia usa a Davi no limite para não prender o Bruno).
   - **Cinco falhas e o `429`.** Com a Davi (`H3`, atleta 3), consulte `ZZZZ-ZZZZ` cinco vezes (`404` nas cinco). Em seguida consulte um código **certo** (gere outro convite). Esperado: `429`, cabeçalho `retry-after: 900` e corpo `{"detail":"muitas tentativas","espere_s":900,"espere_texto":"Você pode tentar de novo em 15 min."}`. Enquanto durar a janela (15 minutos, por conta), **até o código certo é recusado**, e o convite do código certo segue `aberto`. O app mostra o `espere_texto` pronto. Só as falhas contam: `409` e sucesso não contam.
8. **`termo@0` cai: o vínculo antigo do `Velho`.**
   - No banco: `select atleta_id, termo_versao, consentimento_em is not null from vinculo_professor_atleta where atleta_id=4` dá `4|termo@0-provisorio|t`.
   - **Do lado do `Velho`** (`GET /atletas/4/professores` com `H4`): `termo_vigente` `termo@1`; o Carlos aparece com `estado` `termo_desatualizado`, `consentimento` `false`, `termo_desatualizado` `true` e `conectado_texto` nulo. O `seu_professor` é o convite do Início: "Tem um código do seu professor?", `quantidade` 0, `acao` "Digitar".
   - **Do lado do Carlos** (`GET /professores/1/alunos`): o `Velho` **não aparece**. Vínculo na `@0` vale como **sem consentimento** até o novo aceite (o filtro único `atletas_do_professor` não deixa passar).
   - **Voltar:** reconectar com um **código novo** preenche o vínculo antigo: o `Velho` gerou o convite com o Carlos, aceitou com `termo@1` (`201`) e o banco continuou com **uma só linha** de vínculo, agora com `termo@1` e `convite_id`, `estado` `ativo`. Também funciona o `PUT /atletas/4/professores/1/consentimento` com `{"termo_versao":"termo@1"}`: dá `200`, o estado volta a `ativo` e o Carlos passa a ver o `Velho`.
9. **Desfazer pelos dois lados.**
   - **Atleta desfaz:** `DELETE /atletas/1/conexoes/2` com `H1` (a Ana tira a Marina) dá `204`. De novo: `404` `vínculo não encontrado`. A lista da Marina (`GET /professores/2/alunos`) volta **vazia**, na hora.
   - **Professor desfaz:** `DELETE /professores/1/alunos/1` com `HP` (o Carlos tira a Ana) dá `204`. De novo: `404` `atleta_nao_encontrado` (o mesmo `404` de aluno que não existe ou é de outro professor).
   - **Depois:** a lista da Ana volta **vazia** e o `seu_professor` vira o convite ("Tem um código do seu professor?"). **Nenhum aviso** vai ao outro lado. Desfazer **apaga a linha do vínculo**; reconectar é sempre com código novo. O que o professor já confirmou (o tipo de um treino) e os dados do atleta **continuam**.
   - **O caminho antigo** `DELETE /atletas/4/professores/1/consentimento` é o apelido do desfazer: dá `204` e apaga o vínculo (`select count(*) from vinculo_professor_atleta where atleta_id=4` dá `0`).
   - **O registro:** `consentimento_evento` ganhou uma linha por ação (`aceito`, `revogado` quando o atleta desfaz, `desfeito_pelo_professor` quando o professor desfaz), com `termo_versao` e `convite_id`. Os eventos ficam depois do vínculo apagado (só saem com a conta).
10. **Para o Angelo: reconectar o vínculo de teste dele, na máquina dele.** O vínculo que ele tinha foi criado antes pelo operador, sem consentimento (o comando saiu na #670), ou aceito no `termo@0`. Com o `termo@1` ele **cai para "sem consentimento"** (o passo 8 mostra o efeito). Para reconectar, **sem nada do dado dele no repositório** e sem tocar no banco por SQL:
    1. Atualize o código (`git pull` na `main`), migre o **banco dele** (`cd services/api && uv run alembic upgrade head`, que aplica a `0021`) e reinicie a API e o Expo dele (portas dele, 8001 e 8082). Nada deste guia usa essas portas.
    2. Entre no app **como professor** (a conta de professor dele), aba **Alunos**, **Convidar**: dê um nome opcional ao convite e toque em **Gerar código**. Anote o código (ele **não aparece de novo**; se perder, cancele o convite e gere outro). Vale 48 horas e serve uma vez.
    3. Saia e entre **como atleta** (a conta de atleta dele). Em **Conta, Conexões**, o professor antigo aparece como **"Aguardando você"** (vínculo sem aceite ou no `termo@0`). Toque em **Tenho um código**, digite o código e **Continuar**. A tela mostra **quem convidou** e o **termo inteiro** (provisório) com as listas "o que ele vai ver" e "o que ele NÃO vai ver".
    4. Marque **Li e concordo** e toque em **Aceitar e conectar**. O aceite **é** o consentimento e **preenche o vínculo antigo**. Volta a Conexões com "Você está conectado a ...". No professor, a aba Alunos mostra o atleta e o Início do atleta mostra a linha "Seu professor".
    5. **Se o código não funcionar:** `404` "Código não encontrado ou não vale mais" quer dizer inexistente, vencido, usado ou cancelado (o app não diz qual); gere outro. "Muitas tentativas" é a janela de 15 minutos do passo 7. **Não escreva o código, o e-mail nem o nome dele** em issue, PR, captura nem arquivo do repositório.
    - O termo continua **provisório** até a consulta de LGPD ([[produto/termo-1-texto]]); só o Angelo e dado sintético, nenhum aluno real.
11. **Os testes:**
    ```
    uv run pytest services/api/tests/rotas/test_convites_professor.py services/api/tests/rotas/test_conexoes_convite.py \
      services/api/tests/rotas/test_desfazer_e_listas.py services/api/tests/rotas/test_consentimento.py -q
    ```
    Esperado: `77 passed, 1 skipped` (SQLite em memória por padrão; o banco deste guia não é tocado). No app, em `apps/mobile` (`npm ci` na primeira vez):
    ```
    npx jest __tests__/TelaCodigo.test.tsx __tests__/TelaAceitar.test.tsx __tests__/TelaConexoes.test.tsx __tests__/TelaConvidar.test.tsx \
      __tests__/TelaAlunos.test.tsx __tests__/TelaInicio.test.tsx __tests__/conexoesApi.test.ts __tests__/conexoesLista.test.ts \
      __tests__/alunosApi.test.ts __tests__/rotasConexoes.test.tsx __tests__/rotaAlunos.test.tsx __tests__/rotaConvidar.test.tsx
    ```
    Esperado: 12 suítes, `147 passed`.
12. **As telas (capturas por comando).** Em `apps/mobile`, na primeira vez `npx playwright install chromium-headless-shell`. Depois:
    ```
    CAPTURAS_PASTA=/caminho/saida/capturas npm run capturas -- --so=conexoes-aceitar,conexoes-dois,alunos-so-convites,convidar-codigo
    ```
    Esperado: `OK: 16 capturas` (quatro telas, claro e escuro, 390 e 1280). **Usa a API falsa do app** (`apps/mobile/scripts/api-falsa.mjs`, dado sintético), não o banco deste guia. As outras rotas estão em `apps/mobile/scripts/capturas-lib.js`: `conexoes-*` (codigo, erros, desfazer, o que ele vê, termo mudou), `alunos-*` e `convidar-*`.
    **Ver a tela contra a API deste guia (opcional).** Pare a API do passo 4 e suba de novo liberando a origem do Expo; o CORS só libera a origem escrita em `CORS_ORIGENS` (por padrão, a 8081):
    ```
    (cd services/api && LLM_PROVIDER=falso CORS_ORIGENS=http://localhost:8084 uv run uvicorn app.main:app --port 8093)
    (cd apps/mobile && CI=1 EXPO_PUBLIC_API_URL=http://localhost:8093 npx expo start --web --port 8084)
    ```
    Abra `http://localhost:8084` com **`localhost`**, não com `127.0.0.1` (outra origem faz a tela mostrar "Não foi possível falar com o servidor"). Entre com `atleta1@exemplo.com` (ou `professor1@exemplo.com`) e a senha do passo 3. **Não use a 8081 nem a 8082** (a 8082 é o Expo do Angelo). Esta ligação não foi rodada por mim; a QA da Bia exercitou o fluxo pelos testes e2e (#669).
13. **Limpar.** Pare a API (Ctrl+C) e derrube o banco: `docker compose -p treino-meta15 -f infra/docker-compose.yml -f /caminho/saida/porta.yml down -v`. Isso apaga só o volume `treino-meta15_pgdata`; o banco do dia a dia não é tocado.

## O que é novo na Meta 15
- **Rotas de convite e conexão** (adendo 20 da [[decisoes/0004-contrato-tela-evolucao]]): gerar, listar e cancelar convites do professor; consulta e aceite do código; desfazer pelos dois lados; `GET /professores/{id}/alunos`; `GET /atletas/{id}/professores` com `seu_professor` e `conectado_texto`. [[modulos/api]].
- **`termo@1`, provisório**, com `escopo` (`ve[]`, `nao_ve[]`) no termo e na consulta ([[produto/termo-1-texto]]). Vínculos na `@0` valem como sem consentimento até o novo aceite.
- **Tabelas** `convite` e `tentativa_convite` e as colunas `convite_id` (migração `0021`), em [[modulos/banco]].
- **Telas do app:** Conta, Conexões (lista, "Tenho um código", aceitar, desfazer), a aba Alunos do professor com Convidar e a linha "Seu professor" no Início ([[modulos/mobile]]).

## Achados do guia
- **O `worker.carregar_professor` grava a versão vigente do termo**, não a `@0`. Para ver o `termo@0` cair, o guia volta a versão por SQL (passo 3). Com um banco antigo (de antes da Meta 15) o efeito aparece sozinho.
- **Cancelar um convite já cancelado dá `409` `convite_nao_aberto`**, não `404`: o convite existe, só não está mais aberto. Já desfazer duas vezes dá `404`.
- **O `PUT` do reaceite troca a data de "Conectado desde"**: depois do reaceite do `Velho`, o texto passou de 10/11/25 para a data de hoje.
- **A linha "Seu professor" usa só o primeiro nome** do professor ("Carlos vê ..."); com nomes que começam igual, a linha não distingue. O `rotulo_falado` traz os nomes completos.
- O limite de 5 falhas conta por **conta de atleta**: uma conta travada não trava as outras.

Pendente fora deste guia: a ficha do aluno, o chat do professor e o feedback escrito pelo professor são da Meta 16 ([[produto/roadmap]]).
