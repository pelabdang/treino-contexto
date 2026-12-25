---
tipo: metrica
status: em-uso
dono: caio
atualizado: 2026-12-24
links: [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0014-recuperacao-diaria]], [[metricas/recuperacao]], [[metricas/linha-base]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[produto/meta-20-como-rodar]], [[modulos/api]], [[produto/roadmap]], [[glossario]], [[produto/metas/meta-21-checagem-de-forma-e-limites]]
---
# Recuperação do período (`recuperacao_periodo@1`)

## O que mede
O sono, a VFC noturna e a FC de repouso de uma **semana** ou **quinzena**, cada medida comparada com o **normal do próprio atleta**. Cada medida vira um valor
do período (a **mediana** das noites do período) e é comparada com a mediana das 28 noites antes do período, a mesma conta da `recuperacao@2`
([[metricas/recuperacao]]). Decisão: adendo 3 da [[decisoes/0019-feedback-escrito-pelo-professor]] (seções 1 a 3, aceito pelo Theo em 14/12/2026).
É só direção ("abaixo" e "acima" nunca querem dizer bom ou ruim), sem causa, sem conselho e sem limiar clínico.

Função pura em `services/api/app/metricas/recuperacao_periodo.py`: `recuperacao_periodo(primeira_segunda, semanas, noites, parametros)`. Sem banco, sem rede,
sem IA. Quem chama passa as linhas de `recuperacao_dia` (as 28 noites antes e as do período; pode passar mais, a função filtra pela data). **Ligada ao pacote** (23/12): o
`fatos_periodo@2` (#893) leva o resultado ao pedido e a leitura do banco (#895, `recuperacao_periodo_banco`) a alimenta, nas 28 noites antes e nas 7 ou 14 do período, numa consulta só
([[modulos/api]]). Passo a passo com noites sintéticas: [[produto/meta-20-como-rodar]].

## Fórmula
- **Noites do período:** as noites cuja data local de acordar cai de `primeira_segunda` até o domingo do fim: 7 na semana (`semanas=1`), 14 na quinzena
  (`semanas=2`), **juntas** (um valor só). A noite de domingo para segunda é a da segunda seguinte (do período seguinte).
- **Normal:** as noites `primeira_segunda - 28` a `primeira_segunda - 1` (extremos incluídos); o período não entra nele. Na quinzena a janela termina
  antes da **primeira** semana (as duas ficam fora).
- **Valor do período:** `mediana` das noites com valor da medida. Número par de noites: média das duas do meio; o arredondamento (minuto, ms, bpm) é feito **depois**, só no texto.
- **Comparação** (a de `linha_base.medida_robusta`, reaproveitada): `MAD = mediana(|x - normal|)`; `desvio = max(1,4826 x MAD; 0,05 x |normal|)`;
  `z = (valor do período - normal) / desvio`; `abaixo` quando `z <= -2,0`, `acima` quando `z >= 2,0` (o limite pertence ao estado; a comparação tem a folga `TOLERANCIA_Z = 1e-9` por causa do ponto flutuante, #917), senão `dentro`.
  O `desvio` é o de **uma** noite: a mediana de várias noites varia menos, então `abaixo` e `acima` só aparecem em desvios grandes (conservador de propósito).
- **Estado da medida** (cada uma é independente, nesta ordem): `sem_dado` (nenhuma noite do período com valor); `poucas_noites` (menos de **4 de 7** ou **8 de 14**; sem valor e sem
  comparação, só `n` e o total); `aprendendo` (o normal tem menos de **14** noites com valor; traz o valor e `n`, sem normal); `dentro`, `abaixo` ou `acima`.
- **Estado do bloco:** `ok` (ao menos uma medida em `aprendendo`, `dentro`, `abaixo` ou `acima`); `poucas_noites` (há noites com valor, nenhuma medida chega ao
  mínimo); `sem_dado` (nenhuma medida tem noite: sem relógio, sem busca ou período anterior à primeira noite gravada). As três medidas sempre voltam, na ordem
  `sono`, `vfc`, `fc_repouso`.
- **Textos prontos:** sono em `_hm` ("7 h 3 min", "6 h", "45 min"), VFC em "43 ms", FC de repouso em "60 bpm"; `valor_texto`, `normal_texto` e, só em `abaixo` e
  `acima`, `diferenca_texto` ("1 h abaixo", "5 ms abaixo", "8 bpm acima"), com a conta feita entre os valores **arredondados**. Meio arredonda para cima. A frase
  fixa de `poucas_noites` ("Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal.") é montada no pacote (#893), não aqui.

## Dados de entrada
`Noite(noite, sono_s, vfc_ms, fc_repouso_bpm)` (a mesma da `recuperacao@2`, uma linha de `recuperacao_dia`; `None` = a medida não veio). `semanas` 1 ou 2 e
`primeira_segunda` uma segunda-feira (senão `ValueError`).

## Referência
Mediana e MAD: Leys et al. (2013), J. Exp. Soc. Psychol. 49(4):764-766. Constante 1,4826: Rousseeuw e Croux (1993), JASA 88(424):1273-1283 (citações ainda a
conferir nos textos, a mesma pendência da [[metricas/linha-base]]). **Escolha nossa, sem artigo e sem calibração:** o mínimo de mais da metade das noites do período
(4 de 7, 8 de 14: com 3 noites a mediana depende de uma ou duas), o mínimo de 14 noites com valor no normal, a janela de 28 noites, o piso de 0,05 e o limite 2,0
sobre o desvio de uma noite. Rever depois de uns 30 dias olhando só contagens, junto da `recuperacao@2`. `VERSAO = "recuperacao_periodo@1"`; sobe quando mudar mínimo,
janela, piso, limite, medida ou a regra do período.

## Oráculo à mão (valores sintéticos)
Segunda sintética: 11/03/2030. Normais: sono = os 14 valores da [[metricas/recuperacao-oraculo]] (400, 410, 420, 420, 425, 430, 435, 435, 440, 440, 445, 450, 460, 470 min;
mediana 435 min = 26.100 s, MAD 12,5 min, `desvio = max(18,53; 21,75) = 21,75 min = 1.305 s`).

| # | Caso | Conta | Resultado |
|---|---|---|---|
| 1 | Sono, semana, 6 noites: 400, 415, 420, 425, 430, 445 | mediana (420 + 425) / 2 = 422,5 min; `z = (422,5 - 435) / 21,75 = -0,575` | `dentro`; "7 h 3 min" (423), normal "7 h 15 min" |
| 2 | Sono, semana, 5 noites: 360, 370, 375, 380, 390 | mediana 375; `z = -60 / 21,75 = -2,759`; 435 - 375 = 60 min | `abaixo`; "6 h 15 min", "1 h abaixo" |
| 3 | VFC, normal 44, 45, 46, 46, 47, 47, 48, 48, 48, 49, 49, 50, 51, 52 (mediana 48; MAD 1,5; `desvio = max(2,2239; 2,4) = 2,4`); semana 41, 43, 43, 44, 45 | mediana 43; `z = (43 - 48) / 2,4 = -2,083` | `abaixo`; "43 ms", "5 ms abaixo" |
| 4 | FC de repouso, normal 50, 50, 51, 51, 52, 52, 52, 52, 53, 53, 54, 54, 55, 56 (mediana 52; MAD 1; `desvio = max(1,4826; 2,6) = 2,6`); semana 58, 58, 59, 60, 60, 61 | mediana (59 + 60) / 2 = 59,5; `z = 7,5 / 2,6 = 2,885` | `acima`; "60 bpm" (60), "8 bpm acima" |
| 5 | Sono, semana, 3 noites | 3 < 4 | `poucas_noites`, sem valor; bloco `poucas_noites` |
| 6 | Sono, normal com 13 noites, semana de 6 | 13 < 14 | `aprendendo`, "7 h 3 min", sem normal |
| 7 | Sono, 4 de 7 / 3 de 7 | 4 >= 4 / 3 < 4 | `dentro` / `poucas_noites` |
| 8 | Sono, quinzena, 8 de 14 / 7 de 14 | 8 >= 8 / 7 < 8 | `dentro` / `poucas_noites` |
| 9 | Sono, semana, 380, 390, 393, 400 | mediana (390 + 393) / 2 = 391,5 min = 23.490 s; `z = (23.490 - 26.100) / 1.305 = -2,0` exato | `abaixo`; 435 - 392 = "43 min abaixo" |
| 10 | Sono, semana, 470, 477, 480, 490 | mediana 478,5 min; `z = +2,0` exato | `acima`; 479 - 435 = "44 min acima" |
| 11 | Sono, semana, 380, 391, 392, 392, 400 (ímpar) | mediana 392 min; `z = (23.520 - 26.100) / 1.305 = -1,977` | `dentro` |
| 12 | VFC, normal 47, 47, 48 x 5, 49 x 4, 50 x 3 (mediana 48,5; MAD 0,5; `desvio = max(0,74; 2,425) = 2,425`); semana 5 x 43,6 | `z = (43,6 - 48,5) / 2,425 = -2,021` | `abaixo`; "44 ms", normal "49 ms", "5 ms abaixo" |
| 13 | FC de repouso, normal do caso 4; semana 4 x 59,4 | `z = 7,4 / 2,6 = 2,846`; arredondados 59 e 52 | `acima`; "7 bpm acima" (não 7,4) |
| 14 | Sono, quinzena, 4 x 400 na 1a semana e 4 x 440 na 2a | mediana (400 + 440) / 2 = 420 min = "7 h"; `z = -900 / 1.305 = -0,690` | `dentro`; um valor só para as duas semanas |
| 15 | Sono, quinzena com 14 noites de 200 min | o normal não muda (as duas semanas ficam fora): 26.100 s; 435 - 200 = 235 min | `abaixo`, "3 h 55 min abaixo" |
| 16 | A noite em `primeira_segunda - 28` / em `- 29` | entra / não entra no normal | `n_normal` 14 / 13 |
| 17 | A noite de `primeira_segunda + 7` | semana: fora; quinzena: dentro | `n` 3 / 4 |
| 18 | Noite que chega depois: 3 noites (420, 425, 430), depois a 4a (440) | 3 < 4; depois mediana (425 + 430) / 2 = 427,5 min = "7 h 8 min" | `poucas_noites`, depois `ok` |
| 19 | Período sem noite; período anterior à primeira noite gravada; noites sem nenhuma medida | nenhuma medida com noite | bloco `sem_dado`, as três medidas `sem_dado` |
| 20 | Quinzena sem nenhuma noite antes da primeira semana | normal com 0 noites | `aprendendo`, "7 h 15 min", `n_normal` 0 |

## Código e teste
- Código: `services/api/app/metricas/recuperacao_periodo.py`.
- Teste: `services/api/tests/metricas/test_recuperacao_periodo.py` (32 testes: os exemplos 1 a 6 do adendo 3 e as bordas da tabela acima; valor esperado calculado à mão).
- Leitura do banco (#895): `services/api/app/servicos/recuperacao_periodo_banco.py` (`recuperacao_do_periodo`, `janela_de_leitura`); teste em `services/api/tests/servicos/test_recuperacao_periodo_banco.py` (16 testes, nos dois bancos) com as noites sintéticas de `services/api/tests/noites_de_teste.py` (os números do adendo 3: normal de sono 435 min, VFC 48 ms, FC de repouso 52 bpm). A noite que chega depois muda o resultado (caso 18 da tabela) e, no pacote, deixa o "da IA" `desatualizado`.
- Rodado de ponta a ponta com noites sintéticas, o pedido gravado e a noite que chega depois: [[produto/meta-20-como-rodar]] (semana do atleta 1: sono "7 h 3 min" `dentro`, VFC "43 ms" `abaixo`, FC de repouso "60 bpm" `acima`, os mesmos números dos casos 1, 3 e 4).
| 21 | VFC, normal do caso 3 (mediana 48; desvio 2,4); semana 5 x 52,8 / 5 x 43,2 | `z = (52,8 - 48) / 2,4 = +2,0` / `(43,2 - 48) / 2,4 = -2,0` (em ponto flutuante 1,9999999999999984; #917) | `acima`, "5 ms acima" / `abaixo`, "5 ms abaixo" (o limite pertence ao estado) |
| 22 | FC de repouso, normal 52 (desvio 2,6); semana 5 x 57,2 / 5 x 46,8 | `z = +2,0` / `-2,0` | `acima` / `abaixo` |
| 23 | VFC, normal do caso 3; semana 5 x 52,7 / 5 x 43,3 | `z = +-1,9583` | `dentro` (a folga de 1e-9 não engole diferença real) |

## Limitações e quando não usar
- Os parâmetros são escolhas nossas, não calibradas; "abaixo" e "acima" são direção, nunca bom ou ruim.
- O normal exige 14 noites com valor nas 28; com buracos a medida alterna entre `aprendendo` e normal de uma semana para outra.
- A mediana de 4 a 7 noites esconde uma noite fora do comum de propósito; a função não diz **qual** noite faltou nem separa as duas semanas da quinzena.
- Não compara com o período anterior (o `termo@2` diz "comparação com o seu normal"); isso voltaria ao Angelo como mudança do pacote.
- Duas linhas para a mesma data não são tratadas (a tabela `recuperacao_dia` tem uma por atleta e noite).
