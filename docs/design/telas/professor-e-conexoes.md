---
tipo: design
status: rascunho
dono: lia
atualizado: 2026-11-29
links: [[design/telas/inicio-v5-direcoes]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[design/identidade-visual-v3]], [[design/guia-visual]], [[design/tokens]], [[design/telas/consentimento]], [[design/telas/entrar]], [[design/telas/caixa-do-dia]], [[design/telas/chat]], [[design/telas/semana-padrao]], [[design/telas/treino]], [[decisoes/0015-caixa-do-dia-do-professor]], [[decisoes/0016-login-e-deploy-do-piloto]], [[decisoes/0017-chat-do-atleta]], [[produto/roadmap]], [[modulos/mobile]]
---
# Telas: conexões por código de convite e área do professor

Spec da issue #606 (Meta 14, paralela). Implementação nas **Metas 15** (conexões) e **16** (área do professor e chat do professor).
Contrato das conexões na ADR 0018 (#607, da Duda, em escrita): onde esta nota supõe um campo, ele está em "Dúvidas de contrato"
para o Theo. Visual: [[design/identidade-visual-v3]] (volt `#C6F432`, Barlow Condensed, cantos discretos). Todos os nomes, códigos
e números abaixo são **sintéticos**. Nada em `apps/mobile/` muda nesta nota.

## Decisões do Angelo que esta spec obedece (28/11)
| decisão | efeito no desenho |
|---|---|
| código de convite **gerado pelo professor** | o professor tem a tela de gerar; o atleta só digita |
| **aceite do atleta = consentimento** (com termo) | não existe mais "pedido aguardando" nem tela de consentimento separada: aceitar o código **é** consentir |
| **um papel por conta** (ADR 0016) | conta de professor não digita código; conta de atleta não gera |
| professor vê **tudo, menos a Evolução e as conversas do atleta com o chat** | a ficha não tem Evolução; nenhuma tela do professor mostra chat do atleta; o termo diz isso |
| professor tem **chat próprio sobre cada aluno** (Meta 16) | botão "Perguntar sobre <aluno>" na ficha |
| o professor passa o treino em outra plataforma | **nada de prescrever, agendar ou comentar treino aqui**. A área é contexto e check-in: ler, não escrever |

## Mapa de telas
| rota | tela | quem vê |
|---|---|---|
| `/conexoes` | Conexões do atleta (lista, "Tenho um código", desfazer) | atleta |
| `/conexoes/codigo` | Digitar o código | atleta |
| `/conexoes/aceitar` | Quem convidou, termo e aceite | atleta |
| `/alunos` | Alunos (lista e convites abertos) | professor |
| `/alunos/convidar` | Gerar o código | professor |
| `/alunos/<atleta_id>` | Ficha do aluno | professor |
| `/alunos/<atleta_id>/treino/<id>` | Treino do aluno (leitura) | professor |
| `/alunos/<atleta_id>/chat` | Chat do professor sobre o aluno | professor |
| `/caixa-do-dia` | Caixa do dia v3 | professor |

Sem acesso, tudo leva a `/entrar` ([[design/telas/entrar]]). **Papel errado:** o atleta que abre `/alunos` e o professor que abre
`/conexoes` caem na própria tela inicial, sem mensagem de erro (não é falha, é outro lugar).

### Navegação
- **Atleta:** as 4 abas continuam (Início, Treinos, Evolução, Conta). "Conexões" é uma linha dentro de **Conta**, com o número de
  conexões ("Conexões · 1"). Sem aba nova. A tela `/consentimento` ([[design/telas/consentimento]]) **é substituída** por `/conexoes`.
- **Professor:** 3 abas: **Caixa do dia** (abre aqui), **Alunos**, **Conta**. Computador (a partir de 600): a mesma navegação em
  barra lateral de 200. Sem Início, Treinos nem Evolução: o professor não tem dados próprios de treino.
- Aba ativa: ícone e rótulo, com a barra volt `cor.marca` sob o ícone **e** o rótulo em `cor.texto` (nunca só cor). Alvos de 48.

---

# Parte 1: conexões

## Fluxo em uma página
```
PROFESSOR                                ATLETA
 Alunos → "Convidar aluno"                Conta → Conexões → "Tenho um código"
 gera o código  K7M2-9QXD  ── (WhatsApp, voz, papel; fora do app) ──▶ digita
 (válido 48 h, uso único)                 vê quem convidou + o termo
                                          marca "Li e concordo" → "Aceitar e conectar"
 o aluno aparece na lista  ◀──────────── conexão criada + consentimento gravado
 Os dois podem "Desfazer" a qualquer hora (a conexão some dos dois lados).
```
O app **não envia** o código (sem e-mail, sem serviço novo). Ele oferece **Copiar** e **Compartilhar** (folha de compartilhar do
sistema), e o professor manda pelo canal que já usa.

## Professor: gerar o código (`/alunos/convidar`)
**Objetivo:** em dois toques, ter um código para passar ao aluno, sabendo até quando ele vale.
```
┌──────────────────────────────────┐
│ ← Alunos                         │
│ Convidar aluno                   │  fonte.titulo-tela
│ Gere um código e mande para o    │  fonte.corpo, texto-2
│ aluno. Quando ele digitar e      │
│ aceitar, vocês ficam conectados. │
│ Nome do aluno (opcional)         │  fonte.rotulo, visível
│ ┌──────────────────────────────┐ │  campo 48, até 40 caracteres
│ │ Ex.: Ana                     │ │
│ └──────────────────────────────┘ │
│ Só você vê este nome.            │  fonte.rotulo, texto-2
│ [  Gerar código  ]               │  primário, 48 (antes de gerar)
│                                  │
│ ┌──────────────────────────────┐ │  cartão, depois de gerar
│ │ SEU CÓDIGO                   │ │  fonte.sobretitulo
│ │   K7M2 - 9QXD                │ │  fonte.numero-heroi (Barlow), 56
│ │ Vale até 30/11, 14:20.       │ │  fonte.rotulo
│ │ Serve para uma pessoa só.    │ │
│ │ [ Copiar ]   [ Compartilhar ]│ │  secundário, 48 / primário, 48
│ └──────────────────────────────┘ │
│ O aluno vê o que você vai ter    │  fonte.corpo, texto-2
│ acesso antes de aceitar.         │
└──────────────────────────────────┘
```
- **Nome do aluno (opcional):** a etiqueta da ADR 0018 (item 6). Serve para o professor achar o convite na lista de abertos quando
  tem vários. Até 40 caracteres, teclado de texto, sem autocorreção. Vazio é válido (o botão "Gerar código" nunca fica desligado por
  causa dele). **Só o professor vê:** não vai ao aluno, nem à consulta, nem ao texto de compartilhar. A API **apaga** a etiqueta quando
  o convite é usado, cancelado ou vence; depois de usado, a lista mostra o nome real do aluno conectado. Dica do campo: "Ex.: Ana"
  (dica, não valor). Depois de gerar, o campo e o botão somem e o cartão do código ocupa o lugar; "Gerar outro código" volta ao
  formulário vazio.
- **Alfabeto do código:** 8 caracteres, letras maiúsculas e números **sem** `0 O 1 I L` (confusão ao ditar ou ler no sol). Mostrado
  em dois grupos de 4 com hífen; o campo do atleta aceita com ou sem hífen, maiúscula ou minúscula.
- **Leitor de tela** lê o código **caractere a caractere** ("K, 7, M, 2, ...") com `accessibilityLabel` próprio, não a palavra.
- **Copiar** → anúncio e faixa curta "Código copiado." (3 s, visível e anunciada). **Compartilhar** abre a folha do sistema com a frase pronta (vem do app, sem
  dado de saúde, **sem a etiqueta e sem o nome do aluno**): "Seu código para conectar ao meu acompanhamento no Pulso: K7M2-9QXD. Vale até 30/11, 14:20." O Angelo decidiu usar o nome Pulso (29/11), contra a recomendação da Lia; o nome vem de **uma constante do app**, para trocar num lugar só se a marca mudar. Se o aluno ainda não tem o Pulso, a frase sozinha não diz onde achar: o professor acrescenta o que quiser antes de enviar (a folha permite editar). Cancelar a folha não é erro (sem faixa).
- **O código aparece uma vez** (ADR 0018, item 1): só no cartão logo após gerar. Se o professor sair da tela, ele **não** volta a ver o código; cancela o convite e gera outro. A tela avisa embaixo do cartão: "Anote ou envie agora. O código não aparece de novo."
- Validade e uso único **vêm da API** (`expira_em`); o app só formata a data. Validade de 48 h e uso único: **decidido** (pergunta 3). Ao gerar, o convite entra em "Convites abertos" da lista de alunos.
- Um professor pode ter **vários convites abertos** (um por aluno novo); cada "Gerar código" cria outro.

### Estados: gerar
| estado | o que aparece | texto |
|---|---|---|
| inicial | botão "Gerar código" | |
| gerando | botão desligado | "Gerando..." |
| pronto | o cartão do código | |
| erro de rede | faixa de erro acima do botão; **o nome digitado fica** | "Não foi possível gerar o código. Tente de novo." |
| gerou mas a resposta se perdeu | o app não tem o código (a API só o mostra uma vez); o convite sem código aparece em "Convites abertos" | "Não deu para mostrar o código. Cancele o convite em Alunos e gere outro." (raro; evita código duplicado) |
| limite de **20 convites abertos** (`409` `limite_de_convites_abertos`) | faixa neutra (`info-outline`) acima do botão, com o botão "Ver convites abertos" que leva a `/alunos` | "Você já tem 20 convites abertos. Cancele um que não vai usar e tente de novo." Não há tempo a esperar |
| limite de **10 criados por hora** (`429` com `espere_texto`) | faixa neutra, botão desligado | "Você criou muitos convites nesta hora. " + `espere_texto` (frase inteira pronta da API, ex.: "Tente de novo em 12 minutos."; o app não calcula) |
| campo com mais de 40 caracteres | o campo corta em 40 e mostra o contador "40/40" (texto, não só cor) | |
| sem conexão com a internet | faixa de erro, botão continua ativo | "Sem conexão com a internet. Confira o sinal e tente de novo." (vale também para erro de rede) |
| sem acesso (`401`) | `/entrar` | "Seu acesso expirou. Entre de novo." |
| conta não é de professor (`404`, uniforme da ADR 0018) | volta ao início da conta | (sem texto) |

## Atleta: digitar o código (`/conexoes/codigo`)
**Objetivo:** digitar sem errar e saber para quem está indo.
```
┌──────────────────────────────────┐
│ ← Conexões                       │
│ Tenho um código                  │  fonte.titulo-tela
│ Digite o código que seu professor│  fonte.corpo, texto-2
│ mandou.                          │
│ Código                           │  fonte.rotulo, visível
│ ┌──────────────────────────────┐ │  campo 56, fonte.numero-grande, 8 posições
│ │ K7M2 - 9QXD                  │ │  autocapitalizar, sem autocorreção
│ └──────────────────────────────┘ │
│ [  Continuar  ]                  │  primário, 48, desligado até 8 caracteres
└──────────────────────────────────┘
```
- "Continuar" **consulta** o código (não conecta ainda) e abre `/conexoes/aceitar` com o nome de quem convidou.
- Colar funciona; espaços e hífens são ignorados. Teclado de texto, não numérico.
- **Uma mensagem para todo erro de código**: não existe, **venceu**, **já foi usado** ou **foi cancelado** voltam o mesmo `404`
  `convite_invalido` (ADR 0018, item 2), para não ensinar a adivinhar. O app **não consegue** distinguir os quatro casos e **não tenta**:
  "Código não encontrado ou não vale mais. Peça um novo ao seu professor."
- **Tentativas:** **5 falhas em 15 minutos** (por conta) fazem a API devolver `429` com `espere_s` e `espere_texto` prontos (como no
  chat). Enquanto durar, **até o código certo** é recusado; por isso o app mostra o tempo e **desliga "Continuar"** (não deixa insistir).
  O campo e o que foi digitado ficam. O app não calcula o tempo.

### Estados: digitar
| estado | texto |
|---|---|
| vazio | campo com dica "Ex.: K7M2-9QXD" (dica, não valor) |
| consultando | botão "Verificando..." desligado |
| código inválido | "Código não encontrado ou não vale mais. Peça um novo ao seu professor." (`error-outline`, junto do campo) |
| código vencido, usado ou cancelado | o **mesmo** texto de "código inválido", sem dizer qual dos três (decisão da ADR 0018) |
| muitas tentativas (`429`, 5 falhas em 15 min) | faixa neutra (`info-outline`) acima do botão, botão desligado: "Muitas tentativas. " + `espere_texto`, que é **frase inteira** pronta da API (ex.: "Tente de novo em 12 minutos."). Sem `espere_texto`: "Muitas tentativas. Tente de novo em alguns minutos." |
| sem conexão com a internet | "Sem conexão com a internet. Confira o sinal e tente de novo." (o campo mantém o código) |
| erro de rede | "Não foi possível falar com o servidor. Tente de novo." |
| **conta é de professor** | tela inteira no lugar do campo: `info-outline` e "Esta conta é de professor. Para conectar como atleta, entre com outra conta." |
| **já conectado a este professor** (`409` `ja_conectado`, **sem gastar o código**) | "Você já está conectado a Carlos Exemplo." com "Ver conexões" |

## Atleta: quem convidou, termo e aceite (`/conexoes/aceitar`)
Evolui a tela do termo de [[design/telas/consentimento]]: **o termo é o mesmo mecanismo** (texto e versão vêm da API, faixa de
provisório, caixa "Li e concordo" desmarcada) e agora **o botão conecta**.
```
┌──────────────────────────────────┐
│ ← Voltar                         │
│ Conectar com seu professor       │  fonte.titulo-tela
│ ┌ (warning-amber) TEXTO PROVISÓRIO ┐│  igual à spec do consentimento
│ │ Este texto ainda não foi revisto ││
│ └──────────────────────────────────┘│
│ Carlos Exemplo quer acompanhar   │  fonte.titulo-secao
│ seus treinos.                    │
│ ┌ O que ele vai ver ───────────┐ │  cartão, ícone visibility
│ │ ✓ Treinos, check-ins e       │ │  ícone check, texto (não só cor)
│ │   feedback                   │ │
│ │ ✓ Carga e recuperação        │ │
│ │ ✓ Clima e semana-padrão      │ │
│ ├ O que ele NÃO vai ver ───────┤ │  ícone visibility-off
│ │ ✕ A sua Evolução             │ │
│ │ ✕ Suas conversas com o chat  │ │
│ └──────────────────────────────┘ │
│ (texto do termo, da API, inteiro)│  fonte.corpo, sem recolher
│ [ ] Li e concordo                │  alvo 48
│ [ Aceitar e conectar ]           │  primário, 48, desligado até marcar
│ Você pode desfazer a conexão     │  fonte.rotulo, texto-2
│ quando quiser, em Conexões.      │
└──────────────────────────────────┘
```
- O cartão "O que ele vai ver / não vai ver" **resume visualmente** o que o **texto do termo** (da API, da Nina) já diz por extenso. As
  duas listas vêm da API junto do termo (`escopo.ve[]`, `escopo.nao_ve[]`), para **nunca divergirem do texto** e para o app não
  decidir permissão (dúvida de contrato A). A tela **não resume nem corta** o termo.
- O termo **precisa dizer** (para a Nina): o professor vê tudo isso; **não** vê Evolução nem conversas com o chat; um resumo do
  treino vai ao serviço de IA (como no termo atual); como desfazer.
- Botão com a ação: "Aceitar e conectar" (não "OK"). Sem pré-marcar, sem "aceitar tudo".
- **Aceitar = consentir:** a API grava `termo_versao` e hora junto da conexão (uma operação só).

### Estados: aceitar
| estado | texto |
|---|---|
| carregando termo e convite | "Carregando..." (esqueleto) |
| pronto | a tela acima |
| conectando | botão "Conectando..." desligado |
| **conectado** | volta a `/conexoes` com o cartão novo e a faixa visível "Você está conectado a Carlos Exemplo." (fica até sair da tela; anunciada) |
| código venceu, foi usado ou cancelado entre a consulta e o aceite (`404` `convite_invalido`) | volta ao campo, com o aviso: "Este código não vale mais. Peça um novo ao seu professor." |
| muitas tentativas (`429`) no aceite | faixa acima do botão, caixa continua marcada: "Muitas tentativas. " + `espere_texto` (frase inteira da API) |
| já conectado (`409` `ja_conectado`) | "Você já está conectado a Carlos Exemplo." com "Ver conexões" |
| sem conexão com a internet | faixa acima do botão, caixa continua marcada: "Sem conexão com a internet. Confira o sinal e tente de novo." |
| termo mudou (`409`) | termo recarregado, caixa desmarcada: "O texto do termo mudou. Leia de novo antes de aceitar." |
| erro de rede | faixa acima do botão, caixa continua marcada: "Não foi possível conectar. Tente de novo." |

## Atleta: lista de conexões (`/conexoes`)
```
┌──────────────────────────────────┐
│ ← Conta                          │
│ Conexões                         │  fonte.titulo-tela
│ Quem pode ver os seus treinos.   │
│ ┌──────────────────────────────┐ │
│ │ Carlos Exemplo               │ │  fonte.titulo-secao
│ │ (check-circle) Conectado     │ │  ícone + palavra, texto-2
│ │ desde 10/11/26               │ │
│ │ [ O que ele vê ] [ Desfazer ]│ │  secundários, 48
│ └──────────────────────────────┘ │
│ [  Tenho um código  ]            │  primário, 48
└──────────────────────────────────┘
```
- **Vários professores são possíveis** (atleta de multisporte pode ter um para corrida e outro para natação): **aqui**, em
  Conta → Conexões, há **um cartão por professor**, em ordem por nome (pergunta 4). **No Início** o atleta vê uma **linha resumida**
  (decisão 6 do Angelo, 29/11), que **abre esta lista**: ver [[design/telas/inicio-v5-direcoes]], bloco "Seu professor".
- O botão "Tenho um código" **continua** com conexões existentes: é assim que o atleta adiciona o segundo professor.
- "O que ele vê" abre um diálogo com as mesmas duas listas (vê / não vê) e o texto do termo que ele aceitou, com a versão.
- **Desfazer** abre diálogo:
```
┌ Desfazer a conexão? ─────────────┐
│ Carlos Exemplo deixa de ver os   │
│ seus treinos agora. Para voltar  │
│ a ver, você precisa de um código │
│ novo.                            │
│ [  Cancelar  ]  [  Desfazer  ]   │  "Cancelar" primário (foco); "Desfazer" secundário
└──────────────────────────────────┘
```
- Um passo, sem senha (proteção do atleta). Anúncio: "Conexão desfeita." Efeito **imediato** nos dois lados (ver "Quando a conexão
  acaba", abaixo).
- Diferente do desenho antigo, desfazer **apaga a conexão** em vez de deixar "aguardando": não há mais pedido do professor (pergunta 2).

### Estados: lista do atleta
| estado | texto |
|---|---|
| carregando | "Carregando..." (esqueleto de 1 cartão) |
| **vazio** (sem conexão) | linha de pulso, "Você ainda não está conectado a nenhum professor." e, abaixo, "Seu professor gera um código no app. Quando tiver, toque em Tenho um código." com o botão |
| com cartões | acima |
| erro de rede | `wifi-off`, "Não foi possível falar com o servidor", "Tentar de novo" |
| desfazendo | botão "Desfazendo..." |
| erro ao desfazer | "Não foi possível desfazer. Tente de novo." (a conexão continua) |

## Professor: lista de alunos (`/alunos`)
**Objetivo:** ver quem está conectado, quem foi convidado e abrir a ficha. Sem ranking e sem "atenção": a ordem de atenção é da Caixa do
dia; aqui é **ordem alfabética**, para achar rápido.
```
┌──────────────────────────────────┐
│ Alunos                  [+ Convidar]│  título; botão alvo 48
│ ┌ CONVITES ABERTOS ────────────┐ │  só se houver
│ │ Ana · vale até 30/11, 14:20  │ │  fonte.rotulo; etiqueta, ou "Sem nome"
│ │ [ Cancelar convite ]         │ │  secundário, 48
│ └──────────────────────────────┘ │
│ ALUNOS · 2                       │  fonte.sobretitulo
│ ┌──────────────────────────────┐ │
│ │ [AM] Ana Modelo           ›  │ │  iniciais num quadrado superficie-2, raio 8
│ │ Último treino: ter, 25/11    │ │  fonte.rotulo, texto-2
│ ├──────────────────────────────┤ │
│ │ [BE] Bruno Exemplo        ›  │ │
│ │ Sem treino nos últimos 14 dias │
│ └──────────────────────────────┘ │
└──────────────────────────────────┘
```
- Cada linha é um alvo único (≥ 56 de altura), leva à ficha. "Último treino" vem pronto da API (texto); sem treino, a frase acima.
- **Convites abertos não têm "Copiar":** a API **não guarda o código em claro** (só o hash, ADR 0018, item 1) e o mostra uma vez, ao
  gerar. A linha mostra a **etiqueta** (ou "Sem nome"), a validade e **Cancelar convite**. Esta nota dizia o contrário antes da ADR;
  vale a ADR. Convite **vencido** sai da lista de abertos; **usado** vira aluno na lista abaixo (a etiqueta é apagada).
- **Cancelar convite** pede confirmação curta ("Cancelar este convite? O código deixa de valer.") e some da lista. Depois de cancelar,
  quem tentar o código recebe o mesmo "Código não encontrado ou não vale mais.".
- **Provisório até a ficha (Meta 16):** na Meta 15 não há ficha, então "Desfazer conexão" fica como botão **"Desfazer"** na linha do aluno (alvo 48, rótulo "Desfazer conexão com <nome>", diálogo com foco em "Cancelar"). Quando a ficha existir, o desfazer volta ao menu "⋯" dela e sai da linha. Sem treino, a linha diz "Sem treino nos últimos 14 dias" (rótulo fixo do app quando o texto da API vem vazio).
- Computador: lista à esquerda (360) e ficha à direita (mestre e detalhe); no celular, telas empilhadas.

### Estados: alunos
| estado | texto |
|---|---|
| carregando | "Carregando seus alunos..." |
| **vazio** | linha de pulso, "Você ainda não tem alunos conectados." e "Gere um código e mande para o primeiro aluno." com o botão "Convidar aluno" |
| só convites abertos | seção de convites e, abaixo, a frase do vazio |
| erro de rede | "Não foi possível falar com o servidor", "Tentar de novo" |
| outro erro | "Não foi possível carregar. Tente de novo mais tarde." |
| `401` | `/entrar` |

## Quando a conexão acaba (qualquer um desfaz)
- **Para o atleta:** o cartão some da lista.
- **Para o professor:** o aluno **some na leitura seguinte**, junto da caixa do dia e dos treinos. Quem está **dentro da ficha** vê, na
  próxima chamada (`404`, nunca `403`: a API não confirma que a conexão existiu), a tela cheia: `info-outline`, "Esta conexão foi desfeita." e o botão "Voltar para Alunos". Não
  diz **quem** desfez nem por quê.
- **Professor desfaz:** "Desfazer conexão" no menu "⋯" da ficha, com o diálogo: "Você deixa de ver os treinos de Ana Modelo. Para voltar a
  ver, ela precisa aceitar um código novo." O que o professor já gravou (por exemplo o tipo corrigido de um treino, [[design/telas/caixa-do-dia]])
  **fica** com o atleta.
- Sem aviso ao outro lado no app (não há notificação). Se perguntarem, quem convidou explica.

---

# Parte 2: área do professor

## Ficha do aluno (`/alunos/<atleta_id>`)
**Objetivo:** o professor chega do outro app com uma pergunta ("como a Ana está?") e em **um minuto** vê o recente, sem rolar a vida
toda. Ele **lê**; não escreve treino. Tom neutro, sem "alerta", sem juízo, sem conselho (as frases de dado vêm da API).

**Hierarquia, de cima para baixo:**
1. Cabeçalho: nome, "Conectada desde 10/11/26" e o botão **Perguntar sobre Ana** (entrada do chat, primário, 48).
2. Seletor de seções com texto (não só ícone): **Resumo · Treinos · Semana**.
3. Conteúdo da seção.

```
┌──────────────────────────────────┐
│ ← Alunos                    (⋯)  │
│ Ana Modelo                       │  fonte.titulo-tela
│ Conectada desde 10/11/26         │  fonte.rotulo, texto-2
│ [ ✦ Perguntar sobre Ana ]        │  primário, 48 (chat do professor)
│ ┌Resumo┬Treinos┬Semana┐          │  segmentado, alvo 44, ativo: volt + texto forte
│ ├──────┴───────┴──────┤          │
│ │ ÚLTIMOS 14 DIAS               │ │  cartão (mesmo da Início v3)
│ │ Condicionamento 44  Fadiga 58 │ │  fonte.numero-grande; duas linhas, cheia e tracejada
│ │ (gráfico quinzenal, 2 linhas) │ │
│ │ <frase de análise da API>     │ │
│ ├ RECUPERAÇÃO ──────────────────┤ │
│ │ Sono, FC de repouso e HRV     │ │  só o que a API devolve, com data
│ ├ CHECK-INS RECENTES ───────────┤ │
│ │ ter 25/11 · Corrida · PSE 6   │ │
│ │ ✓ Respondeu  · dor no joelho  │ │  texto, não só cor
│ └───────────────────────────────┘ │
└──────────────────────────────────┘
```
**Resumo** (a primeira seção, abre sempre nela):
- **Últimos 14 dias:** o mesmo cartão e a mesma frase de análise do Início do atleta ([[design/telas/inicio-atleta-v3]]): carga
  (condicionamento e fadiga, como **estimativa**, com "aprendendo" quando a API disser) e `numero-grande`. O app não calcula.
- **Recuperação diária** ([[decisoes/0014-recuperacao-diaria]]): os campos e textos que a API manda, com a data. Dia sem dado: "Sem
  dado de recuperação neste dia." (nunca zero).
- **Check-ins recentes:** últimos 5, uma linha cada: data, modalidade, PSE e os atalhos marcados em palavras ("dor", "sono ruim").
  Treino **sem** check-in: selo "Sem check-in" (ícone + texto, `cor.alerta`).
- A **observação livre** do atleta segue a regra da caixa do dia: **só dentro do treino aberto**, nunca na lista.

**Treinos** (lista, `inicio-v3` como padrão do cartão): modalidade com ícone e nome, data, valor principal em Barlow (pace em `m:ss`,
FC em bpm, como o contrato), selo "No normal" / "Fora do normal" **só se a API mandar**. Filtro por modalidade (alvo 44) e "Ver mais".
Toque abre o **treino do aluno** (leitura).

**Treino do aluno:** a mesma ordem aprovada da tela do treino ([[design/telas/treino]]): como foi, comparado ao normal, o que o
atleta respondeu (check-in), os tiros, contexto (clima e feedback). **Somente leitura:** sem botão de confirmar nem editar na ficha
(a correção do tipo continua só na caixa do dia). Falta "Evolução" de propósito: **nenhum link, botão ou aba leva à Evolução do aluno.**

**Semana:** a semana-padrão do aluno ([[design/telas/semana-padrao]]) em leitura, com "Atualizada em dd/mm/aa". Sem semana: "Ana ainda
não montou a semana-padrão."

### O que a ficha **não** tem (e por quê)
| fora | por quê |
|---|---|
| Evolução | decisão 7 do Angelo |
| conversas do atleta com o chat | decisão 7; nem lista, nem contagem, nem "ela perguntou algo" |
| criar, mover ou comentar treino | o treino é passado em outra plataforma; aqui é contexto e check-in |
| ranking entre alunos, notas, "risco" | produto não julga atleta; ver [[design/telas/caixa-do-dia]] |

### Estados: ficha
| estado | o que aparece | texto |
|---|---|---|
| carregando | esqueleto do cabeçalho e de 2 cartões | "Carregando a ficha de Ana..." |
| aluno sem treino ainda | seção Resumo com linha de pulso | "Ana ainda não tem treinos. Quando ela sincronizar o primeiro, ele aparece aqui." |
| seção sem dado | frase da seção (acima) | |
| carga "aprendendo" | cartão com selo | texto da API ("aprendendo") |
| erro de rede | `wifi-off` e "Tentar de novo" | "Não foi possível falar com o servidor" |
| conexão desfeita (`404`) | tela cheia | "Esta conexão foi desfeita." |
| `401` | `/entrar` | "Seu acesso expirou. Entre de novo." |

## Caixa do dia v3 (`/caixa-do-dia`)
Mudanças sobre [[design/telas/caixa-do-dia]] (que **continua valendo** em conteúdo, motivos e lote):
1. **Identidade v3:** `cor.destaque` → `cor.link`/`cor.botao`; cantos 12/8/10; títulos curtos e números em Barlow Condensed; volt só em
   preenchimento (aba ativa, barra de seleção), nunca texto sobre o claro.
2. **É a aba inicial do professor**, não mais "só pelo endereço direto". O `EXPO_PUBLIC_PROFESSOR_ID` some: o professor vem da **sessão**.
3. **Nome do aluno é link para a ficha** (`/alunos/<id>`), com `›` e alvo da linha inteira.
4. **Atleta sem motivo** continua em linha compacta; "Nada a destacar nos últimos 7 dias." como hoje.
5. **Vazio novo**, sem alunos conectados: "Você ainda não tem alunos conectados." e o botão "Convidar aluno".
6. Sem Evolução: o detalhe do treino aberto na caixa **não** acrescenta nada ao que a spec já mostra.

## Chat do professor (`/alunos/<atleta_id>/chat`)
Mesma tela de [[design/telas/chat]], com estas diferenças. A implementação é da Meta 16; **o escopo da ferramenta é da ADR 0017**.
| item | chat do atleta | chat do professor |
|---|---|---|
| cabeçalho | "Pergunte ao seu treino" | "Sobre Ana Modelo" com `‹` para a ficha |
| sobre quem | o próprio atleta | **um aluno por conversa**, fixo pela rota; não dá para trocar de aluno dentro da conversa |
| perguntas prontas (sintéticas, vêm da API) | "Como foi meu último treino?" | "Como foi a semana da Ana?", "Quais treinos dela estiveram fora do normal?", "Ela respondeu os check-ins?" |
| aviso fixo sob o cabeçalho | | "Só você vê esta conversa. Ana não vê o que você pergunta." (`lock-outline`) |
| links nas respostas | treino e Evolução | **só treino do aluno**; **nunca Evolução** |
| conversas | lista do atleta | lista **por aluno**; apagadas se a conexão for desfeita (pergunta 5) |
| recusa | fora de tema | fora de tema **e** o que o professor não pode ver: "Não consigo mostrar isso. Ana não compartilha a Evolução nem as conversas dela." |
| pedido de mudar treino | encaminha ao professor | "O treino é passado na sua outra plataforma. Aqui eu só consulto o histórico dela." |
- Estados de espera, limite, erro e copiar/👍/👎: **iguais** à spec do chat.
- Números vêm do código e passam nas checagens; nenhum número novo é inventado ([[decisoes/0017-chat-do-atleta]]).

## Acessibilidade (toda a nota)
- Alvos ≥ 44 (botões 48, linhas de lista ≥ 56); texto corrido ≥ 16 em formulários e ≥ 14 no resto; escala até 2x, números grandes até 1,3x.
- Nada só por cor: "Conectado" tem `check-circle-outline` + palavra; "vê / não vê" tem ✓ / ✕ **e** o título da lista; abas e segmentos têm
  texto; "Sem check-in" tem ícone e palavra.
- Ao ar livre: `cor.texto` sobre `cor.superficie` (16,94 claro), código de convite em Barlow 800 a 56, alto contraste; o volt nunca é
  texto sobre claro ([[design/identidade-visual-v3]]).
- Leitor de tela: o código lido caractere a caractere; a faixa "Conectado"/"Conexão desfeita"/"Código copiado" é anunciada; diálogos
  com foco em "Cancelar" e Esc fecha; o segmentado é `tablist` com o estado selecionado.
- Foco visível em `cor.link` (anel de 2). Celular de 360 de largura sem rolagem horizontal; reduzir movimento respeitado.

## Privacidade no desenho
- Dado de saúde só com conexão válida **no servidor**: o app esconde, a API recusa.
- **Código de convite não é segredo de longo prazo**, mas é credencial de curto prazo: não vai para log, nem para o endereço da tela, nem
  para captura. Em esboço e teste, só códigos sintéticos como `K7M2-9QXD`.
- O professor **não** vê quantas vezes o aluno falou com o chat, nem se falou.
- O nome do aluno aparece na lista e no cabeçalho da ficha; **nunca** em título de aba do navegador nem em endereço (usa id).
- Repo público: capturas das telas só com os alunos fictícios desta nota.

## O que muda em relação ao app de hoje
| hoje | depois |
|---|---|
| `/consentimento`: lista de professores e termo, vínculo criado por quem opera o piloto | `/conexoes`: **código de convite**; aceitar = consentir; desfazer apaga a conexão |
| caixa do dia só por endereço, professor fixo por variável | login de professor, 3 abas, caixa do dia como aba inicial |
| sem ficha do aluno | ficha com Resumo, Treinos e Semana, e o chat do professor |
| "Retirar consentimento" deixa o vínculo "aguardando" | "Desfazer" encerra a conexão; voltar exige código novo |
| termo fala de um professor "pedindo" | termo novo (Nina, Meta 15): o que o professor vê e **não** vê |

## Dúvidas de contrato (respondidas na ADR 0018, item 9)
A lista abaixo é o que a tela pediu; **vale o que a ADR 0018 decidiu**. Diferenças que importam à tela: o código inválido, vencido ou usado volta `404` `convite_invalido` (no lugar do campo `valido` de B) e o papel errado e o aluno desfeito voltam `404` uniforme, nunca `403`. Como a API não diz "papel errado", o app escolhe a tela "Esta conta é de professor" **pelo papel da sessão** (G), sem esperar o erro.
A. **Escopo no termo:** `GET /termo-de-consentimento` devolver também `escopo.ve[]` e `escopo.nao_ve[]` (textos prontos), para a tela
   do aceite e o diálogo "O que ele vê" nunca divergirem do texto.
B. **Consulta antes de aceitar:** uma rota que, dado o código, devolva só `professor.nome` e `valido` **sem criar nada**; aceitar é
   outra chamada. Idem 429 com `espere_texto` nas tentativas erradas.
C. **Convite:** campos `codigo`, `expira_em`, `estado` (`aberto`, `usado`, `cancelado`, `vencido`); listar os abertos do professor;
   `DELETE` para cancelar; limite de convites abertos por professor; código **sem** `0 O 1 I L`, 8 caracteres.
D. **Aceitar:** uma operação que cria a conexão e grava `termo_versao` + hora; `409` se a versão do termo mudou; `409` se a conta é
   de professor: `404` uniforme (ADR 0018).
E. **Desfazer:** `DELETE` da conexão pelos **dois** lados; após isso, leituras do professor devolvem `404`; o que fazer com as
   **conversas do chat do professor** sobre aquele aluno (apagar, guardar?).
F. **Ficha:** `GET /professores/{id}/alunos` (nome, `conectado_desde`, `ultimo_treino_texto` pronto) e rotas da ficha com o mesmo
   contrato dos treinos do atleta, **sem** Evolução e **sem** chat.
G. **Papel na sessão:** o app precisa saber o papel (`atleta` ou `professor`) na resposta do login para escolher as abas.
H. Textos de dado (pace `m:ss`, FC em bpm, carga com 1 casa) **iguais** aos do atleta; o app não recalcula para o professor.

## Decisões do Angelo (29/11)
As 8 perguntas foram respondidas no PR #645. Todas ficaram como a Lia recomendou, **menos a do nome no texto de compartilhar** (item 9 aqui; a numeração da ADR 0018 é outra).
1. **Quem desfaz:** os dois lados, a qualquer hora, sem aviso ao outro.
2. **Desfazer apaga a conexão:** voltar exige código novo.
3. **Validade do código:** 48 h, uso único.
4. **Mais de um professor por atleta:** permitido.
5. **Conversas do chat do professor:** apagadas quando a conexão acaba.
6. **Etiqueta no convite:** o professor pode dar um nome ao convite (opcional), visível só para ele. Agora desenhado em "Professor: gerar o código" (campo "Nome do aluno (opcional)", até 40 caracteres, apagado pela API ao usar, cancelar ou vencer).
7. **Aluno some da lista do professor** quando a conexão acaba.
8. **Evolução para o professor é só a tela e as séries ao longo do tempo** (Angelo, 29/11). Carga, linha de base, recuperação e a **observação livre do check-in** aparecem ao professor. A observação continua só dentro do treino aberto, nunca na lista. (Na ADR 0018 esta é a decisão 8.)
9. **Texto de compartilhar USA o nome Pulso** (diferente da recomendação). Se a marca mudar, o texto muda junto.
10. **Vários professores no Início** (Angelo, 29/11, pergunta 6): uma **linha resumida** ("Carlos e mais 1…"); tocar abre Conta → Conexões. Desenhado em [[design/telas/inicio-v5-direcoes]].

O contrato (A a H) fica com a Duda na ADR 0018 (#607).
