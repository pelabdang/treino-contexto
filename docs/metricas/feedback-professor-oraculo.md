---
tipo: metrica
status: rascunho
dono: caio
atualizado: 2026-12-14
links: [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0013-feedback-automatico]], [[decisoes/0011-linha-de-base-e-semana-padrao]], [[decisoes/0003-fuso-da-atividade]], [[metricas/checagens-feedback]], [[metricas/checagens-rascunho]], [[metricas/fatos-treino-oraculo]], [[metricas/chat-professor-oraculo]], [[modulos/camada-llm]], [[produto/roadmap]], [[glossario]]
---
# Feedback do professor: oráculo do rascunho, do botão da IA e dos resumos

## O que mede
Se o que a API da Meta 17 fizer bate com a [[decisoes/0019-feedback-escrito-pelo-professor]]: o que vai ao provedor, o que é reprovado e o que cada resumo soma. Tudo **sintético** (o "agora" das fixtures é 2030), com provedor falso e sem rede. Issue #757.

**A implementação chega aos poucos** (07 e 08/12). Da #754 (feedback por treino): a montagem do pedido passa pelo oráculo (`services/api/tests/servicos/test_rascunho_pedido.py`), a `checagens_rascunho@1` ([[metricas/checagens-rascunho]]) roda os textos e os `caminhos` do rascunho rodam na API (`tests/rotas/test_feedback_professor.py`). Da #755: o botão da IA, a `checagens_feedback@7` e o `fatos_treino@3` já existem, e o pedido real do botão está ligado ao oráculo em `services/api/tests/rotas/test_feedback_ia.py`. **Falta** a #756, dividida em 14/12 (P1.1 a P1.12, #813 a #825); a #813 ajustou as fixtures de período aos quatro ajustes do adendo 25 da [[decisoes/0004-contrato-tela-evolucao]] (abaixo). O oráculo roda também contra o código que já há (filtro `atletas_do_professor`, desfazer, exclusão da conta, `Redator`, prompt do botão, funções puras e listas da [[metricas/checagens-feedback]]) e contra uma **referência de teste**, que não é código do produto.

## Fórmula
- **Exemplos** (ADR 0019, itens 3 e 5): `elegíveis = enviados do professor, de aluno visível agora, com enviado_em >= consentimento_em do vínculo vivo`; vão os **10** mais novos, o mais novo por último, cada um cortado em **500** caracteres no fim da última frase inteira (sem frase, na última palavra).
- **Oráculo do pedido:** reprova se aparecer no que foi ao provedor (`completar` ou `conversar`) um texto fora dos esperados, o `MARCADOR-ALUNO-DESCONECTADO-123`, o nome sintético "Zefirina" do exemplo do aluno desconectado, nome de aluno ou data de envio; e também se um esperado **faltar** ou vier fora de ordem.
- **Cópia literal:** 8 palavras seguidas iguais, sem acento, maiúscula nem pontuação.
- **Forma e carga do período** (adendo 25 da [[decisoes/0004-contrato-tela-evolucao]], ajustes 1 a 4; valores calculados à mão):
  1. **Diferenças:** `diferenca_ctl_texto`, `diferenca_atl_texto` e `diferenca_tsb_texto` = domingo menos o domingo anterior, 1 casa, vírgula, com "acima" ou "abaixo" (R01: CTL 42,0 − 40,0 = "2,0 acima"; ATL 55,0 − 45,0 = "10,0 acima"; TSB −13,0 − (−5,0) = −8,0, "8,0 abaixo"). Diferença zero (depois de arredondar a 1 casa): "sem diferença" (decidido na #816, [[metricas/fatos-periodo]]); o oráculo e a função do produto escrevem o mesmo texto.
  2. **`forma.estado`:** `ok`, `poucos_dias` (o `aprendendo` da série) ou `sem_serie`; os números só em `ok` (R01, R02 e R08 em `ok`; R04 e R07 em `poucos_dias`; R03 em `sem_serie`). Em `ok`, `tsb = ctl − atl` do mesmo dia.
  3. **`tsb_texto` com sinal:** "+2,0" (R02), "−13,0" (R01) e "−14,0" (R08), com o menos U+2212; zero é "0,0". Um teste confere o oráculo contra `carga_textos.tsb_texto` da API.
  4. **Carga `null` e soma parcial:** `carga_texto` e `carga_pse_texto` são `null` quando nenhum treino da semana tem o dado (R03: nenhuma carga em pontos; R07, semana 2; R05 e R06: nenhuma carga pela PSE), e cada entrada de `carga` leva `treinos_sem_carga` quando maior que 0 (R01: 2 de 7; R08: 1 de 3, 90,0 pontos de 2 treinos; R07: 1 na semana 1, 75,5 pontos de 2 treinos, e 2 na semana 2). O contador conta **treinos sem carga em pontos**; o adendo não cria um igual para a carga pela PSE.
- **Período:** semana de segunda a domingo, fechada quando `domingo < hoje`; quinzena = duas semanas; janela de 12 semanas; data local pelo fuso de cada atividade ([[decisoes/0003-fuso-da-atividade]]); semana-padrão vigente na segunda ([[decisoes/0011-linha-de-base-e-semana-padrao]]). Duração em minutos, distância em metros, carga em pontos e carga pela PSE em UA, **nunca somadas entre si**.

## Dados de entrada
`services/api/tests/fixtures/feedback_professor/`:

| Arquivo | O que traz |
|---|---|
| `exemplos.json` | 3 professores, 4 alunos, 15 feedbacks; cenários (desconectar pelos dois lados, revogar, termo velho, sem aceite, conta excluída, reconexão, limite exato, apagar, editar, outro professor, sem exemplos); cortes e cópias |
| `rascunho.json` | textos bons e ruins sobre pacotes do [[metricas/fatos-treino-oraculo]] (um sem check-in) e 13 caminhos |
| `botao_ia.json` | textos sem check-in e 21 caminhos (guardado em dia, cada motivo de desatualizado, falhas, limite, sem professor, não elegível, de outro atleta) |
| `resumos.json` (`fixtures_feedback_resumos@2`) | 8 períodos com valores à mão (R01 a R08), com `forma.estado`, `treinos_sem_carga_por_semana` e `null` onde falta o dado; 8 casos de elegibilidade, tipos omitidos e 5 textos de semana e quinzena (TP02, TP03, TP04, TP07, TP08), com o bloco `forma` e `carga` no formato do adendo 25 |

O rascunho e o botão **não usam ferramentas** (só `completar`). As fixtures do chat do professor são outra coisa ([[metricas/chat-professor-oraculo]]; o ajuste delas é a #750).

## Como a implementação se liga
- Exemplos: o teste da API passa a própria montagem para `rodar_cenario(..., montar=...)`.
- Caminhos: os testes da API parametrizam pelos `caminhos`. Hoje só se confere a coerência deles e, nas falhas do provedor, o motivo no `Redator` real.
- Testes em `skip` até o módulo existir: `checagens_feedback@7` e `fatos_treino@3`. `checagens_rascunho.checar_texto(pacote, texto, exemplos)` e `checagens_periodo.checar_texto(pacote, texto)` já existem (#754 e #815) e rodam, inclusive `test_checagens_periodo` e `test_checagens_periodo_forma_e_tsb_com_sinal`. Quem mudar a assinatura ou um código de motivo ajusta o teste no mesmo PR.
- O formato do `fatos_periodo@1` das fixtures **segue os nomes do adendo 25** da [[decisoes/0004-contrato-tela-evolucao]] (`forma{versao, estado, ctl_texto, atl_texto, tsb_texto, diferenca_*_texto}`, `carga{carga_texto, carga_pse_texto, treinos_sem_carga}`, `semana_padrao` sem `tipos` quando não há semana-padrão). Os textos com a forma (`ia_boa_forma`, `ia_boa_forma_hifen`, `ruins_forma`) só rodam na `checagens_periodo` (`skip` até a #815): CTL, ATL e TSB só com a forma `ok` e o TSB com o sinal do pacote ("-" vale pelo "−"), senão `numero_fora_do_pacote`.

## Referência
Regra própria do projeto, sem artigo: [[decisoes/0019-feedback-escrito-pelo-professor]]. Os tetos, as 8 palavras e os 3 tipos são números nossos.

## Código e teste
- Referência (só teste): `services/api/tests/explicacao/oraculo_feedback.py`
- Teste: `services/api/tests/explicacao/test_oraculo_feedback_professor.py` (valores esperados calculados à mão nas fixtures; ex.: R02 = 3 treinos, 155 min, 26.000 m, 130,0 pontos, 660 UA; `test_os_quatro_ajustes_do_adendo_25_estao_nas_fixtures` confere que cada ajuste tem ao menos um período)

## Limitações e quando não usar
- **Não prova a API nem o modelo real.** Nenhuma chamada ao Groq foi feita; o ensaio curto da #757 pede o sim do Angelo na hora e fica para quando houver o pedido de verdade (#754 e #755).
- **Nome no começo da frase:** a heurística da `checagens_feedback` não pega ("Zefirina, vi o seu..."), e a fixture marca `lacuna_de_hoje` para ela. A `checagens_rascunho@1` pega, com as limitações de [[metricas/checagens-rascunho]].
- **Siglas CTL, ATL e TSB:** a `checagens_feedback` as trata como nome próprio e **não muda** (o adendo 25 manda uma lista local na `checagens_periodo`). Os textos `ia_boa` e `rascunho_boa` não as usam; os `ia_boa_forma` as usam e passam na `checagens_periodo@1` ([[metricas/checagens-periodo]]) só com `forma.estado = ok`.
- **Textos de forma no rascunho de período:** a fixture traz só o texto da IA; o ramo de período da `checagens_rascunho` (#815) confere a sigla e o TSB com sinal em `test_checagens_periodo.py`, com textos próprios.
- **"Ausência não é zero" no texto:** "A carga foi 0 pontos" é reprovada pela regra própria da `checagens_periodo@1` (zero só se o pacote o traz medido), além do acaso do 0 de `checkins.sem` (`unidade_trocada`).
- **"Julgamento" no rascunho:** inclui o elogio sem fato (adendo 25 da ADR 0004); as fixtures não o cobram, quem cobra é `test_checagens_rascunho.py`.
- **Frase da dor no período com 1 treino:** a ADR só dá o plural; as fixtures usam 2.
- O teto de 14.000 caracteres do pedido e o corte dos exemplos mais antigos estão em `tests/servicos/test_rascunho_pedido.py`.
