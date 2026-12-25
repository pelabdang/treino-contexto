---
tipo: metrica
status: em-uso
dono: caio
atualizado: 2026-12-24
links: [[decisoes/0013-feedback-automatico]], [[metricas/checagens-feedback]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[produto/metas/meta-21-checagem-de-forma-e-limites]], [[glossario]]
---
# Leitor de campos da forma (`forma_campos@2`) (#932, Meta 21, P5)

**Ligado na P6 (#933):** `checagens_feedback@11` e `checagens_periodo@7` usam o leitor (`forma_sem_verbo` por campos e a conferência de campo em toda linha com rótulo); `checagens_rascunho@4` e o chat não o usam. Dos 24 `xfail` do corpus, 17 viraram passes e ficam os 7 de lista fechada. Na P5 o leitor nasceu desligado. Desenho: adendo 7 da [[decisoes/0013-feedback-automatico]]. Regra própria do projeto, sem artigo.

## O que é
`services/api/app/explicacao/forma_campos.py`: função pura `ler_linha(pacote, linha)` (e `ler_texto`, uma leitura por linha). Só `re`, `unicodedata` e `dataclasses`; sem banco, rede, log nem dependência nova. A leitura devolve:

| Campo da `Leitura` | O que é |
|---|---|
| `campos` | os campos reconhecidos, em ordem: `rotulo`, `valor`, `contagem`, `direcao`, `comparacao`, `ausencia`, `periodo` ("nesta semana/quinzena") e `parentese` (o texto de "esforço 4 (um pouco difícil)"). Cada um traz a medida do grupo, o trecho escrito, a posição e `sustentado` (`True`, `False` ou `None` quando não há o que conferir) |
| `sobra` | as palavras de conteúdo fora dos campos e do conectivo (lista fechada), como escritas |
| `motivos` | zero, um ou os dois códigos novos abaixo |
| `tem_rotulo`, `tem_verbo` | informativos; `tem_verbo` repete as exceções que a checagem de hoje aceita sem verbo, para que "sobra" só reprove o que o caminho de hoje também reprovaria |
| `linha_de_campos` | tem rótulo e nada sobra |
| `aprova_sem_verbo` | as condições da seção 3 do adendo: abre com rótulo (ou "Nenhuma/Sem" ligado a um rótulo), todos os campos sustentados, nada sobra; ou "Há poucos dias de histórico" sustentado pelo pacote |

## Os dois códigos novos (nomes definidos aqui, como manda o adendo)
- `forma_sobra_fora_dos_campos`: linha **sem verbo**, com rótulo, em que sobra palavra de conteúdo ("Pace: 5:44/km, bem lento": `bem` e `lento` sobram).
- `forma_campo_nao_sustentado`: valor, contagem, direção, comparação, período ou ausência que o pacote não sustenta: valor de outra medida (CTL e ATL trocados), número fora do `*_texto` da medida (`esforço 11`), `n de T` que não bate ou fora de ordem, "N treinos" que o pacote não traz, direção diferente do estado (ou direção em `aprendendo`/`poucas_noites`), "nesta quinzena" num pacote de semana, "Nenhuma carga" com carga no pacote, rótulo de medida que o pacote não tem (recuperação num treino sem o bloco).

`forma_sem_verbo` continua sendo da checagem de hoje e **não** é produzido aqui. Linha com rótulo, prosa e verbo segue pelas listas; o leitor só confere os campos dela.

## Como lê (adendo 7, seção 2)
1. Normaliza: minúsculo e sem acento, com o mesmo comprimento do original (os índices valem para a linha escrita).
2. Marca ausências e expressões fixas, depois **rótulos** pela tabela de sinônimos, depois direção, período, contagens (`n de T`, `N treinos/noites/semanas`, `previsto N`, `feito N`, `semana N`), **valores** (`7 h 3 min`, `5:44/km`, `49,1 pontos/h`, `+2,0`, `19 °C`...) e comparação (`normal`, `mediana`).
3. Cada rótulo abre um **grupo** que vai até o próximo rótulo ou o fim da frase; os campos do grupo são conferidos contra a medida do rótulo. "Carga" sozinha resolve pela unidade (`pontos` ou `UA`); "ambos/ambas" distribui a direção aos rótulos anteriores da linha, e todos precisam do mesmo estado. O que vem depois de "Nenhuma carga ..." não pertence a nenhum grupo.
4. Conferência: o valor tem de ser um dos textos da própria medida (valor, normal ou mediana, diferença); duração, distância e temperatura do treino valem como contexto, menos dentro de sono, VFC, FC de repouso e forma; a contagem de "treinos" depende do contexto (atalho da frase, "sem carga", medida do grupo ou total do pacote); ausência só passa se o pacote a diz (`sem_dado`, carga nula, `aprendendo`, `poucas_noites`, forma sem série).
5. Resto: o que sobra depois de tirar campos e conectivos.

Rótulos aceitos (adendo 7, seção 5; mudar a tabela sobe a versão): pace, pace médio; FC média; FC de repouso, FC repouso, FC em repouso; VFC; sono, dormiu, dormiram (o atalho "sono ruim" não é rótulo); carga, carga em pontos, carga pela PSE, UA pela PSE, carga por hora; esforço; sensação; CTL, ATL, TSB; forma; Leves, Moderados, Longos, Intervalados, Fartlek (com previsto e feito; o par conferido é o do próprio tipo, só quando o tipo abre a linha ou a oração); melhor pace, pace do melhor tiro, melhor tiro (a medida `melhor_pace` do intervalado, que não é o pace médio); FC do melhor tiro (`fc_melhor_tiro`). **`@2` (#952):** estes rótulos entram na tabela; na `@1` "melhor pace" era lido como "pace" e reprovava o intervalado certo que a `checagens_feedback@9` aprovava. "FC" sozinha não é rótulo. Dor não é campo: a frase exata da decisão 7 segue obrigatória.

## Testes e o que se mediu
`tests/explicacao/test_forma_campos.py` (um teste por campo, com valores escritos à mão, e o corpus de forma, só a leitura):
- nos 50 textos aprovados do corpus, nenhuma linha recebe motivo do leitor;
- nos 13 falsos reprovados (F1-01 a F1-06, F3-03, F3-04, F4-11, F5-15, F5-17, F6-10, F6-12), toda linha sem verbo (pela checagem de hoje) é `aprova_sem_verbo`;
- nos 4 falsos aprovados por campo (F7-01, F7-02, F7-06, F7-07), o leitor aponta o campo certo (`28,0` e `30,0`; `2 treinos`; `11`; `fora do seu normal`);
- somando o leitor às checagens de hoje, só os 7 de lista fechada seguem passando (F1-10, F7-03, F7-04, F7-05, F7-08, F7-09, F7-10: limitação conhecida, decisão do Theo); nenhum reprovado novo passa.

## Limites
- É leitura de forma e de vínculo campo-valor. Não entende prosa: palavra de conteúdo fora de lista fechada, numa linha com verbo, passa (os 7 acima).
- "Semana N" e os valores de carga por semana são conferidos contra o conjunto das semanas do pacote, não contra a semana dita.
- A contagem de "N noites" com `poucas_noites` só vale como "n de T"; "5 noites com dado" reprova.
- Ainda não foi medido com texto do modelo real; isso só acontece na P11 (Groq, com o "sim" do Angelo na hora).

## Revisão da Duda (#945): três furos fechados
- Ausência de carga confere a **unidade escrita**: "Nenhuma carga em UA" só passa se a carga pela PSE falta no pacote; "Nenhuma carga" sem unidade só passa se as duas faltam (exceto depois de uma contagem, "1 treino sem carga", conferida à parte).
- "N noites" sozinho exige o `n` do pacote (não o `T`); com `poucas_noites` só vale "n de T". A unidade depois do "n de T" tem de ser a da medida (noites na recuperação, treinos na linha de base).
- "Há poucos dias de histórico" aceita só a cauda fixa "para calcular a forma"; qualquer outra sobra reprova (`forma_sobra_fora_dos_campos`).
