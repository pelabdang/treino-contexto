---
tipo: produto
status: provisorio
dono: nina
atualizado: 2026-11-29
links: [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0017-chat-do-atleta]], [[decisoes/0016-login-e-deploy-do-piloto]], [[decisoes/0013-feedback-automatico]], [[design/telas/professor-e-conexoes]], [[design/telas/consentimento]], [[design/telas/chat]], [[produto/roadmap]], [[modulos/api]], [[glossario]]
---
# Texto do `termo@1` e do escopo (`ve[]` e `nao_ve[]`)

Issue #658, Meta 15. **Só documento.** O código (`TERMO_TEXTO` e `escopo`) é a #662, da Duda. Esta nota é a **fonte**: a Duda copia os blocos 1, 2 e 3 **sem reinterpretar**.

> **Provisório e marcado.** O `termo@1` vale até a consulta de LGPD (decisão 7 do roteiro; item 7 do item 6 da [[decisoes/0018-conexoes-professor-atleta-por-convite]]). Não é aconselhamento jurídico. Só dado sintético e o dado do Angelo; nenhum aluno real. O texto abre dizendo que é provisório e o `GET` devolve `provisorio: true`.
> **Revisão pedida:** o Caio revisa o que vai à IA; o Theo revisa o texto todo. Perguntas ao Angelo no fim.

## Bloco 1: versão
```
TERMO_VIGENTE = "termo@1"
TERMO_PROVISORIO = True
```
A versão é `termo@1` (como na ADR 0018). O "provisório" vai na flag e na primeira frase do texto, não no nome. Quando o jurídico aprovar, sai uma versão nova e todos aceitam de novo.

## Bloco 2: `TERMO_TEXTO`
Parágrafos separados por uma linha em branco (`"\n\n"` no código). Os tópicos com `- ` ficam como linhas do mesmo parágrafo.

```
Termo de consentimento (provisório). Este texto ainda será revisado por um advogado e vale só para o piloto, com dados de teste.

Ao aceitar o código de convite, você liga a sua conta ao professor que aparece nesta tela. Aceitar é o seu consentimento. Estes são dados pessoais de saúde.

O que o professor vê. Ele vê os seus treinos (lista, detalhes, séries de cada treino, esforços e clima), o seu check-in com a observação que você escrever, o feedback de cada treino, a sua carga de treino em números, a forma do dia, a sua linha de base (o seu normal), a sua recuperação (sono, variabilidade da frequência cardíaca e frequência cardíaca de repouso) e a sua semana-padrão. Ele pode confirmar ou corrigir o tipo de um treino. Ele vê o seu histórico todo, desde o começo.

O que o professor não vê. Ele não vê a tela de Evolução nem as séries ao longo do tempo. Ele não vê as suas conversas com o chat. Ele não vê os dados de outros atletas, e você também não vê os dos outros. Ele não muda os seus check-ins nem envia treinos no seu nome.

O que vai a um serviço de inteligência artificial. Alguns recursos usam um serviço de IA de terceiros, fora do Brasil (hoje, o Groq). O que foi enviado a ele não pode ser apagado por nós. Nenhum envio leva o seu nome, o seu e-mail, a sua posição ou o arquivo do treino.
- Chat do atleta: quando você pergunta, a sua pergunta e os dados que o chat consulta para responder vão ao serviço. Isso inclui a observação do check-in, se a pergunta precisar dela. Não escreva nomes nem lugares na pergunta nem na observação.
- Feedback da IA: ele só é gerado quando você toca em "Gerar feedback da IA" e vem marcado como "da IA". Vai ao serviço um resumo do treino (números, sensação, esforço percebido e atalhos, entre eles o de dor), sem a observação que você escreveu.
- Feedback do professor como exemplo: o professor conectado pode escrever o feedback dos treinos. Esse texto é enviado ao serviço de IA, como exemplo, para a IA preparar rascunhos e feedbacks no estilo dele. Os exemplos podem ser feedbacks que ele escreveu para você ou para outros alunos, e o feedback que ele escrever para você pode servir de exemplo para outros alunos.
- Resumos de vários treinos (semanal e quinzenal) seguem a mesma regra do feedback por treino.
- Chat do professor: o professor pode perguntar a um chat sobre você. A pergunta dele e os seus dados que o chat consulta vão ao serviço. Esse chat não vê a Evolução nem as suas conversas com o chat.

Nada sai no nome do professor sem ele revisar e enviar. O rascunho da IA é só um ponto de partida.

Desconectar. Você ou o professor podem desfazer a conexão quando quiserem. O acesso do professor acaba na hora. Desconectar não apaga os seus dados. O que o professor já confirmou (como o tipo do treino) e o que já foi enviado ao serviço de IA continuam. As conversas do chat do professor sobre você são apagadas. Para conectar de novo é preciso um código novo, e o professor volta a ver todo o seu histórico.

Este termo é provisório. Antes de qualquer aluno real ele será revisado e substituído por um texto definitivo, e você terá de aceitar de novo.
```

## Bloco 3: `escopo`
Mesma versão e mesmas palavras do bloco 2. O app mostra as listas e não decide permissão.

`escopo.ve` (7 itens, nesta ordem):
```
Seus treinos: lista, detalhes, séries de cada treino, esforços e clima
Seu check-in, com a observação que você escrever
O feedback de cada treino
Sua carga de treino em números e a forma do dia
Sua linha de base (o seu normal) e a sua recuperação: sono, variabilidade da frequência cardíaca e frequência cardíaca de repouso
Sua semana-padrão
Seu histórico todo, desde o começo
```

`escopo.nao_ve` (4 itens, nesta ordem):
```
A tela de Evolução e as séries ao longo do tempo
As suas conversas com o chat
Os dados de outros atletas
Mudar os seus check-ins ou enviar treinos no seu nome (ele só confirma ou corrige o tipo do treino)
```

## Cobertura dos sete pontos da ADR 0018 (item 6)
| # | Ponto | Onde está no texto |
|---|---|---|
| 1 | vê carga em números, recuperação, clima e semana-padrão | "O que o professor vê"; `ve[]` itens 1, 4, 5 e 6 |
| 2 | não vê Evolução nem conversas com o chat | "O que o professor não vê"; `nao_ve[]` 1 e 2 |
| 3 | chat do professor envia dados a IA fora do Brasil | tópico "Chat do professor" |
| 4 | aceitar o código é o consentimento, com o texto antes do botão | segundo parágrafo (a tela mostra o texto antes do botão, spec da Lia) |
| 5 | desconectar tira o acesso na hora, não apaga dados, não desfaz o confirmado | parágrafo "Desconectar" |
| 6 | reconectar devolve o histórico todo | "Desconectar"; `ve[]` item 7 |
| 7 | revisão jurídica e aceite do definitivo antes do primeiro aluno real | primeiro e último parágrafos; `provisorio: true` |

Novos de 29/11 (comentário do Angelo na #658): o texto do feedback do professor vai à IA como exemplo; o feedback da IA só sai quando o atleta toca no botão e vem marcado "da IA"; nada sai no nome do professor sem ele enviar. Da ADR 0017: a pergunta vai a um serviço de IA e a observação livre do check-in pode ir ao Groq no chat. O aviso curto "A sua pergunta vai a um serviço de IA." é da tela do chat ([[design/telas/chat]]) e fica como está.

**Sem prometer o que não existe:** o feedback do professor, o botão "Gerar feedback da IA" e o chat do professor são da Meta 16. O texto os descreve como o que o professor "pode" fazer, para o termo valer quando chegarem sem novo aceite. Enquanto não existem, o aceite não envia nada disso.

## Como a Duda usa (#662)
1. Copie o bloco 2 em `TERMO_TEXTO` e as listas do bloco 3 em `escopo`, na mesma constante e versão. O teste da ADR 0018 (item 9, A) confere que toda versão tem texto e as duas listas.
2. Troque `TERMO_VIGENTE` e `TERMO_PROVISORIO` pelo bloco 1. Os vínculos na `@0` caem para "sem consentimento" (aprovado pelo Theo).
3. O teste que hoje confere `"provisório" in TERMO_TEXTO` continua valendo.
4. Mudou uma palavra? Volte aqui antes. Texto e listas mudam juntos.
5. O app (Rafa, #664) mostra o texto inteiro, sem cortar. Confirmar se as quebras de parágrafo aparecem; se não, ajusta-se a tela, não o texto.

## Perguntas
**Para o Caio (o que vai à IA).**
1. O resumo do feedback da IA segue **sem a observação livre** (ADR 0013, item 2)? O texto diz que sim. Se a Meta 16 mudar isso, o termo muda.
2. "Nenhum envio leva nome, e-mail, posição ou arquivo do treino" é verdade para o chat, para o feedback da IA e para os exemplos do professor? O texto livre que o professor escreve pode ter o nome do aluno.
3. "O que foi enviado não pode ser apagado por nós" vale também para o chat do professor e para os exemplos?

**Para o Angelo (só ele responde).**
1. Os exemplos de estilo podem vir de feedbacks escritos para **outros alunos**, e o feedback de um aluno pode servir de exemplo para outros? O texto diz que sim (é o mais claro). Se só valer o feedback do mesmo aluno, a frase fica mais curta.
2. O feedback do professor pode conter nome do aluno ou da prova. Você aceita esse risco, como aceitou na observação do chat, ou o professor deve ser avisado na tela para não escrever nomes? (O aviso seria da Lia, Meta 16.)
