---
tipo: design
status: em-uso
dono: lia
atualizado: 2026-12-07
links: [[design/telas/professor-e-conexoes]], [[design/telas/feedback]], [[design/telas/treino]], [[design/telas/checkin]], [[design/identidade-visual-v3]], [[design/tokens]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0013-feedback-automatico]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[produto/roadmap]], [[modulos/mobile]]
---
# Telas: feedback escrito pelo professor e tamanho das frases prontas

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
- **Período sem treino:** "Sem treinos nesta semana". Não há resumo nem rascunho; o campo continua livre para o professor escrever à mão.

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
| período sem treino | sem cartão de resumo e sem rascunho; campo livre | "Sem treinos nesta semana" |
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

## Acessibilidade (toda a nota)
- Alvos ≥ 44 (botões 48). Texto do campo ≥ 16. Escala até 2x sem rolagem horizontal; a 360 sem corte de botão.
- Nada só por cor: "Da IA" tem ícone e palavra; "Rascunho da IA" tem ícone e frase; o contador no limite tem ícone e número.
- Leitor de tela: a faixa de nomes é lida **antes** do campo; envio e erro são anunciados; o diálogo de substituição tem foco no botão
  seguro ("Manter o meu"); o selo "Da IA" é lido como "Gerado pela IA".
- Foco visível em `cor.link` (anel de 2). Reduzir movimento respeitado.
- Ao ar livre: `cor.texto` sobre `cor.superficie`; o volt nunca é texto sobre claro ([[design/identidade-visual-v3]]).

## Privacidade no desenho
- O texto do professor sobre o aluno **não** vai para log, URL, captura nem armazenamento local.
- O aviso de nomes é sempre visível: **não há filtro** de nomes no sistema (decisão do Angelo); o aviso é o controle.
- O aluno **não** vê o aviso nem os exemplos; o professor **não** vê o chat do aluno.
- **O professor vê o feedback da IA** que o aluno gerou (decidido, 30/11): na ficha, no treino e no resumo do aluno, **sempre com o selo "Da IA"** e sem dizer quando o aluno o pediu.
- Repo público: capturas só com Ana Modelo, Bruno Exemplo e Carlos Exemplo.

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
| A (campo) | como o app recebe o limite de cada tipo; o `limite_caracteres` citado antes **não está** na ADR 0019 |
| C (leitura) | campos do nome do autor e da data de envio (a ADR tem a coluna `enviado_em`, não define a leitura); formato com mais de um professor |
| E | leitura do "Resumo do período" e da lista de períodos para a tela do professor (a ADR define o pacote `fatos_periodo@1`, não essa leitura) |
| F | teste de comprimento por campo da Parte 3: a ADR não trata; segue como regra de design |
| G | como o app sabe que não há exemplos |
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
