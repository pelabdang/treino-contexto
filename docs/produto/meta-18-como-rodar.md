---
tipo: guia
status: em-uso
dono: nina
atualizado: 2026-12-15
links: [[produto/meta-17-como-rodar]], [[produto/meta-16-como-rodar]], [[produto/roadmap]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/feedback-professor]], [[produto/termo-2-texto]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[metricas/feedback-professor-oraculo]], [[modulos/api]], [[modulos/api-client]], [[modulos/mobile]], [[modulos/camada-llm]], [[glossario]]
---
# Meta 18: como rodar o feedback de semana e quinzena do professor

Passo a passo com **dado sintético**, **sem rede** e **sem Groq**, só do **lado do professor**: escolher o período, ver as frases do período, escrever, editar e apagar o feedback de uma semana e de uma quinzena, abrir um texto antigo (fora das últimas 12 semanas), o limite de 1.000 caracteres, o rascunho da IA de período com o provedor falso, o rascunho recusado e o `429`. Decisões: [[decisoes/0019-feedback-escrito-pelo-professor]] (item 6 e adendos 1 a 3) e o adendo 25 da [[decisoes/0004-contrato-tela-evolucao]] ("Professor: tela de escrever", "Rascunho"). Spec da tela: [[design/telas/feedback-professor]], Parte 4. Guia da meta anterior, que este continua: [[produto/meta-17-como-rodar]].

**Na Meta 18 o atleta ainda não via o resumo; hoje vê.** O cartão no Início, Conta → Resumos, o "visto" e o botão "Gerar feedback da IA" de período são da **Meta 19** e já estão no `main` (rotas #824 e #822, app #774); o guia deles é o [[produto/meta-19-como-rodar]]. **Este guia foi rodado antes disso, em 15/12**, e onde ele diz que o atleta não vê nada (passos 6 e 8) vale para o `main` daquele dia: no `main` de hoje `GET /atletas/1/resumos` dá `200`, e o `feedback_ia` da tela do professor vem com o texto assim que o atleta pede a IA de período. Os passos do professor (escolher, escrever, editar, apagar, rascunho) não mudaram.

**Repositório público:** só valores inventados aqui (`@exemplo.com`, `Carlos Fixture`, `Atleta Fixture ...`, textos de feedback sintéticos). **Nunca** ponha código de convite, e-mail, nome, treino ou feedback reais num arquivo do repositório, numa issue, num PR ou numa captura. Os códigos de convite não aparecem aqui (cada rodada gera os seus).

## Situação da verificação (#826, Nina, 15/12)
Os passos 1 a 13 foram rodados de verdade, numa worktree do `main` (`9739fbc`, o #853; o #854, que veio depois, só mexeu no app e no cliente, nada em `services/`), com **SQLite descartável** (um arquivo na pasta de trabalho), API na porta **8118** e o provedor falso. **Nada usou a rede e o Groq não foi chamado.** As portas 5433, 8001 e 8082 (do Angelo) não foram tocadas e nenhum Postgres subiu. Rodei numa **terça, 15/12**: os períodos e as datas deste guia são os desse dia (veja "Antes de começar"). O app do professor na API real (PR #854, `main` `4f15d9c`) entrou depois da rodada da API; o passo 12 foi refeito com ele (ver abaixo).

**Não rodado, e por quê:**
- **o Groq** (rascunho de período com o texto de um modelo de verdade; o `rascunho_prompt@2` e as checagens contra texto real só valem na rodada do Theo, #828, com o sim do Angelo na hora). Com o provedor falso o texto é sempre o mesmo e **nunca é reprovado por dor, elogio ou número**: o `texto_reprovado` só aparece nos testes (passo 11);
- **o celular de verdade, o leitor de tela e a tela viva** (Expo web contra a API deste guia, vista num navegador): o #854 já está no `main`, mas **não abri a tela**; o passo 12 roda os testes do app (e o teste de integração contra a API de pé), não a tela. A QA da tela e o `design-ok` da Lia são da #827;
- **o Postgres** (o guia da Meta 17 usou um; este usa SQLite, que é o que os testes usam; o `SELECT ... FOR UPDATE` da reserva de `uso_ia` só trava de verdade no Postgres);
- **o `periodo_invalido` por horário de verão, a quinzena que cruza o ano e a semana com buraco** com a API de pé: só pelos testes (`test_periodo.py`, `test_fatos_periodo_banco.py` e o oráculo, passo 11);
- **o aluno que o professor vê com o `termo@1`** e o `termo@2` (nada mudou aqui; ver [[produto/meta-17-como-rodar]], passo 13);
- **o app do atleta** (Meta 19; [[produto/meta-19-como-rodar]]).

## Antes de começar
- Comandos na **raiz** do repositório (onde não disser o contrário), `uv`, `curl` e `python3`. Para os testes do app: Docker com a imagem `node:22` (passo 12). Nenhum Docker de banco.
- **Pasta de trabalho fora do git** (abaixo, `/caminho/saida`). No Windows, `DATABASE_URL` leva a letra da unidade (`sqlite:///C:/caminho/saida/meta18.db`); no Linux e no macOS, quatro barras (`sqlite:////caminho/saida/meta18.db`).
- **Escolha uma porta livre** (abaixo, 8118) e **nunca** a 5433, 8000, 8001, 8081 ou 8082. Confira com `netstat -ano | grep :8118` (Windows) ou `ss -ltn | grep 8118`: sem saída, está livre.
- **Numa worktree não existe `.env`.** O guia põe `DATABASE_URL` e `LLM_PROVIDER` no ambiente do comando. O aviso do `uv` sobre `VIRTUAL_ENV` é só aviso (`unset VIRTUAL_ENV` some com ele).
- **Toda rota exige sessão** (ADR 0016): sem ela, `401`. O guia cria quatro contas (passo 3). `HP` é o `Authorization: Bearer <token>` do professor Carlos (`professor1@exemplo.com`, `professor_id` 1), `HM` o da Marina (`professor2@exemplo.com`, id 2), `H1` e `H2` os dos atletas 1 e 2.
- **Os treinos são relativos a hoje** (o `carregar_chat` desloca as datas). O atleta 1 tem os treinos de id 1 a 11 e o atleta 2, de 12 a 16. Por isso **as datas deste guia mudam com o dia em que se roda**: o guia guarda as segundas em variáveis (passo 6) e a tabela do passo 6 diz quais semanas têm treino. As frases e os números do resumo (por exemplo "2 treinos, 108 min e 20,70 km.") valem para a terça, 15/12; em outro dia, **leia as frases que saírem** e confira só o formato.
- **O provedor falso do ambiente responde sempre o mesmo texto** (`ProvedorFalso.TEXTO_BOM`, três linhas, "Este é um texto de teste do provedor falso..."): serve para ver o fluxo, não o estilo nem as checagens.
- **Acento em `curl` no Git Bash do Windows:** o `curl -d '...é...'` manda o byte do Windows (cp1252), não UTF-8, e a API devolve `400` "There was an error parsing the body" (o corpo não é UTF-8 válido; desde o #857 não é mais `500`; ver "Achados"). **Nos comandos abaixo os textos são sem acento** ("sintetico"). Para testar acento, grave o JSON num arquivo em UTF-8 e use `--data-binary @arquivo.json`; no Linux e no macOS não há o problema.

## Passo a passo
1. **Preparar o banco descartável e instalar:**
   ```
   mkdir -p /caminho/saida/fx
   export DATABASE_URL="sqlite:///C:/caminho/saida/meta18.db"   # Windows; no Linux: sqlite:////caminho/saida/meta18.db
   uv sync
   (cd services/api && uv run alembic upgrade head && uv run alembic current)
   ```
   Esperado: as migrações até `0024 (head)`. Sem migração nova nesta meta: a `0023` já criou `feedback_professor` e `feedback_ia_periodo`, e a coluna `periodo_inicio` é a segunda do período ([[modulos/banco]]).
2. **Dois professores e os atletas fictícios.** Salve `/caminho/saida/fx/identidade.json`:
   ```json
   {
     "assessoria": "Assessoria Fixture Meta 18",
     "professores": [{"nome": "Carlos Fixture"}, {"nome": "Marina Fixture"}],
     "professor_do_piloto": "Carlos Fixture",
     "atletas": []
   }
   ```
   e rode `uv run python -m worker.carregar_professor --fixtures /caminho/saida/fx` (esperado: `professores=2 atletas=0 vinculos=0`) e `(cd services/api && uv run python -m worker.carregar_chat)` (esperado: `atletas=2 treinos=16` e `atleta_a=1  atleta_b=2`: `Atleta Fixture Chat A` com 11 treinos e check-in, `Chat B` com 5 treinos).
3. **As contas** (senha sintética, só para esta máquina):
   ```
   printf 'senha-sintetica-18' | uv run python -m worker.conta criar --email professor1@exemplo.com --professor 1 --senha-stdin
   ```
   e do mesmo jeito `professor2` (`--professor 2`), `atleta1` e `atleta2` (`--atleta 1` e `--atleta 2`). Esperado: `conta criada` nas quatro.
4. **Subir a API com o provedor falso, sem rede, e entrar:**
   ```
   (cd services/api && LLM_PROVIDER=falso uv run uvicorn app.main:app --port 8118)
   ```
   Num segundo terminal, salve `/caminho/saida/h.sh` (as funções que o resto do guia usa) e carregue-o:
   ```
   A=localhost:8118
   tok(){ curl -s -X POST $A/sessao -H 'content-type: application/json' -d "{\"email\":\"$1@exemplo.com\",\"senha\":\"senha-sintetica-18\"}" | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])'; }
   ```
   `. /caminho/saida/h.sh; HP=$(tok professor1); HM=$(tok professor2); H1=$(tok atleta1); H2=$(tok atleta2)`. Esperado: `curl -s -o /dev/null -w '%{http_code}\n' $A/openapi.json` dá `200`. (`H="Authorization: Bearer $HP"`, `J='content-type: application/json'` e `B=$A/professores/1/alunos/1/feedbacks` abaixo.)
5. **Conectar os dois atletas ao Carlos**, já no `termo@2` (convites: [[produto/meta-15-como-rodar]]). Para cada atleta `n` (1 e 2):
   - `POST /professores/1/convites` com `HP` e `{"etiqueta":"Chat n"}` dá `201` com `codigo` (**só aparece nesta resposta**);
   - `POST /atletas/n/convites/consulta` com o token do atleta e `{"codigo":"<COD>"}` dá `200`;
   - `POST /atletas/n/conexoes` com `{"codigo":"<COD>","termo_versao":"termo@2"}` dá `201` com `termo_versao` `termo@2`.
6. **As semanas com treino, as segundas e o atleta que ainda não vê nada.**
   - **Segundas em variáveis.** `SEG` é a segunda da **última semana fechada**; `ANT` a segunda anterior (a quinzena que termina em `SEG` tem chave `ANT`); `VELHA` está **fora** das últimas 12 semanas; `LIMITE` é a mais antiga que ainda vale:
     ```
     eval $(python3 -c "
     from datetime import date, timedelta
     h = date.today(); s = h - timedelta(days=h.weekday() + 7)
     print('SEG=%s ANT=%s LIMITE=%s VELHA=%s' % (s, s - timedelta(7), s - timedelta(77), s - timedelta(84)))")
     ```
     Terça, 15/12: `SEG=2026-12-07`, `ANT=2026-11-30`, `LIMITE=2026-09-21`, `VELHA=2026-09-14`. (A API conta o "hoje" no fuso do atleta, São Paulo; perto da meia-noite o `date.today()` da sua máquina pode divergir um dia.)
   - **Quais semanas têm treino** (de `services/api`):
     ```
     uv run python -c "
     from sqlalchemy import text
     from app.db.session import SessionLocal
     with SessionLocal() as s:
         for r in s.execute(text(\"select date(inicio,'weekday 0','-6 days') seg, atleta_id, count(*) from atividade group by 1,2 order by 1 desc\")): print(tuple(r))"
     ```
     Terça, 15/12: o atleta 1 tem 2 treinos na semana de 07/12 e 2 na de 30/11; o atleta 2, 2 em 07/12 e 1 em 30/11. **Semanas sem treino do atleta 1, dentro das 12 semanas** (para o `periodo_sem_treino`): 02/11, 19/10, 05/10 e 21/09 (`LIMITE`). A 14/09 também não tem treino, mas é a `VELHA`, **fora** da janela: dá `periodo_invalido`, não `periodo_sem_treino`. A data do dia que você rodar pode ser outra: use uma segunda que **não** apareça na tabela e que esteja entre `LIMITE` e `SEG`.
   - **O atleta não via nada de período na Meta 18** (`GET /atletas/1/resumos` com `H1` dava `404`; no `main` de hoje dá `200`, e o que ele vê está no [[produto/meta-19-como-rodar]]). O `GET /atletas/1/atividades/2` traz `feedback_professor` `[]` e `feedback_ia.estado` `nao_pedido`.
7. **A tela de escolher o período e as frases** (`GET /professores/1/alunos/1/feedbacks?escopo=semana` com `HP`; sem `periodo_inicio` vem o último período fechado; todas as respostas, inclusive os erros, trazem `Cache-Control: no-store`):
   - **Semana:** `200`, `periodo_inicio` `SEG`, `alvo_texto` "Semana de 07/12 a 13/12", **`periodos`** com **12** semanas (a mais recente primeiro, até `LIMITE`), cada uma com `periodo_texto`, `periodos_enviados` `[]`, `limite_caracteres` **`1000`**, `aviso_nomes` "O seu texto vai à IA como exemplo; evite nomes.", `rascunho_disponivel` `true` (há treino e está na janela), `sem_exemplos_texto` "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo.", `feedback_professor` `[]` e `feedback_ia` `null`.
   - **`resumo_periodo`** (nunca `null` num período): `frases` (até 90 caracteres cada, sem segunda pessoa) e `sem_treinos_texto` `null`. Na rodada, para a semana de 07/12: "2 treinos, 108 min e 20,70 km.", "Semana 1: sem semana-padrão.", "Leve, medidas: 0 no normal, 0 fora, 2 aprendendo.", "Longo, medidas: 0 no normal, 0 fora, 2 aprendendo.", "Carga pela PSE: 556 UA.", "2 treinos sem carga calculada.", "Check-in em 2 de 2 treinos." e "Cansaço marcado em 1 treino." (sem o `worker.calcular_carga`, os treinos das fixtures ficam sem carga em pontos: é o previsto, e a frase o diz). **Sem datas, sem a observação do check-in, sem sono, VFC e FC de repouso.**
   - **Quinzena** (`?escopo=quinzena`): `periodo_inicio` `ANT`, `alvo_texto` "Quinzena de 30/11 a 13/12", `periodos` com **11** quinzenas (a mais antiga, "Quinzena de 21/09 a 04/10"); `limite_caracteres` `1000`.
   - **Semana sem treino:** `GET ...?escopo=semana&periodo_inicio=<segunda sem treino>` dá `200` com `frases` `[]`, `sem_treinos_texto` "Sem treinos nesta semana." e `rascunho_disponivel` `false`.
   - **Erros no `GET`** (sempre sem eco do que foi enviado, `type` e `loc`): `periodo_inicio` de uma terça `422` `periodo_invalido` ("o período deve começar numa segunda-feira"); a **semana em curso** (a segunda desta semana), `422` "o período ainda não terminou"; `VELHA` sem texto antigo, `422` "o período está fora das últimas 12 semanas"; `escopo=semana&atividade_id=1`, `422` `alvo_invalido`; Marina na rota do Carlos (`HM` em `/professores/1/...`), `404` `professor_inexistente` (em `/professores/2/alunos/1/...`, a rota dela, o `404` é `atleta_nao_encontrado`); o atleta na rota do professor (`H1`), `404`; sem sessão, `401`.
   - **No treino nada de período:** `?escopo=treino&atividade_id=1` traz `periodos` `[]`, `periodos_enviados` `[]`, `resumo_periodo` `null` e `limite_caracteres` `700`.
8. **Escrever, editar e apagar, na semana e na quinzena** (`PUT $B` com `HP`; mesma rota do treino):
   - **Enviar a semana** (`{"escopo":"semana","periodo_inicio":"<SEG>","texto":"  Semana regular, bom volume (texto sintetico).  "}`): `200`; o texto volta **sem as pontas**, com `origem_texto` `professor`, `autor_texto` "Carlos Fixture · 15/12", `enviado_texto` "Você enviou este feedback em 15/12." e `editado_texto` `null`. No `GET` seguinte, `periodos_enviados` traz `{periodo_inicio: SEG, periodo_texto: "Semana de 07/12 a 13/12"}`.
   - **O mesmo texto de novo** não muda nada (`editado_texto` segue `null`, `enviado_em` igual). **Editar** (outro texto): `200` com `editado_texto` "editado em 15/12"; `enviado_em` não muda.
   - **Semana e quinzena são textos separados:** enviar a quinzena (`{"escopo":"quinzena","periodo_inicio":"<ANT>","texto":"Quinzena de retomada (texto sintetico)."}`) dá `200`, e o `GET ?escopo=semana&periodo_inicio=<ANT>` (a semana de 30/11) continua sem texto. O `GET ?escopo=quinzena` traz o texto da quinzena e `periodos_enviados` só com ela.
   - **O atleta não vê o texto de período pelo treino:** `feedback_professor` segue `[]` no treino (o de período está em `/atletas/1/resumos`, [[produto/meta-19-como-rodar]]; na rodada de 15/12 essa rota ainda dava `404`).
   - **O limite é 1.000, e conta caracteres, não bytes:** 1.000 letras `a` dão `200`; 1.001, `422` `texto_longo` ("o texto passa de 1000 caracteres"); texto só com espaços, `422` `texto_vazio`. O `422` nunca repete o texto nem a data enviados.
   - **Erros do `PUT`:** `periodo_inicio` fora da segunda, em curso ou, **só no primeiro texto**, fora das 12 semanas (`VELHA`), `422` `periodo_invalido`; uma quinzena com a primeira semana em `LIMITE` vale (`200`; **apague-a em seguida**, veja abaixo), com `VELHA`, `422`; `escopo` `semana` com `atividade_id` junto ou sem `periodo_inicio`, `422` `alvo_invalido`. Ordem: vínculo (o `404` uniforme), `alvo_invalido`, `periodo_invalido`, `texto_vazio`, `texto_longo`.
   - **Apagar** (`DELETE "$B?escopo=semana&periodo_inicio=<SEG>"` com `HP`): `204`; de novo, também `204`; semana em curso, `422` (mesmo no `DELETE`). Apagar a semana não apaga a quinzena.
   - **Apague a quinzena do `LIMITE`** (`DELETE "$B?escopo=quinzena&periodo_inicio=<LIMITE>"`, `204`). Ela ficou no banco e contaria como texto enviado no passo 10: sem apagar, os números de lá saem 14, 10 e 8, em vez de 13, 10 e 7.
9. **Um texto antigo, fora das últimas 12 semanas** (resposta 2 do Angelo, adendo 25: "Caminho até o texto antigo"). Pela API não se escreve o **primeiro** texto de um período fora da janela; para ter um, **mova** o de uma semana para `VELHA` no banco da rodada (só o seu, sintético):
   ```
   (cd services/api && uv run python -c "
   from sqlalchemy import text
   from app.db.session import SessionLocal
   with SessionLocal() as s:
       s.execute(text(\"update feedback_professor set periodo_inicio='<VELHA>' where escopo='semana' and periodo_inicio='<SEG>'\")); s.commit()")
   ```
   (primeiro envie de novo o texto da semana `SEG`, que o passo 8 apagou). Esperado, com `HP`:
   - `GET ?escopo=semana&periodo_inicio=<VELHA>`: `200` (sem texto, daria `422`), `alvo_texto` "Semana de 14/09 a 20/09", **`rascunho_disponivel` `false`**, `periodos` ainda com as 12 semanas da janela (a `VELHA` não entra), `periodos_enviados` com a `VELHA`, `resumo_periodo` com `frases` `[]` e "Sem treinos nesta semana." (neste banco; se a `VELHA` tivesse treino, as frases viriam) e o texto no `feedback_professor`. É assim que a tela lista "Já enviados" e abre o antigo.
   - **Editar** o antigo (`PUT`): `200`, "editado em 15/12". **Rascunho** do antigo: `422` `periodo_invalido` (o rascunho não tem a exceção do `GET`).
   - **A Marina não abre** o texto do Carlos (`HM` em `/professores/2/alunos/1/feedbacks`, a rota dela, `404` `atleta_nao_encontrado`).
   - **Apagar** o antigo: `204`; depois `GET` e `PUT` da `VELHA` dão `422` `periodo_invalido`: **apagado, não se escreve outro no lugar**.
10. **Os 10 exemplos de qualquer escopo, e o aluno que sai** (ADR 0019, item 3 e condição 1 do Caio; o rascunho de período usa os mesmos exemplos do de treino):
    - Com a quinzena do `LIMITE` já apagada (passo 8), envie **13** textos do Carlos, todos sem acento: 4 de treino do atleta 1 (`atividade_id` 1 a 4), a semana `SEG`, a semana `ANT` e a quinzena `ANT` do atleta 1, e 5 de treino do atleta 2 (`atividade_id` 12 a 16) mais a semana `SEG` do atleta 2 (cada um `200`). Depois, o `sem_exemplos_texto` do `GET` e do rascunho fica `null`.
    - **Os exemplos não têm rota:** veja com um script curto, de `services/api` (`/caminho/saida/ex.py`):
      ```python
      from datetime import datetime, timezone
      from app.db.session import SessionLocal
      from app.servicos import rascunho

      with SessionLocal() as s:
          ex = rascunho.selecionar_exemplos(s, 1, datetime.now(timezone.utc))
          print(len(ex), [e.texto[-14:] for e in ex])
      ```
      `uv run python /caminho/saida/ex.py`. Esperado: **10** (os textos de período contam; do mais antigo ao mais novo, os 3 primeiros enviados ficam de fora).
    - **Desconectar o atleta 2** (`DELETE /professores/1/alunos/2` com `HP`, `204`) e rodar de novo: **7**, **todos do atleta 1**, entre eles os 3 de período. O professor não vê mais a ficha dele (`GET .../alunos/2/feedbacks?escopo=semana`, `404` `atleta_nao_encontrado`); o atleta 2 **continua vendo** o que o Carlos escreveu a ele no treino (`GET /atletas/2/atividades/12` com `H2` traz `feedback_professor`).
    - **Reconectar** (convite novo e aceite, como no passo 5, `201`): o professor volta a ver e editar o que escreveu ao atleta 2, **inclusive a semana** (`periodos_enviados` traz a `SEG`; o `PUT` edita), mas o seletor segue com **7**: o texto antigo não volta a ser exemplo (só entram textos enviados depois do consentimento vigente).
11. **O rascunho da IA de período, com o provedor falso** (`POST $B/rascunho`, `HP`; [[metricas/checagens-rascunho]]). **Os rascunhos contam 10 por hora na conta do Carlos (treino e período somam): faça o `429` por último.**
    - **Semana e quinzena** (`{"escopo":"semana","periodo_inicio":"<SEG>"}` e `{"escopo":"quinzena","periodo_inicio":"<ANT>"}`): `200` com `texto` igual ao do provedor falso, `mensagem` e `motivo` `null`. **Nada é gravado nem enviado:** o `GET` do período segue sem texto e o treino do atleta idem.
    - **Sem treino no período:** a segunda sem treino do passo 6, `422` `periodo_sem_treino` ("este período não tem treinos"); **não gasta** o contador. Em curso, fora da segunda ou fora das 12 semanas (`VELHA`, mesmo com texto antigo), `422` `periodo_invalido`, também sem gastar.
    - **Rascunho recusado, sem provedor real.** Pare a API e suba de novo **sem** o provedor falso e **sem chave**: `(cd services/api && LLM_PROVIDER=groq uv run uvicorn app.main:app --port 8118)` (sem `GROQ_API_KEY` nem `LLM_MODEL` no ambiente; o guia não chama o Groq). O mesmo `POST` dá `200` com `texto` `null`, `mensagem` "Não foi possível gerar o rascunho agora. Escreva o seu texto." e `motivo` **`provedor_nao_configurado`**; o `GET` da tela segue com `rascunho_disponivel` `true`, e `select count(*) from uso_ia where tipo='rascunho'` **não sobe**. Volte à API com o provedor falso para o resto.
    - **O que o provedor falso não mostra:** o `texto_reprovado` (sem elogio, frase da dor, CTL, ATL e TSB só com forma `ok`, 3 a 6 linhas), o `pedido_grande_demais`, o `provedor_erro` e o tempo esgotado. Mesmo marcando dor num check-in do período (`update checkin_treino set dor=1` num dos treinos), o texto falso passa, porque a frase da dor é **opcional** (adendo 25). Isso está nos testes do passo 13.
    - **O limite de 10 por hora:** com o provedor falso, repita o `POST` da quinzena até o `429`: a chamada que passa de 10 dá `429` com `detail` "Você pediu 10 rascunhos na última hora.", `espere_s`, `espere_texto` ("Tente de novo em N minutos.") e `Retry-After`. **Os minutos são arredondados para cima:** `espere_s` 3562 (59,4 minutos) vira "Tente de novo em 60 minutos." (`espere_texto` em `servicos/uso_ia.py`); o `Retry-After` e o `espere_s` ficam em segundos exatos. Na rodada, o `429` veio na 4ª chamada deste passo porque já havia 7 pedidos antes (os rascunhos de treino e de período somam). Conferência: `select count(*) from uso_ia where tipo='rascunho'` dá 10. Depois do `429` o Carlos não pede rascunho por até uma hora.
12. **O app (testes sem Node instalado, com a imagem `node:22`).** As telas de período do professor estão no `main` (PR #851, contra a API falsa do app; PR #854, ligadas à API real). Num clone em LF: `docker run --rm -v <pasta do clone>:/w -w /w/apps/mobile node:22 sh -c "npm ci && npx jest TelaFeedbackPeriodo feedbackPeriodoFicha TelaEscreverFeedback feedbackNaFicha"` (no Git Bash do Windows, `MSYS_NO_PATHCONV=1` antes do `docker`; o `npm ci` precisa de rede, a única exceção deste guia; o clone precisa ter `docs/design/tokens.md`, ver o `tema.test.tsx`). Esperado, no `main` `4f15d9c` (com o #854): as 4 suítes e `capturas` passam, `169 passed` e **nenhum pulado** com estes filtros (a `integracaoApiRealPeriodo` não entra neles; se entrar no filtro, fica pulada sem `API_REAL_URL`, 6 pulados) (rodada de 15/12; o `npm ci` levou cerca de 7 minutos no Docker do Windows). Usam a API falsa do app (`scripts/api-falsa-feedback-professor.js`, com "hoje" fixo em 14/12/2026), **não** o banco deste guia.
    **Teste de integração contra a API de pé (#854).** Com a API deste guia em `--host 0.0.0.0` (no Docker, `host.docker.internal`; sem provedor, `LLM_PROVIDER=groq` sem chave) e, no mesmo `docker run`, `-e API_REAL_URL=http://host.docker.internal:8118 -e API_REAL_PROFESSOR_ID=1 -e API_REAL_ATLETA_ID=1 -e API_REAL_EMAIL=professor1@exemplo.com -e API_REAL_SENHA=senha-sintetica-18`, `npx jest integracaoApiRealPeriodo`. **O teste foi escrito para o banco do autor** (aluno chamado "Ana" e um treino só na semana mais recente): no banco deste guia (depois dos passos 1 a 5, sem texto), **3 passam e 3 falham** no `main` (`a semana abre...` e `enviar, reabrir...`, porque esperam o nome "Ana" em "Feedback enviado para Ana."; o aluno daqui é `Atleta Fixture Chat A`; e a 3ª, `periodo_sem_treino`, porque há treino em várias semanas). A QA da #827 confirmou 3 de 6 e que fecha em 6 de 6 com o teste do PR #859 (issue #858): **veja o PR #859** quando ele entrar e troque este parágrafo. **Não ajustei o teste nem o código.**
    **Ver a tela contra a API deste guia (opcional, **não rodado por mim**):** suba a API com `CORS_ORIGENS=http://localhost:8087` e o Expo com `(cd apps/mobile && CI=1 EXPO_PUBLIC_API_URL=http://localhost:8118 npx expo start --web --port 8087)`; abra `http://localhost:8087` e entre com `professor1@exemplo.com`. **Não use a 8081 nem a 8082.**
13. **Os testes da API (SQLite em memória, sem rede):**
    ```
    uv run pytest services/api/tests/test_periodo.py services/api/tests/test_contrato_professor.py services/api/tests/test_contrato_cliente.py \
      services/api/tests/rotas/test_feedback_professor.py services/api/tests/rotas/test_feedback_professor_periodo.py \
      services/api/tests/rotas/test_feedback_professor_periodo_get.py services/api/tests/rotas/test_rascunho_periodo.py \
      services/api/tests/explicacao/test_fatos_periodo.py services/api/tests/explicacao/test_frases_periodo.py \
      services/api/tests/explicacao/test_checagens_periodo.py services/api/tests/explicacao/test_checagens_rascunho.py \
      services/api/tests/explicacao/test_oraculo_feedback_professor.py services/api/tests/servicos/test_fatos_periodo_banco.py \
      services/api/tests/servicos/test_rascunho_pedido.py -q
    ```
    Esperado: `690 passed, 1 skipped` no `main` `b84f006` (o oráculo é [[metricas/feedback-professor-oraculo]]; a rodada do #826 deu 684 e o #857 acrescentou 6 casos). É onde estão os casos que o provedor falso não mostra: a **condição 1** com o oráculo (aluno desconectado fora dos exemplos), o pedido ao provedor **sem datas, sem observação, sem sono, VFC e FC de repouso**, os tetos (500 por exemplo, 3.500 no pacote, 14.000 no pedido), `texto_reprovado`, a semana com buraco, a mudança de vigência, a quinzena que cruza mês e ano e o horário de verão.
14. **Limpar.** Pare a API (Ctrl+C) e apague a pasta `/caminho/saida` (o banco é o arquivo `meta18.db`; nada mais foi criado, nenhum contêiner de banco).

## Resultado da rodada de 15/12
- **Passos 1 a 11 (API, banco, provedor falso):** todos deram o esperado descrito, no `main` `9739fbc`. Números da rodada: migração `0024 (head)`; `atletas=2 treinos=16`; semana com 12 períodos e quinzena com 11; **13** textos enviados, **10** exemplos e depois **7**; o `429` na 4ª chamada do passo 11 (7 antes, 10 no fim); 1.000 caracteres `200` e 1.001 `422`.
- **Testes da API (passo 13, sem o `test_contrato_cliente.py`):** `677 passed, 1 skipped` em 99 s; o `test_contrato_cliente.py` à parte, `7 passed`.
- **Testes do app (passo 12, Node 22 no Docker, cópia em LF de `apps/mobile`, `packages` e `docs/design/tokens.md`, do `main` `4f15d9c`):** `TelaFeedbackPeriodo`, `feedbackPeriodoFicha`, `TelaEscreverFeedback`, `feedbackNaFicha` e `capturas`: 5 suítes, `169 passed`, 6 pulados (a integração); antes do #854 (em `9739fbc`), as 4 primeiras deram `126 passed`. A integração contra a API de pé: 4 de 6 passaram naquela rodada (a QA da #827 deu 3 de 6 no banco do guia; ver o passo 12). **Só essas;** a pasta inteira do app não foi rodada. Contra a API falsa do app, não contra o banco deste guia.

## O que é novo na Meta 18 (lado do professor)
- **Período fechado** (#814, PR #832): segunda a domingo, `domingo < hoje`; quinzena = duas semanas fechadas; janela de 12 semanas; `periodo_texto` com o ano quando preciso ([[modulos/api]]).
- **Escrever, editar e apagar de período** (#819, PR #840): `PUT` e `DELETE` com `escopo` `semana` ou `quinzena`; 1.000 caracteres; janela só no primeiro texto.
- **Pacote e frases:** `fatos_periodo@1` (#816, PR #841, [[metricas/fatos-periodo]]), `resumo_periodo.frases` (#817, PR #843) e a frase da forma na quinzena (#847, PR #848); pacote do banco (#818, PR #844).
- **Checagens:** `checagens_periodo@1` e o ramo de período da `checagens_rascunho@1` (#815, PR #842, [[metricas/checagens-periodo]]).
- **`GET` da tela de período** (#820, PR #849) e **rascunho de período** (#823, PR #852, `rascunho_prompt@2`, [[modulos/camada-llm]]).
- **Contrato e cliente** (#833, PR #853): `test_contrato_professor.py` e `schema.d.ts` regerado ([[modulos/api-client]]).
- **App do professor** (#773): PR #851 (contra a API falsa) e PR #854 (na API real, tipos do cliente regerado e capturas a 360), os dois no `main` ([[modulos/mobile]]).
- **Sem migração nova** e sem `termo@3`; a redação do `termo@2` para o rascunho de período está em [[produto/termo-2-texto]] ("Proposta de redação da Meta 18").

## Achados do guia
- **O corpo com byte inválido dá `400`** (corrigido no #857, `69dfe13`, issue #856). Na rodada do #826 isso ainda era `500` "erro ao processar o pedido": o `RotaFeedback` capturava a `HTTPException` `400` do Starlette ("There was an error parsing the body") como erro inesperado. Hoje `PUT` com `texto` em cp1252 (o `curl` do Git Bash no Windows) dá `400`, sem eco do corpo, e o `test_feedback_professor.py` cobre (`test_corpo_ilegivel_responde_400_ou_422_e_nao_500`). O app manda UTF-8; gravar o JSON em UTF-8 segue sendo a recomendação.
- **A frase da dor é opcional**, então o provedor falso nunca é reprovado por dor. O `texto_reprovado` só se vê nos testes.
- **Sem `worker.calcular_carga` os treinos das fixtures ficam "sem carga calculada"** (a frase do resumo o diz) e a forma sai `poucos_dias`. É o previsto, e não é falha.
- **O `termo@2` dizia "esses resumos ainda não existem e nada deles é enviado hoje".** A frase foi trocada em 23/12/2026, com o aceite do Angelo (#869): é redação, sem `termo@3`. Ver [[produto/termo-2-texto]] ("Proposta de redação da Meta 18", aplicada). A parte "Hoje o aplicativo ainda não mostra esses resumos a você" **deixou de ser verdadeira** com o #875 (a #774 na API real) e **saiu em 23/12/2026**, com a decisão do Angelo (#888); a redação da Meta 19 está em [[produto/termo-2-texto]] ("Proposta de redação da Meta 19", aplicada).
- **Janela e fuso:** o "hoje" é o do atleta (São Paulo); o `date.today()` do guia é o da sua máquina.

## Não rodado e ressalvas
- **App:** só as 5 suítes acima; a pasta inteira não foi rodada. A integração contra a API de pé teve 2 falhas por suposição do teste (nome "Ana"). **A tela de período num navegador contra a API real não foi aberta nem vista.**
- **O Groq, a tela viva contra a API real, o celular e o leitor de tela:** acima.
- **Pendente fora deste guia (em 15/12):** o atleta vendo o resumo e o botão da IA de período (feito na Meta 19, [[produto/meta-19-como-rodar]]), a QA do professor (#827), a rodada no Groq (#828) e o resultado da meta (#829).
