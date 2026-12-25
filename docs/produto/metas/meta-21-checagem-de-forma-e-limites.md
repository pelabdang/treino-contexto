---
tipo: meta
status: em-andamento
dono: paulo
atualizado: 2026-12-24
links: [[produto/roadmap]], [[produto/roadmap-arquivo]], [[produto/metas/meta-20-recuperacao-nos-resumos]], [[metricas/checagens-feedback]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[metricas/linha-base]], [[metricas/recuperacao]], [[metricas/recuperacao-periodo]], [[metricas/atencao]], [[decisoes/0011-linha-de-base-e-semana-padrao]], [[decisoes/0013-feedback-automatico]], [[decisoes/0014-recuperacao-diaria]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[modulos/camada-llm]], [[metricas/forma-campos]], [[diario/2026-12-24]]
---
# Meta 21: checagem de forma menos heurística e limites `|z|` (EM ANDAMENTO)

> **Situação em 24/12 (Nina, P10, #937):** P1 a P6 no `main` (corpus, adendo 7, mapa, folga `|z|`, leitor, forma por campos). **A P7 (#934) foi ADIADA para a meta seguinte** (a #937 não depende mais dela): ficam sem versão nova a `checagens_periodo@7` e a `checagens_rascunho@5` do plano; vigentes `checagens_feedback@10`, `checagens_periodo@6`, `checagens_rascunho@4`, `forma_campos@1`, `linha_base@4`, `recuperacao@2`, `atencao@4`. Falta P8, P9, P12 (P11 opcional). Onde o texto abaixo fala da P7, leia "adiada".

> **Situação em 24/12: proposta, aguarda o ok do Angelo** (item 26 de "PRECISA DO ANGELO" no [[produto/roadmap]]). O Angelo disse
> "pode seguir" sem escolher; o Theo pediu o plano da candidata que **não muda produto, termo, prompt nem dado**. Issues abertas com label
> `meta-21` (#927 a #939); o Theo dá a largada. As outras candidatas (resumo mensal, gráfico da carga) seguem no roteiro.

## Objetivo
As checagens do texto da IA deixam de depender de frase fixa palavra por palavra e de lista de verbos para a **forma**: a linha é lida
como **campos** (rótulo, medida, valor, contagem, direção, comparação) conferidos contra o pacote. O modelo que reescreve, corta ou junta
a frase pronta com as mesmas informações deixa de reprovar, e o que sobra fora dos campos segue reprovando. Junto, os limites `|z|` da
`linha_base`, da `recuperacao` e da `atencao` passam a obedecer à regra na conta exata (a mesma folga do #917).

## Por que agora
- As duas rodadas da Meta 20 (4 de 12; 6 de 11) reprovaram por **forma**, não por conteúdo; cada correção foi um remendo palavra por
  palavra (`checagens_periodo@4` e `@5`) e a `@5` nunca rodou no modelo ([[produto/metas/meta-20-recuperacao-nos-resumos]], "Achados").
- O F05 do botão de treino (#873) reprova por uma linha que começa com rótulo; a lista de verbos (#880) não cobre.
- #920: 272 casos sintéticos em que `z` sai 2,4999... e o estado sai `dentro` quando a conta exata dá `fora`.

## Entrega visível
- **Corpus de forma** escrito à mão (P1), com as contagens de falsos reprovados e falsos aprovados por família, antes e depois.
- **Adendo da ADR 0013** com a leitura por campos (P2), aceito pelo Theo.
- **Leitor de campos** puro (P5) e as checagens novas: `checagens_feedback@10` (indicativa, com a `checagens_periodo` subindo junto,
  P6); as versões seguintes de `checagens_periodo` e `checagens_rascunho` para a recuperação (P7) ficam para a meta seguinte. Os números reais são os próximos
  livres no `main`.
- **`linha_base@4`, `recuperacao@2`** e, se mudar, `atencao@4`, com o caso exato no oráculo (P4), sem mudar os limites.
- Regressão sem Groq (P8), QA nos dois bancos (P9), notas (P10).

## Critério de pronto
- Corpus com pelo menos 60 casos em 8 famílias; **0 falsos reprovados** nas famílias de forma (rótulo sem verbo, frase cortada,
  reescrita, medidas juntas, variantes de rótulo, ausência) e **nenhum falso aprovado novo** (famílias 7 e 8, inclusive as 17 mutações
  do #925);
- **0 textos aprovados de hoje que viram reprovados** (oráculos, `resumos.json`, fixtures das Metas 17 a 20, frases que os prompts mandam),
  com a tabela de contagens no repositório;
- prompts **sem mudança** (`feedback_prompt@10`, `feedback_periodo_prompt@4`, `rascunho_prompt@4`);
- os 272 casos da #920 classificados como na conta exata; caso exato no oráculo das quatro métricas; o efeito da troca de versão no que já
  está gravado mapeado (P3) e visto na API (P9); **sem migração**;
- e2e sem data fixa, verde no SQLite e no Postgres; nota de QA;
- notas, adendos das ADRs 0011, 0013 e 0014 e glossário atualizados, `docs-ok` da Nina;
- #873 e #920 fechadas.
- **Fora do critério:** a 3ª rodada no Groq (P11), opcional, só com o sim do Angelo na hora.

## Issues e ordem
Label `meta-21`; cada uma até 1 dia.

| Proposta | Issue | O quê | Dono | Depende de |
|---|---|---|---|---|
| P0 | (item 26) | Ok do Angelo ao tema | Angelo | (aguarda) |
| plano | #927 | Este plano, o roteiro e as issues | paulo | (nenhuma) |
| P1 | #928 | Corpus de forma escrito à mão e contagens das versões de hoje | caio-ciencia (revisão da Duda) | (nenhuma) |
| P2 | #929 | Adendo da ADR 0013: leitura da forma por campos, sem dependência nova | caio-ciencia (aceite do Theo) | #928 |
| P3 | #930 | Mapa do impacto de subir `linha_base` e `recuperacao` (#920), sem migração | duda-dados | (nenhuma) |
| P4 | #931 | Folga de ponto flutuante no limite `|z|`: `linha_base@4`, `recuperacao@2`, `atencao`; oráculos com o caso exato; fecha a #920 | duda-dados (revisão do Caio; adendos aceitos pelo Theo) | #930 |
| P5 | #932 | Leitor de campos, função pura, ainda sem ligar | caio-ciencia | #928, #929 |
| P6 | #933 | `forma_sem_verbo` pela leitura por campos; F05; fecha a #873 | caio-ciencia (revisão da Duda) | #932 |
| P7 | #934 | **ADIADA para a meta seguinte.** Recuperação do período pela leitura por campos, no lugar da frase fixa | caio-ciencia (revisão da Duda) | #932, #933 |
| P8 | #935 | Regressão sem Groq: aprovado de hoje segue aprovado | duda-dados | #933, #934 |
| P9 | #936 | QA: e2e SQLite e Postgres, limite exato na API, provedor falso com o corpus | bia-qa | #931, #935 |
| P10 | #937 | Notas, adendos, glossário, `docs-ok` | nina-docs | #931 (a #934 foi adiada) |
| P11 | #938 | **Opcional:** 3ª rodada no Groq, até 12 chamadas, só contagens | Theo com caio-ciencia | #935 e **o sim do Angelo na hora** |
| P12 | #939 | Resultado e roteiro | paulo | #936, #937 |

**Ordem e estimativa (cerca de 5 dias úteis):**
- Dia 1: Caio P1; Duda P3. Dia 2: Caio P2 (manhã) e começa a P5; Duda P4.
- Dia 3: Caio P5 e P6. Dia 4: Caio P7. Dia 5: Duda P8; Bia P9 (a parte dos limites pode começar no dia 3, com a P4 no `main`); Nina P10.
- Dia 6, se der: P12 (e a P11, se houver o sim).
- **Caminho crítico:** a trilha do Caio (P1, P2, P5, P6, P7). Se apertar, a P7 é a que pode ficar para a meta seguinte: a P6 sozinha já
  fecha a #873 e entrega o leitor; o rascunho segue com a `@4` de hoje.

## Regras da meta
- **Nada usa o Groq**, exceto a P11, opcional, com o sim do Angelo na hora; a meta fecha sem ela.
- **Nada muda no produto, no termo nem nos prompts.** Se uma checagem nova exigir prompt novo, parar e avisar o Theo (os prompts de
  período estão a 2 e 11 caracteres do teto de 4.000).
- **Sem migração e sem mudança no modelo de dados.** Se a P3 achar que a troca de versão pede coluna, parar: ADR e aprovação do Theo.
- **Sem dependência nova** (biblioteca de linguagem, modelo baixado): se o Caio achar que precisa, vira alternativa no adendo e decisão do
  Theo; se pedir conta ou serviço pago, "PRECISA DO ANGELO".
- **Nenhum dado real** e nenhum texto gerado por modelo em fixture, issue, PR ou nota: o corpus é escrito à mão.
- A folga do `|z|` **não muda o limite** (2,5 da `linha_base@3`, decisão do Angelo de 17/11; 2,0 da recuperação): faz a conta obedecer à
  regra aprovada. Por isso não vai ao Angelo.

## O que fica de fora
- **Resumo mensal:** pede uma frase nova no `termo@2` (decisão do Angelo). Segue candidata.
- **Gráfico da carga** e a #884: segue candidata (rafa-app com a Lia).
- Mudança de prompt; `fatos_periodo@3` com a frase pronta no pacote (alternativa não adotada na `@4`); mudança de limite, piso ou janela
  da linha de base; janela por tipo raro; `--reconferir`; teto de tentativas; tela do atleta com o "da IA" que cita a recuperação.
- Celular, consulta de LGPD e passos locais do Angelo (itens 1, 6, 10, 11, 13 e 17).

## Riscos
- **Falso aprovado:** ler por campos é mais permissivo na forma. A defesa é a regra "nada sobra fora dos campos", as famílias 7 e 8 do
  corpus e a regressão da P8.
- **Sem confirmação no modelo:** sem a P11, não se sabe quanto o modelo real passa a aprovar; a ressalva fica registrada como na Meta 20.
- **Troca de versão da `linha_base`:** pode deixar textos já gravados `desatualizado`; a P3 mede antes, com dado sintético.
- **Trilha do Caio:** cinco issues em sequência; ver "Caminho crítico".

## PRECISA DO ANGELO
- **Item 26 (a):** ok ao tema desta meta (ou outra escolha). Sem o ok, o Theo decide se larga a P1 e a P3, que não mudam código de produção.
- **Item 26 (b):** sim para a 3ª rodada no Groq (P11), na hora. Um sim só confirma a Meta 20 e esta.

## Resultado
(a preencher no fechamento, P12)
