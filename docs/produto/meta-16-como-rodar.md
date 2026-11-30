---
tipo: guia
status: em-uso
dono: nina
atualizado: 2026-11-30
links: [[produto/meta-15-como-rodar]], [[produto/meta-14-como-rodar]], [[produto/roadmap]], [[decisoes/0017-chat-do-atleta]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0012-check-in-pos-treino]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0016-login-e-deploy-do-piloto]], [[design/telas/professor-e-conexoes]], [[metricas/checagens-chat]], [[metricas/chat-professor-oraculo]], [[modulos/api]], [[modulos/banco]], [[modulos/mobile]], [[modulos/chat]], [[glossario]]
---
# Meta 16: como rodar a ficha do aluno e o chat do professor

Passo a passo com **dado sintético**, **sem rede** e **sem Groq**: um professor e dois atletas conectados por código; a ficha (resumo, treinos, semana); os textos neutros para o professor; o `404` do aluno desconectado; o chat do professor (perguntar, recusa da Evolução, frase de dor por papel, cota própria, perguntas prontas); as conversas apagadas ao desfazer; e o check-in de um treino antigo com "Registrado depois". Decisões: [[decisoes/0017-chat-do-atleta]] (adendo 1) e [[decisoes/0018-conexoes-professor-atleta-por-convite]] (item 6). Spec das telas: [[design/telas/professor-e-conexoes]]. Mapa do chat: [[modulos/chat]].
**Repositório público:** só valores inventados aqui (`@exemplo.com`, `Atleta Fixture ...`, `Carlos Fixture`). **Nunca** ponha código de convite, e-mail, nome, treino, pergunta ou resposta reais num arquivo do repositório, numa issue, num PR ou numa captura. Os códigos de convite não aparecem neste guia (cada rodada gera os seus).

**Situação da verificação (#710, Nina, 30/11):** os passos 1 a 13 foram rodados de verdade numa worktree do `main` (`4854dfc`), com o banco `treino-meta16` (Postgres na 5486, API na 8096) e o provedor falso. **Nada usou a rede e o Groq não foi chamado.** As portas 5433, 8001 e 8082 (do Angelo) não foram tocadas. Os números abaixo são os que saíram; as datas andam com o dia em que se roda (rodei em 30/11). Banco e API foram derrubados no fim.
**Não rodado nesta revisão:**
- **a tela contra a API de verdade** (Expo web na API deste guia): o passo 11 usa a API falsa do app (capturas) e os testes; a ligação está descrita no passo 11, não rodada por mim. Fica para a QA da Bia (#711);
- **o Groq** (a rodada de #712 é do Theo, com o sim do Angelo na hora);
- **o celular de verdade e o leitor de tela**;
- **a exclusão da conta** apagando as conversas do professor: só pelos testes (`test_chat_desconexao.py` e o oráculo), não pelo comando `worker.excluir_conta`.

## Antes de começar
- Comandos na **raiz** do repositório (onde não disser o contrário), pasta de trabalho fora do git (abaixo, `/caminho/saida`), `uv`, Docker, `curl`, `python3` e, para os testes e as capturas do app, `node` com `npm`.
- **Não use o banco do seu dia a dia** (porta 5433) nem as portas 8000, 8001, 8081 e 8082. Rode com `-p treino-meta16`. Abaixo: 5486 (Postgres) e 8096 (API).
- **Numa worktree não existe `.env`.** O guia põe `DATABASE_URL` e `LLM_PROVIDER` no ambiente do comando. O aviso do `uv` sobre `VIRTUAL_ENV` é só aviso (`unset VIRTUAL_ENV` some com ele).
- **Toda rota exige sessão** (ADR 0016): sem ela, `401`. O guia cria contas (passo 3) e entra com `POST /sessao`. Abaixo, `HP` é `Authorization: Bearer <token>` do professor Carlos (conta `professor1@exemplo.com`, `professor_id` 1), `HM` o da Marina (`professor2@exemplo.com`, id 2) e `H1`, `H2`, `H3` os dos atletas 1, 2 e 3.
- **Os treinos são relativos a hoje** (o `carregar_chat` desloca as datas): a ficha olha os últimos 14 dias e o chat os últimos 28.

## Passo a passo
1. **Subir o Postgres.** Salve `/caminho/saida/porta.yml` com
   ```
   services:
     postgres:
       ports: !override
         - "5486:5432"
   ```
   e rode:
   ```
   docker compose -p treino-meta16 -f infra/docker-compose.yml -f /caminho/saida/porta.yml up -d
   export DATABASE_URL="postgresql+psycopg://treino:treino@localhost:5486/treino"
   ```
   Esperado: `treino-meta16-postgres-1` `healthy`.
2. **Instalar e migrar:**
   ```
   uv sync
   (cd services/api && uv run alembic upgrade head && uv run alembic current)
   ```
   Esperado: 22 linhas `Running upgrade` e `0022 (head)`. A `0022` só cria um índice em `conversa (dono_conta_id, atleta_id)`, sem coluna nova ([[modulos/banco]]).
3. **Dois professores, três atletas fictícios e contas.**
   - Salve `/caminho/saida/fx/identidade.json` só com os professores (os atletas vêm do próximo item):
     ```json
     {
       "assessoria": "Assessoria Fixture Meta 16",
       "professores": [{"nome": "Carlos Fixture"}, {"nome": "Marina Fixture"}],
       "professor_do_piloto": "Carlos Fixture",
       "atletas": []
     }
     ```
     `uv run python -m worker.carregar_professor --fixtures /caminho/saida/fx`. Esperado: `professores=2 atletas=0 vinculos=0` e `PROFESSOR_ID=1`.
   - Os atletas **com treino** são os das fixtures do chat: `(cd services/api && uv run python -m worker.carregar_chat)`. Esperado: `atletas=2 treinos=16` e `atleta_a=1  atleta_b=2` (`Atleta Fixture Chat A`, corredora, 11 treinos com check-in; `Chat B`, natação e ciclismo, 5 treinos). **Use os ids que o comando imprimir** nos passos abaixo.
   - Um atleta **sem treino**: troque o `"atletas": []` do `identidade.json` por `"atletas": [{"nome": "Atleta Fixture Sem Treino", "vinculos": []}]` e rode o `carregar_professor` de novo. Esperado: `professores=2 atletas=1 vinculos=0`; ele fica com o id 3.
   - As contas (senha sintética, só para esta máquina):
     ```
     printf 'senha-sintetica-16' | uv run python -m worker.conta criar --email professor1@exemplo.com --professor 1 --senha-stdin
     ```
     e do mesmo jeito `professor2` (`--professor 2`), `atleta1`, `atleta2` e `atleta3` (`--atleta 1`, `2`, `3`). Esperado: `conta criada` nas cinco.
4. **Subir a API com o provedor falso e entrar:**
   ```
   (cd services/api && LLM_PROVIDER=falso uv run uvicorn app.main:app --port 8096)
   ```
   Esperado: `curl -s -o /dev/null -w '%{http_code}\n' localhost:8096/openapi.json` dá `200`. Entre com cada conta (`POST /sessao`, corpo `{"email":"professor1@exemplo.com","senha":"senha-sintetica-16"}`) e guarde os tokens. Esperado para o professor: `papel` `professor`, `professor_id` 1.
5. **Conectar por código (o professor gera, o atleta aceita).** Para os atletas 1 e 2 (e, no passo 8, o 3):
   - `POST /professores/1/convites` com `HP` e `{"etiqueta":"Chat A"}` dá `201` com `convite_id`, `codigo` e `expira_texto`. **O código só aparece nesta resposta**: guarde-o.
   - `POST /atletas/1/convites/consulta` com `H1` e `{"codigo":"<COD>"}` dá `200` com `professor.nome` `Carlos Fixture` e o termo (`termo@1`).
   - `POST /atletas/1/conexoes` com `{"codigo":"<COD>","termo_versao":"termo@1"}` dá `201` (`professor_id` 1, `consentimento_em`).
   - Repita com o atleta 2 (`H2`, etiqueta `Chat B`). Esperado: `GET /professores/1/alunos` (lista pura) traz os dois, com `conectado_texto` "Conectado desde 30/11/26" e `ultimo_treino_texto` ("Último treino: sáb, 28/11" e "Último treino: dom, 29/11"). Detalhes das conexões em [[produto/meta-15-como-rodar]].
6. **A ficha do aluno** ([[modulos/api]], "Ficha do aluno"; spec em [[design/telas/professor-e-conexoes]]). Todas `GET` sob `/professores/1/alunos/1/...` com `HP`:
   - **Resumo** (`/resumo`): `200` com `nome`, `conectado_texto`, `periodo_texto` "Últimos 14 dias", `ultimo_treino_texto`, `carga`, `recuperacao` e `checkins_recentes` (4 no período, com `pse_texto`, `sensacao_texto`, `atalhos` e `observacao_texto`). **Com estas fixtures a carga e a recuperação vêm vazias**: `carga.aviso` `sem_carga_calculada` (`sem_dados_saude`: as fixtures não têm FC de repouso nem máxima) e `recuperacao.estado` `sem_dados`. É o estado "sem dado" da tela, não um erro.
   - **Treinos** (`/treinos`): `200` com `limite` 20 e 11 itens (o mesmo corpo da lista do atleta), `checkin_estado` `feito` e `feedback_estado` `pendente`.
   - **Um treino** (`/treinos/1`): `200` com o mesmo corpo do treino do atleta (esforços, carga, linha de base `linha_base@3`, check-in). A linha de base está `aprendendo` ("4 de 8 treinos do tipo leve nas últimas 12 semanas").
   - **Semana** (`/semana-padrao`): `200` com `vigente` `null` e `vigencias` vazio (a atleta não definiu semana-padrão).
   - **Sem treino** (aluno 3, `Sem Treino`, conectado como no passo 5): `resumo` com `sem_treinos` `true`, `sem_treinos_texto` "Ainda não há treinos. Quando o primeiro for sincronizado, ele aparece aqui." e `ultimo_treino_texto` "Sem treino em 14 dias" (21 caracteres; na lista de Alunos a frase cabe numa linha). `treinos` dá lista vazia.
   - **Caixa do dia v3** (`GET /professores/1/caixa-do-dia`): `versao` `atencao@3`, `alunos` com `atleta_id` e `nome` de cada aluno (o app faz do nome o link para a ficha) e, sem motivo, "Nada a destacar nos últimos 7 dias.".
7. **Textos neutros: o professor não lê "você" nem "seu".** Compare o mesmo dado pelas duas portas, para o treino 1 da atleta 1:
   - Atleta (`GET /atletas/1/atividades/1` com `H1`), `carga.texto`: "Sem a FC de repouso e a máxima **no seu perfil**, não dá para estimar a carga deste treino."
   - Professor (`GET /professores/1/alunos/1/treinos/1` com `HP`), `carga.texto`: "Sem a FC de repouso e a máxima **no perfil do aluno**, não dá para estimar a carga deste treino."
   - **O que o aluno escreveu não se reescreve.** No passo 10, o professor lê o `texto` do check-in e o `observacao_texto` **exatamente** como o aluno escreveu. Mesmo número, mesma conta: só mudam as palavras (`servicos/texto_professor.py`).
   - Os testes: `services/api/tests/rotas/test_ficha_professor_textos.py` e `services/api/tests/servicos/test_texto_professor.py` (no passo 13).
8. **Aluno desconectado e escopo: o mesmo `404`.** O `404` é o de sempre (`atleta_nao_encontrado`), seja o aluno inexistente, de outro professor, sem consentimento ou desfeito:
   - **Sem sessão:** `401` `não autenticado`.
   - **Marina no aluno 1** (`GET /professores/2/alunos/1/resumo` com `HM`): `404` `{"detail":[{"loc":["path","atleta_id"],"msg":"atleta não encontrado","type":"atleta_nao_encontrado"}]}`. Igual ao aluno `999` do Carlos.
   - **O id de outro professor na URL** (Marina com `/professores/1/...`, ou o atleta na rota do professor): `404` `professor_inexistente`. É o id do **próprio** professor que a URL tem de trazer; nada diz que o aluno existe.
   - **O professor nas rotas do atleta** (`GET /atletas/1/atividades` com `HP`): `404` "atleta não encontrado"; a **Evolução** não tem rota do professor (`/atletas/1/evolucao` dá `404`). O professor não vê a Evolução nem as conversas do atleta.
   - **Depois de desfazer** (passo 12): resumo, treinos, um treino, semana, perguntas prontas, lista e criação de conversa do aluno desfeito dão **o mesmo `404`**, inclusive para quem estava dentro da ficha.
9. **O chat do professor com o provedor falso do `.env`** ([[modulos/chat]], adendo 1 da [[decisoes/0017-chat-do-atleta]]).
   - **Perguntas prontas** (`GET /professores/1/alunos/1/chat/perguntas-prontas` com `HP`): `perguntas_prontas_professor@1` em ordem estável e **sem nome nem gênero**. **Antes do check-in com dor do passo 10 saem 3**: "Como foi o último treino do aluno?", "Como foi a semana do aluno?" e "Qual é o normal do aluno nos treinos leves de corrida?". A 4ª, "Em quais treinos o aluno se sentiu mal?", só aparece **depois** do check-in com dor (passo 10); na rodada de verificação o passo 10 já tinha sido feito, por isso saíram 4. Para ver as 4, faça o passo 10 antes deste. A lista muda com o aluno: o `Chat B` recebe "Como foi o último treino de ciclismo do aluno?" e o `Sem Treino` recebe outras 3 ("Quais foram os últimos treinos do aluno?", "Como foi o último treino do aluno?" e "Como está a forma do aluno hoje?").
   - **Perguntar:** `POST /professores/1/alunos/1/conversas` com `{"pergunta":"Como foi o último treino do aluno?"}` dá `201` com uma mensagem `respondida` e as duas linhas do provedor falso (as mesmas para qualquer pergunta) e um link `Abrir treino`. **O provedor falso do `.env` não lê a pergunta**; serve para ver o fluxo. Para a recusa, a frase de dor e a cota, use o roteiro do passo 9 abaixo.
   - **Com roteiro (provedor falso de teste, mesmo banco).** Salve `/caminho/saida/chat_roteiro.py` e rode **de `services/api`** (`uv run python /caminho/saida/chat_roteiro.py`, com `DATABASE_URL` no ambiente). Ele sobe o app na memória sobre o **mesmo banco** do guia, com `ProvedorFalso(roteiro=[...])`, entra com as contas do passo 3 e faz as perguntas:
     ```python
     from app.llm.camada import ChamadaFerramenta, ProvedorFalso, Redator, RespostaConversa
     from app.main import criar_app
     from app.rotas.chat import get_redator
     from fastapi.testclient import TestClient

     prov = {"falso": ProvedorFalso(roteiro=[])}
     app = criar_app("http://localhost:8081")
     app.dependency_overrides[get_redator] = lambda: Redator(prov["falso"], "falso", "falso-1")
     c = TestClient(app, raise_server_exceptions=False)

     def h(email):
         return {"Authorization": "Bearer " + c.post("/sessao", json={"email": email, "senha": "senha-sintetica-16"}).json()["token"]}

     HP, H1 = h("professor1@exemplo.com"), h("atleta1@exemplo.com")
     B = "/professores/1/alunos/1/conversas"

     def pergunta(url, headers, texto, roteiro):
         prov["falso"].roteiro = roteiro
         r = c.post(url, json={"pergunta": texto}, headers=headers)
         if r.status_code not in (200, 201):
             return r.status_code, r.json(), r.headers.get("retry-after")
         m = r.json()["mensagens"][-1]
         return r.status_code, {k: m[k] for k in ("estado", "motivo", "texto")}
     ```
     Os casos (cada um é uma chamada a `pergunta(...)`, com o roteiro: a lista de chamadas de ferramenta e, por último, o texto do modelo):
     - **Pergunta com ferramenta:** roteiro `[RespostaConversa(chamadas=(ChamadaFerramenta("c1","listar_atividades",{"limite":1}),)), "O último treino do aluno foi em 28/11, com 8,20 km em 46 min."]` (a data e os números são os do resultado da ferramenta; mude com o dia). Esperado: `201`, `respondida`.
     - **Recusa da Evolução:** roteiro `[RespostaConversa(chamadas=(ChamadaFerramenta("c1","recusar",{"motivo":"evolucao_do_aluno"}),))]` sobre "Mostra o gráfico de evolução do aluno?". Esperado: `recusada`, `motivo` `evolucao_do_aluno` e o texto fixo "A tela de Evolução é só do aluno e não faz parte do que você vê. Posso mostrar os treinos, a carga e o normal dele." O mesmo motivo no chat **do atleta** é recusado pelo executor (`argumento_invalido`); lá o atleta só tem `fora_do_tema` e `pedido_de_mudanca`.
     - **Ferramentas que o professor não tem:** roteiro com `ChamadaFerramenta("c1","ler_serie",{"serie":"pace"})` (ou `comparar_periodos`). No banco, `mensagem.chamadas_ferramenta` guarda `{"codigo":"ferramenta_nao_permitida","estado":"erro"}` e nenhum dado sai. **Dado de outro aluno:** `listar_atividades` com `{"limite":1,"atleta_id":2}` dá `argumento_invalido` no `atleta_id` (o aluno vem sempre da URL e do filtro de acesso, nunca do modelo).
     - **Frase de dor por papel** (**faça o passo 10 antes**: o treino 11 da atleta 1 só tem `dor` no check-in depois dele; sem isso a frase de dor não é exigida): roteiro `[cham, "Você registrou dor neste treino.\nFoi em 16/09.", "Você registrou dor neste treino.\nFoi em 16/09."]`, com `cham = RespostaConversa(chamadas=(ChamadaFerramenta("c1","listar_checkins",{"periodo":"ultimas_12_semanas"}),))`. Esperado **no professor**: `reprovada`, `motivo` `dor_regra`, e o texto genérico "Não consegui responder agora. Tente de novo em instantes." (o texto reprovado **não** chega ao app nem ao banco). Com `"O aluno registrou dor neste treino.\nFoi em 16/09."` dá `respondida`. No chat **do atleta** vale a frase do atleta ("Você registrou dor neste treino.": `respondida`). É o `checagens_chat@2` com a frase por papel ([[metricas/checagens-chat]]).
     - **Cota própria:** repita a pergunta até dar `429`. Esperado: `429` com `retry-after`, `espere_s` e `espere_texto` ("Você pode perguntar de novo em 60 min.") quando a conta do professor chega a **20 perguntas na hora**; as conversas do atleta continuam livres (cota própria por conta e papel) e o mesmo professor perguntando sobre **outro** aluno também é barrado (a cota é da conta). **Faça esta por último**: depois do `429` o Carlos não abre conversa nova por até uma hora.
   - **Sem sessão e papel errado:** o atleta não consegue as conversas do professor (passo 8); o professor só lista as conversas **dele** (`GET /professores/1/alunos/1/conversas`); as do atleta ficam em `/atletas/1/conversas`, listas separadas.
10. **Check-in de um treino antigo ("Registrado depois").** Sem prazo (#727, [[decisoes/0012-check-in-pos-treino]], adendo 1):
    - **Abrir a pendência:** a atleta 1 apaga o check-in do treino 11, de 75 dias atrás (`DELETE /atletas/1/atividades/11/checkin` com `H1`, `204`). A lista (`GET /atletas/1/atividades?limite=50`) traz `sem_checkin_total` 1 e `sem_checkin_texto` "1 treino sem check-in"; o treino traz `checkin` `null`, `checkin_aberto` `true` (agora todo treino elegível), `checkin_tardio` `true` e `checkin_tardio_texto` "Este treino foi em 16/09. Responda pelo que você lembra."
    - **Registrar:** `PUT /atletas/1/atividades/11/checkin` com `{"pse":7,"sensacao":2,"nada_a_relatar":false,"atalhos":["dor"],"texto":"Dor leve na panturrilha (texto sintético)."}` dá `200` (não há mais `fora_do_prazo`) e o corpo traz `"tardio": true`: é o que o app usa para escrever **"Registrado depois"** no cartão do check-in (`CartoesCheckin`). A carga e o feedback não mudam por causa disso. Depois, `sem_checkin_total` volta a 0 e o treino fica com `checkin_tardio` `false` (não há mais o que responder).
    - **O professor lê** (`GET /professores/1/alunos/1/treinos/11` com `HP`): o mesmo `checkin`, com `tardio` `true`, o atalho `dor` e o `texto` **como o aluno escreveu**. É o dado que dispara a frase de dor do passo 9.
11. **As telas (capturas por comando) e os testes.** Em `apps/mobile` (`npm ci` na primeira vez e, para as capturas, `npx playwright install chromium-headless-shell`):
    ```
    CAPTURAS_PASTA=/caminho/saida/capturas npm run capturas -- --so=ficha,ficha-treinos,ficha-semana,ficha-desfazer,chat-professor,chat-professor-resposta,chat-professor-desfeita,caixa-v3-sem-alunos
    ```
    Esperado: `OK: 32 capturas` (8 telas, claro e escuro, 390 e 1280). **Usa a API falsa do app** (`apps/mobile/scripts/api-falsa.mjs`, alunos 101 a 104), não o banco deste guia. Os testes do app:
    ```
    npx jest __tests__/TelaFicha.test.tsx __tests__/fichaApi.test.ts __tests__/rotaFicha.test.tsx __tests__/ChatProfessor.test.tsx __tests__/rotaChatProfessor.test.tsx __tests__/TelaCaixaDoDia.test.tsx __tests__/CartoesCheckin.test.tsx __tests__/TelaAlunos.test.tsx
    ```
    Esperado: 8 suítes, `119 passed`.
    **Ver a tela contra a API deste guia (opcional, não rodado por mim).** Suba a API com `CORS_ORIGENS=http://localhost:8087` e o Expo com `(cd apps/mobile && CI=1 EXPO_PUBLIC_API_URL=http://localhost:8096 npx expo start --web --port 8087)`; abra `http://localhost:8087` com `localhost` e entre com `professor1@exemplo.com`. **Não use a 8081 nem a 8082.**
12. **Desfazer: as conversas somem; a ficha e o chat dão `404`.**
    - **Antes** (no banco): `select count(*) from conversa where dono_papel='professor' and atleta_id=1` e as mensagens delas (`join conversa`). Na rodada: **20** conversas do professor sobre a atleta 1 (conte as que você abriu: se uma foi sobre o aluno 2, são **19** aqui), uma mensagem cada, e **3** conversas da própria atleta 1 (`dono_papel='atleta'`).
    - **Desfazer:** `DELETE /professores/1/alunos/1` com `HP` dá `204`.
    - **Depois:** as conversas e as mensagens do professor sobre a atleta 1 vão a **0**; as **3** da atleta ficam (a atleta continua dona do que é dela, `GET /atletas/1/conversas` com `H1` dá as 3). A lista do Carlos (`GET /professores/1/alunos`) fica só com os outros alunos. Todas as rotas do passo 8 dão o `404` único.
    - **Os logs só com a conta** (#725): o aceite e o desfazer **não** gravam o par professor e aluno no log; saem só `conta=<id>` (ex.: "convite: aceito conta=3", "aluno desfeito pelo professor: conta=1"). O log INFO **não aparece** com o `uvicorn` padrão (os `logging` do app não têm formato configurado); o teste `tests/rotas/test_logs_sem_par.py` e um script curto com `logging.basicConfig(level=logging.INFO)` sobre o app em memória mostram as linhas.
13. **Os testes da API (SQLite em memória, sem rede):**
    ```
    uv run pytest services/api/tests/rotas/test_ficha_professor.py services/api/tests/rotas/test_ficha_professor_textos.py services/api/tests/servicos/test_texto_professor.py \
      services/api/tests/rotas/test_chat_professor.py services/api/tests/chat/test_chat_professor_papel.py services/api/tests/rotas/test_chat_desconexao.py \
      services/api/tests/rotas/test_checkin.py services/api/tests/rotas/test_desfazer_e_listas.py services/api/tests/rotas/test_logs_sem_par.py -q
    uv run pytest services/api/tests/explicacao/test_fixtures_chat_professor.py -q
    ```
    Esperado: `137 passed, 1 skipped` e, no segundo comando, o oráculo [[metricas/chat-professor-oraculo]] `183 passed` (38 casos). A suíte inteira da API (`uv run pytest services/api/tests -q`) deu `3065 passed, 3 skipped`.
14. **Limpar.** Pare a API (Ctrl+C) e derrube o banco: `docker compose -p treino-meta16 -f infra/docker-compose.yml -f /caminho/saida/porta.yml down -v`. Isso apaga só o volume `treino-meta16_pgdata`; o banco do dia a dia não é tocado.

## O que é novo na Meta 16
- **Ficha do aluno:** `GET /professores/{id}/alunos/{atleta_id}/resumo`, `treinos`, `treinos/{id}` e `semana-padrao`, só pelo filtro `atleta_visivel`, com os mesmos serviços do atleta ([[modulos/api]], adendo 21 da [[decisoes/0004-contrato-tela-evolucao]]).
- **Textos neutros** (#723): `servicos/texto_professor.py` troca "você" e "seu" por "o aluno" e "do aluno" **só nas rotas do professor**; o que o aluno escreveu e o feedback saem como foram escritos.
- **Caixa do dia v3** (`atencao@3`): o nome do aluno leva à ficha ([[modulos/mobile]]).
- **Chat do professor** (#705, #706, #709): rotas em `/professores/{id}/alunos/{atleta_id}/conversas`, `prompt_chat_professor@1`, `checagens_chat@2` com a frase de dor por papel e o motivo `evolucao_do_aluno`, perguntas prontas do professor, cota própria de 20 por hora, conversas apagadas ao desfazer ([[modulos/chat]], [[modulos/banco]]). Fixtures e oráculo: [[metricas/chat-professor-oraculo]].
- **Check-in sem prazo** (#727): `tardio` no `CheckinOut` e "Registrado depois" no app.
- **Logs sem par** (#725): aceite, desfazer e consentimento logam só a conta.

## Achados do guia
- **O provedor falso do `.env` no chat do professor escreve em segunda pessoa.** A resposta do passo 9 traz "Seu treino mais recente foi em 28/11 ..." (o texto do `_demo` em `llm/camada.py` é fixo e foi escrito para o atleta). O resultado da ferramenta chega **neutro**, mas o texto da demo não; as checagens passam. Só vale para a demo (o Groq escreve pelo `prompt_chat_professor@1`). Sugestão para a Duda: o `_conversar_demo` escrever "O treino mais recente do aluno ..." no papel `professor`.
- **O provedor falso do `.env` não faz recusa, dor nem cota** (não lê a pergunta). O guia traz o roteiro do passo 9 para isso; um modo de demo que reconheça "evolução" ajudaria a QA a ver a recusa pela tela.
- **A cota de 20 perguntas por hora é da conta do professor**, não do aluno: depois do `429` no aluno 1, o Carlos também não abre conversa sobre o aluno 2 por até uma hora. Por isso a cota é o **último** caso do passo 9; senão não dá para criar a conversa do aluno 2 que o passo 12 precisaria. Cada pergunta nova abre uma conversa nova no `POST /conversas`.
- **A ficha vem sem carga e sem recuperação** com as fixtures do chat (`sem_dados_saude`): o resumo mostra o estado "sem dado". Para ver a carga, é preciso importar a saúde (guia da [[produto/meta-6-como-rodar]]); não é erro.
- **A ordem muda os ids.** O `carregar_professor` só cria os atletas que a identidade traz; com `atletas: []` primeiro e o `carregar_chat` depois, os ids 1 e 2 são os do chat e o atleta sem treino, criado por último, é o 3. Em outra ordem, use os ids impressos.
- **O log INFO do app não aparece com o `uvicorn` padrão**: para conferir o #725 pelo guia é preciso configurar o `logging` (passo 12); o teste cobre.
- **O `404` de `professor_id` de outro professor tem outro texto** (`professor_inexistente`) que o do aluno (`atleta_nao_encontrado`). É o id do próprio professor na URL, não revela aluno; só vale registrar para a QA não esperar um corpo único em tudo.
- **Aviso nos testes:** `test_continuar_apagar_e_historico_so_da_conversa` emite um `SAWarning` ("Object of type <Mensagem> not in session", `servicos/professor.py:66`, autoflush). Os testes passam; vale a Duda olhar.

Pendente fora deste guia: a QA ([[produto/roadmap]], #711), a rodada no Groq (#712) e o feedback escrito pelo professor (Meta 17).
