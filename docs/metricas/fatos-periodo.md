---
tipo: metrica
status: em-uso
dono: caio
atualizado: 2026-12-23
links: [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0013-feedback-automatico]], [[metricas/fatos-treino]], [[metricas/feedback-professor-oraculo]], [[metricas/carga-treino]], [[metricas/carga-pse]], [[metricas/serie-carga]], [[metricas/linha-base]], [[modulos/camada-llm]], [[produto/roadmap]], [[glossario]]
---
# Pacote de fatos `fatos_periodo@2`

## O que mede
Não é uma métrica nova: é o **pacote de fatos** que o provedor de LLM recebe sobre uma **semana ou quinzena fechada** (ADR 0019, item 6). Reúne o que o código **já calcula**
(`carga@2`, `carga_pse@1`, `linha_base@3`, `serie_carga@2`, semana-padrão) com o texto pronto de cada número. **Nenhum número é novo, nenhuma conta nova (além de somar a carga da semana e
subtrair os dois domingos, abaixo) e nenhuma causa é afirmada.** O mesmo pacote serve ao rascunho do professor e ao "Gerar feedback da IA" do atleta. Issue #816.

## Fórmula
Função pura `fatos_periodo(entrada: EntradaDoPeriodo) -> dict | None` em `services/api/app/explicacao/fatos_periodo.py`: sem banco, sem rede, sem IA, sem relógio, sem log.
A entrada é uma estrutura própria (a P1.6 a monta do banco e escolhe os treinos pela data local com `app/servicos/periodo.py`); a função só lê os atributos das dataclasses
`TreinoDoPeriodo`, `FormaDoPeriodo`, `DiaDaForma`, `MedidaNormal` e `EntradaDoPeriodo`: o resto do objeto é ignorado. Devolve `None` quando o período não tem treino (não há resumo).

Chaves na ordem (lista `ORDEM_DAS_CHAVES`; cada bloco tem a sua função em `BLOCOS`):

| Chave | Conteúdo |
|---|---|
| `versao` | `fatos_periodo@2` |
| `periodo` | `escopo`, `semanas`, `treinos`, `duracao_texto` ("155 min"), `distancia_texto`, `por_modalidade[{modalidade, treinos, duracao_texto, distancia_texto}]` (mais treinos primeiro, empate pelo nome) |
| `semana_padrao` | por semana: `{semana, estado: ok, tipos[{tipo, previsto, feito}]}` ou `{semana, estado: sem_semana_padrao}` (sem `tipos`); os tipos na ordem da semana-padrão; `previsto` conta as repetições do plano |
| `normal` | por tipo: `{tipo, dentro, fora, aprendendo, fora_textos[]}`; **conta medidas**, não treinos; treino sem tipo e tipo sem nenhuma medida não entram; `sem_valor` não é medida |
| `carga` | semana: `{carga_texto, carga_pse_texto[, treinos_sem_carga]}`; quinzena: `{semanas[{semana, carga_texto, carga_pse_texto[, treinos_sem_carga]}]}` |
| `forma` | `{versao: serie_carga@2, estado}` e, só em `ok`, `ctl_texto`, `atl_texto`, `tsb_texto`, `diferenca_ctl_texto`, `diferenca_atl_texto`, `diferenca_tsb_texto` |
| `checkins` | `{com, sem, atalhos{<atalho>: n}}` |
| `tipos_omitidos` | na raiz, **só se maior que 0** |

**Textos** (as mesmas funções da API): duração `duracao_pt` ("1 h" vira "60 min"), distância `distancia_da_atividade` (km com 2 casas; natação em m com ponto de milhar), carga "236,0 pontos" (1 casa, vírgula), carga pela
PSE `numero_pt` + " UA" ("1570 UA", "272,5 UA"), CTL e ATL 1 casa, TSB `carga_textos.tsb_texto` (sinal sempre: "+2,0", "−13,0" com U+2212; zero "0,0").

**Contas** (as únicas): a carga do período é a **soma** da carga de cada semana (e a da PSE, separada: **nunca somadas entre si**); a diferença da forma é o valor do domingo menos o do domingo anterior,
**depois de arredondar cada um a 1 casa**, para a conta fechar à mão ("2,0 acima", "8,0 abaixo"). A diferença do TSB é a do próprio TSB, não "diferença do CTL menos a do ATL" (pode divergir 0,1 por arredondamento).

**Ausência não é zero** (adendo 25, ajuste 4): `carga_texto` e `carga_pse_texto` são `null` quando nenhum treino da semana tem o dado; `treinos_sem_carga` (treinos sem carga **em pontos**) só existe quando maior que 0, para a
soma parcial não parecer total (R01: 236,0 pontos com 2 de 7 sem carga). Um zero **medido** sai "0,0 pontos".

**Forma:** `ok`, `poucos_dias` (o `aprendendo` da série) ou `sem_serie` (também quando a entrada não traz forma). Os números só saem em `ok`, mesmo que venham na entrada.

**Tipos:** entram os **3 tipos com mais treinos** no período (feitos; um tipo previsto e não feito conta 0; empate pelo nome); `tipos_omitidos` é quantos ficaram de fora. O corte vale para `semana_padrao` e `normal`; os totais
(`periodo`, `carga`, `checkins`) não perdem nada. O nome do tipo omitido não vai ao pacote.

**Teto:** `PACOTE_MAX_CARACTERES` = 3.500, medido em JSON compacto (`separators=(",", ":")`, `ensure_ascii=False`) por `tamanho` e `cabe`. **A função nunca corta**: quem chama decide `pedido_grande_demais`. O maior pacote realista do
teste (quinzena, 3 modalidades, 3 tipos com 3 medidas `fora` cada, forma `ok`, 5 atalhos) tem **2.005 caracteres**, e sobram 500 para o bloco `recuperacao` da meta seguinte.

## O que nunca entra
Datas (só "semana 1" e "semana 2"; o dia e o horário nunca), nomes, ids, posição, arquivo, a **observação** do check-in (nem o fato de existir), **sono, VFC e FC de repouso** fora do bloco `recuperacao` (e dele, só os campos da lista fechada acima: nunca valor, mediana, MAD, `z`, noite individual, dia da semana nem estágio do sono; ADR 0019, adendos 2 e 3). O atalho `sono_ruim` do check-in é contagem marcada pelo atleta, como no `fatos_treino`, e **não** é a medida de sono. Teste: o pacote é igual com e sem esses dados na entrada, e o JSON não tem data (ISO ou dd/mm).

## Decisões da #816 (onde o adendo 25 não diz)
- **Diferença zero** (depois de arredondar) de CTL, ATL ou TSB: o `*_texto` é **"sem diferença"**. Não é "0,0 acima" (sugere direção) nem `null` (parece dado ausente). Não tem número, então a `checagens_periodo` não o confunde com um fato numérico.
- **Distância total de mais de uma modalidade:** `distancia_texto` do período é `null`; a distância de corrida, ciclismo e natação não se soma. Com uma modalidade só, é a dela. Cada modalidade traz a sua em `por_modalidade`.
  A distância soma só os treinos que a têm (o contrato não traz contador para distância).
- **Forma `ok` sem o domingo anterior na série** (primeira semana depois do aprendizado): os três `diferenca_*_texto` são `null`; os números do domingo saem.
- **Contador da carga pela PSE:** não existe, e **não entra na `@1`** (decisão do Theo, 14/12): o adendo 25 só nomeia `treinos_sem_carga` (pontos) e o contrato fica como está. A soma parcial da PSE (R01: 1570 UA com 2 treinos sem UA) não é sinalizada; `checkins.sem` dá só a pista dos treinos sem check-in. **Limitação conhecida e candidata a entrar na `fatos_periodo@2`**, junto com a recuperação, para um só salto de versão.
- **Atalho repetido** no mesmo treino conta uma vez; só os cinco atalhos conhecidos entram, em ordem alfabética.

## `resumo_periodo.frases` (#817)
Função pura `frases_do_periodo(pacote)` e `resumo_periodo(pacote, escopo)` em `services/api/app/explicacao/frases_periodo.py` (sem banco, rede nem IA). Monta as frases que o professor vê na tela de escrever, **por código, a partir do mesmo `fatos_periodo@2`**: só os `*_texto` e as contagens do pacote, nenhuma conta nova. Frases do professor sobre o aluno: **sem segunda pessoa**, sem data, nome nem causa. Na ordem da tabela do adendo 25 da ADR 0004 (14 blocos), até **90 caracteres** cada; bloco sem dado não gera frase; o que passa de 90 vira **duas frases, sem cortar** (hoje só a semana-padrão pode crescer: repete "Semana N, feito/previsto:" e reparte os tipos).

| Bloco | Frase (exemplo sintético) |
|---|---|
| totais | "3 treinos, 155 min e 26,00 km." ("1 treino"; sem distância, omite; modalidades misturadas, sem distância total) |
| modalidade (só com mais de uma) | "Corrida: 5 treinos, 255 min e 44,00 km." |
| semana-padrão (por semana) | "Semana 1, feito/previsto: leve 2/1, intervalado 0/1, longo 1/1." ou "Semana 1: sem semana-padrão." (também na semana, como na tabela) |
| normal (por tipo) | "Leve, medidas: 5 no normal, 1 fora, 0 aprendendo." |
| fora do normal (uma por item) | "Leve, fora do normal: 20 s/km mais lento." |
| carga (por semana) | "Carga: 130,0 pontos." e "Carga pela PSE: 660 UA." (na quinzena: "Semana 1, carga: 210,0 pontos."); `null` não gera frase |
| treinos sem carga | "1 treino sem carga calculada." (na quinzena: "Semana 2, 2 treinos sem carga calculada.") |
| forma (`ok`) | "Condicionamento (CTL) 30,0, fadiga (ATL) 28,0, forma (TSB) +2,0." |
| diferença da forma | "CTL: 1,0 abaixo do domingo anterior." (idem ATL e TSB; na quinzena "do domingo anterior à quinzena", pois o `anterior` é o domingo anterior à quinzena (#756, #847); diferença zero: "CTL: sem diferença do domingo anterior."; `null`: nenhuma) |
| forma sem número | `poucos_dias`: "Forma: poucos dias de histórico."; `sem_serie`: nenhuma frase |
| check-ins | "Check-in em 2 de 3 treinos." ("de 1 treino") |
| atalhos (um por frase, ordem alfabética, sem a dor) | "Calor marcado em 1 treino." |
| dor | "O aluno registrou dor em 1 treino." / "em N treinos." |
| recuperação (#896; uma por medida do bloco `recuperacao`, ordem sono, VFC, FC de repouso) | `dentro`: "Sono: 7 h 3 min por noite, dentro do normal."; `abaixo` e `acima`: "VFC: 43 ms, 5 ms abaixo do normal de 48 ms." e "FC de repouso: 60 bpm, 8 bpm acima do normal de 52 bpm."; `aprendendo`: "Sono: 7 h 3 min por noite, ainda sem o normal para comparar."; `poucas_noites`: a frase fixa "Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal." (na quinzena "de 14" e "nesta quinzena"); `sem_dado` e período sem bloco: nenhuma linha |
| tipos omitidos | "Há mais 2 tipos de treino fora deste resumo." ("1 tipo") |

As linhas da recuperação usam só os `*_texto` e `n`/`total` do bloco (nunca valor, mediana, `z`, data nem noite), dizem direção e nunca bom ou ruim, ficam até 90 caracteres (pior caso medido em teste) e não têm segunda pessoa; o contrato não muda (`frases` continua lista de texto, só com mais itens). Testes: `tests/explicacao/test_frases_recuperacao.py` e `tests/rotas/test_feedback_professor_periodo_get.py`.

`sem_treinos_texto`: sem treino no período (sem pacote), `frases = []` e "Sem treinos nesta semana." (ou "nesta quinzena."); com treino, `null`. "fadiga" na frase da forma é do professor (a lista de linguagem proibida vale só para o texto da IA). Teste: `services/api/tests/explicacao/test_frases_periodo.py` (R01 a R07 com as frases escritas à mão, 90 caracteres em todas, nenhuma segunda pessoa nem data, divisão em duas frases).

## Quem leva o pacote ao provedor (#821)
O botão "Gerar feedback da IA" do atleta (`app/servicos/feedback_ia_periodo.py`) monta o pedido com este pacote, **inteiro e sem corte**, e o prompt `feedback_periodo_prompt@1` ([[modulos/camada-llm]]); acima de 3.500 caracteres não chama (`pedido_grande_demais`). A `pacote_visto` da linha gravada é `feedback_ia.impressao_do_pacote(pacote)` (SHA-256 do JSON canônico); o texto fica `desatualizado` quando o pacote de hoje tem outra impressão ou outra versão. Teste com o pacote do banco semeado com observação, nome, arquivo, sono, VFC e FC de repouso marcados: nenhum chega ao pedido, que também não traz data nem id.

## Bloco `recuperacao` (`fatos_periodo@2`, #893)
Sono, VFC e FC de repouso do período, vindos da `recuperacao_periodo@1` ([[metricas/recuperacao-periodo]], adendo 3 da ADR 0019). Entra **depois de `checkins`** (última chave antes de `tipos_omitidos`). A entrada ganha o campo `recuperacao_periodo` (o resultado da função); **sem ele (`None`) o bloco nem a chave existem** (função pura). **O pacote a partir do banco (#895, P4) sempre o passa**: a recuperação vai ao pedido do rascunho do professor e do botão do atleta, agora que a frase do `termo@2` (P8, #898) está no `main`.

Formato, de uma **lista fechada de campos** (`CAMPOS_DA_MEDIDA`): `{"estado": "ok" | "poucas_noites" | "sem_dado", "medidas": [ ... ]}`, e cada medida (na ordem `sono`, `vfc`, `fc_repouso`):

| Campo | Quando |
|---|---|
| `medida` | `sono`, `vfc` ou `fc_repouso` |
| `estado` | `poucas_noites`, `aprendendo`, `dentro`, `abaixo` ou `acima` |
| `n` | noites do período com valor da medida |
| `total` | noites do período (7 na semana, 14 na quinzena) |
| `valor_texto` | `aprendendo`, `dentro`, `abaixo`, `acima` ("7 h 3 min", "43 ms", "60 bpm") |
| `normal_texto` | `dentro`, `abaixo`, `acima` |
| `diferenca_texto` | só `abaixo` e `acima` ("1 h abaixo", "5 ms abaixo", "8 bpm acima") |

Campo sem texto é omitido (não vai `null`). Medida `sem_dado` **não aparece** (citá-la é proibido); bloco `sem_dado` é `{"estado": "sem_dado", "medidas": []}`. `poucas_noites` leva só `n` e `total`: a frase fixa ("Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal.") se monta com `n`, `total` e `periodo.escopo`. **Nunca** vão `valor`, `mediana`, `desvio`, `z`, o mínimo, o `n` do normal, data, dia da semana, noite individual nem estágio do sono. Se o `total_noites` da recuperação não bate com o escopo do período, `ValueError`.

Exemplo (sintético, semana): `{"estado":"ok","medidas":[{"medida":"sono","estado":"dentro","n":6,"total":7,"valor_texto":"7 h 3 min","normal_texto":"7 h 15 min"},{"medida":"vfc","estado":"abaixo","n":5,"total":7,"valor_texto":"43 ms","normal_texto":"48 ms","diferenca_texto":"5 ms abaixo"}]}`.

**Tamanho medido** (`test_tamanho_do_bloco_e_do_pacote_no_pior_caso_cabe_em_3500`): o pior bloco (as três medidas com normal e diferença) tem **437 caracteres** em JSON compacto (a estimativa do adendo era ~500); uma quinzena sintética cheia (12 treinos, 3 tipos, forma `ok`, check-ins com 5 atalhos) com o bloco dá **2.684** de 3.500. Os tipos de treino já são cortados em 3 (`tipos_omitidos`); a recuperação nunca é cortada, e o pacote não é cortado no meio (quem chama decide `pedido_grande_demais`).

**Mudança de versão:** a `@2` muda a chave `versao` de **todo** pacote de período (com ou sem recuperação), então o `pacote_visto` (SHA-256) muda e os "da IA" já gravados com a `@1` passam a `desatualizado` no primeiro acesso. As fixtures `resumos.json` só trocam a versão.

## Dados de entrada
A P1.6 (#818) monta esta entrada do banco em `services/api/app/servicos/fatos_periodo_banco.py` (detalhes em [[modulos/api]], "Pacote de período montado do banco"): o treino entra pela data local, a forma é a da `serie_carga@2` no domingo do período e no **domingo anterior ao período** (semana: 7 dias antes; quinzena: 14 dias antes), a observação do check-in não é lida.

Por treino do período já escolhido: semana (1 ou 2), modalidade, duração (s), distância (m), tipo, carga (pontos), carga pela PSE (UA), atalhos (`None` sem check-in) e as medidas da `linha_base@3`; a semana-padrão vigente na segunda de cada semana
(lista de tipos previstos ou `None`); a forma do domingo e a do domingo anterior ([[metricas/serie-carga]]).
A recuperação (#895) vem da `recuperacao_dia`: as 28 noites antes da primeira segunda e as 7 ou 14 do período, numa consulta só, passadas à `recuperacao_periodo@1` ([[modulos/api]], "Pacote de período montado do banco"). Atleta sem noite: bloco `sem_dado`. A noite que chega depois muda o `n` ou o texto do bloco, e então o `pacote_visto` muda e o "da IA" do atleta fica `desatualizado`; noite do período seguinte ou de outro atleta não muda nada.
Os prompts de período têm a seção da recuperação desde a #897 (`feedback_periodo_prompt@3` e `rascunho_prompt@3`, [[modulos/camada-llm]]): só valem com o bloco no pacote. Passo a passo com noites sintéticas e o pedido gravado: [[produto/meta-20-como-rodar]].

## Referência
Regra própria do projeto, sem artigo (ADR 0013, "Fontes"; [[decisoes/0019-feedback-escrito-pelo-professor]], item 6; [[decisoes/0004-contrato-tela-evolucao]], adendo 25). O teto e os 3 tipos são números nossos.

## Código e teste
- Código: `services/api/app/explicacao/fatos_periodo.py`
- Montagem do banco: `services/api/app/servicos/fatos_periodo_banco.py`; teste `services/api/tests/servicos/test_fatos_periodo_banco.py` (R01 a R08 semeadas no banco)
- Teste: `services/api/tests/explicacao/test_fatos_periodo.py`, contra `fixtures/feedback_professor/resumos.json` (R01 a R08 e TP02, TP03, TP04, TP07, TP08, valores calculados à mão; R01: carga 30,0 + 60,0 + 35,5 + 90,0 + 20,5 = 236,0; UA 160 + 400 + 200 + 180 + 630 = 1570; TSB −13,0 − (−5,0) = 8,0 abaixo)

## Limitações e quando não usar
- Soma parcial da carga pela PSE não é sinalizada (acima; candidata à `@2`). A distância soma só o que existe.
- Os textos de `fora_textos` repetem os da linha de base por treino ("20 s/km mais lento"), sem dizer de qual treino.
- Não diz nada de causa, de recuperação nem de dia da semana. Não serve a treino único (use `fatos_treino`).
- **Visto na tela, com a API de pé** ([[produto/meta-18-como-rodar]], passo 7, 15/12): as frases que saem desse pacote no `GET` da tela do professor (`resumo_periodo.frases`, até 90 caracteres), com dado sintético e sem carga calculada ("2 treinos sem carga calculada."). O que o pacote leva ao provedor, sem datas, observação, sono, VFC e FC de repouso, continua provado só pelos testes (passo 13 do guia).
