# Regressão da forma por campos (#935, Meta 21, P8)

Congela o comportamento de `checagens_feedback@11` e `checagens_periodo@7` (ADR 0013, adendo 7). Sem Groq, sem dado real, sem texto de IA: só os textos escritos à mão do [[metricas/checagens-feedback]] ("Corpus de forma") e mutações geradas por código.

## O que o teste afirma
Teste: `services/api/tests/explicacao/test_regressao_forma_935.py`. Gerador: `tests/explicacao/mutacoes_forma.py` (determinístico, sem sorteio nem relógio).
1. **Nenhum aprovado do corpus reprova** (50 casos).
2. **Os 17 casos resolvidos pela leitura por campos passam** (F1-01 a F1-06, F3-03, F3-04, F4-11, F5-15, F5-17, F6-10, F6-12, F7-01, F7-02, F7-06, F7-07) e **os 7 de lista fechada seguem `xfail` estrito** (F1-10, F7-03, F7-04, F7-05, F7-08, F7-09, F7-10; limitações aceitas, adendo 7 seção 7).
3. **Zero falsos aprovados novos nas mutações.** Cada aprovado vira mutantes que o pacote não sustenta; o conjunto dos que ainda passam tem de ser exatamente o de `fixtures/forma/mutacoes_aprovadas_conhecidas.json`.

## Mutações (1.774 mutantes dos 56 aprovados)
| Tipo | O que troca | Mutantes | Ainda aprovados hoje |
|---|---|---|---|
| número | soma 1 ao último dígito de cada número | 541 | 2 |
| direção | abaixo/acima, dentro/fora | 38 | 0 |
| unidade | bpm, UA, pontos, min, km, /km por outra | 259 | 41 |
| rótulo | troca o rótulo por outro (Sono, Carga, FC média...) | 36 | 2 |
| sufixo | acrescenta cauda a cada linha (", bem lento", " com o João"...) | 732 | 154 |
| prefixo | abre o texto com "Resumo: ", "Ontem, "... | 168 | 0 |
| **Total** | | **1.774** | **199** |

Os 199 são as limitações de hoje, congeladas (não são regressão): cauda em linha de frase pronta ou de ausência (a checagem de forma confere campos, não comenta o resto), "km" trocado por "mi" (unidade fora do pacote não é lista fechada de unidades de distância), número que existe em outro campo do pacote (a regra "número solto só precisa ser algum valor do pacote") e rótulo trocado no rascunho (`checagens_rascunho@4`, fora da P6). Nenhuma delas é nova da P6.

**#952 (`@11`/`@7`):** os 6 aprovados novos da família 9 somam 19 mutantes (cauda e "km" por "mi", como nas outras famílias); nenhum mutante de valor, de rótulo ou de abaixo/acima/dentro/fora passa (o gerador não troca "mais lento" por "mais rápido"; isso tem teste próprio em `test_checagens_melhor_pace_952.py` e `test_checagens_revisao_954.py`), e 2 de unidade do F4-11 passaram a reprovar (a lista encolheu).

**A conta (P6):** 173 mutantes aprovados em `@9`/`@5` e 182 agora. Os 63 que entram vêm só dos 17 casos que a P6 corrigiu (55 de sufixo e 8 de unidade), que antes eram falso reprovado e por isso não geravam mutante. Os 37 de unidade (km por mi) e os 2 de número são falso aprovado real que já existia; follow-up na #951, candidata da Meta 22.

## Como funciona o congelamento
- Mutante aprovado fora da lista: o teste falha e mostra `caso -> tipo:posição`. É falso aprovado novo; corrija a checagem, não a lista.
- Mutante da lista que passou a reprovar: o teste também falha (a lista tem de encolher de propósito, como o `xfail` estrito). Regerar: rodar o gerador sobre os aprovados e gravar as chaves `tipo:posição` ainda aprovadas em `mutacoes_aprovadas_conhecidas.json`, e atualizar as contagens acima.
- Mudar o gerador (tipos, pares, caudas) muda as posições: regerar a lista na mesma PR e conferir que o total de aprovados só caiu.

## Tabela de versões antigas x novas
A comparação com `@9`/`@5` está em [[metricas/checagens-feedback]] ("Corpus de forma"): 0 aprovados viraram reprovados; 17 reprovados viraram aprovados, todos previstos pelo adendo 7. Esta regressão não roda Groq nem muda prompt.
