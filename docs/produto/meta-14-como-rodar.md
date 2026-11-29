---
tipo: guia
status: em-uso
dono: nina
atualizado: 2026-11-29
links: [[produto/meta-12-como-rodar]], [[produto/meta-9-como-rodar]], [[produto/roadmap]], [[decisoes/0017-chat-do-atleta]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0016-login-e-deploy-do-piloto]], [[metricas/checagens-chat]], [[metricas/ferramentas-chat]], [[metricas/chat-oraculo]], [[design/telas/chat]], [[modulos/chat]], [[modulos/api]], [[modulos/mobile]], [[modulos/camada-llm]], [[glossario]]
---
# Meta 14: como rodar o chat do atleta

Passo a passo do chat "Pergunte ao seu treino" com **dado sintético**: Postgres próprio, migrações até a 0020, atletas e treinos fictícios, contas de
login, as rotas do chat com o **provedor falso**, o escopo por sessão e os testes. No fim, o passo do **Groq** com fixtures sintéticas, **que este guia
não rodou**. Decisão: [[decisoes/0017-chat-do-atleta]]. Mapa do módulo: [[modulos/chat]]. Spec da tela: [[design/telas/chat]].
**Repositório público:** só valores inventados aqui (`@exemplo.com`, `Atleta Fixture ...`). **Nunca** ponha treino, pergunta ou resposta do dado real num
arquivo do repositório, numa issue, num PR ou numa captura.

**Reverificação (#650, Nina, 29/11):** os passos 3 (atalho `worker.carregar_chat`), 4, 5 e 6 foram refeitos numa worktree da branch da #648 (`9e00cb3`), com Postgres
próprio (`treino-nina650`, porta 5482, API na 8092), **sem rede e sem chave**. Saiu como descrito abaixo, com os valores do atalho (atletas `Chat A` e `Chat B`, ids 9 e 10 **nessa rodada**, porque o banco já tinha os 8 atletas da Meta 11; os ids dependem do banco).

**Situação da verificação (#602, Nina, 28/11):** os passos 1 a 8 foram rodados de verdade numa worktree limpa do `main` (`34069df`), com o banco
`treino-meta14` (Postgres na 5481, API na 8091). Os números abaixo são os que saíram. Banco e API foram derrubados no fim; **nada usou a rede**.
**Não rodado nesta revisão:**
- **o Groq** (passo 9): só com o "sim" do Angelo na hora. Está descrito, não executado;
- **o passo 5 com o `.env`**: o provedor falso foi ligado por `LLM_PROVIDER=falso` no ambiente do comando, não por um `.env` (numa worktree não existe);
- **a tela contra a API de verdade**: o passo 8 usa a API falsa do app. O Expo web contra o banco deste guia fica para a QA ([[produto/roadmap]], #603);
- **celular de verdade e leitor de tela**: fora desta revisão.

## Antes de começar
- Mesmas ferramentas dos guias anteriores ([[produto/meta-12-como-rodar]]): comandos na **raiz**, pasta de trabalho fora do git (abaixo, `/caminho/saida`),
  `uv`, Docker, `curl`, `python3` e, para as capturas, `node` com `npm`.
- **Não use o banco do seu dia a dia** (porta 5433) nem as portas 8000, 8001 e 8081. Rode com `-p treino-meta14`. Abaixo: 5481 (Postgres) e 8091 (API).
- **Numa worktree não existe `.env`.** O guia põe `DATABASE_URL` e `LLM_PROVIDER` no ambiente do comando. Se o seu shell tiver `VIRTUAL_ENV` de outro
  clone, o `uv` avisa que o ignora; é só aviso (`unset VIRTUAL_ENV` some com ele).
- **Toda rota exige sessão** (ADR 0016): sem ela, `401`. Por isso o guia cria contas (passo 3) e entra com `POST /sessao`.

## Passo a passo
1. **Subir o Postgres.** Salve `/caminho/saida/porta.yml` com
   ```
   services:
     postgres:
       ports: !override
         - "5481:5432"
   ```
   e rode:
   ```
   docker compose -p treino-meta14 -f infra/docker-compose.yml -f /caminho/saida/porta.yml up -d
   export DATABASE_URL="postgresql+psycopg://treino:treino@localhost:5481/treino"
   ```
   Esperado: `treino-meta14-postgres-1` `healthy`.
2. **Instalar e migrar:**
   ```
   uv sync
   (cd services/api && uv run alembic upgrade head && uv run alembic current)
   ```
   Esperado: 20 linhas `Running upgrade` e `0020 (head)`. As do chat são a `0019` (`conversa` e `mensagem`) e a `0020` (a avaliação 👍/👎), em [[modulos/banco]].
3. **Atletas, treinos e contas fictícios.**
   - Os atletas e o professor são os da Meta 11: `uv run python -m worker.carregar_professor --fixtures tests/fixtures/meta11`. Esperado: `professores=2 atletas=8 vinculos=8`.
     Os ids: 1 `Atleta Fixture Ana`, 4 `Atleta Fixture Bruno` (os outros não entram neste guia).
   - Os treinos são **relativos a hoje** (o chat fala em "últimos 7 dias"). Salve como `/caminho/saida/carregar_chat.py`:
```python
from datetime import UTC, datetime, timedelta

from app.db.models import Atividade, Atleta, CheckinTreino
from app.db.session import SessionLocal
from sqlalchemy import select

# (atleta, fonte_id, dias atrás, modalidade, minutos, distância em m, tipo, check-in (pse, sensação, dor))
TREINOS = [
    ("Atleta Fixture Ana", "m14-ana-1", 2, "corrida", 45, 8000.0, "leve", (6, 3, True)),
    ("Atleta Fixture Ana", "m14-ana-2", 5, "corrida", 60, 11000.0, "longo", (7, 4, False)),
    ("Atleta Fixture Ana", "m14-ana-3", 9, "corrida", 40, 7000.0, "leve", (5, 4, False)),
    ("Atleta Fixture Ana", "m14-ana-4", 16, "ciclismo", 70, 30000.0, None, None),
    ("Atleta Fixture Bruno", "m14-bru-1", 1, "corrida", 50, 9000.0, "intervalado", (7, 4, False)),
]
agora = datetime.now(UTC)
with SessionLocal() as s:
    for nome, fonte_id, dias, modalidade, minutos, dist, tipo, ck in TREINOS:
        atleta = s.scalars(select(Atleta).where(Atleta.nome == nome)).one()
        a = Atividade(atleta_id=atleta.id, fonte="fixture", fonte_id=fonte_id, modalidade=modalidade, subtipo=None,
                      inicio=(agora - timedelta(days=dias)).replace(hour=10, minute=0, second=0, microsecond=0),
                      fuso_min=-180, duracao_s=minutos * 60.0, distancia_m=dist, tipo_treino=tipo,
                      tipo_origem="sugestao" if tipo else None)
        s.add(a)
        s.flush()
        if ck:
            s.add(CheckinTreino(atividade_id=a.id, pse=ck[0], sensacao=ck[1], nada_a_relatar=not ck[2], texto=None,
                                versao="checkin@1", registrado_em=agora, atualizado_em=agora, dor=ck[2], cansaco=False,
                                sono_ruim=False, calor=False, trabalho_estresse=False))
    s.commit()
    print(f"{len(TREINOS)} treinos sinteticos gravados")
```
     Rode `uv run python - < /caminho/saida/carregar_chat.py`. Esperado: `5 treinos sinteticos gravados` (4 da Ana, 1 do Bruno).
   - **Atalho, o carregador das fixtures do chat (#648):** em vez do script acima, `(cd services/api && uv run python -m worker.carregar_chat)` grava no banco local os atletas `Atleta Fixture Chat A`
     (corredora, 11 treinos em 11 semanas, com check-ins) e `Atleta Fixture Chat B` (natação e ciclismo, 5 treinos), lidos de `services/api/tests/fixtures/chat/atletas.json`, e calcula a carga.
     Esperado: `atletas=2 treinos=16` e a linha `atleta_a=<id>  atleta_b=<id>` (**use os ids que o comando imprime**: eles mudam conforme o banco, `9` e `10` só são o exemplo de um banco com os 8 atletas da Meta 11 já carregados; com o `carregar_chat` **sozinho num banco vazio** saem `1` e `2`; ponha-os nos comandos abaixo no lugar de 1 e 4 e na criação das contas, `--atleta <id impresso>`).
     O comando roda de `services/api` (o `carregar_professor` acima roda na raiz). Idempotente: rodar de novo só
     leva as datas para hoje (os treinos são relativos a hoje). Recusa um atleta de mesmo nome que não veio da carga. Os valores não reproduzem os 33 casos de `perguntas.json`.
   - As contas (senha sintética, só para esta máquina):
     ```
     printf 'senha-sintetica-14' | uv run python -m worker.conta criar --email atleta1@exemplo.com --atleta 1 --senha-stdin
     printf 'senha-sintetica-14' | uv run python -m worker.conta criar --email atleta4@exemplo.com --atleta 4 --senha-stdin
     ```
     Esperado: `conta criada` nas duas.
4. **Subir a API com o provedor falso:**
   ```
   (cd services/api && LLM_PROVIDER=falso uv run uvicorn app.main:app --port 8091)
   ```
   Esperado: `curl -s -o /dev/null -w '%{http_code}\n' localhost:8091/openapi.json` dá `200`. Entre e guarde os tokens (cada `POST /sessao` devolve um `token`):
   ```
   curl -s -X POST localhost:8091/sessao -H 'content-type: application/json' -d '{"email":"atleta1@exemplo.com","senha":"senha-sintetica-14"}'
   ```
   Esperado: `papel` `atleta`, `atleta_id` 1 e `troca_de_senha_obrigatoria` `false`. Nos comandos abaixo, `H1` é `Authorization: Bearer <token do atleta 1>` e `H4` o do atleta 4.
5. **As rotas do chat com o provedor falso.** Contrato: adendos 16, 17 e 19 da [[decisoes/0004-contrato-tela-evolucao]].
   - **Sem sessão:** `curl -s -o /dev/null -w '%{http_code}\n' localhost:8091/atletas/1/chat/perguntas-prontas` dá `401`.
   - **Perguntas prontas:** `curl -s -H "$H1" localhost:8091/atletas/1/chat/perguntas-prontas`. Esperado com os treinos do script (Ana): `perguntas_prontas@2` com 4 perguntas, em ordem estável
     ("Como foi o meu último treino?", "Como foram os meus últimos 7 dias comparados com os 7 anteriores?", "Como foi o meu último treino de ciclismo?" e
     "Qual foi o meu treino de corrida mais longo este ano?"; a de ciclismo só aparece porque o atleta tem ciclismo). Com o atalho do #648, o `Chat A` (9, só corrida) recebe 3 (sem a de ciclismo) e o `Chat B` (10) recebe 4:
     "Como foi o meu último treino?", "Como foi o check-in de ontem?", "Como está o meu ritmo na natação?" e "Como foi o meu último treino de ciclismo?".
   - **Primeira pergunta** (a conversa nasce com ela; o corpo é só `pergunta`, até 1000 caracteres):
     ```
     curl -s -X POST -H "$H1" localhost:8091/atletas/1/conversas -H 'content-type: application/json' -d '{"pergunta":"Como foi meu último treino?"}' -w ' [%{http_code}]\n'
     ```
     Esperado: `201`, `titulo` igual à pergunta e uma mensagem com `estado` **`respondida`**, `provedor` e `modelo` `falso`, e `texto` de duas linhas feitas só do texto pronto da
     ferramenta `listar_atividades` (28 dias, 3 treinos): `Seu treino mais recente foi em <dd/mm>: corrida, <distância> em <duração>, pace de <pace>.` e `No período, <n> treinos.`
     (com os treinos do script, a Ana tem 4 em 28 dias; com o atalho, o `Chat A` deu `27/11: corrida, 8,20 km em 46 min, pace de 5:37/km` e `No período, 7 treinos.`, com um link `Abrir treino`; as datas andam com o dia em que se roda). O provedor falso do `.env` **não lê a pergunta**: a resposta é a mesma para qualquer texto; serve para ver o fluxo
     do app e da API (ferramenta, checagens, link para o treino) sem rede e sem chave.
   - **Segunda pergunta:** `POST .../atletas/1/conversas/1/mensagens` com `{"pergunta":"E o anterior?"}` dá `200` e a mesma resposta, com `ordem` 2.
   - **Pergunta vazia** (`"   "`): `422` "a pergunta não pode ser vazia". O corpo do erro nunca repete o que foi enviado.
   - **Avaliar:** `PUT .../mensagens/<id>/avaliacao` com `{"valor":1}` na resposta dá `200` com `avaliacao` 1; `{"valor":null}` desfaz. Só a `respondida` leva 👍/👎: a mensagem de
     `erro` dá `409` "só a resposta pode ser avaliada" (para ver o `erro`, suba a API **sem** `LLM_PROVIDER`: o chat responde `erro` / `provedor_nao_configurado` (sem provedor configurado; `provedor_erro` é falha do provedor, como rede ou resposta vazia) e o texto "Não consegui responder agora. Tente de novo em instantes.").
   - **Listar e apagar:** `GET .../atletas/1/conversas` lista a conversa; `DELETE .../conversas/1` dá `204` e a lista volta vazia. No banco,
     `select (select count(*) from conversa), (select count(*) from mensagem)` dá `0 | 0` (as mensagens vão junto).

   > **Provedor falso do chat (#648).** `LLM_PROVIDER=falso` no `.env` (ou no ambiente do comando, passo 4) faz o chat responder sem roteiro: chama `listar_atividades` e escreve duas linhas
   > com o texto pronto do resultado, que passam pela `checagens_chat@1`. Os **testes** continuam montando o roteiro à mão (`ProvedorFalso(roteiro=[...])`); sem roteiro e sem o modo do `.env`, o
   > provedor falso do teste segue dando `erro`. Não responde fora do tema nem escolhe outra ferramenta: para recusa, comparação e as 33 perguntas, os testes (passo 7) ou o Groq (passo 9).
6. **Escopo por sessão: o chat nunca devolve dado de outro atleta.** Com o token do atleta 4 (Bruno) e a conversa 1 do atleta 1 (crie uma de novo se apagou no passo 5):
   - `curl -s -H "$H4" localhost:8091/atletas/1/conversas` dá `404` `{"detail":"atleta não encontrado"}`;
   - `curl -s -H "$H4" localhost:8091/atletas/4/conversas/1` dá `404` `{"detail":"conversa não encontrada"}` (a conversa existe, mas é de outro);
   - `POST .../atletas/4/conversas/1/mensagens` com `{"pergunta":"x"}` dá o mesmo `404`.

   O mesmo `404` do que não existe: quem pergunta não descobre que o recurso é de outro. Dentro do laço, o `atleta_id` das ferramentas vem **da sessão**,
   nunca do modelo ([[decisoes/0017-chat-do-atleta]], item 1); os testes `test_nenhuma_ferramenta_devolve_dado_do_outro_atleta` e `test_atividade_de_outro_e_inexistente_dao_o_mesmo_resultado` (`tests/chat/test_ferramentas_atividades.py`) e o `test_so_le_o_atleta_da_chamada` (`tests/explicacao/test_ferramentas_chat.py`) provam isso.
7. **Os testes do chat (sem rede, com o provedor falso e roteiro):**
   ```
   uv run pytest services/api/tests/chat services/api/tests/rotas/test_chat.py services/api/tests/rotas/test_chat_perguntas_e_avaliacao.py \
     services/api/tests/rotas/test_chat_desconexao.py services/api/tests/llm/test_conversar.py services/api/tests/explicacao/test_checagens_chat.py \
     services/api/tests/explicacao/test_fixtures_chat.py services/api/tests/explicacao/test_ferramentas_chat.py -q
   ```
   Esperado: `429 passed`. Cobrem as ferramentas e seus erros, o laço e os limites, as quatro respostas (`respondida`, `recusada`, `reprovada`, `erro`), o `429` por
   hora, as checagens contra o oráculo ([[metricas/chat-oraculo]], 33 perguntas) e as fixtures. No app, em `apps/mobile` (`npm ci` na primeira vez):
   ```
   npx jest __tests__/TelaChat.test.tsx __tests__/TelaConversas.test.tsx __tests__/chatApi.test.ts __tests__/chatProntas.test.tsx
   ```
   Esperado: 4 suítes, `49 passed`. (Há outras suítes do chat, como `chatEndereco`, `chatHora` e `chatAjustesVisuais`; rode `npx jest` para todas.)
8. **A tela (capturas por comando).** Em `apps/mobile`, na primeira vez `npx playwright install chromium-headless-shell`. Depois:
   ```
   CAPTURAS_PASTA=/caminho/saida/capturas npm run capturas -- --so=chat-conversa,chat-resposta-gostei
   ```
   Esperado: `OK: 8 capturas` (duas telas, claro e escuro, 390 e 1280). **Usa a API falsa do app** (`apps/mobile/scripts/api-falsa.mjs`), que **responde** o chat (gatilhos
   "receita", "mude", "quebrar", "reprovar" e "demorar" mostram recusa, encaminhamento, reprovado e espera longa). Não é o banco deste guia. As outras capturas
   do chat estão em `apps/mobile/scripts/capturas-lib.js` (`chat-comeco`, `chat-conversas`, `chat-apagar`, `chat-prontas-plano-b` e outras). A spec é [[design/telas/chat]].
9. **O Groq com fixtures sintéticas — NÃO RODADO nesta revisão.** Só com o "sim" do Angelo **na hora**: a chamada vai a um serviço externo (plano gratuito) e gasta cota.
   Descrição do que fazer, para quem for rodar:
   - Pare a API do passo 4 e suba de novo com as variáveis do provedor **no ambiente do comando** (ou num `.env` local fora do git):
     ```
     (cd services/api && LLM_PROVIDER=groq LLM_MODEL=<modelo com chamada de ferramentas> GROQ_API_KEY=<chave local> uv run uvicorn app.main:app --port 8091)
     ```
     O `LLM_MODEL` do chat precisa de **chamada de ferramentas confirmada**; a ADR 0017 (A confirmar, item 7) propõe `openai/gpt-oss-120b`, vale só depois da rodada. A chave
     nunca vai ao repositório, a log, a captura nem ao PR.
   - **Só os dados do passo 3** (Ana e Bruno): treinos, datas e check-ins inventados. As perguntas vêm de `services/api/tests/fixtures/chat/perguntas.json` (33, sintéticas).
     Importante: esses 33 casos foram escritos para `atleta_a` e `atleta_b` das fixtures (`atletas.json`); o `worker.carregar_chat` (passo 3) põe no banco atletas com esses nomes de papel, mas
     com treinos próprios, então as perguntas valem como roteiro, não como oráculo. A tabela de comparação (ferramentas esperadas e respostas boa e ruim) é a de [[metricas/chat-oraculo]]. O roteiro da rodada
     que o Caio fez em 28/11 não está no repositório.
   - Esperado: respostas `respondida` ou `recusada`; nenhuma `reprovada` por `numero_fora_dos_resultados`, `prescricao` ou `linguagem_*` ([[metricas/checagens-chat]]);
     fora do tema (receita, política, diagnóstico) com o texto fixo da recusa.
   - **Limites do plano gratuito:** 20 perguntas por hora por atleta no servidor (`429` com `espere_texto`); do lado do Groq, cerca de 4 mil tokens por pergunta e 200 mil por
     dia (a rodada de 28/11 acabou a cota na F01). `LLM_INTERVALO_S` não vale no chat ([[modulos/camada-llm]]). O tempo total por pergunta é 45 s.
   - Com o provedor de verdade saem a pergunta, os resultados das ferramentas e a observação livre do check-in ([[glossario]], "Provedor de LLM"). Com dado sintético, nada sensível.
   - **Não** repita isto com o dado real do Angelo num arquivo do repositório: a rodada com o dado dele é local, por ele ou pelo Theo, e nada do resultado entra no git.
10. **Limpar.** Pare a API (Ctrl+C) e derrube o banco: `docker compose -p treino-meta14 -f infra/docker-compose.yml -f /caminho/saida/porta.yml down -v`. Isso apaga só o
    volume `treino-meta14_pgdata`; o banco do dia a dia não é tocado.

## O que é novo na Meta 14
- **Rotas do chat** (adendos 16, 17 e 19): conversas e mensagens, avaliação 👍/👎, perguntas prontas e o `provedor_limite` (`429`/espera). [[modulos/api]].
- **`prompt_chat@3`**, `checagens_chat@1` ([[metricas/checagens-chat]]) e as ferramentas de [[metricas/ferramentas-chat]].
- **Telas** `/chat`, `/chat/<id>` e `/chat/conversas` e o bloco do chat no Início ([[modulos/mobile]]).
- **Tabelas** `conversa` e `mensagem` (migrações 0019 e 0020), apagadas com a conta ([[modulos/banco]]).

## Achados do guia
- ~~**O provedor falso do `.env` não faz o chat responder**~~ e ~~**sem carregador das fixtures do chat**~~: resolvidos na #648 (passos 3 e 5).
- **`criarConversa` leva a primeira pergunta** (não há "conversa vazia"); a `POST` sem `pergunta` dá `422`.
- **Verificado em 29/11 (atalho):** `201` na primeira pergunta, `200` na segunda, `422` na vazia, avaliação `200`, `404` cruzado entre as contas, `204` ao apagar e `0 | 0` no banco.
- **A avaliação usa o campo `valor`** (`1`, `-1` ou `null`), não `avaliacao` (esse é o nome do campo na leitura).
