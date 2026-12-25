---
tipo: metrica
status: rascunho
dono: caio
atualizado: 2026-12-24
links: [[decisoes/0011-linha-de-base-e-semana-padrao]], [[metricas/carga-oraculo]], [[metricas/tiros-1km]], [[produto/roadmap]], [[glossario]], [[produto/metas/meta-21-checagem-de-forma-e-limites]]
---
# Tipo de treino e linha de base: fixtures de 12 semanas e oráculo

## O que mede
O resultado esperado do **tipo de treino** (origem e divergência) e da **linha de base** (mediana, desvio robusto, estado) para 81
atividades sintéticas de 04/01 a 28/03/2026, com uma semana-padrão que muda de vigência em 02/03. É o oráculo que `tipo_treino@1` (#262),
`linha_base@1` (#263), o serviço (#265), a API (#266) e o QA reaproveitam. Regras: [[decisoes/0011-linha-de-base-e-semana-padrao]].
Nenhum número vem de IA nem de dado real. Rascunho: vira "em-uso" quando as funções puras existirem.

Arquivos (`tests/fixtures/meta7/`): `gerar_fixtures_meta7.py` (gera `atividades.json` e `semana_padrao.json`), `oraculo.py` (valores
esperados e `PARAMETROS`) e o teste `tests/test_fixtures_meta7.py`, que confere o JSON contra o gerador e o oráculo contra uma
referência curta e independente da ADR. Valores que dependem do "A confirmar" ficam em `PARAMETROS`.

## Semana-padrão das fixtures
Vigência A (desde 05/01, `definido_por` atleta) e B (desde 02/03, `professor`). Dia da semana ISO (1 = segunda).

| Dia | Vigência A | Vigência B |
|---|---|---|
| segunda | natação sem tipo | natação `leve` |
| terça | corrida `intervalado` | igual |
| quarta | ciclismo `leve` | igual |
| quinta | corrida `fartlek` | corrida `moderado` |
| sábado | corrida `longo`, ciclismo `moderado` | igual |
| domingo | corrida sem tipo | igual |
| sexta | sem itens | sem itens |

## Casos do encaixe (E1 a E16)
| Caso | Atividade | Esperado |
|---|---|---|
| E1 plano e formato coerentes | 27/01 corrida com 6 tiros | `intervalado`, `semana_padrao` |
| E2 duas corridas no dia | 20/01: 15 min solta e 50 min com tiros | a de 50 min leva o plano; a solta fica sem tipo (abaixo de 20 min) |
| E3 plano diverge, empate de duração | 13/01: duas de 28 min sem esforço | a das 07:30: `intervalado` + `sem_esforco`; a das 18:00: `leve` por reserva |
| E4 item sem tipo (natação) | segundas até 23/02 | sem tipo |
| E5 item de corrida sem tipo | 11/01 corrida 40 min sem esforço | `leve`, `sugestao` |
| E6 dia sem item | sextas | `leve`, `sugestao` |
| E7 reserva por tiros | 09/01 sexta com 6 tiros | `intervalado`, `sugestao` |
| E8 esteira | 06/01 terça | `intervalado` por plano; sem `melhor_pace` |
| E9 pedal virtual | 14/01 quarta | `leve` por plano |
| E10 multiesporte | 10/01: pai, natação, troca, ciclismo, troca, corrida | pai e trocas sem tipo; natação sem tipo; ciclismo `moderado`; corrida `longo` (plano, mesmo com 20 min) |
| E11 data local x UTC | 24/02 às 23:10 local (já quarta em UTC) | `intervalado`, usa a terça |
| E12 `fuso_min` nulo | 12/02 quinta | `fartlek`, dia por `America/Sao_Paulo` |
| E13 tipo prévio | 08/01 `professor`, 15/01 confirmado, 29/01 TrainingPeaks | não mudam |
| E14 antes da primeira vigência | 04/01 domingo | sem plano: `leve`, `sugestao` |
| E15 troca de vigência | quintas: `fartlek` até 26/02, `moderado` de 05/03 | cada uma usa a vigência da sua data |
| divergência `tem_tiros` | 28/03 sábado com 6 tiros | `longo` por plano, divergência `tem_tiros` |

## Linha de base nas sessões-alvo (`linha_base@4`)
Janela de 84 dias, só treinos anteriores à sessão, mínimo de 8, mesmo grupo (isolada x parte de transição); `desvio = max(1,4826 x MAD, piso da métrica)` (FC 4 bpm; pace 3% x mediana; carga por hora 5% x mediana);
`z = (valor - mediana) / desvio`; fora quando `|z| >= 2,5`. A carga é por hora (as pedaladas das fixtures têm 1 h, então carga por hora = carga).
As contas estão comentadas em `oraculo.py`.

| Sessão | Métrica | n | Mediana | Desvio | z | Estado |
|---|---|---|---|---|---|---|
| 13/03 corrida `leve` (306 s/km) | pace médio | 11 | 330 | 9,9 (piso) | -2,424 | dentro (`@2`: fora) |
| 13/03 corrida `leve` (FC 160) | FC média | 8 | 149 | 4 (piso) | 2,75 | fora |
| 20/03 corrida `leve` (330 s/km, FC 150) | pace médio / FC média | 12 / 9 | 330 / 150 | 9,9 / 4 (pisos) | 0 / 0 | dentro |
| 14/03 corrida `longo` (324 s/km) | pace médio | 9 | 335 | 10,05 (piso) | -1,095 | dentro |
| 21/03 corrida `longo` (315 s/km) | pace médio | 10 | 334 | 10,02 (piso) | -1,896 | dentro (`@2`: fora) |
| 17/03 `intervalado` (249 s/km) | melhor pace | 9 | 264 | 7,92 (piso) | -1,894 | dentro (`@2`: fora) |
| 17/03 `intervalado` | FC do melhor tiro / FC média | 9 / 10 | 172 / 160 | 4 / 4 (pisos) | 0 / 0 | dentro |
| 10/03 `intervalado` (255 s/km) | melhor pace | 8 | 264 | 7,92 (piso) | -1,136 | dentro (a de 13/01 é divergente) |
| 18/03 ciclismo `leve` (carga 55 em 1 h) | carga por hora | 10 | 42 | 2,9652 (o piso de 2,1 não age) | 4,384 | fora |
| 18/03 ciclismo `leve` (FC 133) | FC média | 10 | 130 | 4 (piso) | 0,75 | dentro |
| 16/03 natação `leve` | FC média | 2 | | | | aprendendo |
| 19/03 corrida `moderado` | pace médio e FC | 4 | | | | aprendendo |
| 06/01 esteira `intervalado` | melhor pace | 0 | | | | sem valor (esteira) |
| 10/01 brick: ciclismo `moderado` e corrida `longo` | todas | 0 | | | | aprendendo (base própria, sem parte anterior) |

Sem linha de base (com motivo): multiesporte (pai e trocas de 10/01), `sem_tipo` (natação das segundas até 23/02, a corrida solta
de 20/01 e a natação de 10/01), `divergente` (13/01 e 28/03). O motivo `transicao` não existe mais na `@2`: o brick de 10/01 tem linha de base própria.

Efeito da `@3` nas sessões-alvo: três linhas deixam de ser `fora` pela dispersão pequena do pace (13/03, 21/03 e o intervalado de 17/03) e a FC de 13/03
passa a ser calculada com o piso de 4 bpm (continua fora). O caso de 7 amostras (`aprendendo`) e os exemplos sintéticos de cada piso
estão em `services/api/tests/metricas/test_linha_base.py`.

## Limite exato 2,5 (`linha_base@4`, #920)
Nenhuma sessão-alvo acima está na borda: nenhum estado muda da `@3` para a `@4`. O caso da borda está em `test_linha_base.py`: oito treinos de `pace_medio` iguais a 251 s (MAD 0, desvio 3% x 251 = 7,53) e uma sessão a 269,825 s dão `z` exato 2,5, **fora** na `@4` (a `@3` dizia `dentro`, `z = 2,4999999999999987`); 2,499 desvios segue `dentro`. Mesmo para as medianas de 250 a 500 s/km, nos dois lados.

## Como conferir
`uv run pytest tests/test_fixtures_meta7.py` (sem rede).
