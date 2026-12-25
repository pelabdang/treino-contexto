---
tipo: metrica
status: rascunho
dono: caio
atualizado: 2026-12-24
links: [[metricas/checagens-periodo]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[metricas/checagens-feedback]], [[metricas/feedback-professor-oraculo]], [[metricas/fatos-treino]], [[modulos/api]], [[modulos/camada-llm]]
---
# Checagens do rascunho do professor (`checagens_rascunho@4`)

> **Meta 21 (24/12):** a `checagens_rascunho` **não** usa o leitor de campos ([[metricas/forma-campos]]) e não tem `forma_sem_verbo`: segue na `@4` com a `checagens_periodo@6` e a `checagens_feedback@10` no resto do projeto. A versão que trocaria a frase fixa de `poucas_noites` pela leitura por campos (P7, #934, `@5`) foi **adiada para a meta seguinte**; o corpus de forma ([[metricas/checagens-feedback]]) já roda contra a `@4`.

## O que mede
Se o rascunho que a IA preparou para o professor pode ir à tela dele. **Treino** e, desde a #815, **semana e quinzena** (ramo de período, abaixo). Texto reprovado não sai da API nem é gravado. O texto que o **professor** escreve não passa por aqui: só o tamanho e o formato.

## Fórmula
Aprovado só se nenhum motivo aparecer. Usa as funções puras e as listas de [[metricas/checagens-feedback]]; mudar uma lista de lá sobe as duas versões.

| Regra | Códigos |
|---|---|
| Número só do pacote, com a unidade; nada por extenso | `numero_fora_do_pacote`, `numero_por_extenso`, `unidade_trocada` |
| Diagnóstico, culpa, promessa, causa, conselho (a lista já tem "treine"; o rascunho soma "treinem") | `linguagem_*` |
| Elogio só com fato (linha de base `ok`, alguma métrica `dentro`, nenhuma `fora`, sem o atalho dor) | `elogio_sem_fato` |
| Linha de sono, VFC ou FC de repouso: sem juízo nem causa; comparação só no sentido do estado e nenhuma em `aprendendo`; medida `sem_dado` não se cita; sem outros dias; sem outra medida na linha. **Não** exige "noite anterior" nem a frase do `aprendendo` | `linguagem_julgamento`, `linguagem_causa`, `recuperacao_forma`, `recuperacao_mistura`, `recuperacao_outro_dia`, `recuperacao_sem_pacote` |
| Clima e atalhos batem com o pacote | `clima_estado`, `atalho_nao_marcado`, `nome_fora_do_pacote` |
| Dor: frase opcional; se falar, só "Você registrou dor neste treino.", com o atalho marcado e sem parte do corpo | `dor_regra`, `dor_nao_marcada` |
| Sem check-in: nada de esforço, sensação (a térmica passa), PSE, UA, atalho, "nada a relatar" nem dor; "Sem check-in neste treino." vale uma vez. Soma a regra do feedback da IA ([[metricas/checagens-feedback]]), que também reprova o relato atribuído ao aluno ("Você marcou", "Você avaliou"), "cansativo" e "disposição" | `checkin_inexistente_citado` |
| Até 700 caracteres, sem Markdown nem emoji, linhas livres | `forma_vazio`, `forma_tamanho`, `forma_markdown`, `forma_emoji` |
| 8 palavras seguidas iguais a um exemplo do pedido (sem acento, maiúscula nem pontuação) | `copia_de_exemplo` |
| Nome próprio (abaixo) | `nome_fora_do_pacote` |

Liberados: primeira pessoa, "professor", "treinador" e exclamação.

**Nome próprio.** Reprova: maiúscula fora do começo de frase (a regra de sempre); palavra que **abre** a frase seguida de vírgula, fora de uma lista de aberturas comuns ("Hoje,", "No geral,"); palavra com maiúscula que um exemplo usa como nome próprio (no meio da frase; como vocativo; ou abrindo a frase seguida de "!", ":", travessão ou de um verbo, se não for palavra comum nem aparecer em minúscula nos exemplos ou no prompt), em qualquer posição do rascunho; e parte do nome do professor, do aluno do treino ou de um aluno visível a ele. Os nomes só são usados nesta conferência local: não vão ao provedor.

## Ramo de período (#815)
O pacote `fatos_periodo@1` leva `checar_texto` ao ramo de período; o treino não muda e **a versão fica `@1`** (nenhuma lista compartilhada mudou). As peças do período estão em `checagens_periodo.py` ([[metricas/checagens-periodo]]).
- **Tamanho:** até **1.000** caracteres (700 no treino), sem Markdown nem emoji, linhas livres (`forma_vazio`, `forma_tamanho`, `forma_markdown`, `forma_emoji`).
- **Igual ao treino:** número só do pacote e com a unidade, nada por extenso, diagnóstico, culpa, promessa, causa, conselho, `copia_de_exemplo` e `nome_fora_do_pacote` (nome de exemplo, vocativo, nome de aluno). Primeira pessoa, "professor" e exclamação liberados.
- **Só do período:** **sem elogio** (`elogio_sem_fato`, nunca sustentado); dor e atalhos lidos de `checkins.atalhos` (N é `checkins.atalhos.dor`): a frase "Você registrou dor em 1 treino." / "em N treinos." é **opcional**, uma vez, sem parte do corpo, e sem o atalho nenhuma menção; CTL, ATL e TSB **só com `forma.estado = ok`** (com `poucos_dias`, `sem_serie` ou sem o bloco, `nome_fora_do_pacote`), o TSB com o sinal do `tsb_texto` ("-" vale pelo "−"; senão `numero_fora_do_pacote`); "0 pontos" ou "0 UA" só se o pacote traz o zero; data (ISO ou dd/mm) reprova.
- Os exemplos do pedido podem trazer CTL, ATL e TSB: no ramo de período eles não contam como nome próprio de exemplo.
- Teste: `services/api/tests/explicacao/test_checagens_periodo.py` (seção do rascunho) e o `rascunho_boa` de cada texto de `resumos.json`.

## Dados de entrada
O pacote de fatos do treino ([[metricas/fatos-treino]]; sem check-in, com `checkin` e `carga_pse` em `sem_checkin`), o texto, os exemplos que foram no pedido e os nomes conhecidos.

## Referência
Regra própria do projeto, sem artigo: [[decisoes/0019-feedback-escrito-pelo-professor]], itens 2A e 7, e [[decisoes/0004-contrato-tela-evolucao]], adendo 25 (elogio). A lista de aberturas comuns e a regra do nome são nossas.

## Código e teste
- Código: `services/api/app/explicacao/checagens_rascunho.py`
- Testes: `services/api/tests/explicacao/test_checagens_rascunho.py` e `test_oraculo_feedback_professor.py` (textos bons e ruins sobre pacotes calculados à mão)

## Limitações e quando não usar
- **Nome que abre a frase sem vírgula**, que não é de aluno nem do professor e que nenhum exemplo usa como nome próprio, **passa** ("Fulano correu bem.").
- **Apelido desconhecido seguido de "!", ":" ou travessão** ("Fulana!", "Fulana:", "Fulana —"), fora dos nomes conhecidos e dos exemplos, também passa.
- **Exceção ao que a ADR 0019 promete:** o nome que veio de um exemplo ainda passa quando, no exemplo, ele só abre a frase seguido de outra coisa (verbo no presente fora da lista, como "Fulana corre", ou "Fulana no longo..."), ou quando é igual a uma palavra comum.
- O inverso: uma palavra comum fora da lista que abre a frase de um exemplo antes de um verbo, "!", ":" ou travessão é tratada como nome e reprova à toa no rascunho.
- A lista de aberturas é fechada: uma abertura comum fora dela, seguida de vírgula, reprova à toa e gasta a segunda tentativa.
- Um aluno cujo nome é também palavra comum faz a palavra reprovar quando escrita com maiúscula.
- A regra da recuperação vale por linha: sono e ritmo em frases diferentes da mesma linha reprovam.
- Cópia de 8 palavras não pega paráfrase. Elogio fora da lista ("gostei") passa.
- "Esforços" (os tiros detectados) também reprova no treino sem check-in.
- Comparação com a linha de base não é conferida: "Seu pace ficou fora do seu normal." passa mesmo com tudo `dentro` (a [[metricas/checagens-feedback]] também não confere).
- Promessa fora da lista fechada passa ("Na próxima você vai voar.").

**Outras frases que ainda passam** (revisão do Caio no #771). Pelas regras compartilhadas, valem também para o feedback da IA ([[metricas/checagens-feedback]]); o Caio trata à parte.
- **Recuperação, com o sono `abaixo`:** a inversão na linha seguinte ("Você dormiu 5 h 45 min." e, abaixo, "Isso ficou acima do seu normal."); "Você dormiu mais do que o habitual."; "Seu sono foi curto.".
- **Sem check-in, relato atribuído ao aluno:** "Você disse que foi tranquilo.", "Você achou o treino puxado.", "Você classificou como leve.", "Pelo seu relato, foi fácil.".
- **Conselho fora da lista:** "Corra mais leve amanhã.", "Faça um leve amanhã.", "Seria bom treinar leve.".

- Prova só em parte o modelo real. Meta 17 (14/12, #763, `openai/gpt-oss-120b`, só fixtures): 6 chamadas do rascunho de treino com o `@1`, **6 aprovadas, nenhum falso positivo visto**. Meta 18 (23/12, #828, mesmo modelo): **5 chamadas do `rascunho_prompt@2`** (semana 2, quinzena 2, treino 1), **4 aprovadas e 1 reprovada** (`numero_por_extenso`, quinzena); o treino com o `@2` passou (1 chamada). Pouco para concluir (1 chamada por caso, sem rascunho de dois passos). Contagens em [[modulos/camada-llm]], "Rodada com o provedor de verdade, Meta 17" e "Meta 18".

## Versão `@2` (23/12, #894): a recuperação do período
O ramo de **período** passa a usar a regra `checagens_periodo.recuperacao` (sono, VFC e FC de repouso do bloco `recuperacao` do `fatos_periodo@2`), a mesma da IA: sem o bloco ou com ele `sem_dado`, citar reprova; causa, julgamento e termo clínico, conselho, uma noite ou um dia, outra comparação, comentar a falta e outra medida na mesma frase reprovam; número e direção só os do pacote; `poucas_noites` só pela frase fixa; `aprendendo` diz que ainda não há o normal. Códigos novos `recuperacao_outra_comparacao` e `recuperacao_comenta_falta` (e `recuperacao_sem_aprendendo` agora também no ramo de período). O professor fala em primeira pessoa e a frase da dor segue opcional; o ramo de **treino** não muda. Detalhe das regras em [[metricas/checagens-periodo]]. O rascunho continua sem `forma_sem_verbo`.

## Versão `@3` (#916): depois da rodada da #901
O ramo de período usa as mudanças da `checagens_periodo@5` (#924: "FC repouso" como a FC de repouso e a frase de `poucas_noites` cortada, [[metricas/checagens-periodo]], "Versão `@5`") e da `checagens_periodo@4` ([[metricas/checagens-periodo]], "Versão `@4`"): "recuperação" como substantivo deixa de ser `linguagem_conselho` (e fora das frases das medidas não pode julgar nem aparecer sem medida), os rótulos "Sono:", "Forma:" e parecidos não são nome próprio, o ";" separa frases, e a frase de `poucas_noites` reescrita passa se disser só o `n`, o `total` e "sem comparação com o normal". O rascunho de período reprovou em 4 de 4 na rodada (3 `linguagem_conselho`, 2 `nome_fora_do_pacote`, 3 `recuperacao_forma`, 1 `recuperacao_mistura`, 1 `recuperacao_comenta_falta`); os textos candidatos que reproduzem os códigos estão em `tests/explicacao/test_checagens_recuperacao_916.py`. O ramo de treino não mudou.
