---
tipo: guia
status: em-uso
dono: bia
atualizado: 2026-12-25
links: [[produto/metas/meta-21-checagem-de-forma-e-limites]], [[produto/meta-20-qa]], [[metricas/linha-base]], [[metricas/recuperacao]], [[metricas/recuperacao-periodo]], [[metricas/atencao]], [[metricas/checagens-feedback]], [[decisoes/0013-feedback-automatico]], [[modulos/api]]
---
# QA da Meta 21: limite `|z|` exato e checagem de forma por campos

Relatório da issue #936 (Bia, P9). Rodada de **25/12/2026** numa worktree limpa do `main` (`a27dba6`, com a P4 #944, a P6 #948, a P8 #950 e a P10 #949; a **P7 (#934) foi adiada**, então a recuperação do período segue com a frase fixa). Dado **sintético**, **sem rede**, **sem Groq** (nenhuma chave lida), nenhum texto de modelo. Postgres descartável (`postgres:16`, `127.0.0.1:5598`, um banco vazio por suíte); as portas 5433, 8001, 8081 e 8082 e os serviços do Angelo não foram tocados; o contêiner foi removido no fim.

## Resultado em uma frase
Os limites `|z|` (2,5 da `linha_base@4` e da `atencao@4`, 2,0 da `recuperacao@2` e do período) obedecem à regra na conta exata, nas duas pontas e dos dois lados, **sem nenhum falso aprovado ou reprovado** em 9.372 casos gerados e nas quatro visões da API; a troca de versão da linha de base **não** deixa o feedback de treino `desatualizado`; e a leitura por campos tem **0 falsos aprovados** e **uma regressão** em 44 textos novos (issue #952: "melhor pace" do intervalado).

## O que foi rodado
| Item | Banco | Resultado |
|---|---|---|
| Suíte da API inteira (`services/api`) | SQLite | `4802 passed, 4 skipped, 7 xfailed, 1 failed` (a falha é a conhecida do Windows, `test_zips_versionados_sao_os_do_gerador`) |
| `services/worker/tests` | SQLite | `378 passed, 1 failed` (conhecida: `permissao_0600`) |
| e2e Metas 9, 16, 18, 19 e 20 | SQLite | `136 passed, 2 skipped` |
| Resto de `tests/` (Metas 1 a 17 e fixtures) | SQLite | `713 passed, 2 skipped, 4 failed`, todas conhecidas: `meta3::test_3`, `fixtures_clima`, `fixtures_garmin`, `fixtures_saude` |
| e2e Metas 16, 18, 19 e 20 | Postgres | `28`, `31`, `26` e `30 passed` (a Meta 9 só roda em SQLite por desenho) |
| Meta 21 (`test_corpus_forma`, `test_forma_campos`, `test_regressao_forma_935`, folga `|z|` das quatro métricas, e2e novo, feedback e caixa do dia) | Postgres | `558 passed, 7 xfailed` |
| Meta 21, os mesmos | SQLite | dentro da suíte da API acima |

**Nenhuma falha nova.** Dos conhecidos do Windows, `meta9::test_20` e os dois do `meta17` passaram nesta rodada.

## Teste novo
`services/api/tests/test_e2e_meta21.py`, 54 testes, sem data fixa, SQLite em memória ou Postgres (`TEST_DATABASE_URL`). Atleta sintético com 10 leves de FC 150 bpm (desvio 4 bpm): FC 160 é `z = +2,5` exato e 140 é `-2,5`. Cada caso testa `limite - 0`, `limite - 0,9e-9` (ainda `fora`), `limite - 1,1e-9` e `limite - 1e-6` (`dentro`), para cima e para baixo, em **quatro visões**: API da atividade (`linha_base@4`), caixa do dia (`atencao@4`, `fora_do_normal` com "FC média acima/abaixo do habitual"), pacote do feedback de treino e pacote do período (contagem de `fora` e `fora_textos`). Recuperação a 2,0: VFC 48 ms no normal (piso `2,4000000000000004`, o caso do #917) com 52,8 ms, no pacote do treino (`recuperacao@2`) e no do período; sono em segundos inteiros (31.680 `acima`, 31.679 `dentro`, 25.920 `abaixo`, 25.921 `dentro`). Dois testes de versão (abaixo).

**O teste reprova de verdade?** Mutação 1, `TOLERANCIA_Z = 0`: **16 testes falham**. Mutação 2, `recuperacao.limite_fora = 2,1`: **6 falham**. Desfeitas. A mutação do `desatualizado` não foi feita.

## Troca de versão x o que já estava gravado (#930)
- Um feedback `pronto` gravado com o pacote da `linha_base@3` segue `pronto` com a `@4`, **mesmo com a FC no 2,5 exato** e com o pacote tendo mudado de `linha_base@3` para `@4`: `motivos_desatualizado` é vazio e a versão do pacote (`fatos_treino@3`) não sobe. Confere com a exceção do mapa da #930 ([[metricas/linha-base]]).
- O que **muda** na troca: a caixa do dia, a API da atividade e o pacote **novo** passam a dizer `fora` no 2,5 exato; o texto já gravado não é refeito e continua dizendo o que dizia. Isto é a exceção consciente, não um bug.

## Mutações próprias
**Folga `|z|`:** 9.372 casos (4 métricas da linha de base, 3 da recuperação, 3 do período e a atenção; 69 janelas de normal, constantes, com dispersão e aleatórias; limites exatos 2,5, 2,0, -2,5 e -2,0 e `1e-9` de cada lado). **0 falsos aprovados e 0 falsos reprovados.** Controle: a `linha_base@3` sem folga erra o limite exato em 78 de 234 casos, então o gerador acha o problema. O ponto exato em `limite - 1e-9` não é testado (é o próprio ponto de corte, depende do ponto flutuante).

**Forma por campos:** 44 textos escritos por mim (sintéticos, sem dado real e sem texto de IA): 12 bons e 16 ruins de treino (pacotes `f01` e `f02`), 6 bons e 10 ruins de período (`tp02`). Cada texto foi montado dentro da estrutura válida (3 linhas, dor do período com a frase fixa) para só a forma estar em jogo.

| | Resultado |
|---|---|
| Falsos aprovados | **0** nos ruins (valor de outra medida, valor errado, contagem errada, direção contra o estado, sobra "bem lento"/"bem alta"/"bem pesada", medida fora do pacote, esforço errado, forma com CTL/ATL trocados) |
| Falsos reprovados novos | **1**: `O melhor pace foi 4:22/km, fora do seu normal...` (intervalado) era aprovado na `checagens_feedback@9` e a `@10` reprova (`forma_campo_nao_sustentado`). **#952** |
| Falsos reprovados que já eram | `FC do melhor tiro: 171 bpm...` e `Longos: previsto 1, feito 1.` (sem rótulo no leitor; já eram `forma_sem_verbo` na `@9`), também na #952 |
| Falso aprovado que já era | "Foram 3 treinos de **natação**" com pacote de corrida passa nas duas versões (a modalidade não é campo) |
| Reprovações por regra, não por forma (esperadas) | "Treino leve de 47 min e 8,20 km." (sem rótulo e sem verbo); "calor em 1 treino e dor em 2" (a dor só aceita a frase fixa) |

## O que NÃO foi visto
- O **provedor falso com os textos do corpus ponta a ponta** (passa chega ao app, reprova vira `texto_reprovado`/"indisponível" sem gravar): o e2e novo **não** cobre; está coberto só no nível da função (`test_corpus_forma`, `test_regressao_forma_935`, 1.588 mutantes) e nos e2e das Metas 18 a 20, que seguem verdes. Fica para uma issue de acompanhamento se o Theo quiser.
- A recuperação na API da atividade: não existe rota que devolva a noite (dado de saúde); só o pacote.
- A **P7** (recuperação do período por campos): adiada, nada a ver.
- Tela, celular, o texto de um modelo real (a P11 não rodou).
