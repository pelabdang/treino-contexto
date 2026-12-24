---
tipo: guia
status: em-uso
dono: bia
atualizado: 2026-12-24
links: [[produto/metas/meta-20-recuperacao-nos-resumos]], [[produto/meta-20-como-rodar]], [[produto/meta-19-qa]], [[produto/roadmap]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[metricas/recuperacao-periodo]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[produto/termo-2-texto]], [[modulos/api]], [[modulos/camada-llm]], [[glossario]]
---
# QA da Meta 20: sono, VFC e FC de repouso nos resumos de semana e quinzena

Relatório da issue #900 (Bia), **parte do e2e e do backend**. Rodada de **23/12/2026** (quarta) numa worktree limpa do `origin/main` (`970c9ef`, com o guia #914). Dado **sintético**, **sem rede**, **sem Groq**, provedor falso que **grava cada pedido**. SQLite descartável e Postgres descartável (`postgres:16`, contêiner novo, `127.0.0.1:5499`, banco vazio). As portas 5433, 8001, 8081 e 8082 não foram tocadas; o contêiner de Postgres foi parado no fim.

> **Situação em 24/12 (Paulo, #902):** a QA foi registrada como **concluída** no resultado da meta ([[produto/metas/meta-20-recuperacao-nos-resumos]], seção "A QA (#900)"), com o que foi e o que não foi visto. O bug #917 foi corrigido (PR #921) e o `xfail` saiu do e2e (`29 passed, 1 skipped` no SQLite, `main` `19b92a4`). O Groq com os `@4` rodou na #923 (6 de 11). A Lia deu **design-ok na tela viva do professor** (cartão "Resumo do período", comentário no PR #919, 23/12). **Seguem não vistos:** a tela do atleta com o "da IA" que cita a recuperação, o `desatualizado` na tela, o celular, o `fontScale` real e o leitor de tela; as `checagens_periodo@5` e `checagens_rascunho@4` (#925) sem rodada no modelo real.

**Fora desta QA (texto de 23/12):** a tela viva da Lia (`design-ok`), a captura do `aprendendo` da Rafa, o Groq com os prompts `@4` (#916, do Caio), o celular, o `fontScale` real, o leitor de tela. A lista do que pedir a cada um está no fim.

## Resultado em uma frase
O que é API, banco, provedor falso e as checagens da recuperação nos resumos **passou**: o e2e novo roda **verde no SQLite (28 passam, 1 pulado, 1 `xfail`) e no Postgres (29 passam, 1 `xfail`)**, o pedido ao provedor leva **só** a lista fechada de campos da recuperação, os seis estados aparecem como o adendo 3 manda, a noite que chega depois deixa o "da IA" `desatualizado` (e as de outra semana, outro atleta ou fora da janela não mexem em nada), e o termo e os tetos batem com o pedido. Achei **um bug de código, de gravidade baixa** (#917: a VFC exatamente em |z| = 2,0 sai `dentro` por ponto flutuante) e **nenhum vazamento**. O que **não** está fechado: tela viva, celular, `fontScale`, leitor de tela, o texto de um modelo de verdade citando a recuperação.

## O que foi rodado
| Item do critério | Como foi conferido | Resultado |
|---|---|---|
| Banco, contas e carga do guia (passos 1 a 4) | e2e: `alembic upgrade head` (head `0024`, **sem migração nova**), `worker.carregar_professor`, `worker.carregar_chat`, `worker.conta criar` (professores Carlos e Marina, atletas 1 e 2), `POST /sessao`, convites e conexões no `termo@2` | ok |
| Noites sintéticas (passo 5) | e2e grava com as fixtures do adendo 3 (`noites_de_teste.py`): atleta 1 `(20 noites, 20 de sono, 19 de VFC, 20 de FC)` de `seg-14` a `seg+5`; atleta 2 `(19, 17, 0, 18)` de `seg-14` a `seg+4`; nenhuma noite depois do domingo do período; nenhuma rota devolve a tabela | ok (os números do guia batem) |
| As linhas da tela do professor (passo 6, `resumo_periodo.frases`) | e2e pela API: semana do atleta 1 `dentro`/`abaixo`/`acima` com 44, 43 e 55 caracteres; quinzena `ANT` com as três `aprendendo`; atleta 2 (pela Marina) com `poucas_noites` (71) e `aprendendo` (56), **sem linha de VFC**; todas as frases do resumo com **até 90 caracteres**; as linhas vêm **depois da dor** e na ordem sono, VFC, FC de repouso; semana sem noite gravada não tem linha de recuperação e o resto do resumo segue | ok. **A tela do app não foi aberta** |
| O que o rascunho do professor leva (passo 7) | e2e: `POST .../feedbacks/rascunho` de semana e quinzena do atleta 1 e da semana do atleta 2: pedido gravado, prompt `rascunho_prompt@3`, `fatos` igual ao pacote da camada, `exemplos` vazio, observação do check-in (`OBSERVACAO-SINTETICA-20`) **fora**, nada de texto de professor; cada rascunho gasta 1 do **professor** e 0 do atleta; o rascunho não grava texto | ok |
| O que o botão do atleta leva (passo 8) | e2e: `POST /atletas/{id}/feedback-ia`: prompt `feedback_periodo_prompt@3`, corpo só `{"fatos": ...}` (sem exemplos), o mesmo `fatos` do rascunho, guardado em dia sem provedor e sem gastar | ok |
| A lista fechada de campos | e2e, em **todo** pedido: o bloco `recuperacao` vem depois de `checkins`; cada medida só tem `medida`, `estado`, `n`, `total`, `valor_texto`, `normal_texto`, `diferenca_texto`; `valor_texto` e `normal_texto` só no formato "7 h 3 min", "43 ms", "60 bpm"; **nenhuma** data, dia da semana, mês, "noite" (fora o nome do estado `poucas_noites`), mediana, desvio, MAD, `z`, estágio do sono, nome, id, observação; o valor cru do sono (em segundos) e da VFC (com casas, "41,37") das noites do atleta não aparece no corpo | ok |
| Os seis estados | e2e: `dentro`, `abaixo` e `acima` (semana mais recente e quinzena antiga); `aprendendo` (normal com 13 noites, e a quinzena `ANT` com 7 do normal); `poucas_noites` (3 de 7, 7 de 14, 2 de 7 e 1 de 7: a medida leva só `n` e `total`); `sem_dado` (a medida **não vai** ao pedido; o bloco sai `{"estado":"sem_dado","medidas":[]}` quando nenhuma medida tem noite); o bloco sai `poucas_noites` quando há noites mas nenhuma medida chega ao mínimo; os limites 4 de 7 e 8 de 14 chegam ao mínimo e 3 de 7 e 7 de 14, não | ok |
| A noite que chega depois (passo 10) | e2e: o "da IA" fica `pronto`; a noite da **semana seguinte**, a noite **do atleta 2**, a noite **29 dias antes** (fora da janela de 28) e a mudança de valor de uma noite que **não é a mediana** (só o valor cru muda: o pacote é o mesmo) **não** mudam nada; a noite do **domingo do período** (a 7ª de sono) deixa a semana **e** a quinzena `desatualizado`, o professor deixa de ver o texto, a frase do sono vira "7 h 5 min"; a noite da segunda seguinte não é a 8ª; pedir de novo gasta 1 e o pedido leva `n = 7`; a noite que chega **durante** a chamada ao provedor nasce `desatualizado` (o texto não sai, gasta 1, o toque seguinte refaz) | ok |
| Texto da IA que cita a recuperação | e2e: um texto com as três linhas copiadas da tela passa; um texto com VFC de quem não tem VFC, com "por causa do calor" é **reprovado** (`recuperacao_sem_pacote` na nova tentativa, que leva só códigos), nada vai ao banco nem ao app, no botão e no rascunho | ok (só dois textos escritos à mão; as sete regras estão nos testes unitários) |
| O termo (passo 11) | e2e: a frase "O resumo também leva o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período" está no texto servido, cada medida do pedido tem a sua palavra nela, as demais frases (mediana, comparação com o normal, "só quantas noites têm dado", "não leva a data de nenhuma noite", "sem datas e sem a observação") estão lá; **sem `termo@3`**; o vínculo `termo@2` continua `termo_desatualizado` `false` e visível ao professor; conexão com `termo@1` ou `termo@3` dá `409` `termo_desatualizado`; vínculo com versão antiga no banco **some** do professor (`404`, nada vai ao provedor, nada gasto) | ok |
| Atleta sem consentimento | e2e: atleta sem professor usa o botão (e o Carlos recebe `404` na tela e no rascunho dele); consentimento retirado: o professor recebe `404` na hora e nada vai ao provedor, o atleta segue vendo o próprio resumo; reconexão com convite novo volta; a conexão que acaba **durante** a chamada do rascunho descarta o texto (`404`) e a chamada conta | ok |
| Tetos 500, 3.500 e 14.000 | e2e: 10 exemplos de 500+ caracteres chegam cortados em até 500, na última frase inteira, e o texto guardado não muda; com o teto do pedido abaixo do tamanho saem os exemplos mais **antigos**, um a um, e o pacote nunca é cortado; teto absurdo: `pedido_grande_demais`, **sem provedor e sem gastar**; pacote acima do teto de 3.500 (simulado): rascunho e botão respondem sem ir ao provedor, o botão grava `sem_feedback` com `tentativas` 0; o prompt do botão tem 3.975 e o do rascunho 3.998 caracteres (teto 4.000) | ok. **O teto de 3.500 e o de 14.000 só foram atingidos com o valor trocado no teste**: o maior pacote real que rodei tem 1.161 caracteres |
| Contador de IA e `429` | e2e: 10 rascunhos do Carlos gastam 10 e o 11º dá `429` (`detail`, `espere_s`, `espere_texto`, `Retry-After`, `no-store`), sem provedor e sem gastar; a Marina tem a conta dela; o botão: 10 do atleta e o 11º dá `429` e grava `sem_feedback` com `limite_de_chamadas` e `tentativas` 0; o guardado em dia sai `200` no limite; sem provedor configurado nenhum dos dois gasta nem chama | ok |
| Reserva de `uso_ia` com `FOR UPDATE` (Postgres) | e2e no Postgres: **14 rascunhos do mesmo professor ao mesmo tempo** com o contador zerado dão **10 `200` e 4 `429`** e `uso_ia` fecha em 10 | ok (só no Postgres; no SQLite o teste fica pulado) |
| Erros `400`, `404`, `409`, `422` | e2e, nas duas rotas: `periodo_invalido` (não é segunda, em curso, fora das 12 semanas), `periodo_sem_treino`, `alvo_invalido`, `escopo` `mes`; atleta de outro professor, atleta que não existe e a Marina na rota do Carlos dão `404`; atleta de outro id dá `404`; corpo ilegível (byte cp1252, JSON malformado, vazio): `400` ou `422`, nunca `500`, sem eco do enviado, `no-store`, nada em log; `409` `ja_conectado` e `409` `termo_desatualizado`. **Nenhum gasta, chama o provedor ou grava** | ok |
| Datas fixas | e2e com o relógio fixado só no `app` do teste (atleta 3, só dele): a **quinzena de 28/12/2026 a 10/01/2027** (a noite de 11/01 não entra; a janela do normal tem 28 noites exatas, a de 29/11 fica de fora) dá `acima`, `abaixo` e `dentro` com as contas à mão (8 h contra 7 h, 40 ms contra 50 ms, 55 contra 55); a **semana de 04/01/2027**, cujo normal cruza o ano (07/12 a 03/01), dá `acima`; o `periodo_texto` traz o ano ("Quinzena de 28/12/26 a 10/01/27"); o período só **fecha à meia-noite do atleta** (23:59 em São Paulo dá `422` "ainda não terminou", 00:00 dá `200`), sem horário de verão (a conta é UTC-3 o ano todo) | ok |
| Exclusão da conta | e2e: `worker.excluir_conta` do atleta 2 apaga a `recuperacao_dia`, o `feedback_ia_periodo` e todas as tabelas com `atleta_id` dele, o contador e a conta; os atletas 1 e 3 ficam intactos (mesmas contagens de noites e de textos); a Marina passa a receber `404` e nada vai ao provedor | ok |
| Logs | e2e: nenhuma linha de log tem observação, texto da IA, texto reprovado, "7 h 3 min", "60 bpm", "43 ms" nem o valor cru da VFC | ok |
| Os testes da API do guia (passo 13) | `uv run pytest` com os 22 arquivos do passo 13 | **`729 passed` em 128 s** (o guia diz 729) |
| Os números do passo 8 do guia | lidos do e2e: prompt do botão **3.975**, do rascunho **3.998**; rascunho de semana **5.084** (prompt mais corpo), botão de semana **5.047**; corpo do botão **1.072** (semana) e **1.171** (quinzena); pacote **1.062** e **1.161** | batem com o guia |

**Teste novo:** `tests/test_e2e_meta20.py`, **30 testes** (28 passam, 1 pulado e 1 `xfail` no SQLite; 29 passam e 1 `xfail` no Postgres). **Sem data fixa no fluxo principal** (as semanas saem do dia em que se roda, no fuso do atleta; a quinzena que cruza o ano e a meia-noite local usam datas e relógio fixados de propósito, só no `app` do teste); provedor falso que grava o pedido, aceita uma fila de respostas e roda um gancho no meio da chamada; guarda de rede no processo e nos subprocessos; nenhuma chave de provedor no ambiente. Por padrão num SQLite; com `E2E_META20_DATABASE_URL` roda no Postgres e **exige banco vazio e `127.0.0.1`** (o teste recusa um banco com tabelas e um endereço `localhost`). `28 passed, 1 skipped, 1 xfailed` em 18 s no SQLite; `29 passed, 1 xfailed` em 24 s no Postgres. Junto do e2e da Meta 19: `53 passed, 2 skipped, 1 xfailed` em 38 s (SQLite). Cada teste traz um comentário `NAO COBRE` com o que ele deixa de fora; a lista está abaixo.

**O teste reprova de verdade?** Conferi com duas mutações no código, desfeitas depois: (1) deixar o `z` entrar na lista de campos da medida: **9 testes falharam** (os dos pedidos do rascunho e do botão, dos seis estados, da noite que chega, do termo, dos tetos e outros); (2) fazer a impressão do pacote (`pacote_visto`) ignorar o bloco `recuperacao`: o teste da **noite que chega** falhou. Uma terceira (a função pura incluir a segunda seguinte no período) **não** foi pega, de propósito do desenho: a leitura do banco já corta a janela no domingo, então a mutação isolada não muda nada; as duas guardas se protegem entre si (cada uma tem teste unitário).

## Achados
Severidade: **baixa** = quase não acontece ou só confunde. **Informativa** = decisão de produto já registrada, ou observação.

| # | Severidade | Achado | Onde |
|---|---|---|---|
| 1 | baixa (bug de código) | **VFC exatamente no limite |z| = 2,0 sai `dentro`, não `abaixo` nem `acima`**, por ponto flutuante. A nota diz que o limite pertence ao estado. Com o normal do exemplo 3 (VFC 44 a 52, mediana 48, desvio 2,4), semana de 5 noites com VFC 52,8 ms dá `z = 1,9999999999999984` (`dentro`) e 43,2 ms dá `-1,9999999999999984`. O sono (segundos inteiros) dá `2,0` exato e a FC de repouso 57,2 dá `2,000000000000001` (passa por sorte); os exemplos 9 e 10 da nota só cobrem o sono. Só acontece com a mediana exatamente no limite, mas a frase da tela muda de "dentro do normal" para "abaixo". **Issue #917.** O e2e traz o caso como `xfail(strict=True)`: quando for corrigido o teste avisa (e deve perder o `xfail`). **Não conferi** se a `recuperacao@1` (a do dia) e a linha de base do treino sofrem o mesmo (usam a mesma função). | `services/api/app/metricas/recuperacao_periodo.py`, `_medida` |
| 2 | informativa (já decidida) | **O atleta sem professor manda sono, VFC e FC de repouso (só como estado, `n` e texto pronto) ao provedor no toque do botão sem nunca ter aceitado termo nenhum** (o `termo@2` é o da conexão com o professor). O e2e prova o caminho (atleta 2 antes de qualquer vínculo, pedido gravado com `poucas_noites` e `aprendendo`). É a observação 2 do adendo 3 da ADR 0019 (aceita pelo Theo; vale a consulta de LGPD). Registro aqui para a consulta não esquecer. | ADR 0019, adendo 3, seções 5 e 6 |
| 3 | informativa (texto do termo) | O termo diz "o valor típico das suas noites (**a mediana, o valor do meio**)". Com número **par** de noites (a quinzena, ou a semana com 4 ou 6) a mediana é a média das duas do meio e pode não ser o valor de nenhuma noite (a semana do teste: 432,5 min, "7 h 13 min"). Redação da Nina e do Caio; não muda a conta. | [[produto/termo-2-texto]] |
| 4 | informativa (teste) | As noites sintéticas de períodos antigos **se sujam entre si** pela janela de 28 noites: uma semana de 5 semanas atrás entra no normal da semana mais recente se ficar a menos de 28 noites dela. Não é bug do produto (é a regra), mas foi o primeiro erro da minha rodada (o teste via `VFC dentro` onde esperava `abaixo`). O e2e agora escolhe os períodos antigos por conta (`_plano_antigo`) para ficarem fora da janela. | `tests/test_e2e_meta20.py` |

**Nenhum vazamento** (data, dia da semana, noite individual, valor cru, mediana, desvio, `z`, estágio, observação) apareceu em nenhum pedido, resposta ou log, nas duas rotas. **Nenhum `500`.** O guia confere: todos os números do passo 8 e os do passo 13 bateram com o que rodei.

## O que NÃO rodou (franqueza)
1. **A tela viva.** Nem a tela do professor com as linhas novas, nem o "da IA" do atleta com a recuperação foram abertas num navegador. O `design-ok` da Lia segue pendente (lista abaixo).
2. **Os testes do app** (passo 14 do guia, Node 22 no Docker) **não foram rodados por mim**: a #900 deste PR é o e2e e o backend. Os números do guia (`4 suites, 141 passed`) são da Nina.
3. **O guia seguido à mão num clone limpo, comando por comando.** O e2e repete os passos 1 a 12 **em processo** (com o `alembic`, `carregar_professor`, `carregar_chat` e `conta criar` de verdade em subprocesso), mas eu **não** subi a API com `uvicorn` e `curl` nem segui o texto do guia literalmente. Rodei só o passo 13 (os 729). A QA da Meta 19 fez a versão `curl`; esta não.
4. **O Groq e os prompts `@4`.** O provedor falso devolve sempre o mesmo texto e nunca cita a recuperação por conta própria (o único texto que cita foi escrito à mão). Se o modelo copia o `valor_texto`, a frase fixa de `poucas_noites`, se inventa causa ou conselho: é a #901 e a #916 (o Caio corrige em `@4`).
5. **O celular, o `fontScale` real a 2x, o leitor de tela, o claro e o escuro.**
6. **O dia da semana.** Rodei numa **quarta**. As fixtures do chat põem os treinos a um número fixo de dias de hoje, então **nos fins de semana as semanas com treino mudam** (de `10, 8, 6` para `9, 7, 5` semanas atrás). O teste escolhe os períodos antigos por `_plano_antigo` para valer nos dois casos, **mas só conferi isso por conta (tabela das fixtures), não rodando num sábado**.
7. **A busca no Garmin de verdade** (as noites entram direto no banco), o sono com estágios (a tabela não tem a coluna) e a `versao_leitura` de outra origem.
8. **O Postgres além do e2e e do 14 ao mesmo tempo:** os testes da API no Postgres (passo 13, `61 passed` e `175 passed` do guia) não foram repetidos aqui.
9. **A corrida de verdade da noite que chega durante a chamada:** o gancho roda no meio da chamada, na mesma máquina, em SQLite e Postgres; uma segunda conexão de outro processo escrevendo ao mesmo tempo não foi simulada.
10. **O teto de 3.500 e o de 14.000 com dado real:** só o valor trocado no teste os atinge (o maior pacote real que rodei tem 1.161 caracteres e o maior pedido, 5.183).
11. **A recuperação@1 (a do dia) e a linha de base do treino** contra o mesmo problema do #917.

## O que pedir à Lia e à Rafa (tela viva)
**Para subir:** a API do guia (passos 1 a 5, provedor que grava o pedido) com `CORS_ORIGENS=http://localhost:8087` e o Expo web `docker run ... node:22` em contêiner (cópia em LF, `npm ci` antes), como na QA da Meta 19. **Nunca a 8081 nem a 8082.** O que precisa de cada um:

- **Lia, professor** (entrar como `professor1@exemplo.com`, tela de escrever o resumo do aluno, **claro e escuro, a 390 e a 360, com fonte do sistema a 2x**): cartão "Resumo do período" com as linhas novas, que vêm **depois da dor** e têm **até 90 caracteres**: a **semana mais recente do atleta 1** (três linhas: "Sono: 7 h 3 min por noite, dentro do normal.", "VFC: 43 ms, 5 ms abaixo do normal de 48 ms.", "FC de repouso: 60 bpm, 8 bpm acima do normal de 52 bpm."; a mais longa tem 55); a **semana do atleta 2** pela conta da Marina (`professor2@exemplo.com`, `poucas_noites` com 71 caracteres, a mais longa, e `aprendendo`; **sem linha de VFC**); uma **semana de 3 semanas atrás** do atleta 1 (a primeira com treino antes da primeira noite gravada: sem noite, **sem linha de recuperação**). A frase do `poucas_noites` da **quinzena** ("FC de repouso: 7 de 14 noites com dado nesta quinzena; sem comparação com o normal.", **83 caracteres**, a maior possível) só aparece com noites de quinzena como as do e2e; o guia não gera. Perguntas: as linhas quebram em duas a 360 com 2x? A linha do `poucas_noites` (71) é legível? As três linhas juntas passam a roubar a atenção da dor?
- **Lia, atleta** (entrar como `atleta1@exemplo.com`): o "da IA" **só cita a recuperação com o Groq e os prompts `@4`** (#916). Com o provedor falso o texto nunca cita; **não dá para dar o design-ok desta parte agora**. O que dá: o cartão e a tela do resumo com o "da IA" de teste, e o `desatualizado` depois da noite que chega (comando da noite: guia, passo 10, `noites.py chega`).
- **Rafa, a captura do `aprendendo`:** o resumo do professor com as linhas "ainda sem o normal para comparar" aparece na **quinzena `ANT` do atleta 1** (as três linhas: "Sono: 7 h 20 min por noite, ainda sem o normal para comparar.", "VFC: 48 ms, ..." e "FC de repouso: 56 bpm, ...") e na **FC de repouso da semana `SEG` do atleta 2** ("FC de repouso: 60 bpm, ainda sem o normal para comparar."). As rotas de captura são `feedback-periodo-semana-resumo` e `feedback-periodo-quinzena-resumo` (PR #912).
- **Para as duas:** o e2e não conferiu a tela, o `periodo_texto` com o ano ("Quinzena de 28/12/26 a 10/01/27", 31 caracteres) só aparece de janeiro, e o alvo de 48 do botão.

Quem pede a revisão à Lia é o Theo.

## Como repetir
- E2E (SQLite): `uv run pytest tests/test_e2e_meta20.py -q`.
- E2E (Postgres, banco **vazio e próprio**, nunca a 5433): `docker run -d --rm --name <nome> -e POSTGRES_USER=treino -e POSTGRES_PASSWORD=treino -e POSTGRES_DB=<banco> -p 127.0.0.1:<porta>:5432 postgres:16` e `E2E_META20_DATABASE_URL=postgresql+psycopg://treino:treino@127.0.0.1:<porta>/<banco> uv run pytest tests/test_e2e_meta20.py -q` (`127.0.0.1`, não `localhost`). Para repetir, recrie o banco: o teste recusa um banco que já tem tabelas.
- O passo a passo manual: [[produto/meta-20-como-rodar]]. A QA anterior, que este relatório segue: [[produto/meta-19-qa]].

## O que o e2e NÃO cobre, teste a teste
- `banco_na_0024`: migrar um banco com dado; os limites de faixa das três medidas.
- `noites_sinteticas`: a busca no Garmin; noite real; estágios do sono.
- `toda_rota_exige_sessao`: token expirado ou de outro papel em cada rota.
- `atleta_sem_professor`: a consulta de LGPD (achado 2); a tela.
- `os_atletas_se_conectam`: a tela do convite; reaceite pela tela.
- `as_linhas_da_recuperacao`: a tela do professor (largura, quebra, `fontScale`, 360 e 390, claro e escuro).
- `periodo_sem_noite_gravada`: atleta que nunca teve noite (só o período antes da primeira).
- `rascunho_do_professor`: o texto de um modelo de verdade; o rascunho de treino; enviar o texto.
- `botao_do_atleta`: o Groq e os prompts `@4`; a tela do atleta.
- `periodo_sem_noite_pede`: o que um modelo escreveria sem a recuperação.
- `os_seis_estados`: dado ao vivo do Garmin; o limite da VFC (achado 1).
- `texto_da_ia_que_cita`: as sete regras contra texto livre (só dois textos à mão; o resto é dos testes unitários).
- `a_noite_que_chega_depois`: a noite que chega pelo worker; versão de leitura diferente.
- `o_pedido_de_um_periodo_antigo`: fuso diferente do de São Paulo.
- `noite_que_chega_enquanto`: a corrida real entre processos.
- `conexao_que_acaba`: a retirada pela tela; o provedor lento de verdade.
- `bloco_poucas_noites`: o bloco `poucas_noites` na quinzena.
- `quinzena_que_cruza_o_ano`: ano bissexto; o professor lendo a quinzena que cruza o ano.
- `a_semana_so_fecha`: outro fuso; horário de verão de antes de 2019.
- `limite_de_z` (`xfail`, #917): a FC e o sono no limite; a `recuperacao@1`.
- `o_termo_2_tem_a_frase`: o termo na tela do atleta; a consulta jurídica.
- `termo_2_sem_reaceite`: um atleta de verdade que já tinha aceito o `termo@2` antes da frase.
- `teto_de_500` e `teto_de_3500`: pedido e pacote reais acima dos tetos.
- `sem_provedor`: `provedor_erro` e tempo esgotado do botão de período (estão no e2e da Meta 19).
- `o_limite_de_10`: a virada da hora.
- `postgres_rascunhos`: o botão ao mesmo tempo (o da Meta 19 cobre); mais de 14 pedidos.
- `erros_400_404_409_422`: o `409` de 20 convites abertos; professor excluído.
- `excluir_a_conta`: a exclusão do professor; o backup.
- `nada_de_dado_de_saude`: o log do `uvicorn` e do proxy (só o do processo do teste).

## Pendências desta QA
- **#917** (bug baixo): corrigir o limite na VFC e tirar o `xfail` do teste.
- `design-ok` da Lia (tela viva, professor e atleta) e a captura do `aprendendo` da Rafa, pelo Theo; **a #900 só fecha com isso**.
- O Groq com os prompts `@4` (#916 e #901), depois do PR do Caio, e a volta do e2e contra os `@4` (o e2e usa o provedor falso e as checagens, não os prompts, então não deve mudar).
- A consulta de LGPD do atleta sem professor (achado 2) e a redação "valor do meio" (achado 3), da Nina e do Angelo.
- O celular com leitor de tela e o `fontScale` real.
- Uma rodada do e2e num sábado ou domingo (item 6 acima).
