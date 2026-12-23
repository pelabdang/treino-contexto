---
tipo: guia
status: em-uso
dono: nina
atualizado: 2026-12-23
links: [[produto/meta-18-como-rodar]], [[produto/meta-17-como-rodar]], [[produto/roadmap]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/feedback-professor]], [[produto/termo-2-texto]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[modulos/api]], [[modulos/api-client]], [[modulos/mobile]], [[modulos/camada-llm]], [[glossario]]
---
# Meta 19: como rodar o resumo de semana e quinzena do lado do atleta

Passo a passo com **dado sintético**, **sem rede** e **sem Groq**, só do **lado do atleta**: a lista de resumos, o `resumo_novo`, um período, o "visto", o botão "Gerar feedback da IA" de semana e quinzena (com o provedor falso), o `429`, os estados do "da IA" e os erros. O professor escreve antes: esse trecho vem do [[produto/meta-18-como-rodar]] (aqui só o mínimo, no passo 5). Decisões: [[decisoes/0019-feedback-escrito-pelo-professor]] (item 6 e adendos 1 e 2) e o adendo 25 da [[decisoes/0004-contrato-tela-evolucao]] ("Resumos do atleta", "Botão da IA", "Erros"). Spec da tela: [[design/telas/feedback-professor]], "Resumos semanal e quinzenal no app do atleta".

**Repositório público:** só valores inventados aqui (`@exemplo.com`, `Carlos Fixture`, `Atleta Fixture ...`, textos sintéticos). **Nunca** ponha código de convite, e-mail, nome, treino ou feedback reais num arquivo do repositório, numa issue, num PR ou numa captura. Os códigos de convite não aparecem aqui (cada rodada gera os seus).

## Situação da verificação (#834, Nina, 23/12)
Os passos 1 a 15 foram rodados de verdade, numa worktree do `main` (`a234f19`, o #875, que fecha a #774), com **SQLite descartável** (um arquivo na pasta de trabalho), API na porta **8119** e o provedor falso (no passo 12, `LLM_PROVIDER=groq` **sem chave**, que não chama nada). **Nada usou a rede e o Groq não foi chamado.** As portas 5433, 8001, 8081 e 8082 (do Angelo) não foram tocadas e nenhum Postgres subiu. Rodei numa **quarta, 23/12/2026**: as datas e as frases deste guia são as desse dia (veja "Antes de começar").

**Não rodado, e por quê:**
- **o Groq além das contagens** (texto de um modelo de verdade no botão de período): a rodada foi a #836 (só contagens, [[modulos/camada-llm]]). Com o provedor falso o texto é sempre o mesmo e **só é reprovado quando há dor no período** (passo 9); elogio, número fora do pacote e o resto ficam nos testes;
- **o celular, o `fontScale` real, o leitor de tela e a tela viva** (Expo web contra a API deste guia, aberta num navegador): o passo 16 roda os testes do app, não abre a tela. A QA da tela viva e o `design-ok` da Lia são da #835;
- **o Postgres** (este guia usa SQLite; o `SELECT ... FOR UPDATE` da reserva de `uso_ia` só trava de verdade no Postgres; a #835 roda o e2e nele);
- **o atleta que nunca teve professor** (conta sem nenhum vínculo): rodei o atleta 2 **depois de o professor desconectá-lo** (passo 13), que é o mesmo caminho da API; a conta de atleta criada sem vínculo não foi montada à parte;
- **o app do professor vendo o "da IA" do período na tela:** vi a **API** do professor devolver o `feedback_ia` (passo 9); a tela dele não foi aberta.

## Antes de começar
- Comandos na **raiz** do repositório (onde não disser o contrário), `uv`, `curl` e `python3`. Para os testes do app (passo 16): Docker com a imagem `node:22`. Nenhum Docker de banco.
- **Pasta de trabalho fora do git** (abaixo, `/caminho/saida`). No Windows, `DATABASE_URL` leva a letra da unidade (`sqlite:///C:/caminho/saida/meta19.db`); no Linux e no macOS, quatro barras (`sqlite:////caminho/saida/meta19.db`).
- **Escolha uma porta livre** (abaixo, 8119) e **nunca** a 5433, 8000, 8001, 8081 ou 8082. Confira com `netstat -ano | grep :8119` (Windows) ou `ss -ltn | grep 8119`: sem saída, está livre.
- **Numa worktree não existe `.env`.** O guia põe `DATABASE_URL` e `LLM_PROVIDER` no ambiente do comando. O aviso do `uv` sobre `VIRTUAL_ENV` é só aviso (`unset VIRTUAL_ENV` some com ele).
- **Toda rota exige sessão** (ADR 0016): sem ela, `401`. O guia cria três contas (passo 2): o professor Carlos (`professor1@exemplo.com`, `HP`) e os atletas 1 e 2 (`atleta1@exemplo.com`, `H1`; `atleta2@exemplo.com`, `H2`). Cada `H` é o `Authorization: Bearer <token>`. **O atleta só lê o próprio id:** `/atletas/2/...` com `H1` dá `404`.
- **Os treinos são relativos a hoje** (o `carregar_chat` desloca as datas). O atleta 1 tem os treinos de id 1 a 11 e o atleta 2, de 12 a 16. Por isso **as datas deste guia mudam com o dia em que se roda**; o passo 4 guarda as segundas em variáveis. As frases ("Semana de 14/12 a 20/12") valem para 23/12; em outro dia, **leia as que saírem** e confira só o formato.
- **O provedor falso responde sempre o mesmo texto** (`ProvedorFalso.TEXTO_BOM`, três linhas, "Este é um texto de teste do provedor falso...") e o `rodape_texto` de teste ("Texto de teste, gerado sem o provedor de verdade. Não é um feedback de verdade."). Serve para ver o fluxo, não o estilo.
- **Acento em `curl` no Git Bash do Windows:** o `curl -d '...é...'` manda cp1252 e a API dá `400` (passo 10). **Os textos abaixo são sem acento.** Para acento, grave o JSON num arquivo em UTF-8 e use `--data-binary @arquivo.json`.
- **Postgres no Windows:** se rodar o e2e no Postgres (#835), use `127.0.0.1` na `DATABASE_URL`, não `localhost`: com `localhost` cada conexão nova levou 10 s (o IPv6 tenta primeiro e espera). Este guia usa SQLite e não precisa disso.
- **Resposta com `c`:** nos comandos abaixo, `c(){ curl -s -w " [%{http_code}]\n" "$@"; }` imprime o corpo e o status.

## Passo a passo
1. **Preparar o banco descartável e instalar:**
   ```
   mkdir -p /caminho/saida/fx
   export DATABASE_URL="sqlite:///C:/caminho/saida/meta19.db"   # Windows; no Linux: sqlite:////caminho/saida/meta19.db
   uv sync
   (cd services/api && uv run alembic upgrade head && uv run alembic current)
   ```
   Esperado: as migrações até `0024 (head)`. **Sem migração nova nesta meta**: as tabelas `feedback_ia_periodo`, `resumo_visto` e `feedback_professor` são as da `0023` ([[modulos/banco]]).
2. **Um professor, os atletas fictícios e as contas.** Salve `/caminho/saida/fx/identidade.json`:
   ```json
   {
     "assessoria": "Assessoria Fixture Meta 19",
     "professores": [{"nome": "Carlos Fixture"}],
     "professor_do_piloto": "Carlos Fixture",
     "atletas": []
   }
   ```
   Rode `uv run python -m worker.carregar_professor --fixtures /caminho/saida/fx` (esperado: `professores=1 atletas=0 vinculos=0`) e `(cd services/api && uv run python -m worker.carregar_chat)` (esperado: `atletas=2 treinos=16`, `atleta_a=1  atleta_b=2`). Depois as contas (senha sintética):
   ```
   printf 'senha-sintetica-19' | uv run python -m worker.conta criar --email professor1@exemplo.com --professor 1 --senha-stdin
   ```
   e do mesmo jeito `atleta1` (`--atleta 1`) e `atleta2` (`--atleta 2`). Esperado: `conta criada` nas três.
3. **Subir a API com o provedor falso, sem rede, e entrar:**
   ```
   (cd services/api && LLM_PROVIDER=falso uv run uvicorn app.main:app --port 8119)
   ```
   Num segundo terminal, salve `/caminho/saida/h.sh` e carregue-o (`. /caminho/saida/h.sh`):
   ```
   A=localhost:8119
   tok(){ curl -s -X POST $A/sessao -H 'content-type: application/json' -d "{\"email\":\"$1@exemplo.com\",\"senha\":\"senha-sintetica-19\"}" | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])'; }
   ```
   `HP=$(tok professor1); H1=$(tok atleta1); H2=$(tok atleta2); J='content-type: application/json'`. Esperado: `curl -s -o /dev/null -w '%{http_code}\n' $A/openapi.json` dá `200`.
4. **Conectar os dois atletas ao Carlos**, no `termo@2` (convites: [[produto/meta-15-como-rodar]]). Para cada atleta `n` (1 e 2): `POST /professores/1/convites` com `HP` e `{"etiqueta":"Chat n"}` dá `201` com `codigo` (**só aparece nesta resposta**); `POST /atletas/n/convites/consulta` com o token do atleta e `{"codigo":"<COD>"}` dá `200`; `POST /atletas/n/conexoes` com `{"codigo":"<COD>","termo_versao":"termo@2"}` dá `201` com `termo_versao` `termo@2`.
   **As segundas em variáveis** (`SEG` é a última semana fechada; `ANT` a anterior, que dá a chave da quinzena que termina em `SEG`; `LIMITE` é a mais antiga que ainda vale; `VELHA` está fora das 12 semanas):
   ```
   eval $(python3 -c "
   from datetime import date, timedelta
   h = date.today(); s = h - timedelta(days=h.weekday() + 7)
   print('SEG=%s ANT=%s LIMITE=%s VELHA=%s' % (s, s - timedelta(7), s - timedelta(77), s - timedelta(84)))")
   ```
   Quarta, 23/12: `SEG=2026-12-14`, `ANT=2026-12-07`, `LIMITE=2026-09-28`, `VELHA=2026-09-21`. (A API conta o "hoje" no fuso do atleta, São Paulo; perto da meia-noite o `date.today()` da sua máquina pode divergir um dia.)
   **Quais semanas têm treino** (de `services/api`; guarde o script em `/caminho/saida/q.py` se for rodar SQL de novo, ver o passo 9):
   ```
   uv run python -c "
   from sqlalchemy import text
   from app.db.session import SessionLocal
   with SessionLocal() as s:
       for r in s.execute(text(\"select date(inicio,'weekday 0','-6 days') seg, atleta_id, count(*) from atividade group by 1,2 order by 1 desc\")): print(tuple(r))"
   ```
   Quarta, 23/12: o atleta 1 tem treino nas semanas de 21/12 (em curso), 14/12 (2), 07/12 (2), 30/11, 23/11, 16/11, 02/11, 19/10 e 05/10 (1 cada); o atleta 2, em 21/12, 14/12 (2), 07/12 e 30/11. **Sem treino do atleta 1, dentro da janela** (para o `periodo_sem_treino`): 09/11, 26/10, 12/10 e 28/09 (`LIMITE`).
5. **O professor escreve (o mínimo; o resto é do [[produto/meta-18-como-rodar]], passo 8).** Antes de o professor escrever, **o atleta já tem o que ver** (passo 6). Depois, com `B=$A/professores/1/alunos/1/feedbacks` e `HP`:
   ```
   c -X PUT $B -H "Authorization: Bearer $HP" -H "$J" -d "{\"escopo\":\"semana\",\"periodo_inicio\":\"$SEG\",\"texto\":\"Semana regular, bom volume (texto sintetico).\"}"
   ```
   Esperado: `200` com `origem_texto` `professor`, `autor_texto` "Carlos Fixture · 23/12", `enviado_texto` "Você enviou este feedback em 23/12." e `editado_texto` `null`. (Faça este passo só **depois** do passo 6.)
6. **O atleta antes de o professor escrever** (`H1`, `AH="Authorization: Bearer $H1"`):
   - `c $A/atletas/1/resumos -H "$AH"`: `200` com **`itens` `[]`** e `resumo_novo` = a **última semana fechada** (condição 2 do `resumo_novo`: tem treino e nunca foi aberta): `{"escopo":"semana","periodo_inicio":"2026-12-14","periodo_texto":"Semana de 14/12 a 20/12","do_professor":false}`. A lista não traz o período porque ninguém escreveu e o atleta não pediu a IA.
   - `c $A/atletas/1/resumos/semana/$SEG -H "$AH"`: `200`, `sem_treinos_texto` `null`, `feedback_professor` `[]` e `feedback_ia` com `estado` `nao_pedido` (os outros campos `null`). O `GET` **não grava nada** e **não chama o provedor**; a resposta traz `cache-control: no-store`.
   - `c $A/atletas/2/resumos -H "$AH"`: `404` (o `404` uniforme: o atleta não lê o id de outro). Sem sessão, `401`.
7. **O professor escreveu: `resumo_novo`, o "visto" e a edição.** Depois do `PUT` do passo 5:
   - `c $A/atletas/1/resumos -H "$AH"`: `resumo_novo` e o único item da lista são a semana `SEG`, agora com `do_professor` `true` (a lista **não traz o nome do professor**).
   - `c $A/atletas/1/resumos/semana/$SEG -H "$AH"`: `feedback_professor` com um item: o `texto`, `origem_texto` `professor`, `autor_texto` "Carlos Fixture · 23/12", `editado_texto` `null` e **`enviado_texto` `null`** (essa frase é só do professor autor).
   - **Marcar visto:** `c -X PUT $A/atletas/1/resumos/semana/$SEG/visto -H "$AH"`: `204`, sem corpo. Depois, a lista mantém o item e **`resumo_novo` vira `null`**.
   - **Editar** (o mesmo `PUT` do passo 5 com outro texto, depois de 1 s): `200`, `editado_texto` "editado em 23/12". Na lista, `resumo_novo` **volta** (texto enviado ou editado depois do `visto_em`). Marque visto de novo: volta a `null`.
   - **Quinzena:** o `PUT` com `{"escopo":"quinzena","periodo_inicio":"<ANT>","texto":"Quinzena de retomada (texto sintetico)."}` dá `200`. A lista traz **dois itens** (a quinzena, "Quinzena de 07/12 a 20/12", **antes** da semana: no empate de fim, a quinzena vem primeiro) e o `resumo_novo` é a quinzena. Marque a quinzena como vista (`PUT .../resumos/quinzena/$ANT/visto`, `204`): `resumo_novo` `null`.
8. **O atleta sem texto do professor (atleta 2, `AH2`).**
   - `c $A/atletas/2/resumos -H "$AH2"`: `itens` `[]` e `resumo_novo` a semana `SEG` com `do_professor` `false` (é o cartão "com botão" do Início: o atleta nunca abriu a última semana com treino).
   - Peça a IA da **semana `SEG`** (passo 9; ela é pedida pelo atleta 2 do mesmo jeito; **o passo 13 conta com este pedido**) e marque o visto: `resumo_novo` vira `null`, e a semana passa a estar em `itens` (**pedir a IA põe o período na lista**, com `do_professor` `false`).
9. **O botão "Gerar feedback da IA" de período** (`POST $A/atletas/1/feedback-ia`, `AH`, corpo `{"escopo":"semana","periodo_inicio":"<SEG>"}`; a quinzena é igual com `"quinzena"` e a chave `ANT`):
   - **Primeiro pedido:** `200`, `estado` `pronto`, `texto` o do provedor falso (três linhas), `origem_texto` `ia` (**a marca "da IA"**), `rodape_texto` o de teste, `mensagem` e `motivo` `null`. No `GET` do período, o mesmo `feedback_ia`; a lista traz o período.
   - **De novo, mesmo texto:** `200` igual, **sem chamar o provedor e sem gastar o contador** (`select tipo, count(*) from uso_ia group by 1` fica em **1** `feedback_ia`; o toque que chama o provedor conta 1, o guardado em dia não conta).
   - **O professor vê o "da IA" que o aluno pediu:** `GET $B?escopo=semana&periodo_inicio=<SEG>` com `HP` traz `feedback_ia` `pronto` com o texto e o rodapé (sem dizer quando o aluno pediu). Quando o texto fica **desatualizado** (abaixo), o `feedback_ia` do professor volta a `null`: ele só vê texto em dia. O app do professor mostra o bloco "Da IA" ([[modulos/mobile]]).
   - **Desatualizado** (o pacote do período mudou depois do pedido). SQL só no banco descartável, de `services/api`, com este `/caminho/saida/q.py` (`uv run python /caminho/saida/q.py "<sql>"`):
     ```python
     import sys
     from sqlalchemy import text
     from app.db.session import SessionLocal
     with SessionLocal() as s:
         r = s.execute(text(sys.argv[1]))
         if r.returns_rows:
             for x in r: print(tuple(x))
         else:
             s.commit(); print("ok", r.rowcount)
     ```
     Marque dor num check-in do período: `update checkin_treino set dor=1 where atividade_id=2` (um treino do atleta 1 na semana `SEG`). O `GET` do período traz `feedback_ia` com `estado` **`desatualizado`**, **sem o texto antigo**, e o botão volta. A lista e `PUT .../visto` seguem iguais.
   - **O texto reprovado, com o provedor falso e a dor marcada:** o `POST` de novo dá `200` com `estado` **`indisponivel`**, `mensagem` "Ainda não foi possível gerar o feedback deste período. Tente de novo mais tarde.", `motivo` `texto_reprovado`, e **gasta 1** no contador. Com dor no período a frase "Você registrou dor em N treinos." é **obrigatória** no texto da IA do atleta; o texto falso não a traz, e a nova tentativa (só com os códigos) também reprova (o `texto_reprovado` só sai depois dela). **O `pronto` antigo não é apagado:** a linha de `feedback_ia_periodo` segue `pronto`, `tentativas` 1. Desfaça a dor (`update checkin_treino set dor=0 where atividade_id=2`): o `GET` volta a `pronto`, com o mesmo texto.
10. **Erros** (`POST $A/atletas/1/feedback-ia`, `AH`; nenhum **gasta** o contador, e nenhum **repete** o que foi enviado):
    - `periodo_inicio` de uma terça (`2026-12-15`): `422` `periodo_invalido` ("o período deve começar numa segunda-feira"); a **semana em curso** (`2026-12-21`): `422` `periodo_invalido` ("o período ainda não terminou"); `VELHA` sem texto guardado em dia: `422` `periodo_invalido` ("o período está fora das últimas 12 semanas").
    - `{"escopo":"semana"}` (sem data), `{"escopo":"semana","periodo_inicio":"<SEG>","atividade_id":1}` e `{"escopo":"treino","periodo_inicio":"<SEG>"}`: `422` `alvo_invalido` ("alvo inválido"). `escopo` `mes`: `422` `literal_error` (o corpo diz o que se esperava, sem repetir o que foi enviado).
    - Uma semana sem treino do passo 4 (`2026-11-09`): `422` **`periodo_sem_treino`** ("o período não tem treinos").
    - Outro atleta (`/atletas/2/feedback-ia` com `H1`): `404` ("atleta não encontrado"); sem sessão, `401`.
    - **Corpo ilegível dá `400`, nunca `500`** (#856): grave `printf '{"escopo":"semana","periodo_inicio":"%s","x":"\xe9"}' $SEG > cp.json` e `c -X POST ... --data-binary @cp.json`: `400` "There was an error parsing the body", sem eco do corpo. A rota `PUT .../visto` não lê corpo (o teste dela cobre o corpo ilegível).
    - **O resumo que não existe** (`GET` ou `PUT .../visto`): a semana em curso, uma terça, `VELHA` sem texto, uma semana sem treino sem texto do professor nem pedido (`2026-11-09`): `404` `resumo_nao_encontrado`. Com `escopo` `mes` na rota: `422`.
11. **Fora da janela de 12 semanas (só o texto guardado).** Pela API não se escreve o primeiro texto fora da janela ([[produto/meta-18-como-rodar]], passo 9). Para ter um, o Carlos escreve uma semana com treino (por exemplo `2026-11-23`) e o banco a **move** para `VELHA`:
    `uv run python /caminho/saida/q.py "update feedback_professor set periodo_inicio='<VELHA>' where escopo='semana' and periodo_inicio='2026-11-23'"` (esperado `ok 1`). Com `AH`:
    - `GET /atletas/1/resumos`: a `VELHA` **entra** na lista ("Semana de 21/09 a 27/09", `do_professor` `true`, no fim); como o texto nunca foi aberto, vira o `resumo_novo`.
    - `GET .../resumos/semana/<VELHA>`: `200` com o texto do professor, `sem_treinos_texto` "Sem treinos nesta semana." (neste banco a `VELHA` não tem treino) e **`feedback_ia` `null`**: **sem botão** fora da janela.
    - `POST /feedback-ia` da `VELHA`: `422` `periodo_invalido`. O `PUT .../visto` da `VELHA`: `204` (existe, porque tem texto do professor).
12. **Sem provedor de IA** (o botão com a IA desligada). Pare a API e suba de novo **sem** o provedor falso e **sem chave**: `(cd services/api && LLM_PROVIDER=groq uv run uvicorn app.main:app --port 8119)` (sem `GROQ_API_KEY` nem `LLM_MODEL`; o guia não chama o Groq). O `POST` de um período sem linha (atleta 2, semana `ANT`) dá `200` com `estado` `indisponivel`, `mensagem` "O feedback da IA não está ligado neste app." e `motivo` `provedor_nao_configurado`; **não gasta** o contador (`select tipo, count(*) from uso_ia group by 1` não muda) e deixa a linha `sem_feedback` com `provedor_nao_configurado` e `tentativas` 0: o período **entra na lista** do atleta ("Semana de 07/12 a 13/12"). Volte à API com o provedor falso: o pedido seguinte da mesma semana troca essa linha por um `pronto`.
13. **O atleta sem professor** (atleta 2). O Carlos o desconecta (`DELETE $A/professores/1/alunos/2` com `HP`, `204`). O atleta 2 **continua** com o botão e a lista: o `POST` da semana `ANT` dá `200` `pronto` e a lista passa a ter **2 itens** (a `SEG`, que ele pediu no passo 8, e a `ANT`), os dois com `do_professor` `false`. Se o atleta 2 **não** pediu a `SEG` no passo 8, a lista tem só a `ANT` (1 item). O professor, em `GET .../alunos/2/feedbacks`, passa a ver `404` `atleta_nao_encontrado`. (Os testes da API que o guia roda não cobrem o atleta que **nunca** teve vínculo; ver "Não rodado".)
14. **O limite de 10 por hora e o `429`** (**faça por último**: depois do `429` o atleta 1 não pede por até uma hora). O contador é **por conta** (o tipo `feedback_ia`, o mesmo do botão de treino). Pedidos de períodos **diferentes**, com treino, que ainda não tiveram texto guardado em dia, cada um **gasta 1**. Seguindo só os comandos escritos, o atleta 1 chega aqui com **2** gastos (o primeiro pedido e o `texto_reprovado` do passo 9; os erros do passo 10 não gastam). Peça períodos novos até o contador chegar a **10**: as semanas de 07/12, 30/11, 23/11, 16/11, 02/11, 19/10 e 05/10 levam a **9**, a **quinzena de 30/11** dá `200` (é o 10º) e o **pedido novo seguinte** (por exemplo a quinzena de 16/11) dá:
    ```
    HTTP/1.1 429 Too Many Requests
    cache-control: no-store
    retry-after: 3540
    {"detail":"Você fez 10 pedidos à IA na última hora.","espere_s":3540,"espere_texto":"Tente de novo em 59 minutos."}
    ```
    (os minutos do `espere_texto` são arredondados para cima; `espere_s` e `Retry-After` ficam em segundos e variam com o tempo.) **O pedido recusado fica registrado:** em `feedback_ia_periodo`, o período recusado ganha linha **`sem_feedback` com `motivo` `limite_de_chamadas` e `tentativas` 0** (`select escopo, periodo_inicio, estado, tentativas, motivo from feedback_ia_periodo`), sem nada ter ido ao provedor, e o período **continua em `itens`**; `GET .../resumos/quinzena/<16/11>` dá `feedback_ia` `nao_pedido` e o botão segue (o atleta volta para tentar depois). Uma linha que já existe não muda no `429`. O guardado em dia continua saindo com `200` mesmo no limite. Conferência: `select tipo, count(*) from uso_ia group by 1` dá **12** (10 do atleta 1 e 2 do atleta 2, o do passo 8 e o do passo 13; o `429` não conta).
15. **Os testes da API (SQLite em memória, sem rede):**
    ```
    uv run pytest services/api/tests/rotas/test_resumos_atleta.py services/api/tests/rotas/test_feedback_ia_periodo_rota.py \
      services/api/tests/rotas/test_feedback_ia.py services/api/tests/test_contrato_atleta.py \
      services/api/tests/test_contrato_professor.py services/api/tests/test_contrato_cliente.py \
      services/api/tests/servicos/test_feedback_ia_periodo.py services/api/tests/servicos/test_ensaio_botao_periodo.py \
      services/api/tests/servicos/test_fatos_periodo_banco.py services/api/tests/explicacao/test_checagens_periodo.py \
      services/api/tests/explicacao/test_fatos_periodo.py services/api/tests/explicacao/test_frases_periodo.py -q
    ```
    Esperado: `436 passed` em cerca de 90 s (66 s a 90 s conforme a máquina). É onde estão os casos que o provedor falso não mostra: o pedido ao provedor **sem datas, sem observação, sem sono, VFC e FC de repouso e sem texto de professor** (oráculo), o `pedido_grande_demais`, o tempo esgotado, o texto reprovado por elogio e por número, os dois toques ao mesmo tempo, o "visto" em duas gravações ao mesmo tempo, e o corpo ilegível nas rotas novas.
16. **O app do atleta (testes sem Node instalado, com a imagem `node:22`).** Num clone em LF (por exemplo `git archive HEAD apps/mobile packages docs/design/tokens.md | tar -x -C <pasta>`): `docker run --rm -v <pasta>:/w -w /w/apps/mobile node:22 sh -c "npm ci --fetch-retries=6 && npx jest --testTimeout=90000 resumosAluno resumosFrases rotaResumos capturas TelaFeedbackPeriodo feedbackPeriodoFicha"` (no Git Bash do Windows, `MSYS_NO_PATHCONV=1` antes do `docker`; o `npm ci` precisa de rede, a única exceção deste guia; leva por volta de 7 minutos e pode cair com `ECONNRESET`, por isso o `--fetch-retries=6`; o `--testTimeout=90000` evita que o primeiro teste do `rotaResumos` estoure os 5 s do Jest numa máquina lenta). O comando roda as **6 suítes** do resultado: `6 suites, 194 passed`. Os testes usam a API falsa do app (`scripts/api-falsa-resumos.js`, "hoje" fixo em 14/12/2026), **não** o banco deste guia. Resultado na seção "Resultado da rodada".
    **Integração contra a API de pé (`integracaoApiRealResumos`, #774):** precisa de um banco **novo** (o teste do botão só roda com o cartão com botão ainda oferecido; a API não apaga o "visto" nem o texto da IA). Suba a API em `--host 0.0.0.0` com o provedor falso, num banco descartável que passou só pelos passos 1 a 4, e rode no mesmo `docker run`, com `-e API_REAL_URL=http://host.docker.internal:8119 -e API_REAL_EMAIL_PROFESSOR=professor1@exemplo.com -e API_REAL_EMAIL_ATLETA=atleta1@exemplo.com -e API_REAL_SENHA=senha-sintetica-19`, `npx jest integracaoApiRealResumos`. Resultado: na seção "Resultado da rodada".
    **Ver a tela contra a API deste guia (opcional, **não rodado por mim**):** suba a API com `CORS_ORIGENS=http://localhost:8087` e o Expo com `(cd apps/mobile && CI=1 EXPO_PUBLIC_API_URL=http://localhost:8119 npx expo start --web --port 8087)`; abra `http://localhost:8087` e entre com `atleta1@exemplo.com`. **Não use a 8081 nem a 8082.**
17. **Limpar.** Pare a API (Ctrl+C) e apague a pasta `/caminho/saida` (o banco é o arquivo `meta19.db`; nada mais foi criado, nenhum contêiner de banco).

## Resultado da rodada de 23/12
- **Passos 1 a 14 (API, banco, provedor falso):** todos deram o esperado descrito, no `main` `a234f19`. Números da rodada: migração `0024 (head)`; `atletas=2 treinos=16`; o contador chegou a **10** no atleta 1 e o `429` veio na 11ª chamada (`espere_s` 3540 e "Tente de novo em 59 minutos."); `uso_ia` fechou em 11 nessa rodada, que pediu também a quinzena de 02/11 no passo 10; **seguindo só os comandos escritos, fecha em 12** (passo 14).
- **Testes da API (passo 15):** `435 passed` em 95 s no `main` `a234f19`; **`436 passed`** nos `main` `655c086` (QA da Bia, [[produto/meta-19-qa]]) e `f6cf58c` (os 12 arquivos listados).
- **Testes do app (passo 16, Node 22 no Docker do Windows, cópia em LF de `apps/mobile`, `packages` e `docs/design/tokens.md`, do `main` `a234f19`):** `resumosAluno`, `resumosFrases`, `capturas`, `TelaFeedbackPeriodo` e `feedbackPeriodoFicha`: passaram; `rotaResumos`: **10 de 11 com o tempo padrão do Jest (5 s) e 11 de 11 com `--testTimeout=30000`**. O primeiro teste, "busca a lista do atleta da sessão", levou **14 s** na primeira montagem da árvore de telas dentro do Docker do Windows; é a lentidão do ambiente na primeira renderização (os outros 10 levam milissegundos), não um erro de lógica, mas **o teste está sujeito a estourar os 5 s numa máquina lenta**: vale a Rafa dar um `jest.setTimeout` à suíte, como a de integração já faz. Somando as suítes que passaram (com o ajuste do tempo), o total foi `194 passed` e 4 pulados (a integração, sem `API_REAL_URL`). O `npm ci` levou cerca de 15 minutos nessa rodada e 7 na QA da Bia.
- **Integração contra a API de pé (`integracaoApiRealResumos`, `main` `a234f19`):** com um banco **novo** (passos 1 a 4 só, API em `--host 0.0.0.0`, provedor falso, porta 8119), `4 passed` em 4: o cartão com o botão (pedido real e "visto" só depois do `200`), o texto do professor no cartão, na lista e na tela, os erros reais (`404` e `422`, nunca `500`) e a lista sem o período em curso. Contra o banco **deste guia** depois dos passos 1 a 13, o caso do botão não se aplica (o "visto" já foi gravado) e a suíte o declara.

## O que é novo na Meta 19 (lado do atleta)
- **Prompt e geração do "da IA" de período** (#821, PR #866, [[modulos/camada-llm]]): `feedback_periodo_prompt@1`, `checagens_periodo@1`, uma nova tentativa, nada em log, nenhum texto de professor.
- **`POST /feedback-ia` de período** (#822, PR #874): o guardado em dia sem gastar o contador, o `429` gravado (`sem_feedback`, `limite_de_chamadas`, `tentativas` 0) e o contador `feedback_ia` do treino ([[modulos/api]]).
- **Rotas de resumos do atleta** (#824, PR #871): `GET /atletas/{id}/resumos` (`resumo_novo`, `itens`), um período e `PUT .../visto`.
- **Contrato completo** (#825, PR #877, fecha a #756): `test_contrato_atleta.py` e o cliente regerado ([[modulos/api-client]]).
- **App do atleta** (#774, PR #867 e #875): o cartão do resumo no Início, Conta → Resumos e a tela de um resumo, na API real, com a exceção do "visto" do cartão com botão ([[modulos/mobile]]).
- **Rodada no Groq do botão de período** (#836, PR #876): só contagens ([[modulos/camada-llm]]).
- **Sem migração nova** e sem `termo@3`. A frase do `termo@2` "Hoje o aplicativo ainda não mostra esses resumos a você" **deixou de ser verdadeira** com o #875 e **saiu em 23/12/2026**, com a decisão do Angelo ("sim para as 3", #888): o termo agora diz que o atleta vê o que o professor escreveu, que ele também pede o "da IA" de período (só no toque) e que o professor pode ver esse texto. A redação está em [[produto/termo-2-texto]] ("Proposta de redação da Meta 19", aplicada; o PR #881 ficou substituído). O termo segue `termo@2`.

## Achados do guia
- **O `resumo_novo` sem professor** é a última semana fechada com treino (condição 2): o atleta 1 e o atleta 2 o têm antes de qualquer texto. Não é erro.
- **A lista não traz o nome do professor** (decisão da Lia, #867): o nome só aparece no `autor_texto` dentro do resumo.
- **Dor no período e o provedor falso:** o texto de teste não traz a frase da dor, então com dor marcada o botão do atleta dá `texto_reprovado` (a mesma checagem não obriga a frase no rascunho do professor, [[produto/meta-18-como-rodar]]).
- **O `resumo_novo` pode apontar um período fora das 12 semanas** (passo 11) se for o único com texto do professor que o atleta nunca abriu.
- **`periodo_sem_treino`:** a mensagem do botão ("o período não tem treinos") difere da do professor ("este período não tem treinos"); o `type` é o mesmo.

## Não rodado e ressalvas
- **App:** só as suítes citadas; a pasta inteira não foi rodada. **A tela num navegador contra a API real não foi aberta nem vista**; a QA da tela viva, o `fontScale` real a 2x e o leitor de tela são da #835 e do celular.
- **O Groq além das contagens, o Postgres, o celular:** acima.
- **Pendente fora deste guia:** a QA de ponta a ponta (#835), a troca da frase do `termo@2` (decisão do Angelo) e o resultado da meta (#837).
