---
tipo: meta
status: em-uso
dono: paulo
atualizado: 2026-12-25
links: [[produto/roadmap]], [[produto/roadmap-arquivo]], [[produto/meta-21-qa]], [[metricas/regressao-forma]], [[produto/metas/meta-20-recuperacao-nos-resumos]], [[metricas/checagens-feedback]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[metricas/linha-base]], [[metricas/recuperacao]], [[metricas/recuperacao-periodo]], [[metricas/atencao]], [[decisoes/0011-linha-de-base-e-semana-padrao]], [[decisoes/0013-feedback-automatico]], [[decisoes/0014-recuperacao-diaria]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[modulos/camada-llm]], [[metricas/forma-campos]], [[diario/2026-12-24]], [[diario/2026-12-25]]
---
# Meta 21: checagem de forma menos heurística e limites `|z|` (concluída com ressalvas em 25/12)

> **Situação em 25/12: concluída com ressalvas** (P12, #939). P1 a P6 e P8 a P10 fechadas (#928 a #933, #935 a #937), mais a #952
> achada na QA e corrigida no PR #954; #873 e #920 fechadas. **Adiadas, abertas:** a P7 (#934, recuperação do período por campos) e a
> P11 (#938, 3ª rodada no Groq, só com o sim do Angelo). **Aberta nova, fora do critério:** a #951 (unidade e número amarrados ao campo).
> Versões vigentes: `checagens_feedback@11`, `checagens_periodo@7`, `checagens_rascunho@4`, `forma_campos@2`, `linha_base@4`,
> `recuperacao@2`, `atencao@4`; prompts, pacotes e termo **sem mudança**; sem migração (`0024`). O resultado item a item está em
> "Resultado", no fim. O texto entre "Objetivo" e "PRECISA DO ANGELO" é o plano de 24/12, mantido como foi escrito; onde ele cita
> `checagens_periodo@7` e `checagens_rascunho@5` para a P7, leia "adiada" (a `@7` de hoje veio do #954, não da P7).
>
> Histórico: em 24/12 a meta era proposta (item 26 do roteiro); o Angelo disse "pode seguir" sem escolher e o Theo deu a largada.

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
**Concluída com ressalvas em 25/12** (P12, #939). Só dado sintético, sem Groq, sem texto de modelo, sem migração.

### O que foi entregue
- **P1 (#928, PR #941):** corpus de forma escrito à mão em `services/api/tests/explicacao/fixtures/forma/`, hoje **108 casos em 9 famílias**
  (56 aprovados, 52 reprovados; a família 9, "rótulos do intervalado", com 12 casos, entrou no PR #954). Antes da meta: 13 falsos
  reprovados e 11 falsos aprovados ([[metricas/checagens-feedback]], "Corpus de forma").
- **P2 (#929, PR #943):** adendo 7 da [[decisoes/0013-feedback-automatico]], leitura da forma por campos, aceito pelo Theo; sem dependência nova.
- **P3 (#930, PR #942):** mapa do impacto de subir `linha_base`, `recuperacao` e `atencao`, sem migração ([[metricas/linha-base]]).
- **P4 (#931, PR #944, fecha a #920):** folga de ponto flutuante `TOLERANCIA_Z` no limite: `linha_base@4`, `recuperacao@2`, `atencao@4`;
  os limites 2,5 e 2,0 **não mudaram** (adendo 4 da ADR 0011, adendo 2 da ADR 0014).
- **P5 (#932, PR #945):** leitor `forma_campos` ([[metricas/forma-campos]]), função pura; hoje `forma_campos@2`.
- **P6 (#933, PR #948, fecha a #873):** `checagens_feedback@10` e `checagens_periodo@6` com a forma lida por campos; códigos novos
  `forma_sobra_fora_dos_campos` e `forma_campo_nao_sustentado`.
- **P8 (#935, PR #950):** regressão sem Groq congelada ([[metricas/regressao-forma]]). No PR: 1.588 mutantes de 50 aprovados, 182 ainda
  aprovados (limitações congeladas). **Hoje, depois do #954:** 1.774 mutantes de 56 aprovados, **199** congelados em
  `fixtures/forma/mutacoes_aprovadas_conhecidas.json` (154 de sufixo, 41 de unidade, 2 de número, 2 de rótulo). O total subiu porque os 6
  aprovados novos da família 9 geram 19 mutantes de cauda e de "km" por "mi" (limitações já conhecidas); 2 de unidade do F4-11 saíram. Nenhum
  é falso aprovado novo de valor, direção ou rótulo.
- **P9 (#936, PR #953):** QA da Bia nos dois bancos ([[produto/meta-21-qa]]); `services/api/tests/test_e2e_meta21.py` com 54 testes; 9.372
  casos gerados de folga; 44 textos de QA escritos à mão. Achou a **#952**.
- **#952 (PR #954):** `forma_campos@2` com os rótulos "melhor pace" e "FC do melhor tiro" e os cinco tipos da semana-padrão; sobem
  **`checagens_feedback@11`** e **`checagens_periodo@7`**. Revisão da Duda com 68.039 textos mutados: nenhum texto original mudou; os 38
  aprovados que viraram reprovados são todos mutantes com conteúdo errado.
- **P10 (#937, PR #949):** notas, adendos e glossário, com `docs-ok`.
- **Fora da meta, no caminho:** os testes de evolução dependiam do relógio real e quebravam na virada do dia (#946, PR #947, corrigido).

### Critério de pronto, item a item
| Item | Onde | Resultado |
|---|---|---|
| Corpus com pelo menos 60 casos em 8 famílias; 0 falsos reprovados nas famílias de forma (1 a 6) | #928, #933, #952 | **Cumprido.** 108 casos em 9 famílias; **0 falsos reprovados em todas as famílias** (eram 13). `test_corpus_forma.py` |
| Nenhum falso aprovado novo (famílias 7 e 8, inclusive as mutações do #925) | #933, #935, #954 | **Cumprido, com ressalva.** Restam **7** falsos aprovados, todos de lista fechada e já existentes (eram 11), `xfail` estrito por decisão do Theo (adendo 7, seção 7). A família 8 fixou **12** casos do #925 (o plano falava em 17 mutações); 0 falsos aprovados nela. **Ressalva:** a regressão congela 199 mutantes que ainda passam; não são novos (já passavam na `@9`/`@5`), mas incluem falso aprovado real: "km" por "mi", número de outro campo, rótulo trocado no rascunho. Seguem na **#951** |
| 0 textos aprovados de hoje que viram reprovados, com a tabela no repositório | #935, #936, #952 | **Cumprido depois do #954.** A P8 passou; a QA achou **1** falso reprovado novo que o corpus não tinha ("O melhor pace foi 4:22/km..." do intervalado, aprovado na `@9`, reprovado na `@10`, #952), corrigido no PR #954 com teste próprio (`test_checagens_melhor_pace_952.py`) e a família 9. Tabelas em [[metricas/checagens-feedback]] e [[metricas/regressao-forma]] |
| Prompts sem mudança (`feedback_prompt@10`, `feedback_periodo_prompt@4`, `rascunho_prompt@4`) | todos | **Cumprido.** Nenhum arquivo de `services/api/app/llm/` mudou desde o início da meta (conferido com `git diff` neste PR) |
| Os 272 casos da #920 como na conta exata; caso exato no oráculo das quatro métricas; efeito da troca mapeado (P3) e visto na API (P9); sem migração | #930, #931, #936 | **Cumprido.** #920 fechada pela P4. Na QA: 9.372 casos gerados, **0 falsos aprovados e 0 falsos reprovados** (a `linha_base@3` sem folga erra 78 de 234, então o gerador acha o problema); o limite exato visto em quatro visões da API. O feedback gravado com a `linha_base@3` segue `pronto` com a `@4` (exceção consciente do mapa da #930). Última migração segue `0024` |
| e2e sem data fixa, verde no SQLite e no Postgres; nota de QA | #936 | **Cumprido, com ressalva.** `test_e2e_meta21.py` (54 testes) e os testes da Meta 21 no Postgres: `558 passed, 7 xfailed`; e2e das Metas 16, 18, 19 e 20 verdes no Postgres. **Ressalva:** o **provedor falso com os textos do corpus ponta a ponta** (aprovado chega ao app, reprovado vira "indisponível") **não** foi visto no e2e novo; só no nível da função e nos e2e das Metas 18 a 20 |
| Notas, adendos das ADRs 0011, 0013 e 0014 e glossário, `docs-ok` da Nina | #937 | **Cumprido.** PR #949, com `docs-ok`. Este PR acerta três números que ficaram para trás depois do #954 (o total de mutantes em [[metricas/checagens-feedback]], as versões em [[modulos/camada-llm]] e o [[00-inicio]]) |
| #873 e #920 fechadas | #933, #931 | **Cumprido.** As duas fechadas |
| P7 (#934), recuperação do período por campos | #934 | **Adiada, aberta.** A P6 já zerou os falsos reprovados do corpus sem ela, então o ganho medido hoje é **nulo**; ela seria soma e exige corpus novo de recuperação do período. A frase fixa de `poucas_noites` segue como na `@5`. Candidata da Meta 22 |
| Fora do critério: 3ª rodada no Groq (P11) | #938 | **Não feita, aberta.** Sem o sim do Angelo. A aprovação do texto do modelo real nas `checagens_feedback@11`, `checagens_periodo@7` e `checagens_rascunho@4` (e o #925 da Meta 20) segue **desconhecida** |

### Testes neste PR
No `main` `a9984c0`, Windows, SQLite, sem chave de provedor: os 7 arquivos da Meta 21 (`test_e2e_meta21`, `test_corpus_forma`,
`test_forma_campos`, `test_regressao_forma_935`, `test_checagens_forma_933`, `test_checagens_melhor_pace_952`,
`test_checagens_revisao_954`), `512 passed, 7 xfailed` em 19 s. Na QA (`a27dba6`) e no PR #954: API `4802 passed` com 1 falha conhecida.
**Falhas conhecidas do Windows**, não novas e fora desta meta: `test_zips_versionados_sao_os_do_gerador`, `permissao_0600` (worker),
`meta3::test_3`, `fixtures_clima`, `fixtures_garmin` e `fixtures_saude`.

### O que não foi verificado
- O texto do **modelo real** com as versões novas (P11 não rodou).
- O provedor falso com os textos do corpus de ponta a ponta (ver a tabela).
- A recuperação do período por campos (P7 adiada).
- Tela, celular, leitor de tela: nada desta meta muda tela.

### Achados e o que se aprendeu
- **A QA com texto novo acha o que o corpus não tem.** Os 108 casos e os 1.588 mutantes passavam e mesmo assim a `@10` reprovava um texto
  certo do intervalado (#952). Corpus escrito por quem fez a regra cobre o que essa pessoa imaginou; a Bia escrevendo textos próprios é parte
  do método, não redundância. Fica para as próximas metas de checagem: a QA traz textos próprios por tipo de treino.
- **Medir antes de fazer a issue seguinte.** A P7 deixou de ter ganho depois da P6; adiar foi possível porque o corpus dizia quanto cada
  passo resolvia. Vale manter "contagem antes e depois" como entrega de cada issue de checagem.
- **Congelar limitações deixa a dívida visível.** A lista de 199 mutantes mostra o tamanho do que falta (unidade, número de outro campo,
  rótulo no rascunho, cauda); daí a #951 com números, em vez de uma impressão.
- **Os números mudam depois da P10.** A correção da #952 entrou depois das notas e deixou três números velhos; o resultado da meta confere
  os números contra o último PR de código, como na Meta 20.
- **Relógio em teste:** o CI ficou vermelho na virada do dia por teste que usava a data real (#946); o critério "sem data fixa" vale também
  para "sem a data de hoje".

### Abertas ao fechar
- **#934** (P7) e **#938** (P11): abertas, candidatas da Meta 22.
- **#951** (nova, fora do critério): unidade km/mi e número amarrados ao campo; 37 de unidade e 2 de número na conta da P6 (41 e 2 na
  lista de hoje); a lacuna "mais rápido que o seu normal" sem número (achado da revisão do #954); elogio com fato no treino; rótulo trocado
  "Sono:" por "Carga:" no `rascunho@4`. Candidata da Meta 22.
- **#884** (Início com fonte grande), paralela, sem relação com esta meta.

### PRECISA DO ANGELO (ao fechar)
Item 27 do [[produto/roadmap]]: (a) escolher a Meta 22 entre as candidatas; (b) sim ou não para a 3ª rodada no Groq (P11, #938), que
validaria o #925 da Meta 20 e o #954 desta meta. Seguem também a consulta de LGPD (item 6), o reaceite do `termo@2` no banco de teste
(itens 10, 11 e 13) e o celular de verdade (item 1).
