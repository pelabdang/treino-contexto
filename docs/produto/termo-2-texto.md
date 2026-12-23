---
tipo: produto
status: provisorio
dono: nina
atualizado: 2026-12-23
links: [[produto/termo-1-texto]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[produto/roadmap]], [[modulos/api]], [[glossario]]
---
# Texto do `termo@2` e do escopo (`ve[]` e `nao_ve[]`)

Issue #760, Meta 17. Texto conferido pela Nina e pelo Caio no PR #785 e revisado com o que eles pediram (14/12/2026); a aprovação final (`docs-ok`) vem na próxima revisão. O texto abaixo é o mesmo que está em `TERMO_TEXTO` e `TERMO_ESCOPO` (`services/api/app/servicos/consentimento.py`); mudou uma palavra, muda aqui e no código juntos. Substitui o [[produto/termo-1-texto]] como fonte.

> **Provisório e marcado.** Vale até a consulta de LGPD. Não é aconselhamento jurídico. Só dado sintético e o dado do Angelo; nenhum aluno real.

## O que muda em relação ao `termo@1`
- Feedback escrito pelo professor, com edição depois de enviar ("editado em") e feedback da IA do aluno visível ao professor, marcado "da IA" (ADR 0019, itens 4 e 5 de "Consequências").
- Feedback da IA só no toque do botão (a frase "hoje ele é gerado sozinho" sai; nenhuma rotina do aplicativo o gera sozinha, só o comando do operador, que não é recurso do app); vale também para treino sem check-in; não usa os textos do professor como exemplo.
- Rascunho pedido pelo professor: o mesmo resumo do treino vai à IA a pedido dele.
- Resumos semanal e quinzenal: a frase "ainda não existem e nada deles é enviado hoje" foi trocada em 23/12/2026 (aceite do Angelo, issue #869; ver "Proposta de redação da Meta 18", aplicada). O texto vigente diz que o professor pode pedir à IA um rascunho do resumo do período, com os textos dele de exemplo, sem datas e sem a observação livre, e que **mais adiante** o resumo poderá incluir sono, VFC e FC de repouso (decisão do Angelo, 07/12 e 08/12; adendo 2 da ADR 0019). Se o conteúdo mudar além disso, há novo aviso e novo aceite.
- Resumos semanal e quinzenal, Meta 19 (23/12/2026, decisão do Angelo, #888): sai "Hoje o aplicativo ainda não mostra esses resumos a você"; o termo diz que você vê o que o professor escreveu, que você também pode tocar em "Gerar feedback da IA" no período (pedido seu, só no toque, sem os textos do professor) e que o professor pode ver esse texto. Sem `termo@3`.
- O chat do professor não lê os feedbacks (o do professor nem o da IA).
- `ve[]` item 3: "O feedback de cada treino, o escrito por ele e o da IA que você gerou". Os demais itens não mudam. (Em 23/12/2026 passou a "O feedback de cada treino, semana e quinzena, ...": ver "Proposta de redação da Meta 19", aplicada.)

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

O que o professor vê. Ele vê os seus treinos (lista, detalhes, séries de cada treino, esforços e clima), o seu check-in com a observação que você escrever, o feedback de cada treino, de cada semana e de cada quinzena (o que ele escreveu e o da IA, a inteligência artificial, que você gerou, marcado como "da IA"), a sua carga de treino em números, a forma do dia (uma estimativa de quanto você está descansado ou cansado hoje, pela carga dos últimos dias), a sua linha de base (o seu normal), a sua recuperação (sono, variabilidade da frequência cardíaca e frequência cardíaca de repouso) e a sua semana-padrão. Ele pode confirmar ou corrigir o tipo de um treino. Ele vê o seu histórico todo, desde o começo.

O que o professor não vê. Ele não vê a tela de Evolução nem as séries ao longo do tempo. Ele não vê as suas conversas com o chat. Ele não vê os dados de outros atletas, e você também não vê os dos outros. Ele não muda os seus check-ins nem envia treinos no seu nome.

O feedback escrito pelo professor. O professor escreve o feedback dos seus treinos e pode editá-lo depois de enviar; você vê "editado em" com a data. Nada sai no nome dele sem ele revisar e enviar: o rascunho da IA é só um ponto de partida. Se a conexão acabar, o que ele escreveu para você continua visível para você até a exclusão da sua conta, mas deixa de servir de exemplo para a IA.

O que vai a um serviço de inteligência artificial (IA). Alguns recursos usam um serviço de IA de terceiros, fora do Brasil (hoje, o Groq). O que já foi enviado a ele não podemos apagar de lá. O aplicativo não envia o seu nome, o seu e-mail, a sua posição nem o arquivo do treino. O que você escrever (a pergunta, a observação do check-in) vai como você escreveu, e o chat também envia as datas dos seus treinos.
- Chat do atleta: quando você pergunta, a sua pergunta e os dados dos seus treinos que o chat consulta para responder (números, datas, clima, check-in) vão ao serviço. Isso inclui a observação do check-in, se a pergunta precisar dela. Não escreva nomes nem lugares na pergunta nem na observação.
- Feedback da IA, quando você pede: ele só é gerado quando você toca em "Gerar feedback da IA" e vem marcado como "da IA". Nenhuma rotina do aplicativo gera esse feedback sozinha. Os feedbacks gerados antes continuam guardados e só aparecem quando você tocar.
- O que vai no feedback da IA: um resumo do treino, sem a observação que você escreveu. O resumo tem números do treino, comparação com o seu normal, clima, carga, sensação, esforço percebido e as opções rápidas que você marcou no check-in (como dor). Quando existem, vão também o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso da noite anterior. O resumo não leva datas. Vale também para treino sem check-in: nesse caso o resumo vai sem a parte do check-in. Esse feedback não usa os textos do professor como exemplo.
- Rascunho da IA, quando o professor pede: o professor pode pedir um rascunho de feedback de um treino seu. Nesse caso o mesmo resumo do treino, sem a observação que você escreveu e sem datas, vai ao serviço. O pedido é do professor, não seu.
- Feedback do professor como exemplo: o texto que o professor escreve como feedback é enviado ao serviço de IA, como exemplo, para a IA preparar rascunhos no estilo dele. Ele vai como o professor escreveu, sem tirar nomes; por isso o professor é avisado na tela para não escrever nomes. Os exemplos são os 10 últimos feedbacks que ele enviou (de treino, de semana e de quinzena) para alunos conectados a ele, cada um cortado em até 500 caracteres. Junto de cada exemplo de treino vão a modalidade e o tipo daquele treino, de um aluno dele (que pode ser você), sem nome, sem identificação e sem data. O que ele escrever para você pode servir de exemplo para os outros alunos dele. Só entram textos escritos depois da sua conexão atual, e nunca os de aluno desconectado.
- Resumos de vários treinos (semanal e quinzenal): o professor pode escrever o resumo de uma semana ou de uma quinzena sua, e você vê no aplicativo o que ele escreveu. Se quiser, o professor pode pedir à IA um rascunho dele: esse pedido é dele, não seu. Nesse caso o resumo do período vai ao serviço de IA, sem datas e sem a observação que você escreveu, junto com os textos dele de exemplo (descritos acima). Você também pode tocar em "Gerar feedback da IA" no resumo de uma semana ou de uma quinzena. Esse pedido é seu e só acontece quando você toca: o mesmo resumo do período vai ao serviço, sem datas, sem a observação que você escreveu e sem os textos do professor, e o texto volta marcado como "da IA". O professor pode ver esse texto. O resumo leva os treinos feitos, a comparação com a sua semana-padrão e com o seu normal, a carga, a forma do dia (uma estimativa de quanto você está descansado ou cansado hoje, pela carga dos últimos dias) e quantos check-ins e opções rápidas (como dor) você marcou. O resumo também leva o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período: o valor típico das suas noites (a mediana, o valor do meio) e a comparação com o seu normal, que vem das noites de antes do período. Isso só entra quando há noites com dado em número suficiente: com poucas noites, o resumo diz só quantas noites têm dado, e a comparação só aparece quando o seu normal já tem noites suficientes. O resumo não leva a data de nenhuma noite nem a noite de cada dia. Se o que vai nos resumos mudar além disso, você recebe um novo aviso e precisa aceitar de novo.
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
O feedback de cada treino, semana e quinzena, o escrito por ele e o da IA que você gerou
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
- **Caio (feito):** exemplos descritos por completo (10 últimos, 500 caracteres, só depois da conexão atual, nunca de aluno desconectado; semana e quinzena "quando existirem"); "nenhuma rotina do aplicativo gera sozinha"; o chat do professor não lê o feedback do professor nem o da IA. **Resumos:** a recuperação nos resumos depende de uma meta posterior à 18 (a Meta 18 entrega os resumos sem ela); o texto só diz que o resumo "pode incluir" sono, VFC e FC de repouso. Se o conteúdo mudar além disso, haverá novo aviso e novo aceite. O Caio sugeriu tirar a recuperação desse trecho; o Theo decidiu mantê-la (roadmap, itens 16 e 18, e adendo 2: um aceite só, sem `termo@3`). **Meta 20 (#898):** o trecho "poderá incluir" foi trocado por uma frase no presente quando a recuperação passou a ir ao pedido; ver "Proposta de redação da Meta 20".

## Proposta de redação da Meta 18 (#826, Nina, 15/12; revisada com a conferência do Caio no PR #855)
**Status: aplicada em 23/12/2026, decisão do Angelo (issue #869).** O Angelo aceitou a troca como redação, sem `termo@3` e com um aceite só ("Aceito a troca do termo, pode seguir"). Os dois detalhes não foram escolhidos por ele: o Theo adotou as recomendações do Caio e do Paulo, e o Angelo pode mudá-los antes do merge. Escolhas aplicadas: (a) "**Mais adiante** o resumo também **poderá** incluir o sono, a VFC e a FC de repouso" (redação do Caio, não "pode incluir"); (b) a **modalidade e o tipo** do treino de outros alunos **entram no texto**, no item "Feedback do professor como exemplo". A redação está em `TERMO_TEXTO`, no bloco 2, no teste do texto, no e2e da Meta 18 e no `glossario.md`. A frase "Hoje o aplicativo ainda não mostra esses resumos a você" **continua** até a #774 ligar a tela do atleta na API real (Nina, #834); nesse dia ela sai, em todos esses lugares. O texto abaixo é o da proposta, mantido como registro. Conferência: **Caio** (comentário no #855: o que o rascunho de período leva ao provedor **cabe** no `@2`, sem `termo@3`); aceite: **Angelo e Theo**.

**O problema, em uma frase.** O `@2` diz "esses resumos ainda não existem e nada deles é enviado hoje". Com o rascunho de período no `main` (#852), isso já é falso. Não é conteúdo novo; é a frase.

**O que vai à IA no rascunho de período, conferido no código pelo Caio** (`rascunho.py`, `fatos_periodo_banco.py`; [[metricas/fatos-periodo]]):
| O que vai | O que o `@2` diz | Cabe? |
|---|---|---|
| Treinos feitos por modalidade e tipo | "os treinos feitos" | Sim |
| Semana-padrão (previsto e feito) e o normal por tipo, com o texto do que ficou fora | "a comparação com a sua semana-padrão e com o seu normal" | Sim |
| Carga em pontos e pela PSE, nunca somadas | "a carga" | Sim |
| Forma (CTL, ATL e TSB do domingo), só com a forma `ok` | "a forma do dia" | Sim |
| Quantos check-ins e opções rápidas marcadas (inclui dor) | "quantos check-ins e opções rápidas você marcou" | Sim |
| Sem datas, sem a observação (o banco nem lê a coluna `texto`), sem nome nem id | "sem datas e sem a observação que você escreveu" | Sim |
| Os 10 últimos feedbacks do professor, **de qualquer escopo**, de aluno **conectado agora** e enviados depois do consentimento vivo, até 500 caracteres cada, sem filtro de nome | "Feedback do professor como exemplo" | Sim, mas o `@2` diz "de semana e de quinzena, **quando existirem**" (já existem desde a #819) |
| Com cada exemplo, o **rótulo do escopo** e, se for de treino, a **modalidade e o tipo** daquele treino (nunca pacote, nome, id nem data do outro aluno) | não é dito | Pequeno e não identifica ninguém; decisão 3 abaixo |
| Sono, VFC e FC de repouso | "pode incluir" | **Não vai hoje** (sem recuperação no pacote, adendo 3 da ADR 0019); o `@2` cobre quando entrar |

**Três ajustes que o Caio pediu na minha frase:** (1) separar o que o resumo leva **hoje** do que **poderá** levar depois (senão "pode incluir" é lido como "vai"); (2) dizer que os textos do professor sobre **outros alunos dele** vão **junto**, como exemplo; (3) dividir em frases curtas.

**Redação recomendada** (troca só o item "Resumos de vários treinos"; o `escopo` não muda; sem `termo@3`):
```
- Resumos de vários treinos (semanal e quinzenal): o professor pode escrever o resumo de uma semana ou de uma quinzena sua e, se quiser, pedir à IA um rascunho dele. O pedido é do professor, não seu. Nesse caso o resumo do período vai ao serviço de IA, sem datas e sem a observação que você escreveu, junto com os textos dele de exemplo (descritos acima). Hoje o resumo leva os treinos feitos, a comparação com a sua semana-padrão e com o seu normal, a carga, a forma do dia (uma estimativa de quanto você está descansado ou cansado hoje, pela carga dos últimos dias) e quantos check-ins e opções rápidas (como dor) você marcou. Mais adiante o resumo também poderá incluir o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período. Hoje o aplicativo ainda não mostra esses resumos a você. Se o que vai nos resumos mudar além disso, você recebe um novo aviso e precisa aceitar de novo.
```
E, no item "Feedback do professor como exemplo", trocar "(de treino e, quando existirem, de semana e de quinzena)" por "(de treino, de semana e de quinzena)" e acrescentar (decisão 3, adotada) que junto de cada exemplo de treino vão a modalidade e o tipo daquele treino, de um aluno dele (que pode ser você), sem nome, sem identificação e sem data. A frase "Hoje o aplicativo ainda não mostra esses resumos a você" **sai** quando a Meta 19 for ao ar.

**Arquivos que mudam juntos (feito no PR da issue #869)** (mexer no texto sem subir a versão é a prática do `@2` provisório):
1. `services/api/app/servicos/consentimento.py` (`TERMO_TEXTO`);
2. o bloco 2 deste arquivo (`termo-2-texto.md`), copiado do código;
3. o teste que compara o texto do termo com o do código;
4. a linha do `termo@2` em `docs/glossario.md` (hoje diz que os resumos "ainda não existem e nada deles é enviado");
5. o aviso de que a frase do aplicativo sai na Meta 19.
Se algum aceite do `@2` já foi gravado em desenvolvimento, ele vale para o texto antigo (sem aluno real, sem problema).

**Pode ficar como está até o aceite?** Sim, enquanto o termo é provisório, não há aluno real e, sem chave do Groq, o rascunho de período responde `provedor_nao_configurado` e nada sai ([[produto/meta-18-como-rodar]], passo 11). **Antes** da rodada no Groq (#828) e de qualquer aluno ou professor reais, a frase tem de estar trocada.

**Decisões** que o Caio listou (1 aceita pelo Angelo em 23/12; 2 e 3 adotadas pelo Theo conforme a recomendação, sujeitas a mudança pelo Angelo antes do merge):
1. **Aceitar a troca da frase como redação** ("é redação, não conteúdo novo"), sem `termo@3`. Se o Theo ou o Angelo entenderem que muda o contrato com o aluno, é `termo@3` e volta ao Angelo.
2. **"Mais adiante o resumo também poderá incluir o sono, a VFC e a FC de repouso"** (a recomendação do Caio, que separa o que vai hoje do que poderá ir) **ou o "pode incluir"** da primeira proposta.
3. **A modalidade e o tipo do exemplo entram no texto do termo** (uma linha no item "Feedback do professor como exemplo") **ou ficam de fora** de forma explícita.

Para o atleta **sem professor** (que usa o botão sem aceitar termo nenhum), a observação 2 do adendo 3 da [[decisoes/0019-feedback-escrito-pelo-professor]] segue valendo para a consulta de LGPD.

## Proposta de redação da Meta 19 (#834, Nina, 23/12; aplicada na issue #888)
**Status: aplicada em 23/12/2026, decisão do Angelo (#888).** O Angelo respondeu "sim para as 3" às três decisões abaixo: (1) aceitar a troca como redação, sem `termo@3` e sem migração; (2) dizer no termo e no `escopo` que o professor também vê o "da IA" de semana e quinzena; (3) o atleta sem professor segue na consulta de LGPD (sem mudança de código). A proposta é a da Nina, conferida pelo Caio (comentário no PR #881: prompt `@2`, redação sem layout, o pedido só no toque e a lista dos itens que mudam juntos). O PR #881 (rascunho) fica substituído pelo PR da issue #888. O termo continua `termo@2`; os blocos 2 e 3 acima são os da redação nova e são idênticos ao código.

**O problema, em duas frases.** O atleta passou a ver os resumos (#875, app do atleta na API real; rotas #824), então "Hoje o aplicativo ainda não mostra esses resumos a você" **deixou de ser verdadeira**. E o item diz "O pedido é do professor, não seu", mas o atleta agora também pede o "da IA" de período (#822, #875), e o resumo que ele vê traz o texto do professor. As duas mudam juntas (indicação do Caio).

**O que o botão do atleta leva ao provedor, conferido no código** (`feedback_ia_periodo.montar_pedido`; [[modulos/camada-llm]], [[metricas/fatos-periodo]]):
| O que vai | O que o `@2` diz | Cabe? |
|---|---|---|
| O prompt fixo (`feedback_periodo_prompt@2`, #879) e o pacote `fatos_periodo@1`: treinos, semana-padrão e normal, carga, forma, quantos check-ins e opções rápidas (inclui dor) | "Hoje o resumo leva os treinos feitos, a comparação com a sua semana-padrão ..., a carga, a forma do dia ... e quantos check-ins e opções rápidas (como dor) você marcou" | Sim, é o mesmo pacote do rascunho do professor |
| Sem datas, sem a observação do check-in, sem sono, VFC e FC de repouso, sem nome nem id | "sem datas e sem a observação que você escreveu"; sono, VFC e FC de repouso só "mais adiante" | Sim |
| **Nenhum texto de professor e nenhum exemplo** (diferente do rascunho) | o `@2` diz que os exemplos vão no rascunho do professor; para o botão do atleta, a frase "Esse feedback não usa os textos do professor como exemplo" já vale ao treino | Sim, e a proposta o diz também para o período |
| Na nova tentativa, só os códigos da checagem que reprovou (`reprovado_antes_por`) | não é dado do atleta | Sim |
| O texto aprovado volta ao app marcado "da IA"; o reprovado não é gravado nem devolvido; o professor lê o aprovado | `ve[]` item 3 diz "o feedback de cada treino, o escrito por ele e o da IA que você gerou" | **Falta** semana e quinzena (decisão 2) |

Não é conteúdo novo que sai do aparelho: é o **mesmo** pacote do rascunho, a pedido de outra pessoa (o atleta). Por isso a proposta é **redação**, sem `termo@3`, no mesmo raciocínio da troca de 23/12 (#869).

**Redação proposta** (troca só o item "Resumos de vários treinos" do bloco 2; o resto do item, "Hoje o resumo leva ..." e "Mais adiante ...", fica como está):
```
- Resumos de vários treinos (semanal e quinzenal): o professor pode escrever o resumo de uma semana ou de uma quinzena sua, e você vê no aplicativo o que ele escreveu. Se quiser, o professor pode pedir à IA um rascunho dele: esse pedido é dele, não seu. Nesse caso o resumo do período vai ao serviço de IA, sem datas e sem a observação que você escreveu, junto com os textos dele de exemplo (descritos acima). Você também pode tocar em "Gerar feedback da IA" no resumo de uma semana ou de uma quinzena. Esse pedido é seu e só acontece quando você toca: o mesmo resumo do período vai ao serviço, sem datas, sem a observação que você escreveu e sem os textos do professor, e o texto volta marcado como "da IA". O professor pode ver esse texto. Hoje o resumo leva os treinos feitos, a comparação com a sua semana-padrão e com o seu normal, a carga, a forma do dia (uma estimativa de quanto você está descansado ou cansado hoje, pela carga dos últimos dias) e quantos check-ins e opções rápidas (como dor) você marcou. Mais adiante o resumo também poderá incluir o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período. Se o que vai nos resumos mudar além disso, você recebe um novo aviso e precisa aceitar de novo.
```
O que mudou em relação ao texto vigente: (1) sai "Hoje o aplicativo ainda não mostra esses resumos a você"; (2) entra "e você vê no aplicativo o que ele escreveu" (sem descrever layout); (3) "O pedido é do professor, não seu" vira "esse pedido é dele, não seu" e passa a valer só para o rascunho; (4) entram as frases do pedido do atleta, que só acontece no toque, com "sem os textos do professor" e "O professor pode ver esse texto" (só enquanto o texto está em dia).

**Junto, o `escopo` e o item "O que o professor vê"** (decisão 2, recomendada): `ve[]` item 3 passa de "O feedback de cada treino, o escrito por ele e o da IA que você gerou" para **"O feedback de cada treino, semana e quinzena, o escrito por ele e o da IA que você gerou"**, e no bloco 2, em "O que o professor vê", "o feedback de cada treino (o que ele escreveu e o da IA ...)" vira "o feedback de cada treino, de cada semana e de cada quinzena (...)". O professor já lê esse "da IA" na tela do período ([[design/telas/feedback-professor]], Parte 4); o `@2` hoje só o diz do treino.

**Arquivos que mudam juntos** (feito no PR da issue #888; mexer no texto sem subir a versão é a prática do `@2` provisório):
1. `services/api/app/servicos/consentimento.py`: `TERMO_TEXTO` (o item dos resumos e, na decisão 2, "O que o professor vê") e `TERMO_ESCOPO["ve"][2]`;
2. o **bloco 2** (e o bloco 3, se a decisão 2 for sim) deste arquivo, copiados do código;
3. o **teste de consentimento** (`services/api/tests/rotas/test_consentimento.py`): `test_termo_2_texto_e_escopo_...` confere o trecho "Hoje o aplicativo ainda não mostra esses resumos a você" (tem de virar `not in`) e o `ve[2]` por igualdade;
4. o **e2e da Meta 18** (`tests/test_e2e_meta18.py`, a linha que confere a frase "sai quando a #774 ligar na API real (#834)");
5. a linha do `termo@2` em `docs/glossario.md` ("O aplicativo do atleta ainda não mostra esses resumos"; passa a dizer que mostra e que o atleta pode pedir a IA do período);
6. os guias e notas que citam a frase: [[produto/meta-18-como-rodar]] ("Achados"), `docs/produto/metas/meta-18-resumos-semanal-quinzenal.md` (linha 167), [[produto/roadmap]] (linhas ~35, 68 e 466) e `docs/produto/meta-19-como-rodar.md` (linha 172, que já diz que a frase deixou de ser verdadeira; ajustar o tempo verbal quando a troca entrar);
7. `docs/_grafo/glossario.md` (gerado: não foi editado; regenerar com o Graphify).
Aceites do `@2` já gravados em desenvolvimento valem para o texto antigo (sem aluno real, sem problema).

**Antes de qualquer aluno real.** A frase "Hoje o aplicativo ainda não mostra esses resumos a você" saiu, então o texto vigente não afirma mais o que o app já não faz. A rodada no Groq do botão (#836) já rodou só com fixtures, sem aluno.

**Decisões do Angelo (23/12, "sim para as 3"):**
1. **Sim.** Aceitar a troca como redação, sem `termo@3` (o conteúdo que vai à IA é o do pacote do rascunho; o que muda é quem pede e que o atleta vê o resumo). Se o Theo ou o Angelo entenderem que muda o contrato com o atleta, é `termo@3` e todos aceitam de novo.
2. **Sim.** Dizer no termo e no `escopo` que o professor vê o "da IA" de semana e quinzena.
3. **Sim.** O atleta sem professor (usa o botão sem aceitar termo nenhum): a observação 2 do adendo 3 da [[decisoes/0019-feedback-escrito-pelo-professor]] segue valendo para a consulta de LGPD; esta proposta não a resolve.

## Proposta de redação da Meta 20 (#898, Nina, 23/12; aplicada com os ajustes do Caio)
**Status: aplicada em 23/12/2026** (PR #904), com a redação recomendada do Caio (comentário no PR), **sem os números 4/7 e 8/14 e sem o "28"**, e "o valor típico das suas noites (a mediana, o valor do meio)", "o seu normal, que vem das noites de antes do período". Decisão do Angelo de 23/12 ("sim para as duas" e "eu aprovo tudo"); redação sem números conferida pelo Caio; ordem: #898 no `main` primeiro, #895 logo depois, e a #895 leva o teste que falha se o `TERMO_TEXTO` ainda tiver "poderá incluir". Os blocos 2 e 3 acima são os da redação nova e idênticos ao código; **a proposta e a tabela abaixo são o registro do rascunho** (com "4 de 7", "8 de 14" e "28", que **não** entraram no termo). `TERMO_ESCOPO` não mudou. O texto mais abaixo, "A troca só vale quando o código REALMENTE enviar a recuperação ao provedor (P4, #895), e a P4 só entra no `main` **depois** deste PR (roteiro da Meta 20 em [[produto/roadmap]]). **Aplicar só depois da conferência do Caio e do aceite do Theo.** O Angelo já aceitou a troca como redação, sem `termo@3` e sem novo aceite (item 25, "sim para as duas", 23/12). O termo continua `termo@2`; sem migração.

**O problema, em uma frase.** O texto vigente diz "**Mais adiante** o resumo também **poderá** incluir o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período". No dia em que a P4 for ao ar, isso é falso: a recuperação vai, não "poderá ir".

**O que a recuperação leva ao pedido** (adendo 3 da [[decisoes/0019-feedback-escrito-pelo-professor]], seções 1 a 4; [[metricas/fatos-periodo]]):
| O que vai | Como a redação diz |
|---|---|
| Sono (duração), VFC e FC de repouso **do período** | "o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período" |
| Um valor por medida: a **mediana** das noites do período | "o valor típico das suas noites (a mediana)" |
| Comparação com o **normal do atleta**: as 28 noites anteriores ao período; só **direção** (dentro, abaixo, acima) e diferença | "a comparação com o seu normal, das 28 noites anteriores" |
| Só com noites suficientes: **4 de 7** na semana, **8 de 14** na quinzena; abaixo disso, só quantas noites têm dado, sem valor e sem comparação; sem noite nenhuma, nada | "só entra se houver noites com dado: pelo menos 4 de 7 na semana e 8 de 14 na quinzena; com menos, o resumo diz só quantas noites têm dado" |
| Normal com menos de 14 noites com dado nas 28 ("aprendendo") | "a comparação só aparece quando há noites suficientes para o seu normal" |
| **Nunca**: datas, dia da semana, noite individual, série das noites, mediana numérica, MAD, `z`, estágios do sono, qual noite faltou, a observação do check-in | "sem datas" (já no item), "sem a noite de cada dia", "sem a observação que você escreveu" (já no item) |

**Redação proposta** (troca só o item "Resumos de vários treinos" do bloco 2; o resto do item fica como está; a frase "Hoje o resumo leva ..." perde o "Hoje", porque agora há duas frases no presente):
```
- Resumos de vários treinos (semanal e quinzenal): o professor pode escrever o resumo de uma semana ou de uma quinzena sua, e você vê no aplicativo o que ele escreveu. Se quiser, o professor pode pedir à IA um rascunho dele: esse pedido é dele, não seu. Nesse caso o resumo do período vai ao serviço de IA, sem datas e sem a observação que você escreveu, junto com os textos dele de exemplo (descritos acima). Você também pode tocar em "Gerar feedback da IA" no resumo de uma semana ou de uma quinzena. Esse pedido é seu e só acontece quando você toca: o mesmo resumo do período vai ao serviço, sem datas, sem a observação que você escreveu e sem os textos do professor, e o texto volta marcado como "da IA". O professor pode ver esse texto. O resumo leva os treinos feitos, a comparação com a sua semana-padrão e com o seu normal, a carga, a forma do dia (uma estimativa de quanto você está descansado ou cansado hoje, pela carga dos últimos dias) e quantos check-ins e opções rápidas (como dor) você marcou. O resumo também leva o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período: o valor típico das suas noites (a mediana) e a comparação com o seu normal das 28 noites anteriores. Isso só entra quando há noites com dado em número suficiente (pelo menos 4 de 7 na semana e 8 de 14 na quinzena); com menos, o resumo diz só quantas noites têm dado. O resumo não leva a data de nenhuma noite nem a noite de cada dia. Se o que vai nos resumos mudar além disso, você recebe um novo aviso e precisa aceitar de novo.
```
**Conferência frase a frase pedida ao Caio** (adendo 3, seção 6):
1. "o valor típico (a mediana)" e "28 noites anteriores": é a conta da `recuperacao@1` (o período não entra no próprio normal). Basta para o aluno, ou "mediana" assusta?
2. "4 de 7 e 8 de 14" no termo: o número é escolha nossa, "a rever" na ADR. Se mudar, o termo muda junto? Alternativa sem número: "só quando há noites com dado em número suficiente". Recomendação da Nina: **com o número**, que é o que o código faz hoje; se o Caio preferir sem, a frase fica menos exata, mas não errada.
3. Nada promete mais que a ADR: sem causa, sem conselho, sem comparação com o período anterior, sem noite individual.
4. "a comparação com o seu normal" já aparece na frase anterior (treino, semana-padrão); a repetição é de propósito, porque aqui o normal é o das noites.
5. O `escopo` **não muda**: `ve[4]` já diz "a sua recuperação: sono, variabilidade da frequência cardíaca e frequência cardíaca de repouso", e "O que o professor vê" também. O professor passa a ver, em `resumo_periodo.frases`, uma linha por medida; isso cabe nessa frase.

**Itens que mudam juntos quando o Caio e o Theo derem o aceite** (mesmo PR, `termo@2` mantido; mexer no texto sem subir a versão é a prática do `@2` provisório):
1. `services/api/app/servicos/consentimento.py`: `TERMO_TEXTO` (o item dos resumos). `TERMO_ESCOPO` só se o Caio pedir (a proposta não o muda).
2. **Bloco 2** deste arquivo, copiado do código; **bloco 3** só se o escopo mudar. Conferido por script (o texto do código igual ao do bloco).
3. `services/api/tests/rotas/test_consentimento.py` (linha 265: o trecho "Mais adiante o resumo também poderá incluir" vira `not in`, e entram trechos da frase nova, como "o valor típico das suas noites" e "pelo menos 4 de 7 na semana e 8 de 14 na quinzena").
4. `tests/test_e2e_meta18.py` (linhas 759 e 760: a frase "Mais adiante ..." e o `"recuperacao" not in` do pedido; o segundo só pode mudar quando a P4 estiver no `main`, então o teste da Meta 18 passa a conferir a frase nova e deixa o pedido para o e2e da Meta 20, P10).
5. `tests/test_e2e_meta19.py` (linha 979: o mesmo; a linha seguinte, o `"recuperacao" not in` do pedido da quinzena, fica para a P4/P10).
6. `docs/glossario.md`: a linha do `termo@2` (87) e o verbete de recuperação, se citarem "mais adiante".
7. Notas que citam a frase: [[produto/roadmap]] (linhas 25, 32 e o item 25 "Abertos" passa a "Respondido"), `docs/produto/metas/meta-19-resumos-do-atleta.md` (linhas 128, 183, 201), `docs/produto/metas/meta-18-resumos-semanal-quinzenal.md`, `docs/produto/meta-19-qa.md` (linha 36), `docs/design/telas/semana-padrao.md` (linha 30, conferir se é a mesma frase), e a seção "Para a conferência" deste arquivo (a frase do Caio sobre "pode incluir").
8. `docs/_grafo/` (gerado): regenerar com o Graphify, sem editar.
9. Os blocos 2 e 3 viram "aplicada" aqui, com a data; o aviso no cabeçalho "o texto abaixo é o mesmo do código" continua verdadeiro.

**Ordem no roteiro.** P8 (este PR) entra no `main` **antes** da P4 (#895). Se a P8 atrasar, a P4 espera: a recuperação não vai ao provedor com o termo dizendo "poderá". O conteúdo cabe no `@2` (adendo 3, seção 6); se o Caio ou o Theo entenderem que a frase muda o contrato com o atleta, é `termo@3` e volta ao Angelo.
