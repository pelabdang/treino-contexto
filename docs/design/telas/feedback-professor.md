---
tipo: design
status: em-uso
dono: lia
atualizado: 2026-12-14
links: [[design/telas/professor-e-conexoes]], [[design/telas/feedback]], [[design/telas/treino]], [[design/telas/checkin]], [[design/identidade-visual-v3]], [[design/tokens]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0013-feedback-automatico]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0003-fuso-da-atividade]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[metricas/serie-carga]], [[produto/roadmap]], [[modulos/mobile]]
---
# Telas: feedback escrito pelo professor e tamanho das frases prontas

> **Atualizado em 14/12 (#773, Meta 18):** a **Parte 4** especifica semana e quinzena (escolha do período, texto antigo, ficha, frases do resumo, rascunho, editar e apagar, "Da IA" do aluno). Onde a Parte 1 descreve semana e quinzena em poucas linhas, vale a Parte 4.

Spec da issue #703 (Meta 16, paralela). Implementação na **Meta 17** (P7, #758, do professor e P8, #759, do atleta, do Rafa). O contrato é da
[[decisoes/0019-feedback-escrito-pelo-professor]], aceita em 30/11: **onde esta nota e a ADR divergirem, vale a ADR**. O que ela ainda não define
(nomes de campo e leituras) está em "Dúvidas de contrato", em aberto. Nomes, textos e números de exemplo são **sintéticos**. Nada em `apps/mobile/` muda nesta nota.

## Decisões do Angelo (29/11) que esta spec obedece
| decisão | efeito no desenho |
|---|---|
| o **professor escreve** o feedback de cada treino, do semanal e do quinzenal | tela de escrever, aberta **de dentro da ficha** do aluno |
| a IA aprende com os **10 últimos** feedbacks dele, sem treinar modelo | o aviso de que o texto vai à IA como exemplo |
| **sem filtro de nomes**; aviso curto | "O seu texto vai à IA como exemplo; evite nomes." sempre visível ao escrever |
| o professor pode usar o **rascunho da IA**, revisar e enviar **no nome dele** | "Usar rascunho da IA" preenche o campo; **nada sai sem o toque em Enviar** |
| o aluno vê o do professor **em cima**; o da IA só ao tocar **"Gerar feedback da IA"**, marcado "da IA" | cartão com dois blocos; o botão existe mesmo com o do professor presente |
| o **atleta sem professor** também ganha o botão | o cartão funciona sem professor (só o bloco da IA) |
| acaba o feedback automático por check-in | o app não espera mais texto gerado sozinho (ver "O que muda") |
| semanal e quinzenal, mesma regra; **mensal fora** | só três tipos: treino, semana, quinzena |

---

# Parte 1: o professor escreve

## Onde se entra
Sempre **de dentro da ficha** ([[design/telas/professor-e-conexoes]]). Sem aba nova e sem item solto no menu.
| origem | rota | tipo |
|---|---|---|
| treino do aluno (leitura): botão **"Escrever feedback"** | `/alunos/<atleta_id>/treino/<id>/feedback` | treino |
| ficha, seção Resumo: botão **"Feedback da semana"** | `/alunos/<atleta_id>/feedback/semana` | semana fechada (seg a dom) |
| ficha, seção Resumo: botão **"Feedback da quinzena"** | `/alunos/<atleta_id>/feedback/quinzena` | duas semanas fechadas |

O professor escreve **quando quiser** (decisão 4A): sem prazo, fila nem lembrete; sem push na Meta 17.

A regra "a área é contexto, não prescrição" continua: o feedback comenta o que **já aconteceu**, não manda treino futuro. O campo não
aceita anexo, link nem formatação.

## Escrever feedback
**Objetivo:** em um minuto, escrever (ou partir do rascunho da IA e revisar) e enviar, sabendo para quem vai e o que vai à IA.
```
┌──────────────────────────────────┐
│ ← Treino de Ana Modelo           │
│ Feedback do treino               │  fonte.titulo-tela
│ Corrida · ter, 25/11             │  fonte.rotulo, texto-2 (vem do treino)
│ ┌ (info-outline) ──────────────┐ │  faixa neutra, SEMPRE visível
│ │ O seu texto vai à IA como    │ │
│ │ exemplo; evite nomes.        │ │
│ └──────────────────────────────┘ │
│ Seu feedback para Ana            │  fonte.rotulo, visível (etiqueta)
│ ┌──────────────────────────────┐ │  campo multilinha, mín. 5 linhas, 16
│ │                              │ │
│ │                              │ │
│ └──────────────────────────────┘ │
│ 0/700                            │  contador em texto (700 no treino)
│ [ ✦ Usar rascunho da IA ]        │  secundário, 48
│ [      Enviar para Ana      ]    │  primário, 48, desligado se vazio
│ Ana lê este texto no treino.     │  fonte.rotulo, texto-2, sem pronome
└──────────────────────────────────┘
```
- **De onde vem o aviso:** é frase pronta da API (`aviso_nomes`, ADR 0019, item 7); o app não a escreve. Aparece em **todos** os estados da
  tela com campo (vazio, digitando, com rascunho, enviado, erro e sem exemplos), com teste por estado. Enquanto a frase não chega, o
  campo não abre.
- **O aviso de nomes** é uma faixa fixa **acima do campo**: não some ao rolar nem ao digitar e não é um alerta vermelho (é informação).
  O texto é exatamente "O seu texto vai à IA como exemplo; evite nomes." (decisão do Angelo; condição do Caio para o termo). O leitor
  de tela lê a faixa **antes** do campo.
- **Etiqueta visível** "Seu feedback para <primeiro nome>"; o `placeholder` nunca é a etiqueta.
- **Limite (ADR 0019, item 5):** **700** caracteres no treino e **1.000** na semana e na quinzena. Como o app recebe o número está em aberto
  (A). O contador "n/limite" é texto; a partir de 90% ganha o ícone `info-outline` (nunca só cor).
- **Nada é cortado em silêncio:** o campo **não trava** a digitação nem corta o que foi colado. Acima do limite, o contador mostra "720/700"
  com `info-outline`, aparece "Passou do limite em 20 caracteres." e o botão de enviar (ou salvar) fica desligado. A API recusa com `422`.
- **Rascunho da IA ("Usar rascunho da IA"):**
  - O toque pede o rascunho à API (o professor aciona; nunca é automático). O botão vira "Gerando rascunho..." e fica desligado.
  - **Treino não elegível** (`multiesporte_pai` e `troca`): o botão de rascunho **não aparece**; o professor ainda escreve à mão.
  - **Sem exemplos** (nenhum feedback enviado): o rascunho vem mesmo assim, e a tela diz "Você ainda não tem feedbacks enviados; o rascunho
    vem sem o seu estilo." Como o app sabe disso está em aberto (G).
  - O limite é de **10 rascunhos por hora** por professor (`429` com `espere_s` e `espere_texto`).
  - **Campo vazio:** o rascunho preenche o campo. **Campo com texto:** abre o diálogo "Substituir o que você escreveu pelo rascunho
    da IA?" com "Manter o meu" (foco, primário) e "Substituir". O app nunca apaga texto do professor sem esse passo.
  - Depois de preenchido, sob o campo aparece **"Rascunho da IA: revise antes de enviar."** (`auto-awesome`, texto-2). A linha **some**
    quando o professor edita o texto. Enviar o rascunho sem editar é enviar **no nome dele** (decisão do Angelo): o aluno **não** vê
    marca "da IA" nesse texto.
  - O rascunho usa os 10 últimos feedbacks dele como exemplo; a API decide quais e o app não os mostra.
- **Rodapé:** "<Primeiro nome> lê este texto no treino." Sem pronome ("dela"/"dele"): o app não tem o gênero do aluno e não deve supor (decidido na revisão da #806).
- **Enviar:** o botão leva o nome do aluno ("Enviar para Ana"). Sem diálogo de confirmação, porque o texto é curto e **editável depois**
  (decidido: editar sempre; ver "Editar depois"). Depois de enviar, volta à tela de origem com a faixa "Feedback enviado para Ana." (anunciada).
- **Semana e quinzena:** a mesma tela, com o título "Feedback da semana" ou "Feedback da quinzena" e o período em texto pronto da API
  ("Semana de 17/11 a 23/11"). Acima do campo, um cartão **"Resumo do período"**, só leitura, com as frases e os números que a API
  mandar (semana-padrão, normal, carga e forma); **o app não calcula nada**.
- **Escolher o período:** o texto do período é um botão (alvo 48, com `expand-more`) que abre a lista das semanas **fechadas** (segunda a
  domingo) ou das quinzenas das **últimas 12 semanas**, a mais recente primeiro e já escolhida. A quinzena são duas semanas fechadas
  seguidas, escolhidas pelo fim; a semana em curso não entra. Os períodos vêm da API (leitura em aberto, E). Trocar de período com texto
  não enviado abre o mesmo diálogo de "sair sem enviar".
- **Período sem treino:** "Sem treinos nesta semana." (ou "nesta quinzena."; com ponto, adendo 25). Não há resumo nem rascunho; o campo continua livre para o professor escrever à mão.

### Estados: escrever
| estado | o que aparece | texto |
|---|---|---|
| carregando | esqueleto do cabeçalho, do aviso e do campo; o campo só abre com o aviso na tela | "Carregando..." |
| inicial | campo vazio; Enviar desligado | |
| digitando | contador atualiza | "120/700" |
| acima do limite | contador com ícone; enviar desligado; o texto fica inteiro | "720/700" e "Passou do limite em 20 caracteres." |
| recusado pelo tamanho (`422`) | faixa de erro acima do botão; o texto fica | "O texto passou do limite. Encurte e tente de novo." |
| **já existe feedback** (enviado) | aviso de nomes; campo com o texto atual; "Salvar alterações" no lugar de Enviar; "Apagar feedback" | "Você enviou este feedback em 25/11." |
| sem exemplos | linha neutra sob o campo | "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo." |
| treino não elegível | sem o botão de rascunho | |
| período sem treino | sem cartão de resumo e sem rascunho; campo livre | "Sem treinos nesta semana." |
| gerando rascunho | botão "Gerando rascunho..." desligado | |
| rascunho pronto | campo preenchido e a linha de revisão | "Rascunho da IA: revise antes de enviar." |
| rascunho recusado (checagem do backend) | faixa neutra; campo intacto | "Não foi possível gerar o rascunho agora. Escreva o seu texto." |
| limite do rascunho (`429`) | faixa neutra; botão desligado | "Muitos rascunhos agora. " mais o `espere_texto` da API |
| enviando | botão "Enviando..." desligado; campo travado | |
| enviado | volta à origem com faixa | "Feedback enviado para Ana." |
| erro ao enviar | faixa de erro acima do botão; **o texto fica** | "Não foi possível enviar. Tente de novo." |
| sem internet | idem | "Sem conexão com a internet. Confira o sinal e tente de novo." |
| conexão desfeita (`404`) | tela cheia, a mesma da ficha | "Esta conexão foi desfeita." e "Voltar para Alunos" |
| `401` | `/entrar` | "Seu acesso expirou. Entre de novo." |
| sair com texto não enviado | diálogo | "Sair sem enviar?" e "Seu texto será perdido."; "Continuar escrevendo" (foco) e "Sair" |

**Editar depois (decidido, Angelo 30/11):** o professor edita **sempre**; o aluno vê "editado em dd/mm" sob o texto (texto pronto da
API, `editado_texto`). "Salvar alterações" substitui o texto; sem diálogo e sem histórico. Não há prazo para editar.

**Apagar (ADR 0019, itens 1 e 8):** "Apagar feedback" (terciário, alvo 48, só quando há enviado) retira o texto do aluno (`DELETE`). Pede
confirmação, porque não há desfazer: "Apagar este feedback?" e "Ana deixa de ver o texto."; "Manter" (foco, primário) e "Apagar". Enquanto
apaga, o botão mostra "Apagando..."; depois volta à origem com a faixa "Feedback apagado." (anunciada). Falhou: "Não foi possível apagar.
Tente de novo." e o texto continua lá.

**Privacidade do texto:** o que o professor digita **não** vai para log, armazenamento local, endereço nem captura (é dado de saúde de
terceiro). Só vive em memória enquanto a tela está aberta, como no cartão de feedback do atleta.

---

# Parte 2: o aluno lê

Evolui o cartão "Feedback" de [[design/telas/feedback]], no mesmo lugar da tela do treino (logo abaixo do "Check-in"). **Mudança de
fundo:** o texto automático por check-in **acaba**; o cartão passa a ter até dois blocos, o do professor e o da IA.
```
┌ Feedback ────────────────────────┐
│ DO SEU PROFESSOR                 │  fonte.sobretitulo, ícone person-outline
│ Carlos Exemplo · 25/11           │  fonte.rotulo, texto-2
│ <texto do professor, como veio>  │  fonte.corpo, preserva parágrafos
│ ──────────────────────────────── │
│ [ ✦ Gerar feedback da IA ]       │  secundário, 48, antes do toque
└──────────────────────────────────┘
depois de tocar, abaixo do bloco do professor:
│ (auto-awesome) DA IA             │  selo com ícone + palavra
│ <texto da IA, como veio>         │
│ Gerado pela IA a partir dos seus │  fonte.rotulo, texto-2
│ dados. Não é uma recomendação.   │
```
- **Ordem fixa:** professor em cima. O da IA só aparece **depois do toque** do aluno (nunca por conta própria) e **sempre com o selo
  "Da IA"** (ícone `auto-awesome` mais a palavra, não só cor), em fundo `cor.superficie-2`, para nunca parecer do professor.
- **O botão aparece em todo treino elegível**, até **sem check-in** (decidido pelo Angelo em 30/11), mesmo com o do professor (decisão do Angelo) e **sem professor**: então é o único bloco e o cabeçalho "Do seu
  professor" não existe.
- **Treino não elegível** (`multiesporte_pai` e `troca`): **sem botão**. Se houver texto do professor, o cartão mostra só esse bloco; se não
  houver, o cartão não aparece. Como o app sabe da elegibilidade está em aberto (H).
- **Quando o botão some e volta:** com o texto da IA em dia, o botão **some** e o texto aparece nas próximas aberturas sem novo toque; não há
  "gerar de novo". Se o texto ficar desatualizado (por exemplo, o aluno fez o check-in depois), o botão **volta** e o toque gera outro. Como
  a leitura avisa isso, e se o texto antigo continua visível até o toque, está em aberto (I).
- **Mais de um professor:** um bloco "Do seu professor" **por professor**, cada um com nome e data, separados por uma linha, o enviado mais
  recente primeiro (escolha de design; editar não muda a ordem). Todos ficam acima do bloco da IA. O formato da leitura está em aberto (C).
- **Depois de desconectar**, o texto do professor continua visível ao aluno até a exclusão da conta (Angelo, 30/11).
- **Limite:** até 10 pedidos à IA por hora por aluno; mostrar o texto guardado não conta.
- **"Carlos Exemplo · 25/11"** (autor e data) deve vir pronto da API; o app não monta a frase. Os nomes dos campos estão em aberto (C).
- **Marca "da IA":** vem da API; sem a marca o app não mostra o texto (ADR 0019, item 7). O formato do campo está em aberto (J).
- **Feedbacks antigos (automáticos já gerados):** ficam guardados e **só aparecem no toque** de "Gerar feedback da IA", com o selo "Da
  IA" e sem nova chamada ao provedor (resposta 2A). Para o aluno é o mesmo botão.
- O app **não gera, não corta nem confere** o texto: mostra o que veio.

### Estados: cartão do aluno
| estado | o que aparece | texto |
|---|---|---|
| sem professor e antes do toque | só o botão e uma linha | "Peça um feedback da IA sobre este treino." |
| **treino sem check-in** (decidido, Angelo 30/11) | o cartão e o botão aparecem do mesmo jeito; a IA usa o que existir | (nenhum texto extra) |
| treino não elegível | só o bloco do professor, se houver; sem botão | |
| texto da IA desatualizado | o botão volta | |
| professor escreveu, antes do toque | bloco do professor e o botão | |
| gerando | botão "Gerando..." desligado | |
| da IA pronto e em dia | bloco "Da IA" abaixo do do professor; sem o botão | |
| IA indisponível ou checagem falhou | faixa neutra; o botão volta | texto pronto da API; reserva: "Não foi possível gerar agora. Tente de novo mais tarde." |
| limite (`429`) | faixa neutra; botão desligado | "Muitos pedidos agora. " mais o `espere_texto` da API |
| professor ainda não escreveu | o bloco do professor **não aparece** (sem "aguardando"; o aluno não é cobrado) | |
| erro de rede | faixa acima do botão | "Não foi possível gerar. Tente de novo." |
| sem internet | idem | "Sem conexão com a internet. Confira o sinal e tente de novo." |

## O professor lê o da IA
Na ficha, no treino e no resumo do aluno, o professor vê o texto da IA **só depois que o aluno o pediu**, num bloco separado do dele, com o
selo "Da IA" e `cor.superficie-2`. Sem botão de gerar nem de editar. Antes do pedido do aluno, o bloco não existe (sem "aguardando"). Os
textos ao redor são neutros, sem segunda pessoa: a linha sob o texto é "Gerado pela IA a partir dos dados do aluno. Não é uma
recomendação." Quem escreve essa linha (app ou API) está em aberto (J).

## Resumos semanal e quinzenal no app do atleta
Mesma regra: o do professor em cima, o botão "Gerar feedback da IA" embaixo, selo "Da IA". **Decidido pelo Angelo (30/11): um cartão no
Início quando há resumo novo**, não uma lista na aba Treinos.
```
┌ Resumo da semana ────────────────┐   cartão no Início, só com resumo novo
│ Semana de 17/11 a 23/11          │   fonte.titulo-secao (texto pronto da API)
│ Seu professor escreveu um resumo.│
│ [ Ler resumo ›]                  │   alvo 48
└──────────────────────────────────┘
sem texto novo do professor (ou sem professor):
┌ Resumo da semana ────────────────┐
│ Semana de 17/11 a 23/11          │
│ [ ✦ Gerar feedback da IA ]       │   secundário, 48
└──────────────────────────────────┘
```
- **Só aparece com resumo novo** (ADR 0019, item 6): um texto do professor de semana ou quinzena **enviado ou editado** depois do último que o
  aluno abriu, **ou** a última semana fechada com treino que ele ainda não abriu (então o cartão traz "Gerar feedback da IA"). Sem professor,
  só vale a segunda condição. A API decide o que é novo (`resumo_novo`, citado no roteiro e na #756; formato em aberto, K); o app não calcula
  período nem decide "novo".
- **Um cartão por vez** (o mais recente: quinzena se houver, senão semana), para não poluir o Início; fica abaixo do bloco de check-in
  e acima do panorama. **Some** depois que o aluno toca nele (a abertura é gravada). Não há "Agora não".
- **Tocar no cartão** abre `/resumos/<escopo>/<periodo_inicio>` com o mesmo cartão de dois blocos (professor em cima; "Gerar feedback da IA"
  embaixo; selo "Da IA"). No cartão com o botão da IA, o toque abre a tela e já faz o pedido.
  Os resumos antigos ficam acessíveis em **Conta → Resumos** (lista, mais recente primeiro): fora do Início e das abas.
- **Semana sem treino** não tem resumo: não há cartão da IA. Texto que o professor escreveu à mão aparece normalmente.
- Sem resumo: "Os resumos aparecem aqui quando seu professor escrever ou quando você pedir um à IA." (em Conta → Resumos).

---

# Parte 3: tamanho máximo das frases prontas

**Por quê:** na QA da Meta 15, "Sem treino nos últimos 14 dias" (31 caracteres) quebrou em duas linhas ao lado do botão "Desfazer" na
lista de Alunos. O app só mostra o texto pronto da API, então o **limite é um contrato**: a API escreve a frase já cabendo; o app não a
reescreve e só limita linhas (`numberOfLines`), com o rótulo falado completo.

**Regra de medida** (limites de **design**, não métrica): a 390 de largura, fonte 1x, `fonte.rotulo` (14). Em uma linha de lista com
botão à direita (área de texto de uns 190) cabem cerca de **28 caracteres**; em linha de largura cheia (358), cerca de **44**. Com
fonte do sistema aumentada (até 2x) o texto **pode** quebrar: por isso as listas aceitam **2 linhas** (reticências) sem empurrar o
botão para fora.

| onde | frase | máximo (caracteres) | exemplo dentro do limite |
|---|---|---|---|
| lista de Alunos, "Último treino" | `ultimo_treino_texto` | **28** | "Último treino: ter, 25/11" (25) |
| lista de Alunos, sem treino | a mesma | **28** | **"Sem treino em 14 dias" (21)**; antes "Sem treino nos últimos 14 dias" (31) |
| lista de Alunos, "Conectado desde" | `conectado_texto` | **28** | "Conectado desde 05/11/26" (24) |
| lista de Alunos, convite aberto | validade | **28** (a etiqueta tem 40, da ADR) | "Vale até 01/12, 11:20" (21) |
| Início, linha "Seu professor" | frase visível | **44** (uma linha) | "Carlos e mais 2 veem seus treinos" (33) |
| ficha, cabeçalho | `conectado_texto` | **44** | "Conectada desde 10/11/26" (24) |
| ficha, selos ("Sem check-in", "No normal") | rótulo | **16** | "Sem check-in" (12) |
| ficha, frase de análise (Resumo) | texto do cartão dos 14 dias | **140** (3 linhas a 358) | |
| ficha, check-in recente | data, modalidade, PSE e atalhos | **60** | "ter 25/11 · Corrida · PSE 6 · dor" (33) |
| ficha, seção sem dado | frase da seção | **70** | "Sem dado de recuperação neste dia." (35) |
| faixa de erro ou aviso | uma frase | **90** (2 a 3 linhas) | "Não foi possível gerar o código. Tente de novo." (48) |
| `espere_texto` (429) | frase da API | **40** | "Tente de novo em 12 minutos." (28) |
| resumo do período (cartão do professor) | uma frase por item | **90** | |

**Proposta para a sobra da QA:** trocar "Sem treino nos últimos 14 dias" por **"Sem treino em 14 dias"** (21 caracteres, cabe em uma
linha, mesmo sentido para o professor). A frase vem da API (Duda); o app não a escreve.

**Como se garante:** a API (ou a fixture) tem um teste de **comprimento** por campo da tabela, que falha se passar do máximo; o app tem
uma captura com a **frase mais longa permitida** a 390 e a 360, claro e escuro, sem corte do botão.

---

# Parte 4: semana e quinzena (Meta 18, #773)

Spec das pendências de design que o adendo 25 da ADR 0004 deixou para o período ([[decisoes/0004-contrato-tela-evolucao]]; regras de
período no item 6 da [[decisoes/0019-feedback-escrito-pelo-professor]]). Implementação: #819, #820 (escolha, `periodos[]`,
`periodos_enviados[]`, frases), #823 (rascunho) e #833 (API real), do Rafa. **O app não calcula período, janela nem número:** mostra o
que o `GET .../feedbacks` manda. Exemplos e nomes são **sintéticos** (Ana Modelo).

## Resumo das decisões
| # | pendência | decisão |
|---|---|---|
| 1 | formato do ano no `periodo_texto` | **`dd/mm/aa`**, só quando alguma data do período não é do ano de hoje (confirmado; a constante da #814 fica como está) |
| 2 | onde ficam os `periodos_enviados[]` | na **folha de escolha do período**, seção "Já enviados", acima dos períodos recentes; sem tela nova |
| 3 | entradas na ficha | dois botões no fim da seção **Resumo** da ficha, reabertos |
| 4 | escolha do período | o **último fechado** abre por padrão; tocar no texto do período abre a folha |
| 5 | frases do resumo e "Sem treinos nesta..." | até 90 caracteres, sem segunda pessoa; sem treino, sem rascunho |
| 6 | escrever, rascunho, editar, apagar | contador, diálogos e estados abaixo |
| 7 | "Da IA" do aluno | cartão só leitura, recolhido, só se `feedback_ia` vier |

## 1. Formato do ano no `periodo_texto`
**Confirmado: `dd/mm/aa`**, como o resto do app para datas com ano ("Conectado desde 10/11/26", "Atualizada em dd/mm/aa").
| situação (hoje = 14/12/26) | texto |
|---|---|
| tudo no ano de hoje | "Semana de 08/12 a 14/12" |
| alguma data de outro ano | "Semana de 17/11/25 a 23/11/25" |
| quinzena que cruza o ano | "Quinzena de 29/12/25 a 11/01/26" (**31 caracteres**, o pior caso) |

- **Por quê dois dígitos:** quatro dígitos ("17/11/2025") levam o pior caso a 35 e não ganham clareza no Brasil; `dd/mm/aa` já é o padrão.
- **Por quê "alguma data":** quando uma das pontas é de outro ano, **as duas** levam o ano, para a frase não parecer um erro
  ("29/12/25 a 11/01/26", nunca "29/12 a 11/01/26").
- **Cabe:** 31 < 44 (linha de largura cheia, Parte 3). Em título de tela (`fonte.titulo-secao`, maior) e na folha com fonte a 2x o texto
  **pode quebrar em 2 linhas**: nenhum contêiner de `periodo_texto` fixa a altura nem usa `numberOfLines = 1`; o rótulo falado é o texto inteiro.
- Os dois formatos convivem na mesma lista da folha: é esperado. **O app nunca monta nem reformata** o texto.
- Teste de comprimento (dúvida F da Parte 1): `periodo_texto` ≤ **32** caracteres; a captura do pior caso entra na lista da Parte 3.

## 2. Onde ficam os `periodos_enviados[]` e o caminho até o texto antigo
Sem tela nova, sem aba, sem item de menu. O caminho é **a mesma tela de escrever** com outro `periodo_inicio`.
1. A ficha abre a tela do **último período fechado** (decisão 4).
2. O **texto do período** é um botão (alvo 48, com `expand-more`, como na Parte 1) e abre uma **folha** de baixo para cima, "Escolher período".
3. A folha tem até duas seções, **nesta ordem**:
   - **"Já enviados"** = `periodos_enviados[]`, todos, **de qualquer idade**, o mais recente primeiro, **sem paginação** (rola).
     Cada linha leva a marca **"Enviado"** (ícone `check` mais a palavra). Só existe se a lista não estiver vazia.
   - **"Últimas 12 semanas"** = `periodos[]`, o mais recente primeiro. Uma linha que também está em `periodos_enviados[]`
     (mesmo `periodo_inicio`) leva a marca "Enviado" também. **O app só cruza as duas listas pela chave; não calcula nada.**
4. Um período aparece nas duas seções quando está dentro da janela e tem texto. É de propósito: a seção de cima responde "onde há texto?" e a de baixo "o que pode ser escrito?".
```
┌──────────────────────────────────┐
│ ━━  (alça)                       │
│ Escolher período                 │  fonte.titulo-secao
│ JÁ ENVIADOS             │  fonte.sobretitulo
│ ○ Semana de 08/12 a 14/12 ✓ Enviado│  linha 56, radio
│ ○ Semana de 17/11/25 a 23/11/25  │
│   ✓ Enviado                      │
│ ÚLTIMAS 12 SEMANAS               │
│ ● Semana de 08/12 a 14/12        │  selecionado: ícone + "Selecionado"
│ ○ Semana de 01/12 a 07/12        │
│   ...                            │
│ [ Fechar ]                       │  secundário, 48
└──────────────────────────────────┘
```
- Tocar numa linha **fecha a folha** e recarrega a tela com `GET ...&periodo_inicio=`. A linha selecionada tem o ícone e a palavra
  "Selecionado" (não só o preenchimento do radio).
- **Semana e quinzena não se misturam:** a folha lista só o escopo da tela. Para o outro, volta-se à ficha (dois botões).
- **Fora da janela** (texto antigo, só em `periodos_enviados[]`): a tela abre com o texto dele. Pode **editar** e **apagar** (sem prazo).
  Depois de apagar, o período sai de `periodos_enviados[]` e **não há como escrever outro** nele (a API recusa com `422 periodo_invalido`):
  a tela volta à ficha e o período não aparece mais na folha.
- Sem nenhum texto enviado: a seção "Já enviados" **não aparece** (sem lista vazia nem "nenhum").

## 3. A ficha: entradas de semana e quinzena reabertas
Hoje (app da Meta 17) as duas entradas estão escondidas. Voltam na ficha ([[design/telas/professor-e-conexoes]]), **no fim da seção
Resumo**, num cartão próprio, depois de "Check-ins recentes". A ficha é de leitura primeiro; escrever é a ação seguinte, por isso fica
embaixo e **não** no cabeçalho (onde mora "Perguntar sobre Ana").
```
│ ├ FEEDBACK PARA O PERÍODO ──────┤ │  fonte.sobretitulo
│ │ [ Feedback da semana    › ]   │ │  secundário, 48, largura cheia
│ │ [ Feedback da quinzena  › ]   │ │  secundário, 48
│ │ Comenta o que já aconteceu.   │ │  fonte.rotulo, texto-2
```
- **Rotas:** `/alunos/<atleta_id>/feedback/semana` e `/alunos/<atleta_id>/feedback/quinzena` (Parte 1). O treino segue com o botão
  "Escrever feedback" no treino do aluno.
- Os botões **não** mostram estado ("enviado", "pendente"): a API não manda esse dado na ficha, e **o app não o inventa**. O estado
  vive na tela de escrever e na folha (marca "Enviado").
- Sem treino nas últimas semanas: os botões continuam (o professor pode escrever à mão; ver "Sem treinos").
- Rótulo falado: "Feedback da semana, abre a tela de escrever o feedback da semana".

## 4. A escolha do período
- **Padrão:** o `GET` sem `periodo_inicio` devolve o **último período fechado** (a última semana fechada, ou a quinzena que termina nela). A
  tela abre nele, sem passo de escolha antes.
- **Cabeçalho do período** (sempre no topo, abaixo do título da tela):
```
┌──────────────────────────────────┐
│ ← Ana Modelo                     │
│ Feedback da semana               │  fonte.titulo-tela
│ Semana de 08/12 a 14/12  ⌄       │  botão do período, 48 (expand-more)
```
- **Rótulo falado do botão:** "Semana de 08/12 a 14/12, trocar período".
- Trocar de período **com texto novo não enviado** abre o diálogo "Trocar de período sem enviar?" / "Seu texto será perdido." com
  **"Continuar escrevendo"** (foco) e **"Trocar"**. Sem texto novo, troca direto.
- Trocar recarrega os dados (estado "carregando" abaixo); o aviso de nomes **permanece visível** durante a carga.
- **Quinzena:** o texto do período é "Quinzena de 24/11 a 07/12" (duas semanas). A comparação da forma no resumo é com o
  **domingo anterior à quinzena** (nota do Theo na #756; ver seção 5).
- A janela de 12 semanas e a escolha do período são da API: o app não conta semanas nem sabe qual é "o domingo".

## 5. O resumo do período e as frases
Cartão **"Resumo do período"** acima do campo, só leitura, no lugar do cartão descrito na Parte 1 (que continua valendo para a ideia).
Cada item de `resumo_periodo.frases[]` é **uma linha de lista** (marcador, não numeração), `fonte.corpo`, na ordem que a API mandar.
```
┌ RESUMO DO PERÍODO ───────────────┐
│ • 3 treinos, 155 min e 26,00 km. │
│ • Semana 1, feito/previsto: leve │
│   2/1, intervalado 1/1.          │
│ • Semana 1, carga: 210,0 pontos. │
│ • Condicionamento (CTL) 30,0,    │
│   fadiga (ATL) 28,0, forma (TSB) │
│   +2,0.                          │
│ • CTL: 1,0 abaixo do domingo     │
│   anterior.                      │
│ • O aluno registrou dor em 1     │
│   treino.                        │
└──────────────────────────────────┘
```
(Frases de exemplo da [[metricas/fatos-periodo]]; o texto vem da API, o app não as escreve, corta nem reordena.)
- **Até 90 caracteres por frase** (Parte 3): 2 a 3 linhas a 358, sem corte; com fonte a 2x, o cartão **cresce** e a tela rola. Nunca
  `numberOfLines` no cartão: o professor precisa ler a frase inteira.
- **Sem segunda pessoa:** as frases são do professor sobre o aluno ("O aluno registrou dor em 1 treino."). Os textos fixos do app
  **nesta Parte 4** também evitam "você"; os herdados da Parte 1 ("Seu feedback para Ana", "Você enviou este feedback em 25/11.", da
  API) ficam como estão.
- **Sem treino** (`frases = []`): o cartão mostra só `sem_treinos_texto`: **"Sem treinos nesta semana."** ou **"Sem treinos nesta
  quinzena."** (com ponto; a mesma frase que o aluno lê). **Sem rascunho** (`rascunho_disponivel = false`), mas o **campo continua
  livre**: o professor pode escrever à mão.
- **Quinzena e o "domingo anterior":** a frase de diferença da forma diz "do domingo anterior", certo na semana e ambíguo na
  quinzena. **Pedido à API (Caio, na `frases_periodo`, sem subir `fatos_periodo`):** na quinzena, "CTL: 1,0 abaixo do domingo anterior
  à quinzena." (47 caracteres, cabe nos 90). **Plano B até a API mudar:** o app não reescreve a frase; mostra, **só na quinzena**, uma
  linha fixa sob o cartão, `fonte.rotulo`, texto-2: "Na quinzena, a diferença da forma é em relação ao domingo anterior à quinzena."
  (a linha some quando a API passar a mandar a frase certa; hoje é a #820 que decide qual dos dois usar, e não os dois).
- **Dado faltando:** se a API mandar `frases = []` **e** `sem_treinos_texto = null`, o cartão **não aparece** (sem frase inventada).

## 6. Escrever, rascunho, editar e apagar
A tela segue a Parte 1 (aviso de nomes, etiqueta, campo, "Usar rascunho da IA", enviar, editar, apagar), com as regras do período abaixo.
Onde a Parte 1 e esta seção divergirem, vale esta.
```
┌──────────────────────────────────┐
│ ← Ana Modelo                     │
│ Feedback da semana               │
│ Semana de 08/12 a 14/12  ⌄       │  botão do período, 48
│ ┌ (info-outline) ──────────────┐ │  `aviso_nomes`, SEMPRE visível
│ │ O seu texto vai à IA como    │ │
│ │ exemplo; evite nomes.        │ │
│ └──────────────────────────────┘ │
│ ┌ RESUMO DO PERÍODO ───────────┐ │  seção 5
│ ┌ (auto-awesome) DA IA      ▾ ┐ │  seção 7, só se vier; recolhido
│ Seu feedback para Ana            │  etiqueta visível
│ ┌──────────────────────────────┐ │  campo, mín. 6 linhas, 16
│ └──────────────────────────────┘ │
│ 0/1.000                          │  contador em texto
│ Você ainda não tem feedbacks...  │  `sem_exemplos_texto`, se vier
│ [ ✦ Usar rascunho da IA ]        │  secundário, 48; só se `rascunho_disponivel`
│ [      Enviar para Ana      ]    │  primário, 48
│ [ Apagar feedback ]              │  terciário, 48; só se já existe
│ Ana lê este texto no resumo da   │  fonte.rotulo, texto-2, sem pronome
│ semana.                          │
└──────────────────────────────────┘
```
- **Contador e limite:** "n/1.000" em texto. O número é `limite_caracteres` da API (**1.000 é o valor de hoje; o app nunca o fixa**;
  700 no treino). Conta em **pontos de código**, como a API (um emoji é 1; a quebra de linha é 1). **Nada é cortado em silêncio** (a regra da
  Parte 1 vale): acima do limite o contador mostra "1.020/1.000" com `info-outline`, aparece "Passou do limite em 20 caracteres." e
  Enviar (ou Salvar) fica desligado. A partir de 90% o contador ganha `info-outline`. O leitor de tela **não** lê cada tecla: anuncia ao
  cruzar 90% ("900 de 1.000 caracteres") e ao passar do limite ("Passou do limite em 20 caracteres").
- **Rodapé:** "<Primeiro nome> lê este texto no resumo da semana." (ou "da quinzena."), sem pronome, como na Parte 1.
- **Usar rascunho da IA** (#823): igual à Parte 1 (nunca automático; "Gerando rascunho..."; diálogo "Substituir o que você escreveu pelo
  rascunho da IA?" com **"Manter o meu"** em foco; linha "Rascunho da IA: revise antes de enviar." que some ao editar; enviar sem
  editar é no nome do professor). **Sem treino** e **fora da janela** (`rascunho_disponivel = false`): o botão **não aparece**, como no
  treino não elegível, e o motivo já está na tela (o cartão "Sem treinos nesta semana." ou a linha "Período com mais de 12 semanas...";
  tabela de estados). O app **não** adivinha o motivo: a linha de fora da janela só aparece quando o período veio de `periodos_enviados[]`
  e não de `periodos[]`.
- **Sem exemplos:** `sem_exemplos_texto`, quando vier, é uma linha neutra **sob o campo** (como na Parte 1).
- **Editar:** com texto já enviado, o campo abre com ele, o botão é **"Salvar alterações"** (desligado enquanto o texto é igual ao
  salvo) e a linha "Você enviou este feedback em 25/11." (`enviado_texto`, da API) aparece sob o contador. O aluno vê "editado em
  dd/mm". **Sem prazo para editar, mesmo fora da janela.** Depois de salvar, volta à ficha com "Feedback atualizado para Ana.".
- **Apagar:** a regra da Parte 1 ("Apagar este feedback?" / "Ana deixa de ver o texto."; "Manter" em foco e "Apagar"; "Apagando...";
  faixa "Feedback apagado."; volta à ficha). No período, vale também fora da janela. Apagar é idempotente (`204` também sem texto).
- **Enviar:** sem diálogo. Volta à ficha com "Feedback enviado para Ana." (anunciada).
- **Privacidade:** o texto do professor, o rascunho e o "Da IA" **não** vão a log, endereço, captura nem armazenamento local.

### Estados: semana e quinzena
Somam-se aos de "Estados: escrever" (Parte 1), que valem inteiros (erro ao enviar, sem internet, `401`, enviando, enviado, sair com texto).
| estado | o que aparece | texto |
|---|---|---|
| carregando (abrir ou trocar período) | esqueleto do período, do resumo e do campo; aviso de nomes **visível**; nada do período anterior | "Carregando..." |
| inicial, período com treino | resumo, campo vazio, Enviar desligado | |
| **vazio: sem treinos** | cartão só com `sem_treinos_texto`; campo livre; sem rascunho | "Sem treinos nesta semana." / "Sem treinos nesta quinzena." |
| digitando | contador atualiza | "120/1.000" |
| **excedeu o limite** | contador com ícone; Enviar desligado; o texto fica inteiro | "1.020/1.000" e "Passou do limite em 20 caracteres." |
| `422 texto_longo` (reserva) | faixa de erro; o texto fica | "O texto passou do limite. Encurte e tente de novo." |
| `422 texto_vazio` (reserva) | faixa; o texto fica | "Escreva o texto antes de enviar." |
| já existe feedback | texto atual; "Salvar alterações"; "Apagar feedback" | "Você enviou este feedback em 25/11." |
| **fora da janela, com texto** | texto editável; **sem** rascunho; apagar permitido; linha fixa sob o período | "Período com mais de 12 semanas: só é possível editar ou apagar." |
| rascunho recusado | faixa neutra; campo intacto | `mensagem` da API; reserva: "Não foi possível gerar o rascunho agora. Escreva o seu texto." |
| limite do rascunho (`429`) | faixa neutra; botão desligado | "Muitos rascunhos agora. " mais o `espere_texto` |
| `422 periodo_sem_treino` no rascunho | faixa neutra; recarrega o período | "Este período não tem treinos. Escreva o seu texto." |
| `422 periodo_invalido` ao enviar (a janela andou) | faixa de erro; **o texto fica**; o botão do período em destaque | "Este período não aceita mais texto novo. Escolha outro período." |
| apagado | volta à ficha com faixa | "Feedback apagado." |
| erro ao carregar | tela cheia com `error-outline`, texto e **"Tentar de novo"** (48) | "Não foi possível carregar o período. Tente de novo." |
| erro ao apagar | faixa de erro; o texto continua lá | "Não foi possível apagar. Tente de novo." |
| conexão desfeita (`404`) | tela cheia, a mesma da ficha; o texto digitado é descartado | "Esta conexão foi desfeita." e "Voltar para Alunos" |
| trocar de período com texto novo | diálogo | "Trocar de período sem enviar?" e "Seu texto será perdido."; "Continuar escrevendo" (foco) e "Trocar" |

## 7. O "Da IA" do período que o aluno gerou
Cartão **só leitura**, abaixo do "Resumo do período" e acima do campo. **Aparece só quando `feedback_ia` vem** (a API manda só
`pronto` e em dia, com `exibido_em`; `null` caso contrário: sem cartão, sem linha de explicação, sem "ainda não gerou"). Não diz
**quando** nem **se** o aluno pediu (regra da Parte 1).
```
┌ (auto-awesome) DA IA          ▾ ┐   recolhido; alvo 48; "Mostrar" / "Ocultar"
expandido:
│ <texto, como veio>               │  fonte.corpo, `cor.superficie-2`
│ Gerado pela IA a partir dos dados│  `rodape_texto` da API
│ do aluno. Não é uma recomendação.│
```
- **Recolhido por padrão:** o texto chega a 900 caracteres e empurraria o campo para fora da tela; o professor decide se quer ler.
- O selo é **ícone `auto-awesome` mais a palavra "Da IA"**, com `cor.superficie-2` (nunca só cor), como na Parte 2. O app só mostra o
  texto se `origem_texto = "ia"`.
- **Sem botão de copiar nem de "usar este texto":** o professor escreve o dele (a decisão do Angelo é que o texto enviado é dele,
  e o "Da IA" é do aluno). O texto não vai ao campo.
- O app **não** o gera, não o corta nem o confere. Teste por estado: some quando o período muda e a API manda `null`.

## Acessibilidade (Parte 4)
- **Alvos:** botões e linhas ≥ 48; linhas da folha ≥ 56; o cabeçalho do cartão "Da IA" 48; nada abaixo de 44.
- **Leitor de tela:**
  - Ordem: título, botão do período, aviso de nomes, resumo, "Da IA", etiqueta, campo, contador, rascunho, Enviar, Apagar.
  - O período é um título (nível 2). O resumo é uma lista ("item 2 de 7").
  - A folha é um grupo de rádios, com o título "Escolher período"; cada linha lê "Semana de 08/12 a 14/12, enviado, selecionado".
  - Ao escolher, o foco volta ao botão do período e o app anuncia "Semana de 01/12 a 07/12 carregada" (ou o erro).
  - O cartão "Da IA" lê "Gerado pela IA" e o estado "recolhido" ou "expandido".
  - Faixas de envio, apagar, erro, limite e rascunho são **anunciadas**. Diálogos põem o foco no botão seguro: "Continuar escrevendo", "Manter o meu", "Cancelar".
- **Nada só por cor:** "Enviado" tem ícone e palavra; "Selecionado" idem; "Da IA" idem; excedeu o limite tem ícone, número e frase;
  apagar tem ícone e palavra; erro tem ícone.
- **Tema claro e escuro** (tokens de [[design/tokens]]; o que muda é só o tema, as frases são as mesmas):
  | elemento | token |
  |---|---|
  | cartão do resumo, folha | `cor.superficie` com `cor.borda` |
  | faixa do aviso de nomes e de rascunho | `cor.superficie-2`, texto `cor.texto-2` (7,50:1 no escuro) |
  | cartão "Da IA" | `cor.superficie-2`, texto `cor.texto` |
  | faixa de erro | `cor.erro-suave` com texto `cor.texto` e ícone `cor.erro` |
  | faixa de sucesso | `cor.sucesso-suave` com texto `cor.texto` |
  | "Apagar feedback" | segue a Parte 1 (terciário); se levar `cor.erro`, sobre `cor.superficie` (6,54:1 claro, 7,51:1 escuro) |
  | marca "Enviado" e "Selecionado" | ícone e texto `cor.link` ou `cor.texto` (não o volt como texto sobre claro) |
- Escala de fonte até 2x: o resumo e a folha crescem e rolam; **sem rolagem horizontal**; a 360, sem botão cortado.
- Reduzir movimento: a folha e o recolher do "Da IA" abrem sem animação.
- Capturas de revisão (Rafa, no PR): a 390 e a 360, claro e escuro, com a **quinzena que cruza o ano** (31 caracteres), a frase de 90
  caracteres, a fonte a 2x, o contador em 900 e 1.000, "Sem treinos nesta semana.", fora da janela com texto e o "Da IA" aberto.

## Dúvidas de contrato e de produto (Parte 4)
Letras próprias (P1 a P4), para não colidir com A a L da seção "Dúvidas de contrato".
| # | para quem | dúvida | proposta conservadora |
|---|---|---|---|
| P1 | Caio (`frases_periodo`) | "do domingo anterior" na quinzena (seção 5) | a API manda "do domingo anterior à quinzena"; até lá, o plano B do app |
| P2 | Duda | o `GET` de período fora da janela devolve `resumo_periodo` com frases, ou `null`? | o app mostra o que vier; sem cartão se `frases = []` e `sem_treinos_texto = null` |
| P3 | Duda | o `periodo_texto` entra no teste de comprimento (F) | ≤ 32 caracteres, com o pior caso "Quinzena de 29/12/25 a 11/01/26" |
| P4 | Rafa | marcar "Enviado" na folha | só por cruzamento de `periodo_inicio` entre `periodos[]` e `periodos_enviados[]`, sem cálculo |

Os itens E (leitura do resumo e da lista de períodos), G (sem exemplos: `sem_exemplos_texto`) e A (limite: `limite_caracteres`) da seção
"Em aberto" já têm resposta no adendo 25 da [[decisoes/0004-contrato-tela-evolucao]]; marcados como respondidos na tabela "Em aberto" de "Dúvidas de contrato" (abaixo) em 15/12 (#826), sem mudar a spec. Contrato conferido contra o código no guia [[produto/meta-18-como-rodar]].

Nenhuma decisão aqui precisa do Angelo: o formato do ano, a folha, os botões da ficha e o cartão "Da IA" ficam no que o adendo 25 e as
respostas dele (07/12) já fixaram. **Se ele quiser ver o estado "Enviado" nos botões da ficha**, é contrato novo (a API teria de
mandar) e fica para depois.

## O que muda em relação ao app de hoje
| hoje | depois |
|---|---|
| cartão "Feedback" com texto automático depois do check-in, com estados `pendente`, `desatualizado` e `sem_checkin` | cartão com o do professor em cima e "Gerar feedback da IA" (o app não espera mais geração automática) |
| professor só lê | professor escreve feedback de treino, semana e quinzena pela ficha |
| sem resumos semanal e quinzenal | resumos pelo professor ou pela IA, no toque |
| "Sem treino nos últimos 14 dias" (31 caracteres) | "Sem treino em 14 dias" (21) e a tabela de limites por frase |

## Dúvidas de contrato
As letras de A a F são as da primeira versão desta nota; de G em diante, surgiram na revisão contra a ADR 0019 (#765).

### Respondidas pela ADR 0019
| item | pergunta | resposta |
|---|---|---|
| A (valores) | quanto cabe em cada texto | 700 no treino, 1.000 na semana e na quinzena; `422` acima disso (item 5) |
| B | rota do rascunho, `429` e recusa por checagem | `POST .../feedbacks/rascunho`; 10 por hora, `429` com `espere_s` e `espere_texto`; recusa sem texto (itens 7 a 9) |
| C (edição) | editar depois e histórico | edita sempre; o texto é substituído; o aluno vê `editado_texto` (itens 1 e 8) |
| D | pedir o da IA sem professor e sobre texto antigo | `POST /atletas/{id}/feedback-ia`; o guardado em dia volta sem nova chamada (itens 2 e 8) |
| aviso | de onde vem o aviso de nomes | `aviso_nomes`, frase pronta da API (item 7) |

### Em aberto
Para o contrato fino da Meta 17 (adendo da ADR 0004; Duda e Caio). Esta nota não propõe nomes de campo.
| item | o que falta definir |
|---|---|
| A (campo) | **Respondida** (adendo 25 da ADR 0004, "Professor: tela de escrever"): `limite_caracteres` na leitura, 700 no treino e 1.000 em semana e quinzena. Pergunta original: como o app recebe o limite de cada tipo; o `limite_caracteres` citado antes **não está** na ADR 0019 |
| C (leitura) | campos do nome do autor e da data de envio (a ADR tem a coluna `enviado_em`, não define a leitura); formato com mais de um professor |
| E | **Respondida** (adendo 25, mesma seção): `periodos[]`, `periodos_enviados[]` e `resumo_periodo` (`frases[]` e `sem_treinos_texto`) no `GET`. Pergunta original: leitura do "Resumo do período" e da lista de períodos para a tela do professor (a ADR define o pacote `fatos_periodo@1`, não essa leitura) |
| F | teste de comprimento por campo da Parte 3: a ADR não trata; segue como regra de design |
| G | **Respondida** (adendo 25, mesma seção): `sem_exemplos_texto`, frase pronta ou `null`, calculada na leitura. Pergunta original: como o app sabe que não há exemplos |
| H | como o app sabe que o treino não é elegível |
| I | como a leitura avisa que o texto da IA está desatualizado, e se o antigo continua visível até o toque |
| J | marca "da IA": a ADR 0019 usa `origem_texto = "ia"`; o adendo 24 da [[decisoes/0004-contrato-tela-evolucao]] (status proposto) usa `origem_texto` como frase pronta sob o texto. Definir também quem escreve a linha neutra do professor |
| K | formato do `resumo_novo` |
| L | rota da lista de Conta → Resumos |

## Respostas do Angelo (30/11)
1. **Resumos semanal e quinzenal:** um **cartão no Início** quando há resumo novo (resposta 1b), com a lista em Conta → Resumos.
2. **Editar:** sempre, com "editado em dd/mm" (2a).
3. **O professor vê o da IA:** sim, marcado "Da IA" (3a).
4. **Botão "Gerar feedback da IA":** em todo treino, até sem check-in (5b); a ADR 0019 deixa de fora os não elegíveis.
