---
tipo: produto
status: provisorio
dono: nina
atualizado: 2026-12-15
links: [[produto/termo-1-texto]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[produto/roadmap]], [[modulos/api]], [[glossario]]
---
# Texto do `termo@2` e do escopo (`ve[]` e `nao_ve[]`)

Issue #760, Meta 17. Texto conferido pela Nina e pelo Caio no PR #785 e revisado com o que eles pediram (14/12/2026); a aprovação final (`docs-ok`) vem na próxima revisão. O texto abaixo é o mesmo que está em `TERMO_TEXTO` e `TERMO_ESCOPO` (`services/api/app/servicos/consentimento.py`); mudou uma palavra, muda aqui e no código juntos. Substitui o [[produto/termo-1-texto]] como fonte.

> **Provisório e marcado.** Vale até a consulta de LGPD. Não é aconselhamento jurídico. Só dado sintético e o dado do Angelo; nenhum aluno real.

## O que muda em relação ao `termo@1`
- Feedback escrito pelo professor, com edição depois de enviar ("editado em") e feedback da IA do aluno visível ao professor, marcado "da IA" (ADR 0019, itens 4 e 5 de "Consequências").
- Feedback da IA só no toque do botão (a frase "hoje ele é gerado sozinho" sai; nenhuma rotina do aplicativo o gera sozinha, só o comando do operador, que não é recurso do app); vale também para treino sem check-in; não usa os textos do professor como exemplo.
- Rascunho pedido pelo professor: o mesmo resumo do treino vai à IA a pedido dele.
- Resumos semanal e quinzenal: dito como **ainda inexistentes, sem nada enviado hoje**. Quando existirem, o resumo "pode incluir" sono, VFC e FC de repouso do período, sem datas e sem a observação livre (decisão do Angelo, 07/12 e 08/12; adendo 2 da ADR 0019). Se o conteúdo mudar além disso, há novo aviso e novo aceite.
- O chat do professor não lê os feedbacks (o do professor nem o da IA).
- `ve[]` item 3: "O feedback de cada treino, o escrito por ele e o da IA que você gerou". Os demais itens não mudam.

## Bloco 1: versão
```
TERMO_VIGENTE = "termo@2"
TERMO_PROVISORIO = True
```
Os vínculos aceitos na `termo@1` (e na `@0`) valem como sem consentimento até o novo aceite (filtro `atletas_do_professor`; estado `termo_desatualizado`).

## Bloco 2: `TERMO_TEXTO`
```
Termo de consentimento (provisório). Este texto ainda será revisado por um advogado e vale só para o piloto, antes de qualquer aluno real.

Ao aceitar o código de convite, você liga a sua conta ao professor que aparece nesta tela. Aceitar é o seu consentimento. Estes são dados pessoais de saúde.

O que o professor vê. Ele vê os seus treinos (lista, detalhes, séries de cada treino, esforços e clima), o seu check-in com a observação que você escrever, o feedback de cada treino (o que ele escreveu e o da IA, a inteligência artificial, que você gerou, marcado como "da IA"), a sua carga de treino em números, a forma do dia (uma estimativa de quanto você está descansado ou cansado hoje, pela carga dos últimos dias), a sua linha de base (o seu normal), a sua recuperação (sono, variabilidade da frequência cardíaca e frequência cardíaca de repouso) e a sua semana-padrão. Ele pode confirmar ou corrigir o tipo de um treino. Ele vê o seu histórico todo, desde o começo.

O que o professor não vê. Ele não vê a tela de Evolução nem as séries ao longo do tempo. Ele não vê as suas conversas com o chat. Ele não vê os dados de outros atletas, e você também não vê os dos outros. Ele não muda os seus check-ins nem envia treinos no seu nome.

O feedback escrito pelo professor. O professor escreve o feedback dos seus treinos e pode editá-lo depois de enviar; você vê "editado em" com a data. Nada sai no nome dele sem ele revisar e enviar: o rascunho da IA é só um ponto de partida. Se a conexão acabar, o que ele escreveu para você continua visível para você até a exclusão da sua conta, mas deixa de servir de exemplo para a IA.

O que vai a um serviço de inteligência artificial (IA). Alguns recursos usam um serviço de IA de terceiros, fora do Brasil (hoje, o Groq). O que já foi enviado a ele não podemos apagar de lá. O aplicativo não envia o seu nome, o seu e-mail, a sua posição nem o arquivo do treino. O que você escrever (a pergunta, a observação do check-in) vai como você escreveu, e o chat também envia as datas dos seus treinos.
- Chat do atleta: quando você pergunta, a sua pergunta e os dados dos seus treinos que o chat consulta para responder (números, datas, clima, check-in) vão ao serviço. Isso inclui a observação do check-in, se a pergunta precisar dela. Não escreva nomes nem lugares na pergunta nem na observação.
- Feedback da IA, quando você pede: ele só é gerado quando você toca em "Gerar feedback da IA" e vem marcado como "da IA". Nenhuma rotina do aplicativo gera esse feedback sozinha. Os feedbacks gerados antes continuam guardados e só aparecem quando você tocar.
- O que vai no feedback da IA: um resumo do treino, sem a observação que você escreveu. O resumo tem números do treino, comparação com o seu normal, clima, carga, sensação, esforço percebido e as opções rápidas que você marcou no check-in (como dor). Quando existem, vão também o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso da noite anterior. O resumo não leva datas. Vale também para treino sem check-in: nesse caso o resumo vai sem a parte do check-in. Esse feedback não usa os textos do professor como exemplo.
- Rascunho da IA, quando o professor pede: o professor pode pedir um rascunho de feedback de um treino seu. Nesse caso o mesmo resumo do treino, sem a observação que você escreveu e sem datas, vai ao serviço. O pedido é do professor, não seu.
- Feedback do professor como exemplo: o texto que o professor escreve como feedback é enviado ao serviço de IA, como exemplo, para a IA preparar rascunhos no estilo dele. Ele vai como o professor escreveu, sem tirar nomes; por isso o professor é avisado na tela para não escrever nomes. Os exemplos são os 10 últimos feedbacks que ele enviou (de treino e, quando existirem, de semana e de quinzena) para alunos conectados a ele, cada um cortado em até 500 caracteres. O que ele escrever para você pode servir de exemplo para os outros alunos dele. Só entram textos escritos depois da sua conexão atual, e nunca os de aluno desconectado.
- Resumos de vários treinos (semanal e quinzenal): esses resumos ainda não existem e nada deles é enviado hoje. Se passarem a existir, o resumo do período vai ao serviço de IA, sem datas e sem a observação que você escreveu. Ele pode incluir os treinos feitos, a comparação com a sua semana-padrão e com o seu normal, a carga, a forma do dia (uma estimativa de quanto você está descansado ou cansado hoje, pela carga dos últimos dias), quantos check-ins e opções rápidas você marcou e o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período. Se o que vai nos resumos mudar além disso, você recebe um novo aviso e precisa aceitar de novo.
- Chat do professor: o professor pode perguntar a um chat sobre você. A pergunta dele e os seus dados que o chat consulta vão ao serviço. Esse chat não vê a tela de Evolução, as suas conversas com o seu próprio chat nem os feedbacks (o do professor e o da IA).

Desconectar. Você ou o professor podem desfazer a conexão quando quiserem. O acesso do professor acaba na hora.
Desconectar não apaga os seus dados. O que o professor já confirmou (como o tipo do treino) continua. O que já foi enviado ao serviço de IA também continua. As conversas do chat do professor sobre você são apagadas. O feedback que ele escreveu para você deixa de servir de exemplo para os outros alunos; o que já foi enviado ao serviço de IA não volta.
Para conectar de novo é preciso um código novo, e o professor volta a ver todo o seu histórico.

Este termo é provisório. Antes de qualquer aluno real ele será revisado e substituído por um texto definitivo, e você terá de aceitar de novo.
```

## Bloco 3: `escopo`
`escopo.ve` (7 itens):
```
Seus treinos: lista, detalhes, séries de cada treino, esforços e clima
Seu check-in, com a observação que você escrever
O feedback de cada treino, o escrito por ele e o da IA que você gerou
Sua carga de treino em números e a forma do dia
Sua linha de base (o seu normal) e a sua recuperação: sono, variabilidade da frequência cardíaca e frequência cardíaca de repouso
Sua semana-padrão
Seu histórico todo, desde o começo
```

`escopo.nao_ve` (4 itens):
```
A tela de Evolução e as séries ao longo do tempo
As suas conversas com o chat
Os dados de outros atletas
Mudar os seus check-ins ou enviar treinos no seu nome (ele só confirma ou corrige o tipo do treino)
```

## Para a conferência
- **Nina (feito):** clareza e tom do texto; IA definida na primeira vez, "opções rápidas do check-in", forma do dia explicada, os dois chats separados, "Desconectar" em frases curtas. Hoje o app do professor para escrever o feedback (#767) e o do atleta (#766) ainda não foram mergeados; o `termo@2` só pode ir ao ar depois deles, e os nomes entre aspas (botão, "editado em", "da IA") precisam bater com o que as telas mostrarem.
- **Caio (feito):** exemplos descritos por completo (10 últimos, 500 caracteres, só depois da conexão atual, nunca de aluno desconectado; semana e quinzena "quando existirem"); "nenhuma rotina do aplicativo gera sozinha"; o chat do professor não lê o feedback do professor nem o da IA. **Resumos:** a recuperação nos resumos depende de uma meta posterior à 18 (a Meta 18 entrega os resumos sem ela); o texto só diz que o resumo "pode incluir" sono, VFC e FC de repouso. Se o conteúdo mudar além disso, haverá novo aviso e novo aceite. O Caio sugeriu tirar a recuperação desse trecho; o Theo decidiu mantê-la (roadmap, itens 16 e 18, e adendo 2: um aceite só, sem `termo@3`).

## Proposta de redação da Meta 18 (#826, Nina, 15/12): o rascunho de período do professor
**Status: proposta, não está no código.** Os blocos 1 a 3 acima seguem iguais ao `TERMO_TEXTO` e ao `TERMO_ESCOPO` do código. A conferência pedida na #826 e a observação 1 do adendo 3 da [[decisoes/0019-feedback-escrito-pelo-professor]] (frase explícita de que o professor também pode pedir o rascunho de um resumo) ficam assim; **quem confere é o Caio e quem aceita é o Theo**, antes de o rascunho de período chegar a um professor de verdade ou ao Groq (#828).

**Conferência: o que o rascunho de período leva à IA contra o `@2`** (pacote `fatos_periodo@1`, [[metricas/fatos-periodo]]; leitura da Nina, não aceite do Caio):
| O que vai à IA no rascunho de período | O que o `@2` diz | Cabe? |
|---|---|---|
| Treinos feitos (quantidade, duração, distância, por modalidade) e tipos | "os treinos feitos" | Sim |
| Semana-padrão (previsto e feito) e o normal (dentro, fora, aprendendo, com o texto do que ficou fora) | "a comparação com a sua semana-padrão e com o seu normal" | Sim |
| Carga em pontos e pela PSE (em UA), nunca somadas entre si | "a carga" | Sim |
| Forma (CTL, ATL e TSB do domingo, e a diferença para o domingo anterior), só com a forma `ok` | "a forma do dia" | Sim |
| Quantos check-ins e as opções rápidas marcadas (contagem, inclusive a dor) | "quantos check-ins e opções rápidas você marcou" | Sim |
| Os 10 últimos textos do professor, de treino, semana ou quinzena, cortados em 500 caracteres | bloco "Feedback do professor como exemplo" ("de treino e, quando existirem, de semana e de quinzena") | Sim |
| Sem datas, sem a observação do check-in, sem nome | "sem datas e sem a observação que você escreveu" | Sim |
| Sono, VFC e FC de repouso do período | "pode incluir" | **Não vai nesta meta** (sem recuperação no pacote, adendo 3); o `@2` já cobre quando entrar |
| **Quem pede, e se o resumo existe** | "esses resumos ainda não existem e nada deles é enviado hoje" | **Não cabe mais:** com o rascunho de período, o resumo **é enviado** a pedido do professor |

**O que muda e o que não muda.** O **conteúdo** que vai à IA cabe no `@2`: não há `termo@3` por isso. O que não cabe é a frase "ainda não existem e nada deles é enviado hoje", que deixa de ser verdade quando o rascunho de período estiver no ar. Trocar essa frase é **redação** (não aumenta o que vai ao serviço) e, pela observação 1 do adendo 3, é ajuste do `@2` **antes** de ir ao ar. Se o Theo entender que mudar "o resumo existe" muda o contrato com o aluno, é `termo@3` e volta ao Angelo.

**Redação proposta** para o item "Resumos de vários treinos (semanal e quinzenal)" do `TERMO_TEXTO` (troca só esse item; o `escopo` não muda):
```
- Resumos de vários treinos (semanal e quinzenal): o professor pode escrever o resumo de uma semana ou de uma quinzena sua e, se quiser, pedir à IA um rascunho dele. Nesse caso o resumo do período vai ao serviço de IA, a pedido do professor, e não seu, sem datas e sem a observação que você escreveu. Ele pode incluir os treinos feitos, a comparação com a sua semana-padrão e com o seu normal, a carga, a forma do dia (uma estimativa de quanto você está descansado ou cansado hoje, pela carga dos últimos dias), quantos check-ins e opções rápidas você marcou e o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período. Hoje o aplicativo ainda não mostra esses resumos a você. Se o que vai nos resumos mudar além disso, você recebe um novo aviso e precisa aceitar de novo.
```
Se o texto mudar no código (`consentimento.py`), muda aqui e no código juntos, e o teste que confere o texto muda com ele. A frase "Hoje o aplicativo ainda não mostra esses resumos a você" **sai** quando a Meta 19 for ao ar. Para o atleta **sem professor** (que usa o botão sem aceitar termo nenhum), a observação 2 do adendo 3 continua valendo para a consulta de LGPD.
