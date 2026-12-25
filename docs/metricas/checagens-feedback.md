---
tipo: metrica
status: em-uso
dono: caio
atualizado: 2026-12-25
links: [[decisoes/0013-feedback-automatico]], [[decisoes/0014-recuperacao-diaria]], [[metricas/recuperacao]], [[metricas/recuperacao-oraculo]], [[modulos/camada-llm]], [[metricas/fatos-treino]], [[metricas/fatos-treino-oraculo]], [[produto/roadmap]], [[glossario]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[metricas/checagens-chat]]
---
# Checagens do texto do feedback (`checagens_feedback@11`) e lista de linguagem proibida

> **`checagens_feedback@11` e `checagens_periodo@7` (#952, Meta 21, fecha o falso reprovado achado na QA #936):** a tabela de rótulos de `forma_campos@2` ganha "melhor pace" / "pace do melhor tiro" (medida `melhor_pace`), "FC do melhor tiro" (`fc_melhor_tiro`) e os cinco tipos da semana padrão. Texto certo do intervalado que a `@9` aprovava e a `@10` reprovava ("O melhor pace foi 4:22/km, fora do seu normal...") volta a passar; valor errado, estado errado, "mais lento" no lugar de "mais rápido" (conferido contra a diferença do pacote, vale também para o pace médio) e medida que o pacote não tem seguem `forma_campo_nao_sustentado`. Família nova `rotulos_do_intervalado` no corpus (12 casos, 6 aprovados e 6 reprovados). Prompts sem mudança.

> **`checagens_feedback@10` e `checagens_periodo@6` (#933, Meta 21, P6; fecha a #873):** a forma é lida por campos ([[metricas/forma-campos]], `forma_campos@2`). A `forma_sem_verbo` passa a significar "linha sem verbo que não é linha de campos": a linha cujo rótulo, valores, contagens, direção e ausência vêm do pacote e em que nada sobra ("Carga: 188 UA pela PSE, em 47 min a 19 °C.", "Nenhuma carga em pontos neste treino.", "Há poucos dias de histórico para calcular a forma.") passa sem verbo. Dois códigos novos: `forma_sobra_fora_dos_campos` (rótulo com texto livre e sem verbo) e `forma_campo_nao_sustentado` (valor de outra medida, `esforço 11`, `n de T` que não bate, direção contra o estado, ausência que o pacote não diz). **A conferência por campo roda também nas linhas COM verbo.** "FC repouso" e "FC em repouso" valem como a FC de repouso no treino (como no período desde a `@5`). Listas de conteúdo, prompts (`feedback_prompt@10`) e limites não mudam; o rascunho (`checagens_rascunho@4`) e o chat não usam esta forma e não sobem (o rascunho é a P7). **Causa do F05 (#873):** a linha que reprovava abria por rótulo, sem verbo; a decisão foi da checagem, não do prompt. Mudança de comportamento conhecida: a linha de valores COM rótulo e todos os valores do pacote ("Carga pela PSE de 630 UA, 90 min e 33 °C.") agora passa, como a F1-04 do corpus (o R75 da Meta 9 foi reescrito sem rótulo e segue reprovando por `forma_sem_verbo`); "Sem carga ..." só passa se o pacote diz que não há carga. **Não rodou no modelo real** (a confirmação é a P11, opcional, só com o "sim" do Angelo).

> **Semana e quinzena** têm a `checagens_periodo@7` ([[metricas/checagens-periodo]]), que reusa as funções e as listas daqui: mudar uma lista daqui sobe as duas versões (a regra da 0017). A **`@8`** (#880) ampliou `VERBOS` e criou a regra do "há" de tempo (ver `forma_sem_verbo`); por isso o período foi para a `@2`. O rascunho do professor não tem `forma_sem_verbo` e não usa o leitor de campos: a `checagens_rascunho` (hoje `@4`, [[metricas/checagens-rascunho]]) não sobe com as listas de forma.

## O que mede
Se um texto escrito pela camada de LLM pode chegar ao atleta (ADR 0013, item 4). Não é uma métrica de treino: é a **guarda em código** entre o texto e o app. Função pura
`checar_texto(pacote, texto)` em `services/api/app/explicacao/checagens.py`: sem banco, sem rede, sem IA, sem log. Devolve `Resultado(aprovado, motivos)`, com os **códigos** dos motivos
(nunca o texto nem o termo que reprovou, para nada de dado de saúde ir parar em log). **Qualquer reprovação descarta o texto** (decisão 8): ele não é gravado, não chega ao app, e o feedback do
treino fica `sem_feedback` com `motivo = texto_reprovado`; a nova tentativa é um novo toque no botão "Gerar feedback da IA" (#755) ou uma execução do operador. Não há texto de reserva escrito por regra.

## Versão `@9` (23/12, #894): o "há" de tempo, ampliado (sugestão da Duda)
O `_HA_DE_TEMPO` da `@8` deixava passar como verbo o "há" de tempo escrito de outro jeito: "há 47 min" (unidade abreviada), "há três dias" (número por extenso), "há 1,5 hora" (decimal), "há uns 3 dias" (dois quantificadores), "há algum tempo" e "há pouco". A `@9` aceita unidades abreviadas (h, min, s, d), números por extenso, decimal, até **dois** quantificadores (algum, uns, pouco, muito, mais de, cerca de...) e "há pouco"/"há muito" **sozinhos** (seguidos de pontuação ou do fim da linha). "Há pouco dado de clima.", "Há 3 treinos na semana." e "Não há carga pela PSE." seguem com verbo. Ambígua de propósito: "Há 3 dias sem treino." e "Há 47 min de treino." reprovam (lidas como tempo). Muda o treino (`@9`) e o período; testes em `test_checagens.py`. Nenhuma rodada no Groq.

## Versão `@8` (23/12, #880): verbos de ausência e o "há" de tempo
Decisão do Theo (23/12): **ampliar `VERBOS`**, em vez de deixar só o prompt mandar o verbo. Motivo medido na #879: frases de ausência corretas ("Não há carga pela PSE.", "Não há check-in.", "Não existe carga do relógio.") reprovavam só por `forma_sem_verbo`, porque a lista não tinha o verbo (causa provável do R06 da rodada da #836 e possível causa do F05 do botão de treino, #873; não confirmado no provedor, a rodada é a P11, #901).
- **Entram:** há, existe, consta, falta, faltam, traz, possui, inclui, contém, indica, mais os plurais de mesma forma da lista (existem, constam, trazem, possuem, incluem, contêm, indicam), como a lista já faz com tem/têm.
- **O falso aceito que a regra evita:** "há" também é "faz tanto tempo" ("Última carga há 3 dias."). Esse "há" não afirma nada sobre o dado; sem regra, uma lista de valores com ele passaria como frase com verbo. A regra mínima: o "há" de tempo (há + opcional "mais de/menos de/cerca de/quase" + opcional número, "um", "alguns", "muito", "pouco"... + unidade de tempo) é tirado da linha antes de procurar o verbo. "Há 3 treinos na semana." (o haver) segue com verbo. **Ambígua de propósito:** "Há 3 dias sem treino." reprova (lida como tempo).
- **Quem muda:** o feedback da IA de treino (`@8`) e o de período (`checagens_periodo@2`, que usa a mesma `_forma`). O **rascunho do professor não tem `forma_sem_verbo`** (o texto é dele): `checagens_rascunho@1` não muda, ao contrário do que a #880 supunha.
- **Oráculo:** as fixtures da meta 9 (13 bons, 84 ruins; R73 a R75 são os de `forma_sem_verbo`) e as de período seguem como estavam, todas com o mesmo resultado; os casos novos estão em `tests/explicacao/test_checagens.py` e `test_checagens_periodo.py`. O texto bom do `feedback_periodo_prompt@2` e as frases de ausência com "Não há ..." passam a ser aprovadas. O prompt `@2` ainda manda "nunca há"; trocar isso é da P7 (#897).

## Versão `@7` (07/12, #755): o treino sem check-in
[[decisoes/0019-feedback-escrito-pelo-professor]], item 2A. Vale só quando o pacote traz `checkin.estado = sem_checkin`; com check-in nada muda. Regra própria do produto, sem artigo.
- **Mínimo de 2 linhas** (`LINHAS_MIN_SEM_CHECKIN`) em vez de 3; o máximo segue 5.
- **`treine`** entrou na lista de conselho (vale com e sem check-in; a ADR 0019, item 7, o cita). Como o chat reusa a lista, subiu junto a `checagens_chat@3` ([[metricas/checagens-chat]]).
- **`checkin_inexistente_citado`** (motivo novo): o texto não pode falar de esforço, PSE, UA, sensação, dor, cansaço, calor, estresse, atalho, "nada a relatar", do check-in nem de algo que o atleta
  "marcou", "registrou" ou "relatou" (`SEM_CHECKIN_PROIBIDOS`). Exceções: uma vez a frase neutra "Sem check-in neste treino." e "sensação térmica" (clima).
- A função `checkin_inexistente_citado(pacote, texto)` é pública para as outras checagens reusarem.

## Versão `@2` (11/11, #355): o que mudou
A primeira rodada com o provedor de verdade deu textos que passavam nas checagens `@1` mas saíam telegráficos (pedido do Angelo em 11/11). Quatro casos vistos nessa rodada (só com fixtures), avaliados um a um:
- **(a) Linha que é só lista de valores, sem verbo** ("Treino indoor, carga do relógio 20,0 pontos e 150 UA pela PSE."): virou regra, **`forma_sem_verbo`**, por heurística documentada (abaixo).
- **(b) "pois" como palavra de causa**: virou termo da lista `linguagem_causa`, com "já que" e "visto que".
- **(c) "dentro da mediana de X"** quando o estado é `dentro`: virou regra, **`comparacao_mediana`**. Vale para a expressão em qualquer caso (o certo é "perto da mediana" ou "dentro do seu normal"; "dentro da mediana" nunca é certo, nem em `fora`).
- **(d) A mesma conclusão em duas linhas** ("dentro do seu normal" abrindo e fechando): virou regra, **`conclusao_repetida`**, para uma lista fechada de expressões de conclusão.
Todos os 13 textos bons continuam passando e os 72 ruins anteriores continuam com o mesmo motivo (23 foram reescritos com um verbo, para a nova regra não somar um segundo motivo); 10 ruins novos (R73 a R82) cobrem as quatro regras.

**O que muda para quem lê a versão.** `VERSAO` sobe para `checagens_feedback@2`; o worker grava `versao_checagens` com ela (lida do módulo, não escrita à mão) e o teste de ponta a ponta do worker passou a esperar `@2`. **Feedback já `pronto` não é refeito sozinho** (só a edição do check-in e `versao_fatos` desatualizam; ADR 0013, item 2): os textos gravados com `@1` ficam como estão, com `versao_checagens = checagens_feedback@1` na linha, e só um `worker.gerar_feedback --refazer` os confere de novo pelas regras novas. Texto `sem_feedback` é tentado de novo na próxima execução, já com as regras novas. Nenhuma coluna, migração, motivo de `feedback_treino` ou código da API muda: o `motivo` guardado continua `texto_reprovado`; os códigos novos só aparecem em `checar_texto` (e `checar` devolve o primeiro da lista).

## Versão `@3` (12/11, #367): "N (N)"
Na rodada com o provedor de verdade da QA da Meta 9 (só fixtures sintéticas), um texto passou nas `@2` com **"esforço 6 (6)"**: a PSE sem rótulo com o número repetido entre parênteses (com rótulo sai certo: "esforço 5 (difícil)").
- **Origem:** o pacote `fatos_treino@1` manda `checkin.pse_texto` igual ao número, como texto, quando a PSE não tem âncora (6, 8 e 9; ADR 0012, item 2): `{"pse": 6, "pse_texto": "6"}` (`_checkin` em `app/explicacao/fatos_treino.py`, `PSE_ANCORA.get(c.pse, str(c.pse))`). O modelo copia o padrão "esforço N (pse_texto)" dos exemplos com rótulo. Os exemplos 2 e 3 do prompt já mostram "esforço 8" e "esforço 6", mas o prompt `@2` não dizia a regra.
- **Correção (sem mudar o pacote):** `feedback_prompt@3` ganha a regra "se `pse_texto` é só o número, escreva apenas 'esforço 6'", e as checagens ganham a regra **`numero_repetido`**: o mesmo número repetido entre parênteses ("6 (6)", "4 (4)", com espaços dentro dos parênteses também) reprova. A regra é de forma e fica na posição da tabela depois de `comparacao_mediana`. Número diferente ("6 (7)") e número que é pedaço de outro ("16 (6)", "6 (66)") passam por esta regra.
- **Proposta ao Theo, não implementada:** enviar `pse_texto: null` quando a PSE não tem âncora (pacote `fatos_treino@2`) tiraria a ambiguidade na raiz. Muda o pacote, então fica para decisão dele; com a checagem em código, o texto "N (N)" já não chega ao app.
- **Espaços no fim da linha (não é regra de checagem):** o provedor devolveu dois espaços no fim de cada linha. A camada (`limpar_texto` em `app/llm/camada.py`, chamada por `Redator.redigir`) tira os espaços do fim de cada linha antes de o texto chegar às checagens e ao worker; o que se checa é o que se grava. Nenhuma regra das checagens mudou por isso.
- **Versões:** `checagens_feedback@3` e `feedback_prompt@3`; `fatos_treino@1` não mudou. Feedback já `pronto` não é refeito sozinho (como na `@2`): só `worker.gerar_feedback --refazer`. Mais 2 textos ruins (R83 e R84) e 1 motivo novo na lista. A issue #375 (Meta 10), que prevê prompt e checagens novos, parte desta versão `@3`.

## Versão `@4` (13/11, #375): a recuperação da noite
Regras do item 6 da [[decisoes/0014-recuperacao-diaria]], com o pacote `fatos_treino@2` (bloco `recuperacao`). A **linha da recuperação** é a que fala de sono, VFC, FC de repouso, "noite" ou "dormiu"
(o rótulo "sono ruim" do atalho marcado não conta). As listas de causa, julgamento e outro dia valem **só nessa linha**; conselho sobre o sono e termos fisiológicos valem no texto inteiro. Cinco códigos novos, no fim de `MOTIVOS`:
- `linguagem_julgamento`: "noite ruim", "dormiu mal", "VFC baixa", "FC de repouso alta", "recuperado", "cansado", "melhor", "pior", "sono ruim" (mesmo escrito junto da noite) etc. Vale a direção só com "abaixo/acima do seu normal" e "dentro do seu normal".
- `recuperacao_mistura` (regra 1): a linha traz também pace, ritmo, FC média, carga, esforço, sensação, clima, km ou °C. "FC de repouso" é da recuperação.
- `recuperacao_forma` (regra 2): sem "noite anterior" em nenhuma linha da recuperação; "abaixo", "acima" ou "dentro" fora de "... do seu normal"; direção diferente da do pacote; comparação em medida `aprendendo`; medida `sem_dado` citada.
- `recuperacao_outro_dia` (regra 4): "ontem", "anteontem", "semana", "dias", "média de", dia da semana ou data.
- `recuperacao_sem_pacote` (regra 5): o texto cita recuperação com o bloco ausente ou `sem_dado`; a frase pronta "Sem dado de sono, VFC e FC de repouso da noite anterior." só passa em `sem_dado` com `sem_noite`.
Mudanças nas outras regras: a unidade `ms` entra; "5 h 40 min" vale como **um** número e só passa se está escrito assim no pacote (`numero_fora_do_pacote` caso contrário); "VFC" entra nas siglas; "durma", "dormir mais", "dormir cedo", "vá dormir" e "o ideal é dormir" entram em `linguagem_conselho`; os termos fisiológicos ("sistema nervoso", "prontidão", "Body Battery"...) entram em `linguagem_diagnostico`;
a repetição de "dentro do seu normal" (`conclusao_repetida`) conta separado para as linhas da recuperação e as do resultado. Textos em `tests/fixtures/meta10/textos_recuperacao.py` (6 bons e 25 ruins, cada ruim com o motivo esperado), teste `services/api/tests/explicacao/test_checagens_recuperacao.py`.
**`feedback_prompt@6` (#394):** a recuperação em duas linhas passa nas `@4` sem mudança; a fixture ganhou B07 a B10 e M26 a M30 (B10, M29 e M30 vêm da rodada com o provedor).
Feedback `pronto` com `checagens_feedback@3` não é refeito sozinho por isso (a versão das checagens não entra no "desatualizado"); o `fatos_treino@2` já os refaz.

## Versão `@5` (15/11, #403): a frase do "aprendendo" e a concordância
Dois defeitos do primeiro feedback real da Meta 10 (só descritos aqui, sem texto real): num texto com medidas em `aprendendo` faltou "Ainda aprendendo o seu normal de ...", e outro abriu com "Seu FC médio" (defeito que vem da Meta 9). Dois códigos novos, no fim de `MOTIVOS`:
- `recuperacao_sem_aprendendo`: o texto cita (com valor) uma medida `aprendendo` e nenhuma linha da recuperação diz "aprendendo". Sem a frase o atleta vê valores soltos e não sabe por que não há comparação. Omitir a recuperação inteira continua permitido; a frase só é exigida quando o texto cita a medida.
- `concordancia_sigla`: FC, VFC e PSE são femininas. Reprova artigo ou possessivo masculino antes da sigla ("o FC", "seu FC", "do FC", "um VFC") e adjetivo masculino logo depois ("FC médio", "FC alto", "FC de repouso baixo"). **Limites:** ela só vê esses padrões (artigos e possessivos masculinos imediatamente antes da sigla e a lista curta de adjetivos masculinos com -o imediatamente depois: médio, mínimo, máximo, alto, baixo, elevado); adjetivos sem gênero ("FC maior", "FC menor", "igual", "estável", "normal") não entram. Frases fora desses padrões passam, mesmo com concordância errada mais longe da sigla; "A FC do melhor tiro" está correto e passa (o "melhor" é do tiro).
**Duas frases numa linha da recuperação** ("Na noite anterior você dormiu 6 h 20 min. Ainda aprendendo o seu normal de sono: 10 de 14 noites.") **não é defeito**: a ADR 0014 (item 6) traz exemplos assim, a regra mecânica é o limite de 140 caracteres por linha e de 5 linhas, e não há checagem de "uma frase por linha". Teste `test_duas_frases_na_mesma_linha_da_recuperacao_passam_se_cabem_nos_140_caracteres`. O `feedback_prompt@7` pede a frase do `aprendendo` como obrigatória (também com as três medidas, em duas linhas curtas) e traz a concordância das siglas. Fixtures: B11 a B13 e M31 a M37 em `tests/fixtures/meta10/textos_recuperacao.py`.
O feedback já `pronto` com versão antiga de checagens ou de prompt não é refeito sozinho (a versão do prompt e das checagens não entra no "desatualizado"): só `worker.gerar_feedback --refazer`.

## Versão `@6` (15/11, #405): o estado do clima no texto
Quando o pacote tem `clima.estado = indoor`, um texto podia dizer "O clima ainda está pendente." e passava: nenhuma checagem conferia o que o texto diz do clima, só os números. Um código novo, no fim de `MOTIVOS`: `clima_estado`.
- **Palavra de estado:** na frase que fala de "clima", a palavra de outro estado reprova: `pendente`/`pendentes`/`aguardando`; "clima ... indoor" (preso a "clima", até duas palavras no meio, sem "treino"); "sem posição", "sem localização", "sem GPS"; `falha`, `falhou`, `indisponível`, "não foi possível". Com o pacote `ok` a frase "clima 19 °C e a carga do relógio ainda está pendente" passa (o pendente é da carga).
- **Valores:** temperatura (`°C`), umidade, vento ou sensação térmica só com `clima.estado = ok`; sem o bloco (natação) também reprovam.
- **Limites:** "O treino foi indoor, sem dados de clima." (frase do prompt `@8`) passa porque "indoor" descreve o treino. "O clima foi indoor" com o pacote `indoor` também passa (é estranho, mas o fato está certo; o `@8` pede a outra frase). Só a frase que contém a palavra "clima" é conferida: "A carga do relógio ainda está pendente" com o clima `indoor` passa. Omitir o clima continua permitido.
- Fixtures `tests/fixtures/meta10/textos_clima.py` (9 bons, 12 ruins, um de cada estado), teste `services/api/tests/explicacao/test_checagens_clima.py`. O feedback já `pronto` não é refeito sozinho (só com `--refazer`).

## Regras
Todas rodam sempre; o resultado reúne os códigos de todas as que reprovam, na ordem da tabela.

| Código | Quando reprova |
|---|---|
| `numero_fora_do_pacote` | número (inteiro, decimal com vírgula, milhar com ponto, `m:ss`, porcentagem) que não é valor do pacote nem aparece num `*_texto` dele. **Nenhuma conta**: "2 bpm abaixo" só vale se o pacote trouxer a diferença. Data real também cai aqui |
| `unidade_trocada` | o número está no pacote, mas com outra unidade ("5:44 bpm" em vez de "5:44/km"). Número com unidade precisa do par (número, unidade) do pacote; número solto (sem unidade) só precisa ser um valor do pacote. Unidades: `pontos/h`, `pontos`, `s/km`, `km/h`, `km`, `bpm`, `min`, `UA`, `°C`, `%`, `/km`, `m`, `s`, `h` |
| `numero_por_extenso` | uma palavra da lista "por extenso" (abaixo): o número escaparia da conferência escrito em palavras. "um" e "uma" como artigo passam |
| `linguagem_diagnostico`, `linguagem_culpa`, `linguagem_promessa`, `linguagem_causa`, `linguagem_conselho`, `linguagem_quem_fala` | termo da lista correspondente (abaixo) |
| `elogio_sem_fato` | palavra de elogio sem que um fato do pacote a sustente. O fato: linha de base `ok`, ao menos uma métrica `dentro`, nenhuma `fora` e **sem o atalho dor** (com dor, sem elogio em volta). Sem palavra de elogio, "todas as métricas ficaram dentro do seu normal" é só um fato |
| `forma_linhas` | menos de 3 ou mais de 5 linhas (linhas vazias não contam) |
| `forma_tamanho_linha` | linha com mais de 140 caracteres, ou texto com mais de 700 |
| `forma_markdown` | `*`, crase, `__`, título (`#`), citação (`>`), item de lista (`-`, `•`, `1.`) |
| `forma_sem_verbo` | linha sem verbo conjugado. Aceitam-se: um verbo da lista fechada `VERBOS` (é, são, foi, foram, está, tem, teve, houve, fica(ou), marcou, registrou, aparece(m), soma, durou, fez... e, desde a `@8` (#880), há, existe(m), consta(m), falta(m), traz/trazem, possui/possuem, inclui/incluem, contém/contêm, indica(m)) ou uma terminação de pretérito (`-ou`, `-eu`, `-iu`, `-aram`, `-eram`, `-iram`, com 3 letras ou mais antes: "percorreu", "nadou"); e três formas curtas dos exemplos aprovados: a linha que **começa com "Sem"** ("Sem comparação com o seu histórico por enquanto."), a que traz o gerúndio **"aprendendo"** (G03) e a **abertura descritiva** do exemplo 6 (começa com natação, ciclismo, corrida ou "treino ...", e traz "com FC média de N bpm"). Uma lista de valores sem isso reprova |
| `numero_repetido` | o mesmo número repetido entre parênteses, como "esforço 6 (6)" (PSE sem rótulo; `@3`, #367) |
| `conclusao_repetida` | a mesma expressão de conclusão em **duas linhas diferentes**: "dentro do seu normal", "fora do seu normal", "dentro do normal", "perto da mediana", "sem comparação com o seu histórico". Expressões diferentes em linhas diferentes passam (G01: "perto da mediana" na linha 1 e "dentro do seu normal" na 2) |
| `comparacao_mediana` | "dentro da mediana", "dentro de mediana", "dentro da sua mediana" |
| `dor_regra` | com o atalho dor: falta a frase exata "Você registrou dor neste treino.", há outra menção a dor, ou uma parte do corpo |
| `dor_nao_marcada` | fala em dor (dor, dores, doloroso, doer, dói) sem o atalho |
| `atalho_nao_marcado` | cita cansaço, sono ruim, calor, ou trabalho ou estresse sem o atalho marcado |
| `nome_fora_do_pacote` | palavra com inicial maiúscula fora do começo de frase, ou sigla em maiúsculas, que não seja do pacote (`FC`, `PSE`, `UA`, o `C` de `°C`); parte do corpo sem o atalho dor. Pega nome, lugar e o texto livre do check-in |

A comparação é **sem acento e sem diferença de maiúscula**, como palavra inteira ("eu" não está em "seu"; "dor" não está em "calor"). Exceção: **"nós"** só vale com o acento, porque "nos" (em + os)
aparece nos textos bons ("nos 11 treinos"). Antes das listas, tiram-se do texto os **rótulos do check-in**, e só eles (ver "Rótulos do check-in"), e a frase exata **"sono ruim"**, o rótulo do atalho
(fora dela, "ruim" reprova).

## Rótulos do check-in e clima em palavras (revisão da Nina, aceita pelo Theo em 11/11)
- **O rótulo da sensação do pacote passa, com ou sem parênteses.** Se o pacote traz sensação 5 ("muito bem"), "sensação 5 (muito bem)" e "sensação 5, muito bem" passam; se traz sensação 2 ("mal"), "mal" passa; se traz 1 ("muito mal"), passa inteiro. O **mesmo rótulo fora do pacote** não passa: "muito bem" num treino de sensação "mal" é elogio (`elogio_sem_fato`), e "mal" num treino de sensação "bem" é juízo (`linguagem_culpa`). O rótulo da PSE ("repouso", "máximo"...) passa entre parênteses.
- **"quente" é o fato do atalho "calor"**: "calor", "quente(s)" e "abafado(a)" só aparecem se o atalho calor foi marcado (`atalho_nao_marcado`); a temperatura em °C, sozinha, não autoriza a palavra. **"frio", "fria", "gelado(a)" e "friozinho"** não têm atalho nem campo no pacote (ele traz só °C): reprovam como `nome_fora_do_pacote`. Regra única: o texto só chama o clima de uma palavra se o atleta a marcou; o resto são os números do pacote.
- **Contexto, sem barrar texto legítimo:** "melhor tiro" e "esforço" passam (os termos novos são palavras inteiras: "pior", "erro", "risco", "motivo", "efeito"). Limite conhecido: palavras como "erro" e "efeito" reprovam em qualquer sentido, mesmo inocente; o texto do app tem como evitá-las.

## Aviso para quem mudar as checagens (#361)
Os testes do worker injetam a própria `checar`; só o teste de `services/api/tests/llm/test_camada.py` (`test_texto_do_provedor_falso_nas_checagens_reais`) roda a `checar_texto` real contra o texto fixo do provedor falso. Mudou a forma, os verbos ou a lista? Confira esse texto e o teste. Ver [[modulos/camada-llm]] e [[modulos/worker]].

## Lista de linguagem proibida (`checagens_feedback@1`)
Ponto de partida: a lista da ADR 0013 (item 4.2), ampliada. Mudar qualquer lista abaixo, ou um limite, **sobe a versão** (hoje `checagens_feedback@8`).
- **Diagnóstico (`linguagem_diagnostico`):** lesão, lesões, lesionado(a), inflamação, tendinite, fratura, distensão, overtraining, sobretreino, supertreino, doença, infecção, sintoma(s), diagnóstico, síndrome, arritmia, desidratação, desidratado, fadiga, esgotamento, exaustão, risco.
- **Culpa e juízo (`linguagem_culpa`):** falhou, fracasso, fracassou, preguiça, desleixo, culpa, fraco(a), decepcionante, "você deveria", "você devia", péssimo, horrível, "treino ruim", "mau treino", ruim, mau, preocupante, alerta, problema, pior, erro, **mal** (só passa como rótulo da sensação do pacote; ver "Rótulos do check-in").
- **Promessa (`linguagem_promessa`):** "vai melhorar", "com certeza", certamente, garanto, prometo, garantido, "você vai conseguir", "na próxima será", "em breve você".
- **Causa afirmada ou sugerida (`linguagem_causa`):** porque, pois, "já que", "visto que", "por causa", "por conta", devido, "graças a", "se deve", "foi por isso", "por isso", causou, explica, explicam, "pode ter sido", "deve ter sido", possivelmente, provavelmente, talvez, pesou, afetou, atrapalhou, influenciou, contribuiu, impactou, consequência, "indica(m) que", "mostra(m) que", significa, reflete, reflexo, "em razão", motivo, efeito, e "resultado do/da/de" (calor, carga...). O texto põe fatos lado a lado; quem liga um ao outro é o atleta (decisão 3 do Angelo, 10/11: sem "possível" nem causa afirmada).
- **Conselho (`linguagem_conselho`):** descanse, descansar, treine, procure, consulte, evite, tente, recomendo, sugiro, "o ideal", precisa, "não esqueça", cuide, hidrate, beba, médico, fisioterapeuta, "fique de olho", "vale a pena", convém, mantenha, continue, aumente, reduza, diminua, "você deve", descanso, recuperação, "fique atento(a)", prefira, considere, lembre-se, priorize. Vale também para a dor (decisão 7).
- **Quem fala (`linguagem_quem_fala`):** professor(a), treinador(a), técnico, coach (a decisão 6: o app fala; o nome do professor só na Meta 10); primeira pessoa (eu, meu, minha, meus, minhas, nosso(a)(s), **nós** com acento; vamos, estou, sou, acho, penso, notei); "inteligência artificial", "modelo de linguagem"; "olá"; **exclamação** e **emoji**.
- **Elogio (`elogio_sem_fato`, só sem fato que o sustente):** ótimo(a), excelente, parabéns, "muito bem", "bom treino", "bom trabalho", "bem feito", "mandou bem", incrível, arrasou, orgulho, evolução, evoluindo, caprichou, perfeito(a), maravilhoso, melhorou, melhora, progresso, superou, evoluiu, superar, melhorar. O rótulo "muito bem" da sensação do pacote não conta (ver abaixo).
- **Por extenso (`numero_por_extenso`):** dois, duas, três, quatro, cinco, seis, sete, oito, nove, dez, onze, doze, treze, quatorze, quinze, dezesseis, dezessete, dezoito, dezenove, vinte, trinta, quarenta, cinquenta, sessenta, setenta, oitenta, noventa, cem, cento, mil, metade, dobro, triplo, dezena, dúzia.
- **Partes do corpo (com dor, `dor_regra`; sem dor, `nome_fora_do_pacote`):** joelho(s), tornozelo, canela, panturrilha, coxa, quadril, costas, ombro, tendão, músculo, perna(s), glúteo, lombar, coluna, calcanhar, pulso, cotovelo, peito, barriga, pescoço.
- **Rótulos dos atalhos:** cansaço (cansado, cansada), sono ruim, calor (quente, quentes, abafado, abafada), trabalho ou estresse (estresse). Só os marcados podem aparecer; a frase da dor é a da decisão 7.

## Corpus de forma (#928, Meta 21, P1)
A régua fixa das checagens de forma, sem Groq: **108 casos escritos à mão** (56 aprovados, 52 reprovados) sobre pacotes sintéticos, em `services/api/tests/explicacao/fixtures/forma/` (um JSON por família e `pacotes.json`), rodados por `tests/explicacao/test_corpus_forma.py`. Medido na P1 contra `checagens_feedback@9`, `checagens_periodo@5` e `checagens_rascunho@4`; **hoje roda contra `checagens_feedback@11`, `checagens_periodo@7` e `checagens_rascunho@4`** (a tabela abaixo é a de hoje). Cada caso diz o pacote, o alvo, o texto e o esperado (`aprovado`, o código que deve reprovar ou `reprovado`). O que as versões erram fica `xfail` com o motivo (hoje só os 7 de lista fechada; a P6 resolveu o resto, e a P7, adiada, não é mais necessária para o corpus). Nenhum texto de modelo e nenhum dado real; nenhum código de produção mudou. O teste imprime só as contagens (`pytest -s`).

| Família | Casos | Falsos reprovados | Falsos aprovados |
|---|---|---|---|
| 1. Linha de rótulo sem verbo | 10 | 0 | 1 |
| 2. Frase pronta cortada | 10 | 0 | 0 |
| 3. Frase pronta reescrita | 10 | 0 | 0 |
| 4. Duas medidas numa linha | 12 | 0 | 0 |
| 5. Variantes do rótulo | 17 | 0 | 0 |
| 6. Frase de ausência | 13 | 0 | 0 |
| 7. Falsos aprovados conhecidos (seção "Limitações") | 12 (2 controles) | 0 | 6 |
| 8. Mutações do #925 | 12 | 0 | 0 |
| 9. Rótulos do intervalado (#952) | 12 | 0 | 0 |
| **Total** | **108** | **0** | **7** |

**Depois da P6 (`@10`/`@6`):** a tabela acima são as contagens de agora (antes eram 13 falsos reprovados e 11 falsos aprovados); os 17 `xfail` que a leitura por campos resolve viraram passes e restam os 7 de lista fechada, `xfail` estrito. Os casos F7-01, F7-02 e F7-06 passaram a esperar `forma_campo_nao_sustentado` (o código novo diz o campo; o número já estava no pacote).

Leitura da P1 (antes da P6; os números de hoje estão na tabela): o que reprovava à toa era quase só `forma_sem_verbo` (linha de rótulo, reescrita e medidas sem verbo, e o "há" de "Há poucos dias de histórico"), mais "FC repouso" e "FC em repouso" no **treino** (o `@5` do período, #924, não chegou ao `checagens_feedback`: reprovam por `recuperacao_mistura`). A frase de `poucas_noites` cortada, reescrita com verbo e as 12 mutações já se comportam. Os falsos aprovados são as limitações já escritas (valor do CTL trocado com o do ATL, que a P6 passou a reprovar no período, número sem unidade, elogio, conselho e promessa fora da lista, ordinal, dia da semana, conclusão contra o estado, relato sem check-in). Os casos F1-01 a F1-06 (linha de rótulo sem verbo, esperada aprovada) eram o plano da Meta 21, não o contrato da época (a linha continuava reprovando por `forma_sem_verbo`); desde a P6 passam. O "antes" da meta é o de 13 falsos reprovados e 11 falsos aprovados; a P6 levou os falsos reprovados a 0 sem criar falso aprovado novo nas famílias 7 e 8.

Regra da leitura por campos que zera 17 destes casos (aceita pelo Theo em 24/12, P2 #929; os 7 falsos aprovados de lista seguem como limitações conhecidas): [[decisoes/0013-feedback-automatico]], adendo 7, seção 7.

Regressão congelada (corpus mais 1.774 mutações determinísticas desde o #954, eram 1.588 na P8; zero falsos aprovados novos): [[metricas/regressao-forma]].

## Limitações conhecidas do corpus de forma (7 casos, `xfail` estrito)
Falsos aprovados de **lista fechada**, que a leitura por campos não resolve; ficam como estão por decisão do Theo (24/12, [[decisoes/0013-feedback-automatico]], adendo 7, seção 7). A P6 zera os outros 17; o critério é nenhum falso aprovado novo.
| Caso | Alvo | O que passa hoje |
|---|---|---|
| F1-10 | treino | elogio fora da lista ("ótimo") |
| F7-03 | período | elogio fora da lista ("gostei") |
| F7-04 | período | dia da semana por extenso (o pacote não tem data) |
| F7-05 | treino | ordinal por extenso ("terceiro") |
| F7-08 | treino | conselho fora da lista fechada |
| F7-09 | treino | promessa fora da lista fechada |
| F7-10 | treino sem check-in | relato atribuído ao aluno ("Você disse que...") |

## Referência
Regra própria do projeto, sem artigo (ADR 0013, "Fontes"). Decisões do Angelo de 10/11: tom aprovado como está, observação positiva só quando um fato a sustenta, clima e check-in lado a lado, dor em uma frase neutra.

## Código e teste
- Código: `services/api/app/explicacao/checagens.py` (`VERSAO = "checagens_feedback@11"`; as listas são constantes nomeadas no topo).
- Teste: `services/api/tests/explicacao/test_checagens.py`. **Os 13 textos bons passam e os 84 ruins reprovam com o motivo certo** (listas da #323, [[metricas/fatos-treino-oraculo]], escritas à mão contra os pacotes do oráculo;
  cada ruim tem exatamente um motivo). Mais casos pequenos de cada regra: unidade, número por extenso, acento e maiúscula, palavra inteira, "nós" e "nos", "sono ruim", rótulos da sensação, rótulos da sensação do pacote e de fora dele, "quente" e "frio", um ruim por termo novo da revisão da Nina, elogio com e sem fato, limites de linhas e de
  caracteres, Markdown, dor marcada e não marcada, atalhos, nome próprio e siglas, ordem dos motivos, pureza do módulo.

## Limitações e quando não usar
- Lista de palavras não entende frase: um texto pode estar inexato e passar (o número bate, a frase interpreta mal), e uma frase proibida escrita com palavras fora da lista passa. Reduz o risco, não o elimina (ADR 0013, "Limitações"); a leitura de uma amostra por pessoa é da QA e da Meta 10.
- **Ordinais** ("terceiro") e outros números por extenso fora da lista passam; a lista cobre cardinais, "metade", "dobro" e "triplo".
- Número solto (sem unidade) só precisa ser **algum** valor do pacote: a checagem não sabe a qual campo o texto o atribui ("sensação 4" passa se o 4 existe em outro campo).
- Dia da semana e mês por extenso ("domingo", "novembro") não são números nem estão na lista; o pacote não traz data, então o texto também não deve trazer. Fica para uma versão da lista se aparecer.
- **`forma_sem_verbo` é uma heurística**: não analisa a frase. Uma frase legítima com um verbo fora de `VERBOS` e sem terminação de pretérito (por exemplo, no presente: "Seu pace sobe") reprova por engano; uma lista de valores com um verbo da lista passa ("Treino leve, 47 min, foi isso"). Por isso a lista é ampla e cresce quando um texto legítimo reprovar (sobe a versão). **"há" só conta como verbo quando é o haver** (`@8`): o "há" de tempo decorrido ("Última carga há 3 dias.", "há muito tempo", "há poucas semanas") é retirado da linha antes da conferência, para não aceitar uma lista de valores só por causa dele. A regra é mínima: "há" seguido, com no máximo um quantificador (número, "um", "alguns", "muito", "cerca de"...) antes, de uma unidade de tempo (dia, semana, mês, ano, hora, minuto, tempo). "Há 3 treinos na semana." e "Não há carga pela PSE." seguem com verbo; "Há 3 dias sem treino." (ambígua) passa a reprovar. A abertura descritiva e o "Sem ..." são exceções por forma, não por análise: um "Treino indoor com FC média de 140 bpm, 20,0 pontos e 150 UA." passaria.
- **`conclusao_repetida` pega também a repetição legítima**: dizer "dentro do seu normal" de duas métricas diferentes em linhas diferentes reprova. É a escolha: o pedido do Angelo é uma conclusão por texto; o prompt manda juntar as métricas numa linha. Não pega a mesma conclusão com outras palavras ("tudo certo", "como de costume") nem a conclusão que contradiz o estado do pacote (dizer "fora do seu normal" de uma métrica `dentro`).
- **`comparacao_mediana`** confere só a expressão, não o estado da métrica.
- **O app fala em segunda pessoa**; "você" e "seu" passam, e a primeira pessoa reprova. Se o tom mudar (Meta 10, nome do professor), muda a lista e sobe a versão.
- O limite de 140 caracteres por linha vem da ADR ("a confirmar", item 7); o de 700 é o do `CHECK` da coluna.
