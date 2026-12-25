---
tipo: metrica
status: em-uso
dono: caio
atualizado: 2026-12-24
links: [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0013-feedback-automatico]], [[metricas/checagens-feedback]], [[metricas/checagens-rascunho]], [[metricas/fatos-periodo]], [[metricas/feedback-professor-oraculo]], [[modulos/camada-llm]], [[produto/roadmap]], [[glossario]]
---
# Checagens do texto da IA de semana e quinzena (`checagens_periodo@6`)

> **`@6` (#933, Meta 21, P6):** sobe junto com a `checagens_feedback@10` (a forma é compartilhada, regra da 0017) e só por isso: a `forma_sem_verbo` passa a ser a linha sem verbo que não é linha de campos ([[metricas/forma-campos]]), com os dois códigos novos `forma_sobra_fora_dos_campos` e `forma_campo_nao_sustentado`. A conferência por campo (valor, contagem, direção, ausência, `semana N`) roda em toda linha com rótulo; **CTL e ATL trocados passam a reprovar** (era limitação da `@5`). A exceção `_LINHA_DE_RECUPERACAO` e a frase fixa de `poucas_noites` (inteira ou cortada) ficam como estavam: a P7 (#934), que as trocaria pela leitura por campos (`checagens_periodo@7`), foi **adiada para a meta seguinte**. O rascunho segue na `checagens_rascunho@4`. Ver [[metricas/checagens-feedback]].

> **`@3` (#894, 23/12): a recuperação do período** (sono, VFC e FC de repouso do bloco `recuperacao` do `fatos_periodo@2`, [[metricas/fatos-periodo]]). Função `checagens_periodo.recuperacao`, também usada pelo ramo de período da `checagens_rascunho@2`. Só as frases que falam das três medidas são tocadas:
>
> | Regra (adendo 3 da ADR 0019, seção 4) | Código |
> |---|---|
> | Causa ("explica", "reflexo de", "consequência", "por causa"...) | `linguagem_causa` |
> | Conselho ("durma mais", "reduza", "priorize"...), em qualquer parte do texto | `linguagem_conselho` |
> | Julgamento e termo clínico ("recuperação ruim", "preocupante", "ideal", "insuficiente", "saudável", "fadiga", "estresse", "doença", "overtraining"; "abaixo" e "acima" são só direção) | `linguagem_julgamento` (e `linguagem_diagnostico`) |
> | Uma noite só ou um dia ("na noite anterior", "ontem", "na quarta", "numa noite", "dormiu", data) | `recuperacao_outro_dia` |
> | Outra comparação ("semana passada", "em relação a", "melhorou", "subiu"...) | `recuperacao_outra_comparacao` (novo) |
> | Número ou direção que o pacote não traz: valor, normal e diferença são os `*_texto` **da própria medida**, a contagem de noites é `n` ou `total`, direção só "abaixo/acima/dentro do normal" e igual ao estado; `dentro` com `aprendendo` ou `poucas_noites` reprova | `numero_fora_do_pacote`, `recuperacao_forma`, `recuperacao_mistura` (medida trocada, outra medida ou carga na mesma frase) |
> | Citar medida `sem_dado` (ou a recuperação sem o bloco) | `recuperacao_sem_pacote` |
> | Comentar a falta ("dormiu pouco", "não usou o relógio", "como só houve 3 noites"); `poucas_noites` só pela frase fixa "Sono: 3 de 7 noites com dado nesta semana; sem comparação com o normal." | `recuperacao_comenta_falta` (novo), `recuperacao_forma` |
> | `aprendendo` citada sem dizer que ainda não há o normal | `recuperacao_sem_aprendendo` |
>
> A linha da recuperação no formato do adendo ("Sono: 7 h 3 min por noite (...), dentro do normal de 7 h 15 min.") não reprova por `forma_sem_verbo`; qualquer outra linha sem verbo, sim. Listas e códigos são escolhas nossas, sem artigo; os textos bons e ruins da seção 4 estão em `tests/explicacao/test_checagens_periodo_recuperacao.py`. Com a `checagens_feedback@9` o "há" de tempo cobre unidades abreviadas, números por extenso e quantificadores (sugestão da Duda; ver [[metricas/checagens-feedback]]). **Limite:** a checagem é por lista de palavras e não entende a frase; uma conclusão sobre a falta ou uma causa com palavras fora das listas passa. A regra de verbo exime a linha inteira que começa com "Sono:", "VFC:" ou "FC de repouso:". **Rodou no Groq em 23/12 (#901, contagens abaixo e em [[modulos/camada-llm]]).**

> **`@2` (#880, 23/12):** a `forma_sem_verbo` reconhece "há", "existe", "consta", "falta", "faltam", "traz", "possui", "inclui", "contém" e "indica" (e os plurais) como verbos, e o "há" de tempo ("há 3 dias") não conta. Vem da `checagens_feedback@8` ([[metricas/checagens-feedback]], "Versão `@8`"); o resto das regras é o da `@1`. **O que a #894 (P5, as sete regras de recuperação do adendo 3) herda:** a `@2` já está tomada por esta mudança, então a #894 deve subir para `checagens_periodo@3` (e a `checagens_rascunho@2`, que esta mudança não tocou, fica para ela); o roteiro da Meta 20 chama as duas de `@2` e precisa ser lido assim. Frases de ausência como "Não há carga pela PSE." não precisam mais de prompt que mande o verbo.

## O que mede
Se o texto que a IA escreveu sobre uma **semana ou quinzena fechada** pode chegar ao atleta (ADR 0019, item 7; adendo 25 da ADR 0004, "Regras da ciência"). Não é uma métrica de treino: é a **guarda em código** entre o texto e o app,
a mesma ideia da [[metricas/checagens-feedback]]. Função pura `checar_texto(pacote, texto)` em `services/api/app/explicacao/checagens_periodo.py`: sem banco, sem rede, sem IA, sem log. Devolve `Resultado(aprovado, motivos)` com só os **códigos**
dos motivos (nunca o texto nem o termo). Texto reprovado não é gravado nem chega ao app. O rascunho do professor usa as mesmas peças no ramo de período da [[metricas/checagens-rascunho]]. Issue #815.

## Fórmula
Aprovado só se nenhum motivo aparecer. **Reusa** as funções e as listas da `checagens_feedback` (mudar uma lista de lá sobe as duas versões, a regra da 0017; a #815 não mudou nenhuma, então a `checagens_feedback@7` e a `checagens_rascunho@1` ficaram; a #880 ampliou `VERBOS` e subiu a `checagens_feedback@8` e esta `@2`, e o rascunho segue `@1`, pois não tem `forma_sem_verbo`):

| Regra | Códigos |
|---|---|
| Número só do pacote [[metricas/fatos-periodo]], com a unidade; nada por extenso; **nenhuma data** (ISO ou dd/mm) | `numero_fora_do_pacote`, `numero_por_extenso`, `unidade_trocada` |
| Diagnóstico, culpa, promessa, causa, conselho, quem fala (as listas da `checagens_feedback`; "fadiga" segue reprovando) | `linguagem_*` |
| **Sem elogio**, com ou sem fato (o pacote de período não traz fato que sustente um) | `elogio_sem_fato` |
| **Forma:** 3 a 6 linhas, até 140 caracteres cada, até **900** no total (treino: 3 a 5, 700); sem Markdown; linha com verbo; sem conclusão nem número repetido | `forma_linhas`, `forma_tamanho_linha`, `forma_markdown`, `forma_sem_verbo`, `conclusao_repetida`, `comparacao_mediana`, `numero_repetido` |
| **Dor:** N é `checkins.atalhos.dor`. Com N, a frase "Você registrou dor em 1 treino." (N = 1) ou "em N treinos." é **obrigatória**, uma vez, sem parte do corpo e sem conselho; sem o atalho, nenhuma menção. Só se cita atalho marcado em `checkins.atalhos` | `dor_regra`, `dor_nao_marcada`, `atalho_nao_marcado`, `nome_fora_do_pacote` |
| **CTL, ATL e TSB:** só com `forma.estado = ok`; com `poucos_dias`, `sem_serie` ou sem o bloco `forma`, reprovam, em qualquer caixa | `nome_fora_do_pacote` |
| **TSB com o sinal:** o número depois da sigla TSB é o `tsb_texto` com o sinal (o "-" vale pelo "−"; zero é "0,0", sem sinal) ou o "N acima/abaixo" do `diferenca_tsb_texto`; sem sinal, com o sinal trocado ou outro valor reprova | `numero_fora_do_pacote` |
| **Ausência não é zero:** "0 pontos" e "0 UA" só passam se o pacote traz esse zero medido; carga `null` não vira zero | `numero_fora_do_pacote` |
| Sono, VFC e FC de repouso (o pacote não traz recuperação), clima (o pacote não traz), nome próprio | `recuperacao_sem_pacote`, `clima_estado`, `nome_fora_do_pacote` |

As siglas CTL, ATL e TSB são uma **lista local** (`checagens_periodo.SIGLAS_DA_FORMA`, como o `_trocar_siglas` do chat): `checagens.SIGLAS_PERMITIDAS` **não muda**. Com a forma `ok` elas saem da conferência de nome próprio; fora do `ok` ficam e reprovam.

**Ramo de período do rascunho** (`checagens_rascunho`): até 1.000 caracteres, sem Markdown nem emoji, primeira pessoa liberada, frase da dor opcional, o resto como no treino (cópia de exemplo, nome de exemplo). Ver [[metricas/checagens-rascunho]].

**Sobre os 900 caracteres:** seis linhas de até 140 somam no máximo 845 com as quebras, então o teto só pega, na prática, o texto com linhas em branco a mais; vale pelo total do texto, como o adendo 25 manda.

## Dados de entrada
O pacote `fatos_periodo@1` ([[metricas/fatos-periodo]]; `checkins.atalhos` para dor e atalhos, `forma` para as siglas e o TSB) e o texto.

## Referência
Regra própria do projeto, sem artigo: [[decisoes/0019-feedback-escrito-pelo-professor]], item 7, e [[decisoes/0004-contrato-tela-evolucao]], adendo 25 ("Regras da ciência"). Os tetos (3 a 6 linhas, 140, 900) e a lista de siglas são números e escolhas nossas.

## Versão `@4` (#916): o que a rodada da #901 mostrou
A rodada no Groq da #901 (23/12, contagens em [[modulos/camada-llm]]) aprovou 4 de 12; o que reprovava era a **forma** e algumas listas, não as regras de conteúdo. Sem chamar o provedor, textos candidatos escritos à mão (bons e ruins, `tests/explicacao/test_checagens_recuperacao_916.py`) reproduziram os códigos e mostraram o que era falso reprovado. Mudanças, todas conferidas em memória:
- **Linhas do botão:** o teto é **6 mais o número de medidas do bloco** `recuperacao` (3 a 9). Escolha: a recuperação **não** vai numa linha só porque três medidas com valor, normal e diferença passam dos 140 caracteres de uma linha; uma linha por medida é também o que o prompt manda. O teto de 140 por linha e de 900 no total fica. Sem o bloco, o teto continua 6.
- **`poucas_noites` reescrita:** além da frase pronta palavra por palavra, passa a frase com **uma só medida** (a que está em `poucas_noites`), "N de T noites" com o `n` e o `total` do pacote, "sem comparação com o normal", nenhum outro número e nenhuma direção (abaixo, acima, dentro). Valor, comparação, causa, julgamento e comentário sobre a falta continuam reprovando. A frase pronta continua valendo; a diferença é que o modelo que a reescreve com as mesmas informações deixa de reprovar. Alternativa não adotada: entregar a frase pronta no pacote (`frase_texto`) exigiria `fatos_periodo@3`, nova lista fechada de campos (adendo 3, seção 1) e a mudança de todos os testes do pacote; a checagem menos frágil já cobre o caso.
- **"recuperação" não é conselho no período:** a lista de conselho do feedback de treino traz "recuperacao" e "descanso" (onde significa "foque na recuperação"); no período o substantivo sozinho, que o texto de sono, VFC e FC de repouso usa, reprovava como `linguagem_conselho`. Agora só o verbo de conselho reprova ("priorize", "recomendo", "descanse"). Em troca, "recuperação" **fora das frases das medidas** não pode julgar ("boa recuperação", "bem recuperado": `linguagem_julgamento`) nem aparecer sem medida no pacote (`recuperacao_sem_pacote`). A lista de `checagens_feedback` **não mudou** (`@9`).
- **Rótulo com maiúscula:** "Sono", "Recuperação", "Forma", "Carga", "Treino(s)", "Semana(s)", "Quinzena", "Dor" e "Check-in(s)" passam a valer como palavra comum para a regra de nome próprio (maiúscula fora de começo de frase): "...26,00 km; Sono: ..." reprovava como `nome_fora_do_pacote`. Nome de pessoa e de lugar continuam reprovando.
- **O ";" separa a medida do treino:** o que vem depois de ";" e fala de sono, VFC ou FC de repouso vira frase própria quando o trecho antes dele não fala (uma medida dita depois de ";" no mesmo trecho do treino reprovava como `recuperacao_mistura`). O ";" que continua a mesma medida não separa ("...; sem comparação com o normal"; "...; não usou o relógio" segue reprovando como `recuperacao_comenta_falta`).
- **Contagem de noites:** "3 de 7 noites" confere os **dois** números com `n` e `total` (antes só o último: "3 de 7" passava para uma medida com 5 de 7).
- **Não mudou:** número fora do pacote, número por extenso (a causa é o prompt: "2 treinos, não dois"), `forma_sem_verbo` (na `@4` a linha de rótulo sem verbo continua reprovando, como deve; o prompt manda verbo. Desde a `@6` só reprova a que sobra fora dos campos), conselho, elogio, dor. Limite: não vi o texto que o modelo escreveu na rodada; as causas são as que os textos candidatos reproduzem, não as que o modelo confirmou. A nova rodada (outro "sim" do Angelo) confirma.

## Segunda rodada no Groq (24/12, #916): `checagens_periodo@4` e `checagens_rascunho@3`
11 chamadas, 6 aprovadas e 5 reprovadas; detalhe em [[modulos/camada-llm]], "Segunda rodada com o provedor de verdade, Meta 20". **Botão: 4 de 4 aprovadas** (antes 1 de 4). **Rascunho:** 1 de 4 na primeira chamada (antes 0 de 4), 2 de 4 com a nova tentativa. Reprovou só `recuperacao_forma` 5 e `recuperacao_mistura` 1; os códigos que a #916 atacou (`linguagem_conselho`, `nome_fora_do_pacote`, `forma_linhas`, `numero_por_extenso`, `forma_sem_verbo`) não reprovaram. As 5 reprovações são de duas causas lidas na memória do processo: a frase pronta de `poucas_noites` cortada antes de "; sem comparação com o normal" (4 respostas) e o rótulo "FC repouso" sem o "de" (1 resposta, e uma aprovada que o escapou: lacuna da checagem, não corrigida). Propostas na nota do módulo.

## Versão `@5` (#924): o que a segunda rodada da #923 mostrou
Sem chamar o provedor; textos escritos à mão em `tests/explicacao/test_checagens_fc_repouso_924.py`. Dois achados, dois ajustes pequenos:
- **"FC repouso" é a FC de repouso:** o rótulo sem "de" (e "FC em repouso") não era lido como a medida, então a frase escapava da conferência de número e direção. Agora a regra da recuperação (e a exceção de `forma_sem_verbo` da linha de rótulo) lê "FC repouso", "FC em repouso" e "FC de repouso", em qualquer caixa e com mais de um espaço, como a mesma medida: a leitura certa passa, número errado (`numero_fora_do_pacote`), direção errada (inclusive a da VFC dita na FC de repouso, `recuperacao_forma`), valor de outra medida e medida fora do pacote reprovam como antes. "FC média" ou "FC" sozinha não é tocada. A regra de nome próprio do texto inteiro não mudou (uma variante em maiúsculas no meio da frase, como "FC REPOUSO", segue reprovando por ela).
- **`poucas_noites` cortada:** além da frase pronta inteira e da reescrita da `@4`, passa a frase **cortada antes do "; sem comparação com o normal"**, e só ela: "Sono: 3 de 7 noites com dado nesta semana." (ou "quinzena"), igual palavra por palavra à frase pronta sem a segunda parte, com `n` e `total` do pacote. Qualquer valor, direção, comparação, comentário, causa, julgamento, outro número ou outra medida a mais cai nas regras de sempre (teste de mutação com 17 variações reprovadas). Vale uma vez por medida, a inteira ou a cortada. Escolha: o menor ajuste seguro; o prompt não mudou (os dois prompts de período estão perto do teto de 4.000 caracteres) e o "; sem comparação" segue sendo o que o prompt manda.
- **Rascunho:** `checagens_rascunho@4` (usa a mesma função `recuperacao`).

## Código e teste
- Código: `services/api/app/explicacao/checagens_periodo.py` (e o ramo de período em `checagens_rascunho.py`)
- **Quem as usa no botão do atleta (#821):** `services/api/app/servicos/feedback_ia_periodo.py` (`pedir`): `checagens_periodo.checar_texto` sobre o texto do provedor, mais o teto de 900 caracteres do `CHECK` da tabela; reprovou, uma nova tentativa só com os códigos; reprovou de novo, `sem_feedback` com `texto_reprovado` e nada gravado. O prompt do botão (`feedback_periodo_prompt@2`) manda as frases que estas checagens aceitam; teste em `services/api/tests/servicos/test_feedback_ia_periodo.py`, com o oráculo `resumos.json` (a `ia_boa` de TP02 a TP08 aprova e os `ruins` disparam a nova tentativa). Nota: [[modulos/camada-llm]].
- Teste: `services/api/tests/explicacao/test_checagens_periodo.py` (textos sintéticos bons e ruins por código: elogio, dor ausente, dor com parte do corpo, N errado, CTL com `poucos_dias`, TSB sem sinal, TSB negativo, 7 linhas, 901 caracteres) e, sobre as fixtures, `test_oraculo_feedback_professor.py` (`test_checagens_periodo` e `test_checagens_periodo_forma_e_tsb_com_sinal`, antes em `skip`; textos `ia_boa` e `ruins` de TP02, TP03, TP04, TP07 e TP08)

## Rodada no Groq com a recuperação (#901, 23/12, `checagens_periodo@3` e `checagens_rascunho@2`)
Só contagens, pacotes sintéticos, sem nova tentativa, detalhe em [[modulos/camada-llm]], "Rodada com o provedor de verdade, Meta 20". **12 chamadas** (teto), **4 aprovadas, 8 reprovadas**; nenhum 429, erro ou resposta vazia; entrada 33.180 tokens, saída 5.164, 3,20 caracteres por token; pacote de 852 a 1.343 caracteres (teto 3.500), pedido de 4.837 a 5.821 nos resumos (teto 14.000), prompts de 3.975 e 3.998 (teto 4.000).
- **Botão (`feedback_periodo_prompt@3`, 4 chamadas):** 1 aprovada. Reprovadas: `forma_linhas` 2 (7 linhas; o teto é 6), `recuperacao_forma` 2, `forma_sem_verbo` 1, `numero_por_extenso` 1.
- **Rascunho (`rascunho_prompt@3`, 4 chamadas):** 0 aprovadas. Reprovadas: `recuperacao_forma` 3, `linguagem_conselho` 3, `nome_fora_do_pacote` 2, `recuperacao_comenta_falta` 1, `recuperacao_mistura` 1.
- **F05 do botão de treino (4 chamadas):** 3 aprovadas; 1 `forma_sem_verbo`.
- **Nunca disparou:** `linguagem_causa`, `linguagem_julgamento`, `recuperacao_outro_dia`, `recuperacao_outra_comparacao`, `recuperacao_sem_pacote`, `numero_fora_do_pacote`, `dor_*` (as regras mais caras da P5 não foram quebradas). O que reprova é a **forma** (frase pronta de `poucas_noites` e de `aprendendo`, número de linhas) e o **conselho** no rascunho. Causas prováveis e propostas (sem aplicar) em [[modulos/camada-llm]]; o texto não foi lido depois da rodada, então são hipóteses.

## Limitações e quando não usar
- **Valor trocado entre as siglas:** desde a `@6` o CTL escrito com o valor do ATL (e vice-versa) **reprova** (`forma_campo_nao_sustentado`; antes passava). O TSB é conferido pelo sinal e pelo número, e só quando o número vem logo depois da sigla (até 30 caracteres, sem outro número no meio).
- **Elogio fora da lista** ("gostei") passa. A lista é a da `checagens_feedback`.
- **Conta nova no texto** (somar duas semanas, "caiu 75,0") é pega só quando o resultado não está no pacote; o número que por acaso existe no pacote passa.
- **Número sem unidade** que existe em qualquer lugar do pacote passa ("2" de `semanas` vale para qualquer "2").
- **Data por extenso** ("dia 18 de fevereiro") passa pelo número só se o número não estiver no pacote; dia da semana ("no domingo") passa, porque a forma é do domingo.
- **Frase de ausência (#880):** a regra de verbo é heurística; "Não há ..." passa e "Há 3 dias sem treino." (lida como tempo) reprova. A confirmação no modelo real foi a rodada da P11 (#901, 23/12): o F05 do botão de treino teve 1 `forma_sem_verbo` em 4 chamadas (antes, 2 em 4), numa linha de rótulo, não numa frase com "há".
- **Modelo real no botão (#836, 23/12):** 8 chamadas no Groq com o `feedback_periodo_prompt@1` e pacotes sintéticos (7 pacotes): 6 aprovadas, 2 reprovadas, as duas `forma_sem_verbo` no mesmo pacote (R06, a nova tentativa não corrigiu). Nenhum outro código disparou. A amostra é pequena; contagens em [[modulos/camada-llm]], "Rodada com o provedor de verdade, botão de período". O **rascunho do professor** de período teve 4 chamadas em 23/12 (#828: 3 aprovadas, 1 `numero_por_extenso`). **`feedback_periodo_prompt@2` (#878) NÃO foi rodado no Groq** (nova rodada pede novo "sim" do Angelo); só o provedor falso e o teste de que as frases novas passam. Medido: "Não há ..." reprova por `forma_sem_verbo` porque "há" não está em `checagens.VERBOS`; a proposta de ampliar a lista fica com o Theo (ver [[modulos/camada-llm]]).
- **Com a API de pé** ([[produto/meta-18-como-rodar]], passo 11): o provedor falso devolve um texto fixo de 3 linhas que passa nas checagens de período (a frase da dor é opcional), então o `texto_reprovado` **não** aparece no guia; só nos testes.
