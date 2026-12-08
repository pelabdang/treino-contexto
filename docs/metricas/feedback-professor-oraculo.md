---
tipo: metrica
status: rascunho
dono: caio
atualizado: 2026-12-08
links: [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0013-feedback-automatico]], [[decisoes/0011-linha-de-base-e-semana-padrao]], [[decisoes/0003-fuso-da-atividade]], [[metricas/checagens-feedback]], [[metricas/checagens-rascunho]], [[metricas/fatos-treino-oraculo]], [[metricas/chat-professor-oraculo]], [[modulos/camada-llm]], [[produto/roadmap]], [[glossario]]
---
# Feedback do professor: oráculo do rascunho, do botão da IA e dos resumos

## O que mede
Se o que a API da Meta 17 fizer bate com a [[decisoes/0019-feedback-escrito-pelo-professor]]: o que vai ao provedor, o que é reprovado e o que cada resumo soma. Tudo **sintético** (o "agora" das fixtures é 2030), com provedor falso e sem rede. Issue #757.

**A implementação chega aos poucos** (07 e 08/12). Da #754 (feedback por treino): a montagem do pedido passa pelo oráculo (`services/api/tests/servicos/test_rascunho_pedido.py`), a `checagens_rascunho@1` ([[metricas/checagens-rascunho]]) roda os textos e os `caminhos` do rascunho rodam na API (`tests/rotas/test_feedback_professor.py`). Da #755: o botão da IA, a `checagens_feedback@7` e o `fatos_treino@3` já existem, e o pedido real do botão está ligado ao oráculo em `services/api/tests/rotas/test_feedback_ia.py`. **Falta** a #756. O oráculo roda também contra o código que já há (filtro `atletas_do_professor`, desfazer, exclusão da conta, `Redator`, prompt do botão, funções puras e listas da [[metricas/checagens-feedback]]) e contra uma **referência de teste**, que não é código do produto.

## Fórmula
- **Exemplos** (ADR 0019, itens 3 e 5): `elegíveis = enviados do professor, de aluno visível agora, com enviado_em >= consentimento_em do vínculo vivo`; vão os **10** mais novos, o mais novo por último, cada um cortado em **500** caracteres no fim da última frase inteira (sem frase, na última palavra).
- **Oráculo do pedido:** reprova se aparecer no que foi ao provedor (`completar` ou `conversar`) um texto fora dos esperados, o `MARCADOR-ALUNO-DESCONECTADO-123`, o nome sintético "Zefirina" do exemplo do aluno desconectado, nome de aluno ou data de envio; e também se um esperado **faltar** ou vier fora de ordem.
- **Cópia literal:** 8 palavras seguidas iguais, sem acento, maiúscula nem pontuação.
- **Período:** semana de segunda a domingo, fechada quando `domingo < hoje`; quinzena = duas semanas; janela de 12 semanas; data local pelo fuso de cada atividade ([[decisoes/0003-fuso-da-atividade]]); semana-padrão vigente na segunda ([[decisoes/0011-linha-de-base-e-semana-padrao]]). Duração em minutos, distância em metros, carga em pontos e carga pela PSE em UA, **nunca somadas entre si**.

## Dados de entrada
`services/api/tests/fixtures/feedback_professor/`:

| Arquivo | O que traz |
|---|---|
| `exemplos.json` | 3 professores, 4 alunos, 15 feedbacks; cenários (desconectar pelos dois lados, revogar, termo velho, sem aceite, conta excluída, reconexão, limite exato, apagar, editar, outro professor, sem exemplos); cortes e cópias |
| `rascunho.json` | textos bons e ruins sobre pacotes do [[metricas/fatos-treino-oraculo]] (um sem check-in) e 13 caminhos |
| `botao_ia.json` | textos sem check-in e 21 caminhos (guardado em dia, cada motivo de desatualizado, falhas, limite, sem professor, não elegível, de outro atleta) |
| `resumos.json` | 6 períodos com valores à mão (R01 a R06), 8 casos de elegibilidade, tipos omitidos e textos de semana e quinzena |

O rascunho e o botão **não usam ferramentas** (só `completar`). As fixtures do chat do professor são outra coisa ([[metricas/chat-professor-oraculo]]; o ajuste delas é a #750).

## Como a implementação se liga
- Exemplos: o teste da API passa a própria montagem para `rodar_cenario(..., montar=...)`.
- Caminhos: os testes da API parametrizam pelos `caminhos`. Hoje só se confere a coerência deles e, nas falhas do provedor, o motivo no `Redator` real.
- Testes em `skip` até o módulo existir, com assinatura **proposta**: `checagens_rascunho.checar_texto(pacote, texto, exemplos)`, `checagens_periodo.checar_texto(pacote, texto)`, `checagens_feedback@7` e `fatos_treino@3`. Quem mudar a assinatura ou um código de motivo ajusta o teste no mesmo PR.
- O formato do `fatos_periodo@1` das fixtures (nomes de campo) é **proposta** para a #756; a ADR só nomeia os blocos.

## Referência
Regra própria do projeto, sem artigo: [[decisoes/0019-feedback-escrito-pelo-professor]]. Os tetos, as 8 palavras e os 3 tipos são números nossos.

## Código e teste
- Referência (só teste): `services/api/tests/explicacao/oraculo_feedback.py`
- Teste: `services/api/tests/explicacao/test_oraculo_feedback_professor.py` (valores esperados calculados à mão nas fixtures; ex.: R02 = 3 treinos, 155 min, 26.000 m, 130,0 pontos, 660 UA)

## Limitações e quando não usar
- **Não prova a API nem o modelo real.** Nenhuma chamada ao Groq foi feita; o ensaio curto da #757 pede o sim do Angelo na hora e fica para quando houver o pedido de verdade (#754 e #755).
- **Nome no começo da frase:** a heurística da `checagens_feedback` não pega ("Zefirina, vi o seu..."), e a fixture marca `lacuna_de_hoje` para ela. A `checagens_rascunho@1` pega, com as limitações de [[metricas/checagens-rascunho]].
- **Siglas CTL, ATL e TSB:** a mesma heurística as trata como nome próprio. Os textos bons de período não as usam; a #756 decide se entram nas siglas permitidas.
- **"Julgamento" no rascunho:** inclui o elogio sem fato (adendo 25 da ADR 0004); as fixtures não o cobram, quem cobra é `test_checagens_rascunho.py`.
- **Frase da dor no período com 1 treino:** a ADR só dá o plural; as fixtures usam 2.
- O teto de 14.000 caracteres do pedido e o corte dos exemplos mais antigos estão em `tests/servicos/test_rascunho_pedido.py`.
