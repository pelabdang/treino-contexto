---
tipo: design
status: rascunho
dono: lia
atualizado: 2026-12-14
links: [[design/guia-visual]], [[design/tokens]], [[design/telas/treino]], [[design/telas/semana-padrao]], [[design/telas/evolucao-tiros]], [[decisoes/0012-check-in-pos-treino]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0010-carga-de-treino]], [[modulos/mobile]], [[glossario]]
---
# Tela: check-in pós-treino e lista de pendentes

Spec da issue #295, antes da implementação (#299, do Rafa). Contrato em [[decisoes/0012-check-in-pos-treino]]
(itens 2, 3, 4 e 7; a ADR foi aceita em 10/11, PR #305). Os campos `checkin_aberto` e `pse_sugerida` que esta nota pediu
já estão na API (#298, PR #311, adendo 9 da ADR). As dúvidas de desenho foram respondidas pelo Theo em 09/11 (seção final).
Todos os dados são **sintéticos**. Nada em `apps/mobile/` muda nesta nota.

**Atualização de 14/12 (issue #794, P17 da #786):** a seção "Sugestão do Garmin" descreve a tela quando a API traz
`sugestao_garmin` (adendo 2 da ADR 0012, itens 3 e 6, aceito pelo Theo em 14/12). **Sem sugestão, a tela é a de hoje,
sem nenhuma mudança** (decisão do Angelo: a sugestão vale só quando o FIT trouxe o valor).

Esboço do tema claro, em celular pequeno (360 por 640): ![[design/telas/checkin-claro.svg]]
(arquivo `docs/design/telas/checkin-claro.svg`; mostra a pergunta 1 e a pergunta 3, cada uma **sem rolar**). O tema
escuro usa a coluna "escuro" de [[design/tokens]] com o mesmo layout. Nenhuma cor nova: os pares usados já estão na
tabela de contraste.

## Objetivo
Logo depois do treino, o atleta diz **como foi** em três toques: o esforço (PSE), a sensação e uma observação.
Com isso o app calcula a "Carga pela PSE" do treino. A tela responde: "como foi esse treino para mim?". Quem não fez
o check-in no dia acha os treinos pendentes numa lista e faz de lá.

Este é **dado de saúde** (dor, sono, estresse). O desenho trata isso: nada de rascunho guardado, nada de check-in
em captura, link ou lista ([[decisoes/0012-check-in-pos-treino]], item 5).

## Onde fica e como se chega
| rota | tela | entrada |
|---|---|---|
| `/checkin/<atividade_id>` | check-in (criar, editar) | botão "Fazer check-in" ou "Editar" no cartão "Check-in" da tela de um treino ([[design/telas/treino]]); linha da lista de pendentes |
| `/checkins-pendentes` | lista de pendentes | linha "Check-ins pendentes" na evolução dos tiros |

- **Tela do treino**: ganha o cartão "Check-in" e, com check-in feito, o cartão "Carga pela PSE" (ver "Cartões na tela
  do treino").
- **Evolução**: abaixo de "Semana-padrão", uma linha de texto com `assignment` e `chevron-right`, alvo 48:
  "Check-ins pendentes" e, se houver, "· 2" (o `total` da API). Se a busca falhar, a linha aparece sem número.
- "Voltar" usa `router.back()`. O endereço `/checkin/<id>` abre direto na web.
- Em multiesporte, cada **parte** é uma atividade com a sua tela de treino e o seu check-in. O treino inteiro
  (`multiesporte_pai`) e a troca não têm check-in.

## Dados
Pelo cliente gerado (a ser regerado na #296 e #298):
- `GET /atletas/{id}/atividades/{id}`: traz `checkin` (ou `null`), `carga_pse` (ou `null`), `checkin_aberto` (booleano) e
  `pse_sugerida` (inteiro ou `null`).
- `PUT .../checkin` com `pse`, `sensacao`, `nada_a_relatar`, `atalhos` e `texto`; `200` com o `CheckinOut`.
- `DELETE .../checkin`: `204`.
- `GET /atletas/{id}/checkins/pendentes?dias=7`: `pendentes[]` com `atividade_id`, `modalidade`, `data_local`,
  `hora_local`, `duracao` e `titulo`; mais `total` e `dias`. **Sem nenhum campo do check-in.**

| campo | valores | na tela |
|---|---|---|
| `pse` | 0 a 10 | botão numerado; âncora vem do app só como rótulo fixo da escala (tabela abaixo) |
| `pse_texto` | âncora ou o número | texto ao lado do número, mostrado como veio (sem repetir o número) |
| `sensacao`, `sensacao_texto` | 1 a 5; "muito mal" a "muito bem" | linha com ícone e texto da API |
| `atalhos[].chave`, `.texto` | `dor`, `cansaco`, `sono_ruim`, `calor`, `trabalho_estresse` | chips; o texto vem da API no resumo |
| `nada_a_relatar`, `texto` | booleano; até 500 caracteres | botão e campo |
| `carga_pse.texto`, `valor_texto`, `estado` | "270 UA", `calculada`, `sem_checkin`, `sem_duracao` | cartão "Carga pela PSE" |
| `checkin_aberto` | `true` quando dá para criar (ou já existe check-in, pois editar não tem prazo); `false` em `multiesporte_pai` e `troca`. **Não há mais prazo de criação** (#727, 30/11) | decide se o cartão "Check-in" oferece "Fazer check-in" (ver "Cartões na tela do treino") |
| `pse_sugerida` | 0 a 10 ou `null`; numa parte de multiesporte, a PSE do check-in da parte anterior | aviso "Na parte anterior você marcou N (âncora)." e botão "Usar N" na pergunta 1 |
| `pendentes[].titulo`, `data_local`, `hora_local` | texto pronto | linha da lista |
| `sugestao_garmin` | `{pse, pse_texto, sensacao, sensacao_texto, texto}` ou `null`; `pse` e `sensacao` podem vir `null` (só um dos dois) | tela única "Confirmar check-in" (ver "Sugestão do Garmin"); `texto` é o rótulo "do Garmin", pronto |

O app não calcula carga, não escolhe âncora de PSE fora da escala fixa da ADR e não decide quem é pendente nem se o treino aceita
check-in (`checkin_aberto` vem pronto; não há mais prazo). Só a data curta `dd/mm/aa` é convertida, como nas outras telas.

### Escala da PSE (CR-10) e da sensação
Os rótulos dos botões são os da ADR 0012 (item 2), conferidos nas fontes pelo Caio. Se uma âncora mudar na ADR, muda aqui.
| PSE | rótulo no botão | PSE | rótulo no botão |
|---|---|---|---|
| 0 | repouso | 6 | (só o número) |
| 1 | muito leve | 7 | muito difícil |
| 2 | leve | 8 | (só o número) |
| 3 | moderado | 9 | (só o número) |
| 4 | um pouco difícil | 10 | máximo |
| 5 | difícil | | |

Sensação: 1 "Muito mal", 2 "Mal", 3 "Normal", 4 "Bem", 5 "Muito bem".

## Hierarquia da informação
**Check-in (uma pergunta por vez):**
1. A pergunta atual, grande, e "Pergunta N de 3".
2. As opções, todas visíveis sem rolar em 360 por 640.
3. O treino a que o check-in se refere (modalidade, duração e data), em linha pequena no alto.

**Tela do treino:** o check-in (feito ou por fazer) vem **depois** dos dados do treino e antes do clima; a carga pela PSE
fica logo abaixo do check-in.

**Pendentes:** o treino mais recente no alto, com o que o treino foi (modalidade, tempo, data) e a ação (fazer check-in).

## Os 3 toques
| toque | pergunta | o que acontece |
|---|---|---|
| 1 | "Qual foi o esforço do treino?" | tocar um número escolhe e **vai para a pergunta 2** |
| 2 | "Como você se sentiu no treino?" | tocar uma opção escolhe e **vai para a pergunta 3** |
| 3 | "Quer registrar mais alguma coisa?" | tocar **"Nada a relatar" salva na hora**; ou marcar atalhos e/ou digitar e tocar "Salvar check-in" |

- O caminho mais curto (nada a relatar) é de **3 toques e nenhum "Próximo" nem "Salvar"**.
- Com atalho ou texto, o terceiro toque é o atalho e o "Salvar check-in" é um toque a mais (marcar vários atalhos
  e digitar não pode salvar sozinho). O texto livre nunca conta como toque ([[decisoes/0012-check-in-pos-treino]], item 2).
- O `PUT` sai **uma vez**, no fim, com as três respostas. Nada é enviado antes.
- Voltar de uma pergunta para a anterior: "Voltar" no alto (volta à pergunta, não sai da tela) e o gesto de voltar do sistema.
  As respostas já dadas ficam marcadas. Sair da tela de verdade: "Voltar" na pergunta 1.

## Layout do check-in (celular de 360 por 640, margem 16)

### Pergunta 1: PSE
```
┌──────────────────────────────────┐
│ ← Voltar                         │  botão de texto, alvo 44
│ Check-in do treino               │  fonte.titulo-tela
│ (🏃) Corrida, 45 min · 09/11/25  │  chip + fonte.rotulo, cor.texto-2
│ Pergunta 1 de 3  ▬▬ ▭▭ ▭▭        │  texto + 3 segmentos (o texto é quem informa)
│ Qual foi o esforço do treino?    │  fonte.titulo-secao
│ 0 é repouso e 10 é o máximo...   │  fonte.legenda
│ ┌────────────┐ ┌────────────┐    │  grade de 2 colunas, botões de 52
│ │0 repouso   │ │6           │    │  coluna da esquerda: 0 a 5
│ │1 muito leve│ │7 muito difí│    │  coluna da direita: 6 a 10
│ │2 leve      │ │8           │    │
│ │3 moderado  │ │9           │    │
│ │4 um pouco d│ │10 máximo   │    │
│ │5 difícil  ✓│ │            │    │
│ └────────────┘ └────────────┘    │
│ A PSE é só sua: não se compara...│  fonte.legenda
└──────────────────────────────────┘
```
- Botão: número em `fonte.titulo-secao` (18, 700) e, ao lado, a âncora em `fonte.rotulo` (14); altura 52, `raio.medio`,
  contorno de 1 em `cor.borda-forte`. Escolhido: fundo `cor.destaque-suave`, contorno de 2 em `cor.destaque` e `check`.
  Sem cor de "gravidade": a escala é a mesma cor, para o número não parecer "bom" ou "ruim".
- "um pouco difícil" e "muito difícil" podem quebrar em duas linhas a 160 de largura: o botão cresce, sem cortar.
- Lido de cima para baixo na coluna da esquerda e depois na da direita (0 a 10 em ordem para o leitor de tela).
- Em 320 de largura ou com fonte grande, a grade vira **uma coluna** de botões de 48 e a tela rola (cabe em 3 telas de rolagem).

### Pergunta 2: sensação
```
│ Pergunta 2 de 3  ▬▬ ▬▬ ▭▭
│ Como você se sentiu no treino?
│ ┌──────────────────────────────┐
│ │ (☹☹) Muito mal            ✓ │  ícone + texto, linhas de 56
│ │ (☹)  Mal                     │
│ │ (😐) Normal                  │
│ │ (☺)  Bem                     │
│ │ (☺☺) Muito bem               │
│ └──────────────────────────────┘
```
- Cinco linhas de 56 (`lista.linha-altura`), ícones `sentiment-very-dissatisfied`, `sentiment-dissatisfied`,
  `sentiment-neutral`, `sentiment-satisfied`, `sentiment-very-satisfied`, todos em `cor.texto-2` (nunca vermelho a
  verde). O texto diz o que o ícone diz. Escolhido: fundo `cor.destaque-suave`, contorno 2 e `check`.
- Ordem de cima para baixo: do pior ao melhor, como a escala (1 a 5).

### Pergunta 3: observação
```
│ Pergunta 3 de 3  ▬▬ ▬▬ ▬▬
│ Quer registrar mais alguma coisa?
│ Toque no que combina. Pode marcar mais de um.
│ [Dor] [✓ Cansaço] [Sono ruim]
│ [Calor] [✓ Trabalho ou estresse]
│ Quer acrescentar algo? (opcional)
│ ┌──────────────────────────────┐
│ │ Semana puxada no trabalho.   │  campo de texto, 3 linhas
│ └──────────────────────────────┘
│                        26 de 500   fonte.legenda
│ Toque em Salvar check-in para guardar.   dica, 2 linhas fixas (36)
│ [        Salvar check-in       ]   primário, 48
│ [        Nada a relatar        ]   secundário, 48
│ "Nada a relatar" salva na hora.   (sem atalho nem texto; com algum marcado, abre o diálogo de descartar)
```
- **Atalhos** (chips tocáveis, altura 48, vários ao mesmo tempo): "Dor", "Cansaço", "Sono ruim", "Calor", "Trabalho ou
  estresse". Marcado: fundo `cor.destaque-suave`, contorno 2 e `check` (nunca só cor). Desmarcado: contorno 1 em `cor.borda-forte`.
- **Texto livre**: campo multilinha de 3 linhas, `maxLength` 500, rótulo "Quer acrescentar algo? (opcional)", contador
  "N de 500" em `fonte.legenda`. Sem preenchimento automático (`autoComplete="off"` na web). Acima de 450, o contador passa a `cor.alerta` com ícone `warning-amber`.
- **"Salvar check-in"** (primário, único primário): desligado até haver **um atalho ou texto**; o motivo vem em texto:
  "Marque um atalho, escreva algo ou toque em Nada a relatar." A dica fica **sempre** num contêiner de **2 linhas de altura
  fixa (36 px)** e só troca o texto: com atalho ou texto, vira "Toque em Salvar check-in para guardar." Assim o Salvar e o
  "Nada a relatar" não mudam de lugar ao marcar um atalho (#382, aprovado pela Lia).
- **"Nada a relatar"** (secundário): salva na hora com `nada_a_relatar: true`, sem atalhos e sem texto. Se houver
  atalho marcado ou texto escrito, o toque abre o diálogo "Descartar o que você marcou?" ("Nada a relatar apaga os
  atalhos e o texto desta pergunta." botões "Cancelar" e "Nada a relatar"), para não apagar texto sem querer.
- Teclado aberto: o campo e os botões sobem com o teclado (o botão "Salvar check-in" fica visível).

### Editar um check-in existente
Mesma rota. Em vez do passo a passo, **uma só tela** com os três blocos juntos (já preenchidos), porque quem edita sabe o
que quer mudar:
```
│ ← Voltar
│ Editar check-in
│ (🏃) Corrida, 45 min · 09/11/25
│ ┌ Esforço (PSE) ────────────────┐
│ │ 5 · difícil          [Mudar] │   toca em Mudar: abre a grade de PSE na própria tela
│ └───────────────────────────────┘
│ ┌ Sensação ─────────────────────┐
│ │ (☺) Bem              [Mudar]  │
│ └───────────────────────────────┘
│ ┌ Observação ───────────────────┐
│ │ [✓ Cansaço] [✓ Trabalho ou e…]│
│ │ campo de texto                │
│ │ ( ) Nada a relatar            │   opção que limpa atalhos e texto
│ └───────────────────────────────┘
│ [          Salvar alterações     ]   primário, desligado até mudar
│ [          Apagar check-in       ]   texto, cor.erro, alvo 48
```
- "Mudar" abre a mesma folha de opções (PSE em grade, sensação em lista) com o valor atual marcado; tocar escolhe e
  fecha. O resumo do bloco mostra o novo valor.
- "Nada a relatar" é uma opção marcável (rádio com ícone), **não** salva sozinha aqui. Marcar limpa atalhos e texto
  (com o diálogo de descarte se houver conteúdo); marcar um atalho ou digitar desmarca "Nada a relatar".
- Editar não tem prazo. O `PUT` substitui o registro inteiro.

### Sugerir a PSE da parte anterior (multiesporte)
Na **pergunta 1**, se o `GET` da atividade trouxer `pse_sugerida` (inteiro, a PSE do check-in da parte anterior do mesmo
multiesporte), aparece acima da grade um aviso neutro com `info-outline`: **"Na parte anterior você marcou 5 (difícil)."** e o
botão de texto **"Usar 5"**. O botão tem o mesmo efeito de tocar o 5 (escolhe e vai para a pergunta 2). A grade continua toda
tocável; a sugestão **não vem marcada**, para não virar resposta sem o atleta ver. Com `null`, nada aparece.
- A API manda **só o número**: o app não recebe a modalidade da parte anterior, por isso o aviso não a cita. A âncora entre
  parênteses vem da tabela fixa da escala (acima), a mesma dos botões. Para 6, 8 e 9, que não têm âncora, o aviso é só
  "Na parte anterior você marcou 6.".
- Leitor de tela: o aviso é lido antes da grade, e o botão como "Usar 5, botão".

## Sugestão do Garmin (#794, P17 da #786)
Contrato: `sugestao_garmin` no `GET` da atividade ([[decisoes/0012-check-in-pos-treino]], adendo 2, item 6.5; a P16, #793,
entrega o campo e o adendo à [[decisoes/0004-contrato-tela-evolucao]]). A API só manda o campo quando **não há check-in**, a
atividade é elegível e **não é multiesporte**; em qualquer outro caso vem `null`. O que a tela faz com o campo:

**Regra de ouro:** a sugestão é só um valor inicial. **Nada é gravado até o atleta tocar "Confirmar check-in"**, e esse toque
é o `PUT` de hoje, com as três respostas. A observação continua escolha do atleta, "Nada a relatar" inclusive.

### Qual tela abre
| `sugestao_garmin` | tela |
|---|---|
| `null` | **a de hoje**: passo a passo de 3 perguntas, sem nenhuma mudança |
| com `pse` e `sensacao` | tela única "Confirmar check-in" com os dois valores já preenchidos (abaixo) |
| só `pse` ou só `sensacao` (o outro `null`) | a mesma tela única; o bloco sem valor abre aberto, para escolher (abaixo) |
| `checkin` já existe (editar) | a tela "Editar check-in" de hoje; a API manda `null` |
| multiesporte (parte) | `null`: segue o aviso "Na parte anterior você marcou N" (`pse_sugerida`). Se um dia vierem as duas, o app segue só a `pse_sugerida` (regra do item 2 do adendo) |

O app não cria sugestão, não a converte e não a arredonda: mostra `pse`, `pse_texto`, `sensacao`, `sensacao_texto` e `texto`
como vieram. Valor `null` é "sem sugestão" para aquele campo.

### Layout: tela única, celular de 360 por 640, margem 16
Os dois valores sugeridos e a observação na mesma tela, no formato da edição ("Editar check-in"), para o caminho mínimo
caber em dois toques.
```
┌──────────────────────────────────┐
│ ← Voltar                         │  botão de texto, alvo 44
│ Confirmar check-in               │  fonte.titulo-tela
│ (🏃) Corrida, 45 min · 09/11/25  │  chip + fonte.rotulo, cor.texto-2
│ Confira o que veio do Garmin e   │  fonte.corpo, cor.texto-2 (texto fixo do app)
│ mude o que quiser. Só vale       │
│ depois de Confirmar check-in.    │
│ ┌ Esforço (PSE) ────────────────┐│
│ │ 7 · muito difícil    [Mudar]  ││  valor: fonte.titulo-secao; PSE e âncora da API
│ │ (⌚) do Garmin                 ││  marca: ícone watch + texto da API
│ └───────────────────────────────┘│
│ ┌ Sensação ─────────────────────┐│
│ │ (☺) Bem              [Mudar]  ││  ícone sentiment-* + sensacao_texto
│ │ (⌚) do Garmin                 ││
│ └───────────────────────────────┘│
│ ┌ Observação ───────────────────┐│
│ │ Quer registrar mais alguma    ││  a pergunta 3 de hoje: atalhos, texto,
│ │ coisa?                        ││  "Nada a relatar" (rádio, não salva sozinho)
│ │ [Dor] [Cansaço] [Sono ruim]   ││
│ │ [Calor] [Trabalho ou estresse]││
│ │ campo de texto (opcional)     ││
│ │ ( ) Nada a relatar            ││
│ └───────────────────────────────┘│
│ Escolha a observação ou Nada a   │  dica, 2 linhas fixas (36), como hoje
│ relatar para confirmar.          │
│ [      Confirmar check-in      ] │  primário, 48; desligado até a observação
└──────────────────────────────────┘
```
- A tela rola em 360 por 640 (três blocos mais o botão); "Confirmar check-in" fica visível ao fim da rolagem e, com o teclado
  aberto, sobe com ele (como a pergunta 3 de hoje).
- Os blocos "Esforço (PSE)" e "Sensação" são os da edição: valor, `[Mudar]` (alvo 48), que abre a mesma folha de opções
  (PSE em grade, sensação em lista) com o valor atual marcado. Tocar um valor escolhe e fecha.
- "Nada a relatar" é rádio marcável e **não salva sozinho** aqui (a diferença para a pergunta 3 de hoje, que salva na hora): o
  que confirma é só o botão. Marcar limpa atalhos e texto (com o diálogo de descarte se houver conteúdo); marcar um atalho ou
  digitar desmarca "Nada a relatar" (mesma regra da edição).
- "Confirmar check-in" fica desligado até haver **um atalho, texto ou "Nada a relatar"** e os dois valores preenchidos. O motivo
  vem em texto no contêiner fixo de 2 linhas (36): "Escolha a observação ou Nada a relatar para confirmar."; com um valor
  faltando: "Escolha o esforço e a sensação para confirmar." Com tudo pronto: "Toque em Confirmar check-in para guardar."
- Tema claro e escuro: mesmo layout, só a coluna "escuro" de [[design/tokens]]. Nenhuma cor nova.

### Como marcar "do Garmin" (ícone e palavra, não só cor)
- Marca em linha própria, **abaixo do valor**: ícone `watch` de 16 em `cor.texto-2` mais o `texto` da API (hoje "do Garmin"),
  em `fonte.legenda` (13, peso 600; o token é 13, o "12" desta nota estava errado), `cor.texto-2`, sobre o fundo do bloco. Contraste do par `cor.texto-2` sobre `cor.superficie`:
  7,92 no claro e 8,83 no escuro ([[design/tokens]]). O ícone `watch` entra na lista de ícones do app.
- O ícone e a palavra andam juntos; a cor é a mesma do texto secundário e **não é a informação**. Sem cor de destaque: o valor
  sugerido **não** usa o estado "escolhido" (`cor.destaque-suave`, contorno 2 e `check`), porque ainda não foi escolha do atleta.
- **O app não escreve a frase da marca**: mostra o `texto` como veio. Se vier vazio, nulo ou só espaços, **a marca não
  aparece** e o valor segue preenchido (o leitor de tela ainda ouve "sugestão", ver acessibilidade).
- **Quando a marca sai:** assim que o atleta escolhe qualquer valor na folha "Mudar" (inclusive o mesmo número), aquele
  valor vira escolha dele e a marca some, só daquele bloco. A marca é só da tela: o check-in gravado não guarda a origem e o
  cartão "Check-in" do treino não mostra a marca.

### Estados
| estado | o que aparece |
|---|---|
| sem sugestão (`null`) | **a tela de hoje**, sem mudança |
| sugestão de PSE e sensação | tela única acima; os dois blocos com valor e marca; confirmar desligado até a observação |
| só PSE sugerida | bloco "Esforço" com valor e marca; bloco "Sensação" **aberto**, com as cinco linhas de 56 sem valor marcado; o atleta toca uma e o bloco passa ao resumo com `[Mudar]`, sem marca |
| só sensação sugerida | bloco "Sensação" com valor e marca; bloco "Esforço" aberto com a grade de PSE sem valor marcado (grade de 2 colunas, 52 de altura; a tela rola) |
| atleta muda um valor | o bloco mostra o novo valor **sem marca**; o outro bloco mantém a sua; o `PUT` leva o valor mudado e o que ficou sugerido |
| atleta não muda nada | o `PUT` leva os valores sugeridos, só depois de "Confirmar check-in" |
| salvando | como hoje: "Salvando..." no botão, tudo desligado, nada se perde |
| erro ao confirmar | como o "erro ao salvar" de hoje (rede, `422`, `404`, outro, mesmos textos): o aviso aparece acima do botão, **as respostas continuam** (valores sugeridos, valores mudados, marcas, observação) e o botão volta a ligar. A sugestão não some nem é gravada em parte |
| salvo | como hoje: "Check-in salvo" com o resumo; a API passa a mandar `null` e a sugestão nunca mais aparece |
| carregando | como hoje ("Carregando o check-in...") |

- Bloco aberto (só uma das sugestões) sem valor: não há valor pré-marcado; o leitor de tela lê o grupo de opções (`radiogroup`,
  nenhuma marcada), como na tela de hoje; não há "sem resposta" (ajuste de 14/12, PR #809).
  Tocar uma opção **escolhe sem sair do bloco** (não há "pergunta seguinte" nesta tela).
- Sair sem confirmar: a regra de hoje ("Sair sem salvar?" só com atalho ou texto) vale igual. Valores sugeridos ou mudados
  sozinhos não pedem confirmação. **Nenhum rascunho**: ao voltar, a sugestão reaparece como veio da API.

### Contagem de toques
| caso | toques | caminho |
|---|---|---|
| sem sugestão, nada a relatar | 3 | PSE, sensação, "Nada a relatar" (salva na hora), como hoje |
| sem sugestão, com atalho | 4 | PSE, sensação, atalho, "Salvar check-in", como hoje |
| **sugestão de PSE e sensação, nada a relatar** | **2** | "Nada a relatar" e "Confirmar check-in" |
| sugestão de PSE e sensação, com um atalho | 2 | o atalho e "Confirmar check-in" (cada atalho a mais é um toque; digitar o texto não conta) |
| sugestão de PSE e sensação, muda um valor | 4 | "Mudar", o valor novo, "Nada a relatar", "Confirmar check-in" |
| só uma das duas, nada a relatar | 3 | o valor que falta (a opção já está aberta), "Nada a relatar", "Confirmar check-in" |

O caminho mínimo cai de **três toques** (PSE, sensação, "Nada a relatar") para **dois**: a observação mais a confirmação, como
diz o item 6.4 do adendo. O ganho é de um toque porque, com a sugestão, o esforço e a sensação não precisam de toque, mas
"Nada a relatar" deixou de salvar sozinho: confirmar é um toque à parte, de propósito, para a sugestão não virar resposta sem
o atleta ver. O pior caso com sugestão (um valor mudado) é de 4 toques, o mesmo de hoje com atalho; nunca passa disso.

### Acessibilidade da sugestão
- O resumo de cada bloco é lido **uma vez só**, como "Esforço (PSE), sugestão do Garmin: 7, muito difícil" e, em seguida, o
  botão "Mudar esforço" (elemento separado: no React Native o botão não fica dentro de outro elemento acessível; ajuste de 14/12,
  PR #809). Idem "Sensação, sugestão do Garmin: bem" e "Mudar sensação". Montagem: rótulo do bloco + "sugestão" + `texto` da API + ":" + valor e
  texto da API. O ícone `watch` fica fora da leitura (decorativo). O PSE sem âncora (6, 8 e 9) é lido "sugestão do Garmin: 6".
- Depois de mudar o valor, o resumo é lido sem "sugestão": "Esforço (PSE): 6" (e "Mudar esforço"), e o app anuncia
  "Esforço atualizado: 6" (live region polida).
- **Foco:** ao abrir, o foco vai ao título "Confirmar check-in" e a leitura segue na ordem da tela (voltar, título, treino, apoio,
  Esforço, Sensação, Observação, dica, Confirmar). Ao fechar a folha "Mudar", o foco volta ao `[Mudar]` do mesmo bloco.
  Nos blocos abertos (sem valor), as opções são `radiogroup` com `radio` e `checked`, como hoje.
- **Alvos de toque de 44 ou mais:** `[Mudar]` 48, opção de PSE 52, de sensação 56, chip de atalho 48, rádio "Nada a relatar" 48,
  "Confirmar check-in" 48. A marca "do Garmin" não é tocável e não precisa de alvo.
- Web: anel de foco de 2 em `cor.foco`; Tab percorre `[Mudar]`, atalhos, campo, rádio e botão; Enter e espaço ativam; Esc
  fecha a folha. Fonte grande: a marca quebra em duas linhas sem cortar e a tela rola. Nada abaixo de 12.
- Cor nunca é a única informação: a origem é ícone e palavra; o botão desligado diz o motivo em texto.

### Comprimento das frases prontas da API (a Duda testa na P16)
O layout comporta, a 320 de largura e fonte normal, **sem cortar e sem quebrar**:
| campo | máximo | por quê |
|---|---|---|
| `texto` (a marca) | **24 caracteres** | hoje "do Garmin" (9); cabe numa linha ao lado do ícone de 16 em 288 de largura útil |
| `pse_texto` | **16** | o maior da escala é "um pouco difícil" (16); 6, 8 e 9 podem ser só o número |
| `sensacao_texto` | **10** | "Muito mal" e "Muito bem" (9); "Mal" e "Bem" são menores |

Sem emoji, sem quebra de linha e sem ponto final nos três. Passou do limite: o app **não corta nem reduz a letra**, deixa a
linha quebrar e o bloco crescer (a tela rola), mas é falha de contrato a corrigir na API. Fixtures do Rafa: `texto` "do
Garmin", `pse` 7 com `pse_texto` "muito difícil", `sensacao` 4 com `sensacao_texto` "Bem" (valores inventados), e variações com
`pse` ou `sensacao` `null` (e o respectivo `*_texto` `null`).

### O que a tela NÃO faz
- **Não grava sem confirmar:** nenhum `PUT`, rascunho, armazenamento local ou envio ao abrir, ao mudar um valor ou ao sair.
  Só "Confirmar check-in" grava, e grava o que está na tela.
- **Não mostra a sugestão depois do check-in:** com check-in a API manda `null`; a tela de editar, o cartão "Check-in" do treino
  e a lista de pendentes não têm marca nem valor do Garmin.
- **Não aparece para o professor:** a sugestão é só do atleta; o que o professor vê é o check-in confirmado, como hoje. Nenhuma
  tela do professor, caixa, chat ou feedback cita a sugestão.
- Não aparece em lista, em pendentes nem em exportação (item 6.5 do adendo).
- Não converte nem arredonda valor do Garmin, não inventa a frase da marca e não escolhe sugestão para partes de multiesporte.
- Não registra a sugestão nem as respostas em log, URL ou rota (a privacidade desta nota vale).

### Dúvidas para a P16 e a P17
1. **Apagar o check-in:** com a regra do item 6.2 (a API devolve a sugestão enquanto não há check-in), depois de "Apagar check-in" a
   tela de fazer de novo voltaria a abrir pré-preenchida. O desenho aceita isso; a Duda confirma que é o comportamento da API.
2. **`texto` vazio com valor presente:** o desenho esconde só a marca (ver acima); a Duda confirma que a API nunca manda valor sem `texto`.

## Cartões na tela do treino ([[design/telas/treino]])
**Sem check-in.**
```
┌ Check-in ────────────────────────┐
│ (assignment) Você ainda não fez  │
│ o check-in deste treino.         │
│ Sem check-in: a carga pela PSE   │  texto da API (carga_pse.texto, estado sem_checkin)
│ precisa da PSE do treino.        │
│ [        Fazer check-in        ] │  primário, 48
└──────────────────────────────────┘
```
**Com check-in.**
```
┌ Check-in ────────────────────────┐
│ Esforço (PSE)        5 · difícil │  linhas de 44
│ Sensação                     Bem │
│ Observação  Cansaço, Trabalho ou │
│             estresse             │
│ Semana puxada no trabalho.       │  texto livre, se houver
│ [ Editar ]  [ Apagar check-in ]  │  secundário e texto cor.erro, 48
└──────────────────────────────────┘
┌ Carga pela PSE ──────────────────┐
│ 270 UA                           │  fonte.numero-destaque (valor_texto)
│ Carga pela PSE: 6 x 45 min = 270 │  texto da API, fonte.corpo, cor.texto-2
│ UA.                              │
│ Não se compara com a carga do    │  fonte.legenda
│ relógio (pontos): são escalas... │
└──────────────────────────────────┘
```
- "Observação": "Nada a relatar" quando `nada_a_relatar`; senão os atalhos separados por vírgula e, abaixo, o texto livre.
- Carga pela PSE: valor em `fonte.numero-destaque` e a unidade "UA" dentro de `valor_texto`, mostrado como veio. `estado =
  sem_duracao`: só o `texto` da API (sem número). `pse = 0`: "0 UA" vale. Sem `carga_pse` (atividade sem check-in
  elegível), o cartão não aparece.
- **Quando o cartão aparece** (regra pelo `checkin_aberto` e pelo `checkin` do `GET`, decidida em 09/11):
  | `checkin` | `checkin_aberto` | cartão "Check-in" |
  |---|---|---|
  | existe | `true` (sempre, pois editar não tem prazo) | "Com check-in", com "Editar" e "Apagar check-in" |
  | `null` | `true` | "Sem check-in", com "Fazer check-in" |
  | `null` | `false` e a atividade é `multiesporte_pai` ou `troca` | **não aparece** (o treino inteiro e a troca não têm check-in; as partes têm) |
- O app só lê `checkin_aberto` (não existe prazo). O `422` `atividade_sem_checkin` (ver Estados)
  fica como rede de segurança, para o endereço `/checkin/<id>`
  digitado direto na web.
- **Apagar** abre o diálogo: título "Apagar este check-in?", texto "A PSE, a sensação e a observação deste treino serão
  apagadas. Isso não pode ser desfeito.", botões "Cancelar" (primário) e "Apagar" (secundário, texto `cor.erro`).

## Check-in de treino antigo (#727, decidido em 30/11)
O Angelo quer fazer check-in de treinos de semanas atrás. **O prazo de 7 dias deixa de existir**: todo treino elegível sem check-in aceita
"Fazer check-in", pela tela do treino. Só o **Início** continua olhando os recentes.

**Onde fica (nenhuma tela nova de verdade; sem poluir o Início):**
| lugar | o que muda |
|---|---|
| **tela do treino** (principal) | o cartão "Check-in" mostra "Sem check-in" com "Fazer check-in" **sempre** (some o aviso de prazo). É por aqui que o atleta chega ao treino antigo, pela aba Treinos, onde o selo "Sem check-in" já existe |
| **aba Treinos** | linha no topo "N treinos sem check-in ›" quando N > 0 (N vem da API); leva à lista abaixo. Cabe junto dos filtros, em linha própria, sem cartão grande |
| **lista "Sem check-in"** (`/checkins-pendentes`, mesma rota, **renomeada**) | todos os treinos sem check-in, do mais recente ao mais antigo, com "Mostrar mais" (a API pagina); título "Sem check-in"; subtítulo "Treinos que ainda não têm check-in" (sem "7 dias") |
| **Início** | **não muda**: a pergunta do dia e "+ N treinos sem check-in" continuam só para os **recentes** (a API diz quais; o app não calcula a janela). O link "+ N" abre a mesma lista |

**Treino antigo:** quando a API marcar `checkin_tardio` (treino fora da janela recente), o cabeçalho da pergunta 1 ganha uma linha de apoio:
"Este treino foi em 12/10. Responda pelo que você lembra." (data pronta da API, ícone `info-outline`; o app não calcula "antigo").
Sem essa linha o fluxo é o mesmo de hoje.

**Efeito (ADR 0012, adendo 1):** o check-in tardio dá ao treino a **carga pela PSE** (cartão "Carga pela PSE"), mas essa carga **não entra
na CTL/ATL**: a carga e a forma do período **não mudam**. O app só busca o treino de novo ao salvar, como já faz. **Feedback já gerado não
é refeito sem pedido**: o feedback do professor não muda; o da IA, se o aluno quiser, ele pede de novo no botão. O app não calcula nada.

## Lista "Sem check-in" (`/checkins-pendentes`)
```
┌──────────────────────────────────┐
│ ← Voltar                         │
│ Sem check-in                     │  fonte.titulo-tela
│ Treinos que ainda não têm        │  fonte.corpo, cor.texto-2
│ check-in                         │
│ ┌──────────────────────────────┐ │  cartão com linhas tocáveis (altura 72)
│ │ (🏃) Corrida, 45 min       > │ │  chip + titulo (corpo-forte)
│ │ 09/11/25 às 07:10            │ │  fonte.corpo, cor.texto-2
│ │ ──────────────────────────── │ │
│ │ (🏊) Natação, 40 min       > │ │
│ │ 08/11/25 às 06:30            │ │
│ └──────────────────────────────┘ │
│ 2 treinos sem check-in           │  fonte.legenda (do total)
└──────────────────────────────────┘
```
- Mais recente no alto (ordem da API). Cada linha é `accessibilityRole="button"` e abre `/checkin/<atividade_id>` direto na pergunta 1.
- Linha com ícone da modalidade **e** o nome no título ("Corrida, 45 min"); a cor não é a informação.
- **Nada do check-in** aparece na lista, nem "pendente de quê". Só o treino.
- Depois de salvar na tela de check-in, o botão da tela "Salvo" é "Voltar aos pendentes", e a lista recarrega sem o treino feito.
- Web larga (a partir de 600): a mesma coluna, até 720, margem 24.

## Estados
Segue [[design/guia-visual]], "Estados". O conteúdo na tela não some quando uma nova ação começa.

### Check-in
| estado | o que aparece | texto |
|---|---|---|
| carregando (abre editando, ou carrega o treino) | esqueleto do cabeçalho e dos blocos; o texto fica para o leitor de tela | "Carregando o check-in..." |
| respondendo | a pergunta atual (1, 2 ou 3) | ver acima |
| salvando | o botão da ação vira "Salvando..." com indicador e fica desligado; opções desligadas; nada é perdido | "Salvando..." |
| salvo | ícone `check-circle-outline` de 40 em `cor.sucesso`, título, resumo curto (PSE, sensação, observação) e o botão primário | "Check-in salvo" / "Voltar ao treino" (ou "Voltar aos pendentes") |
| erro ao carregar (rede) | `wifi-off` de 40, frase e "Tentar de novo" | "Não foi possível falar com o servidor" |
| erro ao carregar `404` | `error-outline` e frase | "Treino não encontrado" (ou "Atleta não encontrado") |
| erro ao salvar (rede) | aviso de erro (`alert`) acima do botão; **as respostas ficam**; o botão volta a ligar | "Não foi possível falar com o servidor. Suas respostas continuam aqui. Tente salvar de novo." |
| erro ao salvar `422` genérico | aviso de erro; respostas ficam | "Algum dado do check-in não foi aceito. Confira as respostas e tente de novo." |
| `422` `atividade_sem_checkin` | tela de aviso e "Voltar ao treino" | "Este treino não pede check-in." |
| erro ao salvar `404` | aviso de erro | "Treino não encontrado." |
| erro ao salvar (outro) | aviso de erro; respostas ficam | "Não foi possível salvar. Tente de novo mais tarde." |
| apagando | "Apagando..." no botão; desligado | "Apagando..." |
| apagado | volta ao treino com o cartão "sem check-in"; aviso curto (live region) | "Check-in apagado." |
| erro ao apagar | aviso de erro; o check-in continua | "Não foi possível apagar. Tente de novo." |

Desde 30/11 (#727) **não há prazo de 7 dias**: o `422` `fora_do_prazo` deixa de existir e, se a API ainda o devolver, o app trata como erro genérico ao salvar. O app **não** mostra o texto técnico do `detail` da API (que não repete a entrada) e **não** escreve respostas em log.

### Pendentes
| estado | o que aparece | texto |
|---|---|---|
| carregando | esqueleto de três linhas | "Carregando seus treinos..." |
| vazio | `check-circle-outline` de 40 em `cor.texto-2`, título e frase; sem botão primário | "Nenhum treino sem check-in" / "Você fez o check-in de todos os seus treinos." |
| carregando mais | o botão "Mostrar mais" vira "Carregando..." | |
| lista | as linhas e o total | "2 treinos sem check-in" (1: "1 treino sem check-in") |
| erro (rede) | `wifi-off`, frase e "Tentar de novo" | "Não foi possível falar com o servidor" |
| erro (outro) | `error-outline` e frase | "Não foi possível carregar os pendentes. Tente de novo mais tarde." |

### Sair com respostas
Só pede confirmação quando já há **conteúdo sensível** digitado ou marcado na pergunta 3 (atalho ou texto) e o atleta
sai da tela: "Sair sem salvar?" / "O que você escreveu aqui será perdido." / "Continuar" e "Sair". PSE e sensação sozinhas
não pedem: são dois toques e voltam a ser feitos. **Nenhum rascunho é guardado** (nem em memória do aparelho, nem no
navegador): o check-in é dado de saúde ([[decisoes/0012-check-in-pos-treino]], item 5).

## Textos (resumo)
Perguntas: "Qual foi o esforço do treino?", "Como você se sentiu no treino?", "Quer registrar mais alguma coisa?".
Apoios: "0 é repouso e 10 é o máximo. É a sua percepção.", "A PSE é só sua: não se compara com a de outros atletas.",
"Toque no que combina. Pode marcar mais de um.", "Nada a relatar salva na hora.", "Toque em Salvar check-in para guardar.".
Botões: "Fazer check-in", "Editar", "Apagar check-in", "Salvar check-in", "Salvar alterações", "Nada a relatar", "Voltar".
Cartão: "Check-in", "Carga pela PSE" (UA, nunca "pontos").

## Acessibilidade
- Contraste AA em todos os pares (nenhuma cor nova); nada abaixo de 12 ([[design/tokens]]).
- Alvos: botão de PSE 52, opção de sensação 56, chip 48, botões 48, linha da lista 72. A grade de PSE tem 8 de espaço entre botões.
- Nada só pela cor: escolhido = `check` + contorno mais grosso; a sensação tem ícone **e** texto; os segmentos de progresso
  têm o texto "Pergunta N de 3"; o contador de caracteres tem ícone de alerta.
- Ordem de leitura (pergunta 1): Voltar, título, treino, "Pergunta 1 de 3", pergunta, apoio, botões 0 a 10, nota. Cada botão
  é lido como "PSE 5, difícil, botão" (e "PSE 6, botão"; escolhido: "selecionado"); a sensação: "Sensação, bem, botão".
  Os botões são um grupo de rádio (`accessibilityRole="radiogroup"` e `radio`, com `checked`).
- **Mudança de pergunta**: o app anuncia "Escolhido: PSE 5, difícil. Pergunta 2 de 3: como você se sentiu no treino?" e leva o
  foco ao título da pergunta nova. A transição não anima com "reduzir movimento" ligado.
- Atalhos: `accessibilityRole="checkbox"` e `checked`; o campo de texto tem rótulo e o contador anunciado ao passar de 450.
- Anel de foco de 2 em `cor.foco` na web; teclado: setas movem entre as opções, Enter escolhe; Esc fecha folhas e diálogos.
- Fonte grande: a grade de PSE vira uma coluna; nada é cortado; a barra de botões da pergunta 3 rola junto.
- Ao ar livre (sol): texto principal e botões em contraste alto, sem cinza claro; pergunta em 18.
- Lista: cada linha é lida como "Corrida, 45 minutos, 09/11/25 às 07:10, botão".

## Privacidade no desenho
- Nenhuma captura, esboço ou exemplo com check-in real. Os desta nota são sintéticos.
- O app não escreve respostas em log, URL, parâmetro de rota nem armazenamento local; a rota leva só o `atividade_id`.
- A lista de pendentes e a evolução não mostram PSE, sensação nem observação.
- Teste e captura do Rafa: só com a API falsa e texto marcador sintético.

## Como gerar capturas sintéticas
Como em [[modulos/mobile]] (`npm run api-falsa`): a API falsa precisa dos cinco endpoints, com atividades sintéticas
com e sem check-in, uma natação, um treino antigo (30 dias) sem check-in e uma parte de multiesporte; e estados forçados pelo `EXPO_PUBLIC_ATLETA_ID`,
como na semana-padrão. Um estado por captura, 390 de largura, claro e escuro.
As capturas ficam em `docs/design/telas/checkin/` (`checkin-<estado>-<tema>.png`); a lista completa está em [[modulos/mobile]]. O estado de erro de cada fluxo e o tema escuro foram capturados no #334.

## O que muda em relação ao app de hoje
| hoje | proposta | issue |
|---|---|---|
| a tela do treino não fala de esforço | cartões "Check-in" e "Carga pela PSE" | #299 |
| sem rota de check-in | `/checkin/<id>` e `/checkins-pendentes` | #299 |
| evolução sem lembrete | linha "Check-ins pendentes" | #299 |
| com `sugestao_garmin`, o check-in abre pelo passo a passo vazio | tela única "Confirmar check-in" pré-preenchida, marcada "do Garmin", que só grava ao confirmar (sem sugestão, a tela é a de hoje) | #794 |
| sem ícones de sensação | cinco ícones `sentiment-*`, `assignment`, `edit` e `check` em [[design/tokens]] | #299 |

## Dúvidas de desenho
Todas respondidas pelo Theo em 09/11 (comentário no PR #309). O que decidiu já está no corpo da nota; a lista fica como registro.
1. **Quarto toque.** Com atalho ou texto o caminho é PSE, sensação, atalho, "Salvar check-in" (4 toques). Só "Nada a relatar"
   fecha em 3. Está bom, ou o Theo prefere atalho de um toque único (um atalho só, salvando na hora)? Perde o "vários atalhos".
   **Respondida (Theo, 09/11):** aceito. "Nada a relatar" fecha em 3 toques; com atalho ou texto são 4, para permitir vários
   atalhos. O Theo leva ao Angelo como informação.
2. **Treino que não pede check-in.** O app só recebe `checkin: null` e `carga_pse: null`, igual para "sem check-in" e para
   `multiesporte_pai`/`troca`. Peço um campo na #298 que diga se o treino aceita check-in (e, idealmente, se o prazo ainda está
   aberto, `checkin_aberto`), para o cartão não oferecer "Fazer check-in" onde só virá `422`. Sem isso, o app trata o `422`.
   **Respondida (Theo, 09/11):** sim. A #298 entregou `checkin_aberto` (booleano) no `GET` da atividade. Regra em "Cartões
   na tela do treino".
3. **PSE da parte anterior.** A ADR deixa para a #299. O app não sabe qual é a parte anterior. Peço à #298 um campo no `GET` da
   atividade, por exemplo `pse_sugerida: {modalidade, pse, pse_texto}`, só quando a parte anterior tem check-in. Sem esse campo,
   a sugestão não aparece.
   **Respondida (Theo, 09/11):** sim, mas como **inteiro ou `null`** (sem modalidade nem texto). O app resolve a âncora pela
   tabela fixa da escala. Texto em "Sugerir a PSE da parte anterior".
4. **Entrada na evolução.** A linha "Check-ins pendentes" busca o `total` ao abrir a evolução (uma chamada a mais). Aceitável? A
   alternativa é sem número, só o link.
   **Respondida (Theo, 09/11):** pode buscar o `total` ao abrir a evolução.
5. **"Mudar" na edição** abre a mesma folha da criação. Prefere que a edição reaproveite o passo a passo, com as respostas marcadas?
   **Respondida (Theo, 09/11):** fica a tela única com "Mudar".
6. **Prazo de 7 dias: acabou** (Angelo, 30/11, #727). Antes: decidido em 10/11 como 7 dias. Hoje todo treino elegível sem check-in aceita "Fazer check-in" (ver "Check-in de treino antigo").
