---
tipo: design
status: em-uso
dono: lia
atualizado: 2026-12-07
links: [[design/telas/professor-e-conexoes]], [[design/telas/feedback]], [[design/telas/treino]], [[design/telas/checkin]], [[design/identidade-visual-v3]], [[design/tokens]], [[decisoes/0013-feedback-automatico]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[produto/roadmap]], [[modulos/mobile]]
---
# Telas: feedback escrito pelo professor e tamanho das frases prontas

Spec da issue #703 (Meta 16, paralela). Implementação na **Meta 17** (P7, #758, do professor e P8, #759, do atleta, do Rafa). O contrato é da
[[decisoes/0019-feedback-escrito-pelo-professor]], aceita em 30/11: onde esta nota supõe um campo, ele está em "Dúvidas de contrato". Nomes, textos e números de
exemplo são **sintéticos**. Nada em `apps/mobile/` muda nesta nota.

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
│ 0/600                            │  contador em texto (limite vem da API)
│ [ ✦ Usar rascunho da IA ]        │  secundário, 48
│ [      Enviar para Ana      ]    │  primário, 48, desligado se vazio
│ Ana lê este texto no treino dela.│  fonte.rotulo, texto-2
└──────────────────────────────────┘
```
- **O aviso de nomes** é uma faixa fixa **acima do campo**: não some ao rolar nem ao digitar e não é um alerta vermelho (é informação).
  O texto é exatamente "O seu texto vai à IA como exemplo; evite nomes." (decisão do Angelo; condição do Caio para o termo). O leitor
  de tela lê a faixa **antes** do campo.
- **Etiqueta visível** "Seu feedback para <primeiro nome>"; o `placeholder` nunca é a etiqueta.
- **Limite:** o tamanho máximo vem da API (`limite_caracteres`, ADR 0019; o 600 do esboço é só exemplo). O app mostra o contador "n/limite"
  em texto e **trava a digitação no limite**; a partir de 90% o contador ganha o ícone `info-outline` (nunca só cor).
- **Rascunho da IA ("Usar rascunho da IA"):**
  - O toque pede o rascunho à API (o professor aciona; nunca é automático). O botão vira "Gerando rascunho..." e fica desligado.
  - **Campo vazio:** o rascunho preenche o campo. **Campo com texto:** abre o diálogo "Substituir o que você escreveu pelo rascunho
    da IA?" com "Manter o meu" (foco, primário) e "Substituir". O app nunca apaga texto do professor sem esse passo.
  - Depois de preenchido, sob o campo aparece **"Rascunho da IA: revise antes de enviar."** (`auto-awesome`, texto-2). A linha **some**
    quando o professor edita o texto. Enviar o rascunho sem editar é enviar **no nome dele** (decisão do Angelo): o aluno **não** vê
    marca "da IA" nesse texto.
  - O rascunho usa os 10 últimos feedbacks dele como exemplo; a API decide quais e o app não os mostra.
- **Enviar:** o botão leva o nome do aluno ("Enviar para Ana"). Sem diálogo de confirmação, porque o texto é curto e **editável depois**
  (decidido: editar sempre; ver "Editar depois"). Depois de enviar, volta à tela de origem com a faixa "Feedback enviado para Ana." (anunciada).
- **Semana e quinzena:** a mesma tela, com o título "Feedback da semana" ou "Feedback da quinzena" e o período em texto pronto da API
  ("Semana de 17/11 a 23/11"). Acima do campo, um cartão **"Resumo do período"**, só leitura, com as frases e os números que a API
  mandar (semana-padrão, normal, carga e forma); **o app não calcula nada**. Sem dado: "Sem dados nesta semana." e o campo continua livre.

### Estados: escrever
| estado | o que aparece | texto |
|---|---|---|
| carregando | esqueleto do cabeçalho e do campo; o aviso de nomes **já visível** | "Carregando..." |
| inicial | campo vazio; Enviar desligado | |
| digitando | contador atualiza | "120/600" |
| **já existe feedback** | campo com o texto atual; "Salvar alterações" no lugar de Enviar | "Você enviou este feedback em 25/11." |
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
API, `editado_em`). "Salvar alterações" substitui o texto; sem diálogo. Não há prazo para editar.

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
│ [ ✦ Gerar feedback da IA ]       │  secundário, 48, sempre presente
└──────────────────────────────────┘
depois de tocar, abaixo do bloco do professor:
│ (auto-awesome) DA IA             │  selo com ícone + palavra
│ <texto da IA, como veio>         │
│ Gerado pela IA a partir dos seus │  fonte.rotulo, texto-2
│ dados. Não é uma recomendação.   │
```
- **Ordem fixa:** professor em cima. O da IA só aparece **depois do toque** do aluno (nunca por conta própria) e **sempre com o selo
  "Da IA"** (ícone `auto-awesome` mais a palavra, não só cor), em fundo `cor.superficie-2`, para nunca parecer do professor.
- **O botão aparece em todo treino**, até **sem check-in** (decidido pelo Angelo em 30/11), mesmo com o do professor (decisão do Angelo) e **sem professor**: então é o único bloco e o cabeçalho "Do seu
  professor" não existe.
- **"Carlos Exemplo · 25/11"** (autor e data) vem pronto da API; o app não monta a frase.
- **Feedbacks antigos (automáticos já gerados):** ficam guardados e **só aparecem no toque** de "Gerar feedback da IA", com o selo "Da
  IA" e sem nova chamada ao provedor (resposta 2A). Para o aluno é o mesmo botão.
- O app **não gera, não corta nem confere** o texto: mostra o que veio.

### Estados: cartão do aluno
| estado | o que aparece | texto |
|---|---|---|
| sem professor e antes do toque | só o botão e uma linha | "Peça um feedback da IA sobre este treino." |
| **treino sem check-in** (decidido, Angelo 30/11) | o cartão e o botão aparecem do mesmo jeito; a IA usa o que existir | (nenhum texto extra) |
| professor escreveu, antes do toque | bloco do professor e o botão | |
| gerando | botão "Gerando..." desligado | |
| da IA pronto | bloco "Da IA" abaixo do do professor | |
| IA indisponível ou checagem falhou | faixa neutra; o botão volta | texto pronto da API; reserva: "Não foi possível gerar agora. Tente de novo mais tarde." |
| limite (`429`) | faixa neutra; botão desligado | "Muitos pedidos agora. " mais o `espere_texto` da API |
| professor ainda não escreveu | o bloco do professor **não aparece** (sem "aguardando"; o aluno não é cobrado) | |
| erro de rede | faixa acima do botão | "Não foi possível gerar. Tente de novo." |
| sem internet | idem | "Sem conexão com a internet. Confira o sinal e tente de novo." |

## Resumos semanal e quinzenal no app do atleta
Mesma regra: o do professor em cima, o botão "Gerar feedback da IA" embaixo, selo "Da IA". **Decidido pelo Angelo (30/11): um cartão no
Início quando há resumo novo**, não uma lista na aba Treinos.
```
┌ Resumo da semana ────────────────┐   cartão no Início, só com resumo novo
│ Semana de 17/11 a 23/11          │   fonte.titulo-secao (texto pronto da API)
│ Seu professor escreveu um resumo.│   ou "Peça um resumo da IA." (sem professor)
│ [ Ler resumo ›]                  │   alvo 48
└──────────────────────────────────┘
```
- **Só aparece com resumo novo:** o do professor ainda não lido, ou, para quem não tem professor ou quer a IA, um **convite** "Peça um
  resumo da IA" **uma vez por período fechado** (segunda a domingo). A API diz quando há resumo novo (`resumo_novo`); o app não calcula
  período nem decide "novo".
- **Um cartão por vez** (o mais recente: quinzena se houver, senão semana), para não poluir o Início; fica abaixo do bloco de check-in
  e acima do panorama. **Some** depois de lido (ou dispensado com "Agora não", que não pune: volta no próximo período).
- **Ler resumo** abre `/resumos/<id>` com o mesmo cartão de dois blocos (professor em cima; "Gerar feedback da IA" embaixo; selo "Da IA").
  Os resumos antigos ficam acessíveis em **Conta → Resumos** (lista, mais recente primeiro): fora do Início e das abas.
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
- **O professor vê o feedback da IA** que o aluno gerou (decidido, 30/11): na ficha e no treino do aluno, **sempre com o selo "Da IA"** e sem dizer quando o aluno o pediu.
- Repo público: capturas só com Ana Modelo, Bruno Exemplo e Carlos Exemplo.

## O que muda em relação ao app de hoje
| hoje | depois |
|---|---|
| cartão "Feedback" com texto automático depois do check-in, com estados `pendente`, `desatualizado` e `sem_checkin` | cartão com o do professor em cima e "Gerar feedback da IA" (o app não espera mais geração automática) |
| professor só lê | professor escreve feedback de treino, semana e quinzena pela ficha |
| sem resumos semanal e quinzenal | resumos pelo professor ou pela IA, no toque |
| "Sem treino nos últimos 14 dias" (31 caracteres) | "Sem treino em 14 dias" (21) e a tabela de limites por frase |

## Dúvidas de contrato (para a ADR 0019, Caio e Duda)
A. `limite_caracteres` vindo da API, por tipo (treino, semana, quinzena).
B. Rota do rascunho sob pedido do professor, com `429` e `espere_texto`; recusa por checagem sem texto parcial.
C. Feedback do professor com `autor_nome`, `escrito_em` e `editado_em`; **editar depois** (a API decide se guarda histórico).
D. "Gerar feedback da IA" pelo atleta sem depender de professor; o texto antigo guardado volta sem nova chamada (2A).
E. Resumo do período para o professor ler ao escrever: frases e números prontos, sem número novo no app.
F. Teste de **comprimento** por campo de texto pronto da tabela da Parte 3.

## Respostas do Angelo (30/11)
1. **Resumos semanal e quinzenal:** um **cartão no Início** quando há resumo novo (resposta 1b), com a lista em Conta → Resumos.
2. **Editar:** sempre, com "editado em dd/mm" (2a).
3. **O professor vê o da IA:** sim, marcado "Da IA" (3a).
4. **Botão "Gerar feedback da IA":** em todo treino, até sem check-in (5b).
