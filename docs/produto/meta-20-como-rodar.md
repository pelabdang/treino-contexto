---
tipo: guia
status: em-uso
dono: nina
atualizado: 2026-12-24
links: [[produto/metas/meta-20-recuperacao-nos-resumos]], [[produto/meta-20-qa]], [[produto/meta-19-como-rodar]], [[produto/meta-18-como-rodar]], [[produto/meta-19-qa]], [[produto/roadmap]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0014-recuperacao-diaria]], [[decisoes/0004-contrato-tela-evolucao]], [[produto/termo-2-texto]], [[metricas/recuperacao-periodo]], [[metricas/recuperacao]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[modulos/api]], [[modulos/camada-llm]], [[modulos/mobile]], [[glossario]]
---
# Meta 20: como rodar o sono, a VFC e a FC de repouso nos resumos de semana e quinzena

Passo a passo com **dado sintético**, **sem rede** e **sem Groq**: as noites sintéticas no banco, a recuperação do período nas frases da tela do professor, o que vai ao provedor no **rascunho do professor** e no **botão "Gerar feedback da IA" do atleta** (com um provedor falso que grava o pedido), os estados de cada medida (`dentro`, `abaixo`, `acima`, `aprendendo`, `poucas_noites`, `sem_dado`), a noite que chega depois e deixa o "da IA" `desatualizado`, o termo e o que **não** é verificado. A conta é a [[metricas/recuperacao-periodo]]; o pacote é o `fatos_periodo@2` ([[metricas/fatos-periodo]]); a decisão é o adendo 3 da [[decisoes/0019-feedback-escrito-pelo-professor]]. Os dois lados do resumo (o professor escreve, o atleta vê) estão em [[produto/meta-18-como-rodar]] e [[produto/meta-19-como-rodar]]; **aqui só entra o que a Meta 20 mudou.**

**Repositório público:** só valores inventados (`@exemplo.com`, `Carlos Fixture`, noites e textos sintéticos). **Nunca** ponha código de convite, e-mail, nome, treino, sono ou feedback reais num arquivo do repositório, numa issue, num PR ou numa captura. Os códigos de convite não aparecem aqui (cada rodada gera os seus).

## Situação da verificação (#899, Nina, 23/12)
Os passos 1 a 12 foram rodados de verdade **duas vezes** (a segunda do zero, seguindo o texto abaixo, num banco novo), no `main` `528567b` (o #913, a frase fixa de `poucas_noites`; antes dele, o #912), com **SQLite descartável**, API na porta **8148** e um provedor falso que grava o pedido. **Nada usou a rede e o Groq não foi chamado.** As portas 5433, 8001, 8081 e 8082 (do Angelo) não foram tocadas. Rodei numa **quarta, 23/12/2026**: as datas deste guia são as desse dia (veja "Antes de começar"). Os números de testes do passo 13 foram conferidos no mesmo `main`.

**Reconferido em 24/12 (Paulo, #902), no `main` `19b92a4`** (depois do #925): versões vigentes `feedback_periodo_prompt@4` (3.998 caracteres) e `rascunho_prompt@4` (3.989), `checagens_periodo@7` (a `@5` até a P6 da Meta 21, #933, que subiu para a `@6` junto com a `checagens_feedback@10`; a #952 subiu para `@7` e `checagens_feedback@11`) e `checagens_rascunho@4`; os 22 arquivos do passo 13 dão `733 passed` e o e2e `tests/test_e2e_meta20.py` dá `29 passed, 1 skipped` (SQLite). Os passos 1 a 12 **não** foram repetidos com a API de pé: os prompts `@4` e as checagens `@6`/`@4` não mudam o corpo do pedido, o pacote nem as frases da tela, só o prompt e o que passa nas checagens. O resultado da meta está em [[produto/metas/meta-20-recuperacao-nos-resumos]].

**Não rodado, e por quê:**
- **O Groq** (texto de um modelo de verdade citando a recuperação): rodou à parte, em duas rodadas (#901 e #923), com o sim do Angelo na hora; quem segue este guia não chama o Groq. Com o provedor falso o texto é sempre o mesmo e **nunca cita a recuperação**. Ver "A rodada no Groq" abaixo;
- **O texto reprovado por causa da recuperação** (causa, conselho, julgamento, noite ou dia, outra comparação, medida `sem_dado`, comentário sobre a falta): o provedor falso não escreve nada disso. As sete regras estão nos testes do passo 13 (`test_checagens_periodo_recuperacao.py`, `test_checagens_recuperacao.py`);
- **A tela viva** (as linhas novas no cartão "Resumo do período" do professor, o "da IA" do atleta com a recuperação): o guia vê a **API** (passo 6) e o passo 14 roda os testes do app; ninguém abriu a tela num navegador. A QA (#900) também não viu a tela do atleta com a recuperação nem o `desatualizado` na tela;
- **O Postgres do guia inteiro:** este guia roda em SQLite. Rodei no Postgres só os testes de leitura das noites e do pacote e os das rotas do botão e do rascunho (passo 13); o e2e da meta no Postgres rodou na QA (#900, [[produto/meta-20-qa]]);
- **A busca das noites no Garmin de verdade** (`worker.buscar_recuperacao` com conta real): as noites aqui são gravadas direto no banco pelas fixtures dos testes. A busca com o cliente falso está no [[produto/meta-10-como-rodar]];

## Antes de começar
- Comandos na **raiz** do repositório (onde não disser o contrário), `uv`, `curl` e `python3`. Para os testes do app (passo 14): Docker com a imagem `node:22`. Nenhum Docker de banco no caminho principal.
- **Pasta de trabalho fora do git** (abaixo, `/caminho/saida`). No Windows, `DATABASE_URL` leva a letra da unidade (`sqlite:///C:/caminho/saida/meta20.db`); no Linux e no macOS, quatro barras (`sqlite:////caminho/saida/meta20.db`).
- **Escolha uma porta livre** (abaixo, 8148) e **nunca** a 5433, 8000, 8001, 8081 ou 8082. Confira com `netstat -ano | grep :8148` (Windows) ou `ss -ltn | grep 8148`: sem saída, está livre.
- **Numa worktree não existe `.env`.** O guia põe `DATABASE_URL` e `LLM_PROVIDER` no ambiente do comando. O aviso do `uv` sobre `VIRTUAL_ENV` é só aviso (`unset VIRTUAL_ENV` some com ele).
- **Toda rota exige sessão** (ADR 0016). O guia cria três contas (passo 2): o professor Carlos (`professor1@exemplo.com`, `HP`) e os atletas 1 e 2 (`atleta1@exemplo.com`, `H1`; `atleta2@exemplo.com`, `H2`), todos com a senha `senha-sintetica-20`. O atleta só lê o próprio id.
- **Os treinos são relativos a hoje** (o `carregar_chat` desloca as datas) e **as noites também** (o `noites.py` as põe a partir da segunda `SEG`). Por isso **as datas mudam com o dia em que se roda**. As frases com número ("Sono: 7 h 3 min por noite...") **não mudam**: vêm das fixtures. Em 23/12: `SEG` 14/12, `ANT` 07/12. O atleta 1 tem treino nas semanas de 21/12, 14/12 (2), 07/12 (2), 30/11, 23/11, 16/11, 02/11, 19/10 e 05/10; o atleta 2, em 21/12, 14/12 (2), 07/12 e 30/11. Se rodar de outro dia, confira com o SQL do passo 5 e troque a semana de "sem noite" (abaixo, 23/11) por uma semana com treino **antes** da primeira noite gravada.
- **O provedor falso responde sempre o mesmo texto** (três linhas, "Este é um texto de teste do provedor falso...") e o `rodape_texto` de teste. Serve para ver o fluxo e o **pedido**, não o estilo.
- **Acento em `curl` e em `python3 -c` no Git Bash do Windows** vira cp1252 (a API dá `400`; o `python3` lê errado). Os textos abaixo são sem acento e os scripts ficam em arquivos (`-c` só com ASCII). Para ler a saída com acento: `PYTHONIOENCODING=utf-8`.
- **Postgres (opcional):** onde o guia diz SQLite, o mesmo vale num Postgres descartável, **sempre `127.0.0.1`, nunca `localhost`** (no Windows, `localhost` leva 10 s a cada conexão nova) e num **banco vazio e próprio**: `docker run -d --rm --name <nome> -e POSTGRES_USER=treino -e POSTGRES_PASSWORD=treino -e POSTGRES_DB=<banco> -p 127.0.0.1:<porta livre>:5432 postgres:16` e `DATABASE_URL=postgresql+psycopg://treino:treino@127.0.0.1:<porta>/<banco>`. Nunca a 5433.
- **Resposta com `c`:** nos comandos, `c(){ curl -s -w " [%{http_code}]\n" "$@"; }` imprime o corpo e o status.

## Scripts de apoio (guarde em `/caminho/saida`; **fora do git**)
**`sobe.py`**: sobe a API com o provedor falso **gravando cada pedido** (só o corpo do usuário e o tamanho do prompt) em `pedidos.jsonl`. Não muda o código do app: troca o método `completar` do `ProvedorFalso` na hora de subir.
```python
import json, os, sys
import uvicorn
from app.llm import camada
orig = camada.ProvedorFalso.completar
def completar(self, sistema, usuario, timeout_s):
    with open(os.environ["PEDIDOS"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"sistema_chars": len(sistema), "usuario": usuario}, ensure_ascii=False) + "\n")
    return orig(self, sistema, usuario, timeout_s)
camada.ProvedorFalso.completar = completar
uvicorn.run("app.main:app", port=int(sys.argv[1]))
```
**`noites.py`**: grava as noites sintéticas com as fixtures de `services/api/tests/noites_de_teste.py` (os números do adendo 3 da ADR 0019, calculados à mão em [[metricas/recuperacao-periodo]]). Roda **de `services/api`** com `PYTHONPATH=.`.
```python
import sys
from datetime import date, timedelta
from app.db.session import SessionLocal
from tests import noites_de_teste as nt

modo, seg = sys.argv[1], date.fromisoformat(sys.argv[2])
with SessionLocal() as s:
    if modo == "base":
        # Atleta 1: normal de 14 noites e, na semana SEG, sono em 6 noites, VFC em 5 e FC de repouso em 6
        nt.normal(s, 1, seg)
        nt.periodo(s, 1, seg, sono=nt.SONO_DENTRO, vfc=nt.VFC_ABAIXO, fc=nt.FC_ACIMA)
        # Atleta 2: sono com 3 noites (poucas_noites), VFC sem nenhuma (sem_dado), FC com normal de 13 noites (aprendendo)
        nt.normal(s, 2, seg, sono=nt.SONO_MIN, vfc=[], fc=nt.FC[:13])
        nt.periodo(s, 2, seg, sono=[420, 430, 440], vfc=[], fc=[58, 59, 60, 60, 61])
    elif modo == "controle":  # uma noite da semana SEGUINTE (nao e do periodo SEG)
        nt.gravar(s, 1, seg + timedelta(days=7), sono_min=300)
    elif modo == "chega":     # o domingo do fim da semana SEG: a 7a noite de sono do atleta 1
        nt.gravar(s, 1, seg + timedelta(days=6), sono_min=440)
print("ok", modo)
```
**`confere.py`**: lê o `pedidos.jsonl` e, para cada pedido, imprime o escopo, o bloco `recuperacao` (medida, estado, `n`, `total`), os campos fora da lista fechada, a última chave do pacote, se a observação, uma data ou uma palavra proibida aparece, e o tamanho (prompt mais corpo).
```python
import json, re, sys
PERMITIDOS = {"medida", "estado", "n", "total", "valor_texto", "normal_texto", "diferenca_texto"}
PROIBIDO = re.compile(r"noite|mediana|desvio|\"z\"|\bmad\b|sono_s|vfc_ms|fc_repouso_bpm|periodo_inicio|Fixture|exemplo\.com|atleta_id", re.I)
DATA = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}")
for i, l in enumerate(open(sys.argv[1] + "/pedidos.jsonl", encoding="utf-8"), 1):
    d = json.loads(l); u = d["usuario"]; f = json.loads(u)["fatos"]
    r = f.get("recuperacao")
    medidas = [(m["medida"], m["estado"], m.get("n"), m.get("total")) for m in (r or {}).get("medidas", [])]
    campos = {k for m in (r or {}).get("medidas", []) for k in m}
    achadas = PROIBIDO.findall(u.replace("poucas_noites", ""))  # "poucas_noites" e o nome do estado, nao uma noite
    print(i, f["periodo"]["escopo"], "| recuperacao:", None if r is None else r["estado"], medidas,
          "| campos fora da lista:", sorted(campos - PERMITIDOS), "| ultima chave:", list(f)[-1],
          "| observacao:", "MARCA" in u, "| data:", bool(DATA.search(u)), "| palavra proibida:", achadas,
          "| chars:", d["sistema_chars"] + len(u))
```
**`q.py`** (SQL só no banco descartável; de `services/api`: `uv run python /caminho/saida/q.py "<sql>"`):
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
**`frases.py`** (mostra as frases da tela do professor com o comprimento) e **`termo.py`** (confere o texto do termo):
```python
# frases.py
import json, sys
d = json.load(sys.stdin)
for f in d["resumo_periodo"]["frases"]: print(len(f), f)
print("sem_treinos_texto:", d["resumo_periodo"]["sem_treinos_texto"], "| feedback_ia:", d["feedback_ia"])
```
```python
# termo.py
import json, sys
x = json.load(sys.stdin)["termo"]["texto"]
for k in ("O resumo também leva o sono", "não leva a data de nenhuma noite", "Mais adiante", "poderá incluir"):
    print(k, "->", k in x)
```

## Passo a passo
1. **Preparar o banco descartável e instalar:**
   ```
   mkdir -p /caminho/saida/fx
   export DATABASE_URL="sqlite:///C:/caminho/saida/meta20.db"   # Windows; no Linux: sqlite:////caminho/saida/meta20.db
   uv sync
   (cd services/api && uv run alembic upgrade head && uv run alembic current)
   ```
   Esperado: as migrações até `0024 (head)`. **Sem migração nova nesta meta**: a recuperação do período lê a `recuperacao_dia` da `0014` ([[modulos/banco]]).
2. **Um professor, os atletas fictícios e as contas.** Salve `/caminho/saida/fx/identidade.json`:
   ```json
   {
     "assessoria": "Assessoria Fixture Meta 20",
     "professores": [{"nome": "Carlos Fixture"}],
     "professor_do_piloto": "Carlos Fixture",
     "atletas": []
   }
   ```
   Rode `uv run python -m worker.carregar_professor --fixtures /caminho/saida/fx` (esperado: `professores=1 atletas=0 vinculos=0`) e `(cd services/api && uv run python -m worker.carregar_chat)` (esperado: `atletas=2 treinos=16`, `atleta_a=1  atleta_b=2`). Depois as contas:
   ```
   printf 'senha-sintetica-20' | uv run python -m worker.conta criar --email professor1@exemplo.com --professor 1 --senha-stdin
   ```
   e do mesmo jeito `atleta1` (`--atleta 1`) e `atleta2` (`--atleta 2`). Esperado: `conta criada` nas três.
3. **Subir a API com o provedor que grava o pedido, e entrar:**
   ```
   cd services/api
   export LLM_PROVIDER=falso PEDIDOS=C:/caminho/saida/pedidos.jsonl
   uv run python C:/caminho/saida/sobe.py 8148
   ```
   Num segundo terminal, salve `/caminho/saida/h.sh` e carregue-o (`. /caminho/saida/h.sh`):
   ```
   A=127.0.0.1:8148
   c(){ curl -s -w " [%{http_code}]\n" "$@"; }
   tok(){ curl -s -X POST $A/sessao -H 'content-type: application/json' -d "{\"email\":\"$1@exemplo.com\",\"senha\":\"senha-sintetica-20\"}" | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])'; }
   HP=$(tok professor1); H1=$(tok atleta1); H2=$(tok atleta2); J='content-type: application/json'
   PH="Authorization: Bearer $HP"; AH="Authorization: Bearer $H1"; AH2="Authorization: Bearer $H2"
   eval $(python3 -c "
   from datetime import date, timedelta
   h = date.today(); s = h - timedelta(days=h.weekday() + 7)
   print('SEG=%s ANT=%s' % (s, s - timedelta(7)))")
   B=$A/professores/1/alunos/1/feedbacks
   ```
   Esperado: `curl -s -o /dev/null -w '%{http_code}\n' $A/openapi.json` dá `200`. `SEG` é a última semana fechada (em 23/12, `2026-12-14`) e `ANT` a anterior (`2026-12-07`, a chave da quinzena que termina em `SEG`). Em todos os comandos abaixo, a API e o `q.py` usam o **mesmo** `DATABASE_URL` do passo 1 (exporte-o também no terminal do `q.py` e do `noites.py`).
4. **Conectar os dois atletas ao Carlos**, no `termo@2` (convites: [[produto/meta-15-como-rodar]]). Para cada atleta `n` (1 e 2): `POST /professores/1/convites` com `HP` e `{"etiqueta":"Chat n"}` dá `201` com `codigo` (**só aparece nesta resposta**); `POST /atletas/n/convites/consulta` com o token do atleta e `{"codigo":"<COD>"}` dá `200`; `POST /atletas/n/conexoes` com `{"codigo":"<COD>","termo_versao":"termo@2"}` dá `201` com `termo_versao` `termo@2`.
5. **As noites sintéticas** (de `services/api`, com `DATABASE_URL` do passo 1):
   ```
   PYTHONPATH=. uv run python C:/caminho/saida/noites.py base $SEG
   uv run python C:/caminho/saida/q.py "select atleta_id, min(noite), max(noite), count(*), count(sono_s), count(vfc_ms), count(fc_repouso_bpm) from recuperacao_dia group by 1"
   ```
   Esperado em 23/12: `ok base`; atleta 1: `(1, '2026-11-30', '2026-12-19', 20, 20, 19, 20)` (14 noites do normal mais 6 do período, com a VFC em 5 delas); atleta 2: `(2, '2026-11-30', '2026-12-18', 19, 17, 0, 18)` (**nenhuma** VFC). As noites usam os números do adendo 3: o normal de sono (mediana 7 h 15 min), de VFC (48 ms) e de FC de repouso (52 bpm), e a semana `SEG` do atleta 1 com sono `dentro` (exemplo 1), VFC `abaixo` (3) e FC de repouso `acima` (4). Quais semanas têm treino: `uv run python C:/caminho/saida/q.py "select date(inicio,'weekday 0','-6 days') seg, atleta_id, count(*) from atividade group by 1,2 order by 1 desc"`.
6. **As frases da tela do professor (`resumo_periodo.frases`).** Para cada caso, `curl -s "$A/professores/1/alunos/<N>/feedbacks?escopo=<E>&periodo_inicio=<DATA>" -H "$PH" | PYTHONIOENCODING=utf-8 python3 C:/caminho/saida/frases.py`. As linhas da recuperação vêm **depois** da dor e do cansaço, na ordem sono, VFC, FC de repouso, cada uma com **até 90 caracteres**, sem segunda pessoa e sem data:
   - **Atleta 1, semana `SEG`** (`dentro`, `abaixo`, `acima`): "Sono: 7 h 3 min por noite, dentro do normal." (44), "VFC: 43 ms, 5 ms abaixo do normal de 48 ms." (43) e "FC de repouso: 60 bpm, 8 bpm acima do normal de 52 bpm." (55).
      - **Comprimento das frases fixas de `poucas_noites`** (contado em `frases_periodo.py`, semana com `n` de 1 a 3 e quinzena com `n` de 1 a 7): semana, sono 71, VFC 70, FC de repouso 80; quinzena, sono 74, VFC 73, FC de repouso 83 (o pior caso). Todas abaixo dos 90.
   - **Atleta 2, semana `SEG`** (`poucas_noites`, `aprendendo`, `sem_dado`): "Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal." (71) e "FC de repouso: 60 bpm, ainda sem o normal para comparar." (56). **A VFC não tem linha**: nenhuma noite com VFC, a medida é `sem_dado` e não se cita.
   - **Atleta 1, quinzena `ANT`** (`aprendendo`): "Sono: 7 h 20 min por noite, ainda sem o normal para comparar.", "VFC: 48 ms, ainda sem o normal para comparar." e "FC de repouso: 56 bpm, ainda sem o normal para comparar.". A quinzena `ANT` só tem 7 noites do normal antes dela (as 28 noites antes da **primeira** semana; as duas semanas do período ficam fora do normal), menos que as 14 exigidas: por isso as três ficam `aprendendo`, com o valor e sem o normal.
   - **Atleta 1, semana de 23/11** (período sem noite gravada): **nenhuma linha de recuperação** (bloco `sem_dado`; as outras frases do resumo seguem iguais).
   - **A frase fixa de `poucas_noites`** é a do #913 (sem "só", com "com o normal"): a mesma na tela do professor, no prompt (`feedback_periodo_prompt@4`, `rascunho_prompt@4`) e nas checagens (`frase_poucas_noites`). Desde as `checagens_periodo@5` e `checagens_rascunho@4` (#925; o período está na `@6` desde a Meta 21, sem mudar isto) a checagem também aceita a frase **cortada** antes do "; sem comparação com o normal" e lê "FC repouso" (sem o "de") como a FC de repouso; a tela continua com a frase inteira. Na quinzena é "FC de repouso: 7 de 14 noites com dado nesta quinzena; sem comparação com o normal.".
7. **O rascunho do professor leva a recuperação.** Antes, ponha uma observação com marca nos check-ins do atleta 1 (ela **não pode** ir ao provedor): `uv run python C:/caminho/saida/q.py "update checkin_treino set texto='MARCA-OBS-20 dormi mal e acordei as 3h' where nada_a_relatar=0 and atividade_id in (select id from atividade where atleta_id=1)"` (esperado `ok 2`). Depois, com `HP`, `POST $B/rascunho` com `{"escopo":"semana","periodo_inicio":"<SEG>"}` e de novo com `{"escopo":"quinzena","periodo_inicio":"<ANT>"}`: cada um dá `200` com `texto` o do provedor falso (três linhas), `mensagem` e `motivo` `null`, e `sem_exemplos_texto` "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo." (o Carlos não enviou nenhum). Os dois gastam 1 cada no contador de **rascunho** do Carlos (`select u.tipo, c.atleta_id, c.professor_id, count(*) from uso_ia u left join conta c on c.id=u.conta_id group by 1,2,3` dá `('rascunho', None, 1, 2)`). O texto do provedor falso passa nas `checagens_rascunho@4` (não cita a recuperação; ver "Não rodado").
8. **O botão do atleta leva a recuperação.** Com `AH`, `POST $A/atletas/1/feedback-ia` com `{"escopo":"semana","periodo_inicio":"<SEG>"}` e depois com `{"escopo":"quinzena","periodo_inicio":"<ANT>"}`: cada um dá `200` com `estado` `pronto`, `origem_texto` `ia` e o rodapé de teste. **Rode `python3 C:/caminho/saida/confere.py C:/caminho/saida`** e leia as linhas 1 a 4 (rascunho semana, rascunho quinzena, botão semana, botão quinzena):
   - **Semana:** `recuperacao: ok [('sono', 'dentro', 6, 7), ('vfc', 'abaixo', 5, 7), ('fc_repouso', 'acima', 6, 7)]`. **Quinzena:** `ok [('sono', 'aprendendo', 13, 14), ('vfc', 'aprendendo', 12, 14), ('fc_repouso', 'aprendendo', 13, 14)]`.
   - `campos fora da lista: []` (só `medida`, `estado`, `n`, `total`, `valor_texto`, `normal_texto` e `diferenca_texto`), `ultima chave: recuperacao` (o bloco vem depois de `checkins`), `observacao: False` (a `MARCA-OBS-20` do passo 7 não foi), `data: False` e `palavra proibida: []`. **Conferência a olho:** o corpo do usuário do pedido do botão tem só `fatos` (o do rascunho também tem `exemplos`, uma lista vazia aqui); o `valor_texto` é "7 h 3 min", "43 ms", "60 bpm" (**nunca** o valor cru das noites, a mediana numérica, o desvio ou o `z`); nenhuma noite individual, dia da semana ou data; nada de estágio do sono; sem nome nem id. O tamanho (prompt mais corpo) ficou em **5.084** (rascunho de semana) e **5.047** (botão de semana) caracteres com os prompts `@3` (rodada de 23/12); com os `@4` o corpo é o mesmo e a conta dá **5.075** e **5.070** (calculado, não medido de novo), bem abaixo dos 14.000 do pedido; o corpo do usuário do botão tem **1.072** (semana) e **1.171** (quinzena) caracteres, e o pacote dentro dele, um pouco menos, abaixo dos 3.500 do teto. O prompt do botão tem **3.998** caracteres e o do rascunho, **3.989** (`@4`, teto 4.000; eram 3.975 e 3.998 com os `@3`).
   - O `pedidos.jsonl` só tem o que foi ao provedor falso. **Num pedido real o corpo é o mesmo.** Nada disso vai a log: o log da API não tem noite, valor nem texto (`grep -c "MARCA\|7 h 3" /caminho/saida/api.log` dá `0` se você redirecionar a saída da API para esse arquivo).
9. **Os estados `aprendendo`, `poucas_noites` e `sem_dado` no pedido.**
   - **Atleta 2, semana `SEG`** (`AH2`, `POST $A/atletas/2/feedback-ia`): `200` `pronto`. Linha 5 do `confere.py`: `recuperacao: ok [('sono', 'poucas_noites', 3, 7), ('fc_repouso', 'aprendendo', 5, 7)]`. A medida `poucas_noites` leva **só** `n` e `total` (sem valor, sem comparação); a `aprendendo` leva o `valor_texto` e **nada** de normal; a VFC (`sem_dado`) **não aparece** (citá-la é proibido).
   - **Atleta 1, semana de 23/11** (`POST $A/atletas/1/feedback-ia` com `{"escopo":"semana","periodo_inicio":"2026-11-23"}`): `200` `pronto`. Linha 6: `recuperacao: sem_dado []`, ou seja, `{"estado":"sem_dado","medidas":[]}`: o bloco existe e não cita nada.
   - O bloco só fica `poucas_noites` quando **nenhuma** medida chega ao mínimo (4 de 7, 8 de 14) e só fica `sem_dado` quando nenhuma medida tem noite; os dois valem nos testes do passo 13.
10. **A noite que chega depois deixa o "da IA" `desatualizado`.** Com `AH`, `est(){ c $A/atletas/1/resumos/semana/$SEG -H "$AH" | grep -o '"feedback_ia":{"estado":"[a-z_]*"'; }`.
    - `est` dá `pronto` (o do passo 8).
    - **Controle:** `PYTHONPATH=. uv run python C:/caminho/saida/noites.py controle $SEG` (uma noite da **semana seguinte**, a segunda 21/12, de **outro período**). `est` continua `pronto`: noite fora do período não muda o pacote.
    - **A noite do domingo, 20/12:** `PYTHONPATH=. uv run python C:/caminho/saida/noites.py chega $SEG` (a 7ª noite de sono). `est` dá **`desatualizado`**, o `GET` do período traz `texto` `null` e o botão volta. A quinzena `ANT` também fica `desatualizado`; o **atleta 2** segue `pronto` (noite de outro atleta não muda nada). O professor, em `GET $B?escopo=semana&periodo_inicio=<SEG>`, vê o `feedback_ia` `null` (só vê texto em dia), e a frase do sono virou "Sono: 7 h 5 min por noite, dentro do normal." (a mediana das 7 noites).
    - **Pedir de novo:** `POST` da semana `SEG` dá `200` `pronto`, **gasta 1** e o `confere.py` mostra a linha 7 com `('sono', 'dentro', 7, 7)`. O que muda o pacote é o `n` ou o texto da medida; a data da noite nunca vai.
    - **Contador, ao fim do passo 10:** `select u.tipo, c.atleta_id, c.professor_id, count(*) from uso_ia u left join conta c on c.id=u.conta_id group by 1,2,3` dá `('feedback_ia', 1, None, 4)` (semana, quinzena, 23/11 e a semana de novo), `('feedback_ia', 2, None, 1)` e `('rascunho', None, 1, 2)`. Em `feedback_ia_periodo` há 4 linhas `pronto`, todas com `tentativas` 1. **Se você seguir outra ordem, o número muda: leia o contador, não decore.**
11. **O termo (frase nova; sem reaceite).** Gere um convite (`POST /professores/1/convites` com `HP`, `{"etiqueta":"Termo"}`) e consulte-o com `AH` (`POST /atletas/1/convites/consulta`, `{"codigo":"<COD>"}`), passando o corpo por `PYTHONIOENCODING=utf-8 python3 C:/caminho/saida/termo.py`. Esperado: "O resumo também leva o sono" `True`, "não leva a data de nenhuma noite" `True`, "Mais adiante" `False`, "poderá incluir" `False`. A frase vale no presente e sem números, e o termo **continua `termo@2`** (sem `termo@3`): `GET /atletas/1/professores` com `AH` traz `termo_vigente` `termo@2`, `termo_versao` `termo@2` e **`termo_desatualizado` `false`** para o Carlos. Ou seja, **uma conta de teste que já tinha aceito o `termo@2` não precisa aceitar de novo** (a tela de reaceite só aparece quando a versão sobe). O texto completo e a conferência frase a frase estão em [[produto/termo-2-texto]].
12. **Sem recuperação, nada muda.** (Os testes do passo 13 cobrem; aqui o que o guia já mostrou.) A semana de 23/11 do passo 9 e o atleta 2 mostram que **sem noites o bloco vem `sem_dado` e as frases ficam como eram**; o pacote sem o bloco (a entrada sem `recuperacao_periodo`, nos testes; a chave nem vai ao pedido) leva o prompt a **não** falar de sono, VFC nem FC de repouso.
13. **Os testes da API (SQLite em memória, sem rede):**
    ```
    T=services/api/tests
    uv run pytest $T/metricas/test_recuperacao_periodo.py $T/servicos/test_recuperacao_periodo_banco.py $T/servicos/test_fatos_periodo_banco.py \
      $T/explicacao/test_fatos_periodo.py $T/explicacao/test_fatos_periodo_recuperacao.py $T/explicacao/test_frases_periodo.py \
      $T/explicacao/test_frases_recuperacao.py $T/explicacao/test_checagens_periodo.py $T/explicacao/test_checagens_periodo_recuperacao.py \
      $T/explicacao/test_checagens_recuperacao.py $T/servicos/test_prompts_recuperacao.py $T/servicos/test_feedback_ia_periodo.py \
      $T/servicos/test_ensaio_botao_periodo.py $T/rotas/test_feedback_ia_periodo_rota.py $T/rotas/test_rascunho_periodo.py \
      $T/rotas/test_feedback_professor_periodo_get.py $T/rotas/test_resumos_atleta.py $T/rotas/test_feedback_ia.py \
      $T/test_contrato_atleta.py $T/test_contrato_professor.py $T/test_contrato_cliente.py $T/rotas/test_consentimento.py -q
    ```
    Esperado no `main` `19b92a4` (24/12): **`733 passed`** em cerca de 140 s (eram `729` no `528567b`, antes dos #918, #921 e #925) (190 s com o `npm ci` do passo 14 rodando ao lado). É onde estão os casos que o provedor falso não mostra: o oráculo à mão (`recuperacao_periodo`), as sete regras de texto, as frases fixas dos prompts passando nas checagens, o pedido sem data, observação, valor cru, mediana, desvio nem `z`, o pacote igual com e sem esses dados, a leitura numa consulta só e os tetos de tamanho. **No Postgres** (`127.0.0.1`, banco vazio, nunca a 5433), com `TEST_DATABASE_URL=postgresql+psycopg://treino:treino@127.0.0.1:<porta>/<banco>`: `uv run pytest $T/servicos/test_recuperacao_periodo_banco.py $T/servicos/test_fatos_periodo_banco.py -q` dá **`61 passed`** em cerca de 40 s, e `uv run pytest $T/rotas/test_feedback_ia_periodo_rota.py $T/rotas/test_rascunho_periodo.py $T/servicos/test_feedback_ia_periodo.py $T/rotas/test_feedback_professor_periodo_get.py -q` dá **`175 passed`** em cerca de 180 s.
14. **O app (testes sem Node instalado, com a imagem `node:22`).** Num clone em LF (por exemplo `git archive HEAD apps/mobile packages docs/design/tokens.md | tar -x -C <pasta>`): `docker run --rm -v <pasta>:/w -w /w/apps/mobile node:22 sh -c "npm ci --fetch-retries=6 && npx jest --testTimeout=90000 feedbackPeriodoFicha capturas resumosFrases TelaFeedbackPeriodo"` (no Git Bash do Windows, `MSYS_NO_PATHCONV=1` antes do `docker`; o `npm ci` precisa de rede, a única exceção deste guia). O que a #912 cobre: as frases da recuperação vêm **depois da dor**, na ordem da API, cada uma com até 90 caracteres, e a captura do resumo tem rota própria de semana e quinzena do professor (`feedback-periodo-semana-resumo` e `feedback-periodo-quinzena-resumo`, com a altura do conteúdo). Esperado no `main` `528567b`: **`4 suites, 141 passed`** em cerca de 65 s (o `npm ci` leva por volta de 10 minutos). **Ver a tela contra a API deste guia (opcional, não rodado):** suba a API com `CORS_ORIGENS=http://localhost:8087` e o Expo com `(cd apps/mobile && CI=1 EXPO_PUBLIC_API_URL=http://127.0.0.1:8148 npx expo start --web --port 8087)`; entre como `professor1@exemplo.com`. **Não use a 8081 nem a 8082.**
15. **Limpar.** Pare a API (Ctrl+C), apague a pasta `/caminho/saida` (o banco é o arquivo `meta20.db`) e, se subiu um Postgres, `docker stop <nome>` (o contêiner `--rm` some).

## Resultado da rodada de 23/12
- **Passos 1 a 11 (API, banco, provedor que grava o pedido):** deram o esperado descrito, nas duas rodadas, no `main` `528567b`. Números: migração `0024 (head)`; `atletas=2 treinos=16`; noites do atleta 1 `(20, 20, 19, 20)` e do atleta 2 `(19, 17, 0, 18)`; frases com 44, 43 e 55 caracteres (atleta 1) e 71 e 56 (atleta 2); **6 pedidos** gravados antes da noite que chega (2 do rascunho e 4 do botão) e o 7º depois dela; prompt de 3.975 (botão) e 3.998 (rascunho) caracteres (os `@3` daquele dia; os `@4` têm 3.998 e 3.989); `uso_ia` fechou em `feedback_ia` 4 (atleta 1), `feedback_ia` 1 (atleta 2) e `rascunho` 2 (Carlos).
- **Testes da API (passo 13):** `729 passed` em 191 s (SQLite em memória); **Postgres** (`127.0.0.1`, `postgres:16` descartável, porta 5497): `61 passed` em 40 s nos dois arquivos de leitura das noites e do pacote e `175 passed` em 180 s nos quatro das rotas e do serviço do botão e do rascunho.
- **Testes do app (passo 14, Node 22 no Docker do Windows, cópia em LF de `apps/mobile`, `packages` e `docs/design/tokens.md` do `main` `528567b`):** `feedbackPeriodoFicha`, `capturas`, `resumosFrases` e `TelaFeedbackPeriodo`: `4 suites, 141 passed` em 64 s, com `--testTimeout=90000`. Não rodei a pasta inteira, nem a `rotaResumos` nem a integração contra a API de pé (são do guia da Meta 19 e a #912 não as tocou).
- **Termo:** a frase nova está no texto servido e o `termo@2` não pediu reaceite (passo 11).

## O que é novo na Meta 20
- **`recuperacao_periodo@1`** (#892, PR #905): a mediana das noites do período (o valor do meio; com número par de noites, a média das duas do meio, que pode não ser o de nenhuma noite) contra o normal das 28 noites antes, estados `sem_dado`, `poucas_noites`, `aprendendo`, `dentro`, `abaixo`, `acima`; oráculo à mão ([[metricas/recuperacao-periodo]]).
- **`fatos_periodo@2`** (#893, PR #907): o bloco `recuperacao` depois de `checkins`, lista fechada de campos ([[metricas/fatos-periodo]]).
- **O pacote lido do banco** (#895, PR #908): as 28 noites antes e as 7 ou 14 do período numa consulta só, sem migração; a noite que chega depois deixa o "da IA" `desatualizado` ([[modulos/api]]).
- **`checagens_periodo@3`, `checagens_rascunho@2` e `checagens_feedback@9`** (#894, PR #909; antes, a lista de verbos da #880, PR #906: `checagens_feedback@8` e `checagens_periodo@2`): as sete regras da recuperação e o "há" ([[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[modulos/camada-llm]]).
- **`feedback_periodo_prompt@3` e `rascunho_prompt@3`** (#897, PR #910): a seção da recuperação, só com o bloco no pacote ([[modulos/camada-llm]]).
- **Depois das rodadas no Groq:** `feedback_periodo_prompt@4` e `rascunho_prompt@4` com `checagens_periodo@4` e `checagens_rascunho@3` (#916, PR #918); o limite `|z| = 2,0` com folga de ponto flutuante (#917, PR #921); **`checagens_periodo@5` e `checagens_rascunho@4`** (#924, PR #925). São as versões vigentes no fim da meta.
- **As linhas da recuperação em `resumo_periodo.frases`** (#896, PR #911) e a captura da tela do professor (PR #912, [[modulos/mobile]]).
- **O `termo@2` com a frase no presente** (#898, PR #904): sem `termo@3` e sem reaceite ([[produto/termo-2-texto]]).
- **Sem migração** e **sem rota nova**: o contrato do `GET` do período mudou só no conteúdo de `frases` (mais linhas, até 90 caracteres).

## O que NÃO é verificado
- **O modelo de verdade** (Groq): se obedece à seção da recuperação do prompt, se copia o `valor_texto` e a frase fixa, se inventa causa ou conselho. As checagens pegam o que está nas listas de palavras; o resto depende das rodadas (#901 e #923). **As `checagens_periodo@5` (hoje `@6`, Meta 21) e `checagens_rascunho@4` não rodaram contra o modelo** (a 3ª rodada depende do sim do Angelo).
- **A checagem por lista de palavras não entende a frase.** Uma causa, um julgamento ou um comentário sobre a falta com palavras fora das listas passa. A linha da recuperação não passa pela regra do verbo (a que começa com "Sono:", "VFC:" ou "FC de repouso:").
- **Os parâmetros da recuperação são escolhas nossas, sem artigo e sem calibração:** o mínimo de 4 de 7 e 8 de 14 noites, as 14 noites com valor no normal, a janela de 28 noites, o piso de 0,05 e o limite 2,0. Rever depois de uns 30 dias olhando só contagens, junto da `recuperacao@1`.
- **"Abaixo" e "acima" são direção, não bom ou ruim**, e **não** comparam com o período anterior. A mediana de 4 a 7 noites (com número par, a média das duas do meio) esconde uma noite fora do comum de propósito.
- **A tela viva, o celular, o `fontScale` real e o leitor de tela** (as linhas novas no cartão do professor; o "da IA" com a recuperação no atleta). **A busca no Garmin real** também ficou de fora (acima); o Postgres do e2e rodou na QA (#900).
- **O que o professor lê "da IA" é o que o atleta pediu:** a recuperação vai ao provedor a **pedido** de quem toca (o professor no rascunho, o atleta no botão), conforme o `termo@2`. O guia não verifica o aceite de um atleta real; ainda **não há aluno real**.

## A rodada no Groq só com o sim do Angelo
O guia **não chama o Groq** e não precisa de chave. As rodadas com o provedor de verdade foram do Theo, só com fixtures sintéticas de período **com recuperação**, cada uma com o **sim do Angelo na hora**, só contagens no repositório (detalhe em [[modulos/camada-llm]]):
- **1ª (23/12, #901, PR #915)**, `rascunho_prompt@3` e `feedback_periodo_prompt@3` com `checagens_rascunho@2` e `checagens_periodo@3`, mais o F05 do botão de treino: 12 chamadas, 4 aprovadas.
- **2ª (24/12, #923)**, os prompts `@4` com `checagens_rascunho@3` e `checagens_periodo@4`: 11 chamadas, 6 aprovadas (botão 4 de 4; rascunho 1 de 4, 2 de 4 com a nova tentativa).
- **As `checagens_periodo@5` e `checagens_rascunho@4` (#925) não rodaram no Groq.** Quem repete este guia **não** repete a rodada. Uma 3ª rodada precisa de um novo sim.

## Achados do guia
- **A quinzena fica `aprendendo` com poucas noites antes:** o normal da quinzena termina antes da **primeira** semana; com 14 noites de normal gravadas, a quinzena `ANT` vê só 7 delas (as outras 7 são do próprio período). Não é erro: é o `aprendendo` do passo 6, a regra da nota.
- **A palavra "noite" no corpo do pedido** aparece só no nome do estado `poucas_noites`; o `confere.py` a tira antes de procurar. Nenhuma noite individual vai.
