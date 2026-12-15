---
tipo: roteiro
status: em-uso
dono: paulo
atualizado: 2026-12-14
links: [[produto/roadmap-arquivo]], [[produto/plano-mvp-execucao]], [[produto/metas/meta-17-feedback-do-professor]], [[produto/metas/meta-16-leitura-do-professor]], [[produto/meta-17-esforco-garmin-como-conferir]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/feedback-professor]], [[00-inicio]]
---
# Roteiro de metas

Metas em ordem, cada uma com no máximo 1 semana de trabalho. Só se trabalha em issues da **meta atual**.
Ao fechar uma meta, o Paulo registra o resultado em `docs/produto/metas/`, revisa este roteiro e **move a meta fechada para [[produto/roadmap-arquivo]]**.
Este arquivo guarda só a meta atual, a próxima e as candidatas. Agentes: não leiam o arquivo inteiro de metas antigas.

| Meta | Tema | Situação |
|---|---|---|
| 0 a 17 | Fundação, tiros, upload FIT, clima, esforços, carga, linha de base, check-in, feedback, recuperação, caixa do dia, treino inteiro, chat, conexões, leitura do professor, feedback do professor por treino | feitas, fechadas ou pausadas. Tabela e detalhes em [[produto/roadmap-arquivo]]; a Meta 17 fechou em 14/12 ([[produto/metas/meta-17-feedback-do-professor]]) |
| **18** | **O professor escreve o feedback de semana e quinzena, com rascunho da IA** | **atual desde 14/12, em andamento** (decisão do Angelo de 07/12; dividida em 14/12, item 20, resposta (b); P0 e P1.1 a P1.7a feitas, #812 a #819; a #847, achada no meio, também feita; abertas #820, #823, #833, #773 e #826 a #829; paralela que segue da Meta 17: #786, fora do critério) |
| 19 | O atleta vê os resumos semanal e quinzenal | **próxima, depois da 18** (decisão do Angelo de 14/12, item 20, resposta (b); issues #821, #822, #824, #825, #774 e #834 a #837; a #756, guarda-chuva das duas, fecha com a #825) |

---

### Meta 18: o professor escreve o feedback de semana e quinzena, com rascunho da IA (atual desde 14/12; decisões do Angelo de 07/12 e 14/12)
> Nasce do "sim" do Angelo (07/12) ao item 14 de "PRECISA DO ANGELO": o que saiu da Meta 17. **Dividida em 14/12** (item 20, resposta
> **(b)** do Angelo): esta meta fica com o **lado do professor** (escrever semana e quinzena, com rascunho da IA); o **lado do atleta**
> (cartão no Início, Conta → Resumos, o "visto" e o botão "Gerar feedback da IA" de período) vai para a **Meta 19**. O atleta só vê o
> resumo do professor na Meta 19. O contrato já está pronto e **não muda**: a [[decisoes/0019-feedback-escrito-pelo-professor]] (item
> 6, `fatos_periodo@1`, `checagens_periodo@1`) e o adendo 25 da ADR 0004 (rotas de período, resumos do atleta, regras da ciência, ordem
> das entregas). As fixtures de período já estão no `main` (PR #768). **Atual desde o fechamento da Meta 17 em 14/12** (#764,
> [[produto/metas/meta-17-feedback-do-professor]]). O
> termo não muda nesta meta: o `termo@2` da Meta 17 já fala dos resumos (item 16, resposta (a)) e da recuperação neles (item 18, 08/12).
> Só dado sintético e o do Angelo.
>
> **Também em 07/12** (item 18 de "PRECISA DO ANGELO", encaixado na #776): o Angelo aceitou uma **decisão sem código** sobre sono, VFC
> e FC de repouso nos resumos, **nesta meta e antes do pacote** (P0). A ADR 0019 deixou a recuperação fora do pacote do período, e o
> feedback por treino só olha a noite anterior: uma mudança de semanas não aparece em lugar nenhum. Decidir antes da P1.4 evita refazer
> o pacote e as fixtures. **Em 08/12 veio o "sim" de princípio** (item 18 (b)): a recuperação **entra** nos resumos. A P0 decide
> **como** (medidas, mínimo de noites, comparação, frases), não **se**. A implementação fica numa meta **depois da 19**; nas Metas 18 e
> 19, os resumos saem sem recuperação, com a P1.4 desenhada para receber o campo sem refazer. O princípio já está na ADR 0019 pelo
> adendo 2 (PR #781); a P0 detalha em cima dele.
>
> **Onde ficou cada issue na divisão (14/12).** Na fronteira, o critério foi: fica na 18 o que o professor precisa para escrever e
> rascunhar; vai para a 19 o que só o atleta usa.
> - **Prompt de período da #821 (P1.8) vai para a 19.** O rascunho do professor **não** usa esse prompt: usa o `rascunho_prompt@1`,
>   com os exemplos dele (ADR 0019, "Quem gera"); o prompt de período é o do "Gerar feedback da IA" do atleta, sem exemplos. O que o
>   rascunho divide com o botão do atleta é o **pacote** (P1.4 e P1.6) e as **checagens** (P1.3), e esses ficam na 18.
> - **Contrato completo e cliente regerado (#825, P1.12) vão para a 19**, porque conferem também as rotas do atleta (#822, #824) e
>   fecham a #756. Para a #773 ligar na API real **ainda na 18**, abriu-se a **#833 (P1.12a)**: o teste de contrato e o cliente só das
>   rotas do professor; a #825 estende o mesmo teste com as do atleta.
> - **O "da IA" do aluno na tela do professor:** o campo vem na P1.7b (#820), mas na Meta 18 ninguém gera esse texto (o botão é da
>   #822). A #773 testa esse estado com a API falsa e com a linha gravada pelo teste; na API real, quem confere é a QA da Meta 19.
> - **#756** fica aberta como guarda-chuva das duas metas (labels `meta-18` e `meta-19`) e fecha com a #825.
>
> **Revisão com o resultado da Meta 17 (14/12, #764).** Feitas: a P0 (#812, adendo 3 da ADR 0019 aceito pelo Theo, PR #831) e a P1.1 a
> P1.7a (#813 a #819, PRs #838, #832, #842, #841, #843, #844 e #840). Achada no meio e feita: a **#847** (frase da forma na quinzena, Caio, PR
> #848), que a spec de período da #773 (PR #846, no `main`) já consome. O que a Meta 17 ensinou e passa a valer aqui:
> - **API falsa conferida contra o OpenAPI** no PR que liga a #773 na API real: na Meta 17 a falsa devolvia objeto onde a real devolvia
>   lista, e os testes do app passaram sem pegar.
> - **Cliente pelo gerador:** a #833 roda `npm run gerar` em contêiner `node:22` e confere a diferença, inclusive o `schema.d.ts`
>   ajustado à mão nos PRs #808 e #840.
> - **Uma branch por PR:** nunca mesclar a branch de outro PR aberto (PRs #766 e #767); quando dois PRs tocam os mesmos arquivos, a issue
>   diz quem entra primeiro. Aqui: a P1.7b, a P1.10 e a P1.12a, nessa ordem, em `rotas/feedback_professor.py` e no cliente (Risco 4).
> - **Uma rota de captura por estado da spec** já no PR da #773, para o design-ok não levar três rodadas.
> - **Falhas só do Windows:** a lista está na nota da Meta 17 ("Achados e o que se aprendeu"); falha fora dela é nova.
> - **Na rodada da P6 (#828)**, se o Angelo der o sim, a repetição do F05 do botão de treino (3 a 4 chamadas) pode ir junto; não entra no
>   critério desta meta.
> - **A observação 1 do Caio no adendo 3** (frase explícita de que o professor também pode pedir o rascunho de um resumo) é ajuste de
>   redação do `termo@2` antes de ir ao ar, sem `termo@3`: a Nina propõe o texto na P4 (#826) e o Caio confere, com o aceite do Theo.
>   Mudar o conteúdo seria `termo@3` e volta ao Angelo.

- **Objetivo:** o professor escreve, de dentro da ficha, os resumos **semanal e quinzenal** do aluno, podendo começar de um rascunho da
  IA no estilo dele.
- **Entrega visível:** no app do professor, semana e quinzena na tela de escrever (escolha do período, textos antigos, as frases do
  período, rascunho, limite de 1.000, editar e apagar); as rotas de período do professor no OpenAPI e no cliente; o guia
  `meta-18-como-rodar`. O atleta ainda não vê nada (Meta 19).
- **Critério de pronto:**
  - período fechado (segunda a domingo; quinzena = duas semanas fechadas) com a semana-padrão, o normal, a carga e a forma, **sem datas,
    sem a observação e sem sono, VFC e FC de repouso** no que o rascunho leva ao provedor (teste com o oráculo); os casos do item 6 da
    ADR 0019 (semana com buraco, sem semana-padrão, mudança de vigência, quinzena que cruza mês e ano, horário de verão, semana em
    curso) com valores calculados à mão;
  - `checagens_periodo@1` e o ramo de período da `checagens_rascunho` com as regras do adendo 25 (sem elogio; a frase de dor; CTL, ATL
    e TSB só com a forma `ok`); rascunho reprovado não chega ao app nem ao banco; nada em log; tetos (1.000 na escrita, 3.500 no
    pacote, 14.000 no pedido) com teste;
  - **condição 1 do Caio** no rascunho de período (aluno desconectado fora dos exemplos, com o oráculo);
  - contrato das rotas do professor conferido contra o adendo 25 e cliente regerado (#833);
  - tela do professor com teste por estado e por papel (sem segunda pessoa nos textos fixos), frases prontas com tamanho máximo e teste
    de comprimento, ligada na API real, design-ok da Lia na tela rodando; e2e sem data fixa; QA num clone limpo seguindo só o guia,
    provedor falso, sem rede;
  - uma rodada no Groq **do rascunho de período**, só com fixtures de período, com o sim do Angelo na hora;
  - sem termo novo: o que o rascunho de período leva à IA está dentro do que o `termo@2` já diz (a Nina e o Caio conferem na QA);
  - **P0 fechada:** o adendo de **como** a recuperação entra nos resumos aceito pelo Theo, antes de a P1.4 começar o pacote, com a
    lista das issues de implementação para a meta da recuperação.
- **Issues** (largada em 14/12, PR #830; divisão em 14/12, PR desta divisão, "Refs #756"). Cada uma até 1 dia; o critério de cada uma
  está na própria issue. Em todas as da API: período fechado de segunda a domingo e quinzena = duas semanas fechadas (P1.2); ao provedor
  **nunca** vão datas, a observação do check-in nem sono, VFC e FC de repouso (teste com o provedor falso que grava os pedidos); a regra
  de CTL, ATL e TSB (só com a forma `ok`) vale **também no rascunho de período** (P1.3); sem migração (a `0023` basta; faltou coluna,
  para e pede o Theo).

  | Proposta | Issue | Título | Dono | Depende de |
  |---|---|---|---|---|
  | P0 | #812 | Decisão sem código: **como** sono, VFC e FC de repouso entram nos resumos (adendo 3 da ADR 0019: medidas, mínimo de noites, comparação, frases, atleta sem professor; exemplos sintéticos; conferência contra o `termo@2`; lista das issues da meta da recuperação; registrar o aceite do adendo 2, que o arquivo ainda dá como pendente) | caio-ciencia (aceite do Theo) | nenhuma. **Feita:** PR #831 |
  | P1 | #756 | API dos resumos: **guarda-chuva das Metas 18 e 19**; fecha com a P1.12 (#825, Meta 19) | caio-ciencia com duda-dados | P1.1 a P1.12 |
  | P1.1 | #813 | Fixtures de período: ajustes 1 a 4 do adendo 25 (diferenças de ATL e TSB, `forma.estado`, TSB com sinal, carga `null` e `treinos_sem_carga`), valores à mão | caio-ciencia | nenhuma. **Feita:** PR #838 |
  | P1.2 | #814 | Período fechado (segunda a domingo, `domingo < hoje`; quinzena pelo fim), janela de 12 semanas, chave na segunda, horário de verão, `periodo_texto` com o ano | duda-dados (revisão do Caio) | nenhuma. **Feita:** PR #832 |
  | P1.3 | #815 | `checagens_periodo@1` (3 a 6 linhas, 900; sem elogio; frase de dor; CTL, ATL e TSB só com forma `ok`, TSB com sinal) e o ramo de período da `checagens_rascunho` | caio-ciencia | P1.1. **Feita:** PR #842 |
  | P1.4 | #816 | `fatos_periodo@1`, função pura, sem datas, sem observação e sem recuperação, pronta para receber o bloco da P0 depois sem refazer | caio-ciencia | P0, P1.1. **Feita:** PR #841 |
  | P1.5 | #817 | `resumo_periodo.frases` (até 90, sem segunda pessoa) | caio-ciencia | P1.4. **Feita:** PR #843 |
  | P1.6 | #818 | Pacote a partir do banco (atividades pela data local, semana-padrão vigente na segunda, linha de base, carga, série, contagens de check-in, nunca a observação) | duda-dados (revisão do Caio) | P1.2, P1.4. **Feita:** PR #844 |
  | P1.7a | #819 | Professor: `PUT` e `DELETE` de período (1.000; janela só no primeiro texto; reconexão) e `periodos_enviados` | duda-dados | P1.2. **Feita:** PR #840 |
  | P1.7b | #820 | Professor: `GET` da tela de período (`periodos[]`, `resumo_periodo`, `rascunho_disponivel`, o "da IA" do aluno) | duda-dados | P1.5, P1.6, P1.7a |
  | P1.10 | #823 | Rascunho de período do professor (exemplos de qualquer escopo, **condição 1 com o oráculo**, tetos) | duda-dados com caio-ciencia | P1.3, P1.6, P1.7b |
  | achado | #847 | Frase da forma na quinzena: "do domingo anterior à quinzena" (nota do Theo na #756); a semana não muda. **Feita:** PR #848 | caio-ciencia | P1.5 (#817) |
  | P1.12a | **#833** | **Nova (14/12):** contrato das rotas de período do professor contra o adendo 25, cliente regerado, notas da API (meio dia); não fecha a #756 | duda-dados | P1.7a, P1.7b, P1.10 |
  | P2 | #773 | App do professor: escrever o feedback de semana e quinzena, na API real | rafa-app (revisão da Lia) | P1.7b (escrita e leitura), P1.10 (rascunho), P1.12a (fim); #758 (fechada) |
  | P4 | #826 | Documentação: `meta-18-como-rodar` (só o professor), módulos, métricas, glossário, diário; `termo@2` conferido com o Caio | nina-docs | P1.12a, P2 |
  | P5 | #827 | QA de ponta a ponta do professor (o que o rascunho leva à IA, condição 1, `termo@2`); tela viva e design-ok | bia-qa com lia-design | P4 |
  | P6 | #828 | Rodada no Groq **do rascunho de período**, só com fixtures, com o sim do Angelo na hora | Theo | P1.10 |
  | P7 | #829 | Resultado da meta e roteiro; Meta 19 passa a atual | paulo-planejador | P5, P6 |

  **Ordem e paralelo.** Começam **já** (`pronto-para-fazer`): P0 e P1.1 (Caio) e P1.2 (Duda). Depois, em duas trilhas:
  - *Caio:* P0 e P1.1 → P1.4 (assim que o Theo aceitar a P0) → P1.3 e P1.5 → apoio na P1.10 (checagens e oráculo da condição 1). A P1.3
    não depende da P0 e entra antes da P1.4 se o aceite demorar.
  - *Duda:* P1.2 → P1.7a → P1.6 (quando a P1.4 entrar) → P1.7b → P1.10 → P1.12a.
  - *Rafa e Lia:* a #773 pode reatar já o código guardado na branch `rafa/773-semana-quinzena-rascunho` à **API falsa**, no formato do
    adendo 25, e fechar com a Lia as pendências de design de período (spec no `main`, PR #846); liga na API real quando a P1.7b e a
    P1.10 entrarem e fecha com a P1.12a. A #774 (Meta 19) **não** entra agora (a P17 da #786 já fechou, PR #809).
  - *Theo:* P6 assim que a P1.10 entrar, sem esperar a QA, com o sim do Angelo na hora.

  **Caminho crítico:** P0 → P1.4 → P1.6 → P1.7b → P1.10 → P1.12a → P2 na API real → P4 → P5 → P7. **Risco 1 (tamanho):** a trilha da
  Duda soma cerca de 5,5 dias; com o app na API real, a documentação e a QA, a meta fica em **cerca de 6 a 7 dias úteis**, ainda um
  pouco acima de 1 semana (era 8 a 9 com o atleta). **Plano em volta:** a Nina começa o guia pelos passos da API assim que a P1.10
  entrar, sem esperar a #773, e a Bia prepara o e2e na API falsa; se ainda passar, o que escorrega é a P4 e a P5, não o escopo. **Risco
  2:** a P0 vem antes da P1.4; se o aceite atrasar, o Caio adianta a P1.3 e a Duda a P1.7a, e só o pacote espera (ordem do item 18).
  **Risco 3 (termo):** se a P0 concluir que a recuperação precisa ir à IA de um jeito que o `termo@2` não cobre, vem um `termo@3`; volta
  ao Angelo antes de a P0 fechar, e a P1.4 segue sem a recuperação. **Risco 4:** a P1.7a, a P1.7b e a P1.10 mexem em
  `rotas/feedback_professor.py` e no cliente; cada PR regera o cliente e a P1.12a confere o conjunto do professor. **Risco 5 (revisto
  em 14/12):** a Meta 17 fechou; a paralela #786 segue aberta só pela conferência da escala nos FITs reais (passo manual do Theo ou do
  Angelo, só contagens, [[produto/meta-17-esforco-garmin-como-conferir]]) e **não entra no critério nem disputa ninguém** desta meta.
- **Quem:** caio-ciencia, duda-dados, rafa-app, lia-design, nina-docs, bia-qa, Theo (aceite da P0, rodada no Groq), Angelo (sim da
  rodada).
- **Fora:** **tudo o que o atleta vê** (Meta 19: cartão no Início, Conta → Resumos, o "visto", o botão "Gerar feedback da IA" de
  período, o prompt de período do atleta, o contrato completo e o fechamento da #756); o feedback mensal; plano por data; aviso por push;
  **implementar** a recuperação no pacote de período (só o **como**, P0); aluno real.

### Meta 19: o atleta vê os resumos semanal e quinzenal (depois da 18; decisão do Angelo de 14/12)
> Nasce da resposta **(b)** do Angelo ao item 20 de "PRECISA DO ANGELO" (14/12): a segunda metade da antiga Meta 18. Começa quando a
> Meta 18 fechar (#829), sem esperar o Angelo. Mesmo contrato (ADR 0019, item 6; adendo 25 da ADR 0004), sem mudança; sem termo novo
> (`termo@2`); só dado sintético e o do Angelo. As issues já existem (labels `meta-19`); a #829 revê esta seção com o que a Meta 18
> ensinar antes de ela virar a atual.

- **Objetivo:** o aluno vê o resumo semanal e quinzenal do professor em cima e o da IA só ao tocar "Gerar feedback da IA", marcado "da
  IA", num **cartão no Início** quando há resumo novo e na lista em **Conta → Resumos**.
- **Entrega visível:** no app do atleta, o cartão do resumo no Início, Conta → Resumos e a tela de um resumo com o botão da IA; no app do
  professor, o "da IA" do período que o aluno gerou; as rotas do atleta no OpenAPI e o contrato de período completo; o guia
  `meta-19-como-rodar`.
- **Critério de pronto:**
  - "Gerar feedback da IA" de período com o prompt de período (sem exemplos do professor), `checagens_periodo@1` e uma nova tentativa;
    ao provedor **sem datas, sem a observação, sem sono, VFC e FC de repouso, sem texto de professor** (teste com o oráculo); texto
    reprovado não chega ao app nem ao banco; desatualizado quando o pacote muda; nada em log;
  - `resumo_novo`, o "visto" (com a exceção do cartão com botão) e o pedido que falhou registrado (`sem_feedback` com `tentativas = 0`
    no `429`), com teste;
  - contrato de período completo contra o adendo 25, cliente regerado, **#756 fechada** (#825);
  - telas do atleta com teste por estado, frases prontas com tamanho máximo e teste de comprimento, ligadas na API real, design-ok da
    Lia na tela rodando; e2e sem data fixa; QA num clone limpo seguindo só o guia, provedor falso, sem rede;
  - uma rodada no Groq **do botão da IA de período**, só com fixtures de período, com o sim do Angelo na hora;
  - sem termo novo: o que o botão leva à IA está dentro do `termo@2` (a Nina e o Caio conferem na QA).
- **Issues** (labels `meta-19`; abertas ou movidas em 14/12):

  | Proposta | Issue | Título | Dono | Depende de |
  |---|---|---|---|---|
  | P1.8 | #821 | Prompt de período do atleta e geração do "da IA" do período (`feedback_ia_periodo`, `pacote_visto`, desatualizado, nada em log) | caio-ciencia (revisão da Duda) | P1.3, P1.4 (Meta 18) |
  | P1.9 | #822 | `POST /feedback-ia` de período (guardado sem chamar; linha `sem_feedback` com `tentativas = 0` no `429`) | caio-ciencia com duda-dados | P1.6 (Meta 18), P1.8 |
  | P1.11 | #824 | Atleta: `GET /resumos` (`itens`, `resumo_novo`), `GET` de um período, `PUT .../visto` | duda-dados | P1.6 (Meta 18), P1.8 |
  | P1.12 | #825 | Contrato de período completo (estende o teste da #833 com as rotas do atleta), cliente regerado, notas da API; **fecha a #756** | duda-dados | P1.9, P1.11, P1.12a (Meta 18) |
  | P3 | #774 | App do atleta: cartão do resumo no Início, Conta → Resumos e a tela de um resumo, na API real | rafa-app (revisão da Lia) | P1.11 (lista, cartão, visto), P1.9 (botão da IA), P1.12 (fim); #759 (fechada) |
  | P4 | #834 | Documentação: `meta-19-como-rodar`, módulos, glossário ("resumo novo", "visto"), diário; `termo@2` conferido com o Caio | nina-docs | P1.12, P3 |
  | P5 | #835 | QA de ponta a ponta da vista do atleta (e o "da IA" do aluno na tela do professor, na API real); tela viva e design-ok | bia-qa com lia-design | P4 |
  | P6 | #836 | Rodada no Groq **do botão da IA de período**, só com fixtures, com o sim do Angelo na hora | Theo | P1.9 |
  | P7 | #837 | Resultado da meta e roteiro; a meta da recuperação nos resumos (lista da P0) passa a próxima | paulo-planejador | P5, P6 |

  **Ordem:** *Caio:* P1.8 → P1.9. *Duda:* P1.11 (depois da P1.8) → P1.12. *Rafa e Lia:* a #774 reata a branch
  `rafa/774-resumos-rascunho` à API falsa no primeiro dia e liga na real quando a P1.11 e a P1.9 entrarem. *Theo:* P6 assim que a P1.9
  entrar. **Caminho crítico:** P1.8 → P1.11 → P1.12 → P3 na API real → P4 → P5 → P7, cerca de **4 a 5 dias úteis**. **Risco:** a
  Duda espera a P1.8 no primeiro dia; ela usa o dia para revisar a P1.8 e preparar os testes da P1.11 contra as fixtures.
- **Quem:** caio-ciencia, duda-dados, rafa-app, lia-design, nina-docs, bia-qa, Theo (rodada no Groq), Angelo (sim da rodada).
- **Fora:** o feedback mensal; plano por data; aviso por push; a recuperação nos resumos (a meta seguinte); aluno real.

### Candidatas sem número
- **Busca automática do Garmin em servidor e para vários atletas** (duda-dados): a busca diária na máquina do Angelo é paralela da
  Meta 17 (item 17 de "PRECISA DO ANGELO"); em servidor, junto da Meta 13 (pausada); vários atletas dependem da API oficial da Garmin
  (item 1 de "Em aberto").
- **Recuperação nos resumos semanal e quinzenal (implementação)** (caio-ciencia, com a Duda): "sim" de princípio do Angelo em 08/12
  (item 18); vira a meta **depois da 19** (era "depois da 18" antes da divisão de 14/12), seguindo o **como** da P0 da Meta 18: `fatos_periodo`, checagens, fixtures, telas se
  preciso e uma rodada no Groq só com fixtures. Sem termo novo: o `termo@2` já cita a recuperação nos resumos.
- **Tela dos esforços e dos treinos de transição no app** (rafa-app, com a Lia): na Meta 12 (#467). A Meta 5 entregou só a API. A tela de
  um treino (#159, feita) já existe e é onde os esforços entram; depois ela recebe o check-in (Meta 8) e o feedback (Meta 9).
  As pendências do app (#213 e #237) podem vir junto.
- **Tela da carga no app** (rafa-app, com a Lia): a carga do treino e a forma do dia em números estão na Meta 12 (#466); o gráfico da série
  fica aqui (decisão 3 da Meta 12). A Meta 6 entregou a carga só na API e no gráfico em `entregas/`. Spec da Lia
  antes (CTL, ATL e TSB como estimativa, o aviso "aprendendo" e os dias sem carga), depois a tela; a API já devolve a série sem
  arredondar e a proposta é 1 casa na tela (Theo, #142).
- **Tela da linha de base no app** (rafa-app, com a Lia): na Meta 12 (#465). A Meta 7 entregou a `linha_base` só na API; o lugar natural é a tela
  de um treino, junto do tipo e da divergência.
- **Revisar o limite de "fora do normal" ou a métrica por tipo** (caio-ciencia): se a taxa de sessões "fora" ficar acima do
  esperado para um limite de `|z| >= 2,5`, rever o limite, o piso ou a métrica de cada tipo (`linha_base@3`). Achado da conferência
  local da Meta 11: com poucas amostras do tipo ou dispersão muito pequena, o `z` pode sair grande; o limite não mede relevância esportiva; investigação na #455; vira a `linha_base@3` na Meta 12 (#462, decisão 2).
- **Janela maior para tipo raro** (caio-ciencia): tipo feito a cada duas semanas ou menos segue em "aprendendo" com 12
  semanas e mínimo de 8; uma janela por tipo resolveria.
- **Esforço curto no `intervalado` sem série de 1 km** (caio-ciencia): hoje o treino compara só pela FC média e pela carga por
  hora; falta uma métrica do melhor esforço curto (depende da detecção, ADR 0008).
- **Motivo de falta** (depois da Meta 8): com a semana-padrão já dá para saber qual treino planejado não aconteceu.
- **Hífen sem quebra no estado vazio da tela da semana-padrão** (rafa-app): feita na #303 (PR #304), paralela da Meta 8.
- **App em celular:** nenhuma tela foi aberta num iOS ou Android até a Meta 9; estava no critério das Metas 8 (#301) e 9 (#332)
  e não foi feito. Em 12/11 o Angelo decidiu não fazer a sessão agora: **pendência conhecida, sem data**. No lugar, a simulação no
  Chrome em tamanho de celular (#369), que não substitui o aparelho (Expo Go, iOS, Android, leitor de tela). Desde 16/11 (decisão 10 da
  Meta 11), amarrado ao ensaio com professor e atletas; sai da lista de cada meta.
- **Cartão de feedback na tela rodando** (bia-qa, com a Lia): ninguém viu o cartão fora dos testes e das capturas na Meta 9. Feita na
  #369 da Meta 10 (PR #416), no Chrome em 390 px.
- **`--reconferir`** (caio-ciencia, com a Duda): reconferir os textos prontos com as checagens atuais sem chamar o provedor; ficou fora da
  #407 ([[diario/2026-11-16]]). Sem issue.
- **Feedback anterior à migração 0015 na fila pelo clima** (duda-dados): hoje só com `--refazer` (#409). Sem issue.
- **Comando para carregar os treinos sintéticos da Meta 11** (duda-dados): o guia usa um script próprio no passo 4 (achado do guia). Sem
  issue.
- **Capturas do check-in no tema escuro e nos estados de erro:** feita na Meta 9 (#334, PR #351).
- **Sono, VFC e FC de repouso do Garmin Connect:** viraram a Meta 10 (feita). **Estado de treino, prontidão, estágios do sono e
  estresse** (métricas proprietárias do Garmin) ficam aqui, sem issue. **Treinos planejados do Garmin Connect** (duda-dados, com o
  Caio): podem alimentar a semana-padrão e o motivo de falta; modelo de dados novo, sem issue.
- **Feedback: gatilho depois do `PUT` do check-in** (duda-dados): **sai com a Meta 17**, que acaba com o feedback automático (o da IA
  só nasce no toque, ADR 0019).
- **Feedback: teto de tentativas para texto que sempre reprova** (Theo): hoje sem teto, contido só pelo limite por execução (item 4
  da ADR 0013).
- **Checagem de forma menos heurística** (caio-ciencia): a regra do verbo da `checagens_feedback@2` reprova verbo fora da lista e não
  pega a mesma conclusão com outras palavras.
- **Resumo mensal** (plano, seção 4.6): o semanal e o quinzenal estão nas Metas 18 (professor) e 19 (atleta) (saíram da Meta 17 em 07/12; divididos em 14/12); o mensal fica aqui (decisão de 29/11).
- **Login, contas e deploy** (duda-dados, com o Theo): virou a Meta 13 (decisão 5 da Meta 12).
- **`carga_pse@2` pelo tempo total** (caio-ciencia, com a Duda): a `carga_pse@1` usa o cronômetro; pediria gravar o tempo
  corrido na importação.
- **Série diária da carga pela PSE e comparação com a `carga@2`** (caio-ciencia): fora da Meta 8 por decisão do Angelo.
- **Lembrete do check-in** (WhatsApp ou e-mail) e **check-in semanal**: conta ou serviço novo, "PRECISA DO ANGELO" quando
  chegar a vez.
- **Abrir as fontes das ADRs 0008, 0011 e 0012** (caio-ciencia): Borg e Foster na 0012, ainda citadas sem conferir no texto.
- **#213** (rafa-app, revisão da Lia): acessibilidade e visual da tela de evolução. **#237** (rafa-app, com a Lia): mesma
  aparência para distância e pace na tela de um treino; pode tocar o contrato (ADR 0004). A #237 está na Meta 12 (P7); a
  #213 (tela da evolução) fica aqui.
- **#74** (vault do Graphify, `docs/_grafo/`): quando o Theo pedir o grafo de novo.
- **Calibração da detecção de esforços pelos recordes pessoais** (caio-ciencia): os recordes já estão no banco (#174, Meta 6);
  falta mapear a categoria da fonte para as faixas (`d1000`, `t20`...) e decidir a regra (`esforcos@2`).

---

## PRECISA DO ANGELO

Bloqueios e decisões que o time não toma sozinho. O time segue planejando em volta deles.

Resolvidos na Meta 1: exportação da Garmin em `dados-teste/garmin/`, Docker instalado, conferência do resultado
real, esteira fora do gráfico (#51) e as decisões da Meta 2 (sem deploy, atleta fixo por configuração, 5 bpm na FC,
stack Expo). A chave do provedor de LLM foi entregue e está no `.env` (fora do git).
- **Histórico público:** resolvido (Angelo, 03/11).
- **Atividades do resumo sem arquivo FIT: resolvido (Angelo, 03/11).** Não faltam arquivos. Ver [[modulos/ingestao-garmin]].
- **Open-Meteo:** o Angelo indicou a API gratuita para o desenvolvimento; o plano comercial continua em aberto para produção.
- **Meta 3: resolvido (Angelo, 03/11).** Guardar o FIT localmente; sem login, só local; 10 MB; qualquer
  modalidade, só corrida na série. Registrado na [[decisoes/0006-upload-de-fit]].
- **Meta 4: resolvido (Angelo, 03/11).** Posição de início arredondada a ~1 km, sem trajeto; ao Open-Meteo só posição
  arredondada e horário; passado relendo os arquivos locais; investigação da série de tiros em paralelo; "pode criar" para
  as issues da Meta 4 e para as propostas da Meta 3 (#118, #119, #120). Registrado na [[decisoes/0007-clima-da-atividade]].

- **Decisões de 04/11: resolvidas.**
  - **Clima do histórico real:** sim, nesta ordem: primeiro o `importar_garmin` sem rede por padrão (#132, feita: clima só com `--com-clima`), depois
    `--so-posicao` (local) e então uma rodada pequena de clima. A execução é local; os números ficam só em `entregas/`.
  - **Série de tiros:** sessões com 2 tiros entram; num treino misto, os tiros de 1 km do bloco principal contam; o valor
    principal é o melhor pace de tiro e o painel de FC mostra a FC do melhor tiro; treino de transição vira um rótulo
    sugerido e corrigível (Meta 5).
  - **Detecção de esforços** antes da carga, com a renumeração das metas; corrida por distância e ciclismo por tempo.
  - **Carga (Meta 6):** o limiar vem dos dados de saúde da exportação Garmin, sem estimar; atleta sem esses dados fica
    "sem carga" com motivo; pode guardar todos os dados de saúde (só no banco local); conferir a carga com o histórico real
    localmente, com os números só em `entregas/`.
  - **"Pode criar"** para as issues das Metas 5 e 6 e para as propostas da Meta 4.

- **Decisões de 06/11: resolvidas.** Parada de 15 s ou mais na corrida (30 s no ciclismo) corta a sequência do
  treino-chave (#165, ADR 0008 item 6); "ok para todas" as recomendações do treino de transição (ADR 0009). Ver
  [[diario/2026-11-06]].

- **Decisões de 07/11 e 08/11: resolvidas.** "Sim" às sete propostas da ADR 0010; `tiros_1km@6`, mínimo de 2 tiros mantido e
  velocidade habitual do ciclismo confirmada (#243); `carga@2` (#255). Ver [[diario/2026-11-07]], [[diario/2026-11-08]] e
  [[produto/metas/meta-6-carga-treino]].
- **Decisões da conferência local da Meta 5 (#169): todas respondidas em 07/11** (#243 e o multiesporte). Nenhuma pendente.

- **Meta 7: respondida em 09/11.** As cinco perguntas da #147:
  1. abrir as issues e começar: ok (abertas #260 a #273);
  2. início frio só com "ainda aprendendo", sem valores da literatura: ok;
  3. janela de 8 semanas, mínimo de 8 treinos do mesmo tipo: ok (no adendo 2 a janela virou 12 semanas, `linha_base@2`);
  4. **mudou:** "tudo bem o app sugerir", mas o tipo de treino vem do atleta ou do treinador, apontando os tipos por dia da
     semana (ex. genérico do plano: "terça intervalado, quinta fartlek, sábado longo", natação sem tipo). Virou a
     semana-padrão da Meta 7, com a regra (`leve`/`longo` na corrida) só como reserva para dia sem plano;
  5. limite "fora do normal" proposto na ADR 0011 e trazido para aprovação: ok.

- **Meta 7, seção "A confirmar" e adendo 2 da ADR 0011: resolvidos em 09/11.** "Ok para as sete" e "ok para as quatro"
  (`linha_base@2`); a semana-padrão do Angelo foi cadastrada no banco local para a conferência (#269). Ver
  [[diario/2026-11-09]].

- **Meta 8: respondida em 09/11 ("ok para as cinco").** Abrir e começar (issues #293 a #303); 3 toques com CR-10, sensação
  em 5 níveis, atalhos com texto livre e "nada a relatar"; `carga_pse@1` por atividade, sem série diária; o Angelo abre a
  tela de check-in no celular uma vez no fim da meta (#301); a observação segue a regra dos dados de saúde da Meta 6.

- **Meta 8, "A confirmar" da ADR 0012: resolvido em 10/11 ("ok para as cinco").** Prazo de 7 dias para registrar, editar e
  apagar sem prazo; toda atividade pede check-in, menos o pai e as trocas do multiesporte, um por parte; PSE, sensação e
  observação obrigatórias; "Carga pela PSE" em UA; sem login no piloto local. ADR aceita (PR #305). Ver
  [[diario/2026-11-10]] e [[produto/metas/meta-8-check-in]].

- **Meta 9 (feedback automático por treino): respondida em 10/11.** "Ok" aos oito padrões abaixo, sem mudança; no item 6 o
  Angelo esclareceu que o feedback é **por texto**, sem áudio (o título antigo do item dava a entender áudio; o item virou "Tom do texto").
  Issues #322 a #335. Os padrões aceitos:
   1. **Abrir as issues e começar a Meta 9** com a lista P1 a P13 acima (mais a P14, pedido dele). Feito: #322 a #335.
   2. **O que vai ao provedor de LLM** (serviço externo; a chave já está no `.env`). *Padrão:* só o pacote de fatos
      (números, unidades, estados e rótulos do tipo, do clima e da carga; PSE, sensação e os atalhos marcados); **nunca** o
      texto livre da observação, nome, data real, posição ou qualquer identificador; nada disso em log.
   3. **Dado real no provedor.** *Padrão:* na Meta 9, só fixtures sintéticas vão ao provedor de verdade, numa rodada pequena e
      local; gerar o feedback dos treinos reais do Angelo fica para um "sim" explícito dele, rodado localmente, sem nada no
      repositório. **O "sim" veio em 10/11** (item abaixo, com os limites).
   4. **Custo.** *Padrão:* só o plano gratuito do provedor atual (Groq), sem cartão, com limite de chamadas por execução do
      `worker.gerar_feedback`; qualquer plano pago ou provedor novo volta para ele.
   5. **Quando o feedback aparece.** *Padrão:* só depois do check-in (o feedback usa PSE e sensação, e isso dá motivo para
      fazer o check-in); treino sem check-in mostra "Faça o check-in para ver o feedback"; editar o check-in marca o feedback
      como desatualizado e ele é refeito.
   6. **Tom do texto.** O feedback é texto escrito, sem áudio (esclarecimento do Angelo em 10/11). *Padrão:* quem fala no
      texto é o app, sem o nome do professor até existir professor de verdade (Meta 10); frases curtas, em segunda pessoa, sem
      diagnóstico, culpa, promessa nem causa afirmada; o Angelo lê os 5 exemplos sintéticos da ADR 0013 antes do código.
   7. **Atalho "dor" no feedback.** *Padrão:* o feedback automático não comenta dor além de uma frase neutra ("Você registrou
      dor neste treino."), sem conselho; alerta sensível é do professor (plano, seção 4.4) e fica para a Meta 10.
   8. **Texto reprovado nas checagens.** *Padrão:* sem feedback naquele treino, com o motivo na API ("ainda não foi possível
      gerar o feedback"), e uma nova tentativa no próximo `worker.gerar_feedback`; nenhum texto de reserva escrito por regra
      nesta meta.
- **Meta 8, o celular (#301): decidido em 10/11.** O Angelo abre a tela de check-in no celular dele (Expo Go, rede de casa,
  dado sintético) na QA da Meta 9 (#332), junto com o cartão de feedback, numa só sessão. Informação, sem decisão: o caminho
  mínimo do check-in fecha em 3 toques; com atalho ou texto são 4 (Theo, 09/11).
- **Meta 9, os dois itens novos: respondidos em 10/11 ("sim para as duas").**
  1. **P14 (#335), buscar a atividade do dia no Garmin Connect: sim.** Paralela da Meta 9, fora do critério de pronto, **só no
     piloto local e só na conta dele**; credenciais e token só no `.env` ou em pasta local fora do git; biblioteca não oficial
     (`garminconnect`), aceita como limitação do piloto; a API oficial continua sendo o caminho de produção (depende do CNPJ,
     item 1 de "Em aberto"). Nada da conta dele entra no repositório.
  2. **Feedback dos treinos reais dele no provedor de LLM: sim, explícito** (responde à decisão 3 para os treinos reais). Os
     limites continuam valendo: rodado **só localmente**, por ele ou pelo Theo; ao provedor vai só o pacote de fatos (nunca o
     texto livre da observação, nome, data real, posição ou identificador); **nada do pacote, do texto gerado ou do resultado**
     entra no repositório, em issue, PR ou log; só o plano gratuito do Groq, com limite de chamadas por execução. A QA da meta
     (#332) não muda: fixtures sintéticas e provedor falso, mais a rodada pequena com fixtures no provedor de verdade.
- **Meta 10: respondida em 12/11 ("ok para as nove").** As nove perguntas da #333 valeram com as recomendações, menos a 6: o Angelo
  não fará a sessão do celular agora e pediu a simulação no Chrome pelo Theo (#369). Lista completa em "Meta 10", "Decisões do
  Angelo". Issues #368 a #380; paralela #367, aberta a pedido dele. "A confirmar" da ADR 0014: "ok para as cinco" (12/11); recuperação
  em duas linhas (13/11, #394).

- **Meta 11 (caixa do dia do professor): respondida em 16/11 ("ok para as 10").** As dez perguntas da #380 valeram com as recomendações,
  sem mudança; na 5 (sim) entrou a P14 (#431). Issues #417 a #431. Resumo em "Meta 11", "Decisões do Angelo"; as perguntas, como foram
  feitas:
   1. **Abrir as issues e começar a Meta 11** com a lista P1 a P13 da seção "Meta 11" (paralelas #382 e #402). *Recomendação:* sim. Alternativa: uma
      meta de telas do atleta (carga, linha de base, esforços, com #213 e #237).
   2. **Login.** *Recomendação:* sem login nesta meta; o professor do piloto local é fixo por configuração, como o atleta fixo da Meta 2.
      Login, contas e controle de acesso de verdade vêm com a meta de deploy, que pede conta e serviço novos e volta para você.
   3. **Dado de outros alunos.** *Recomendação:* na Meta 11, só atletas sintéticos (fictícios, escritos à mão). Nenhum dado de outro aluno
      real até existirem o termo de consentimento, o contrato com a assessoria e a consulta de LGPD (plano, seção 8).
   4. **Consentimento no código.** *Recomendação:* atleta sem vínculo com o professor, ou com vínculo sem consentimento registrado, nunca
      aparece na caixa nem nos treinos dele (o campo já existe no banco). O texto do termo fica para a consulta jurídica.
   5. **Você na caixa, só no banco local.** *Recomendação:* sim: vincular a sua conta a um professor de teste só no banco local, para
      conferir os motivos com treinos reais, com nada no repositório (como a #379). Se "não", a meta usa só os atletas sintéticos.
   6. **Motivos de "precisa de atenção" (`atencao@1`).** *Recomendação:* quatro, todos com o que o código já calcula: treino que diverge
      da semana-padrão; treino fora do normal na linha de base; atalho "dor" marcado no check-in; treino sem check-in perto do fim do prazo
      de 7 dias. **Fora:** recuperação abaixo do normal (não é alerta, Meta 10) e treino planejado que não aconteceu (motivo de falta,
      candidata).
   7. **O que o professor vê de cada treino.** *Recomendação:* o tipo, a PSE, a sensação, os atalhos, o feedback e a observação livre do
      check-in (o aluno escreve para o professor; enquanto só houver atletas sintéticos e você, não há terceiro exposto). A observação
      continua nunca indo ao provedor de LLM. Rever na consulta de LGPD, antes do primeiro aluno real.
   8. **Confirmação em lote.** *Recomendação:* a correção do professor vence a sugestão e a semana-padrão e não é desfeita pela
      reimportação nem por versão nova da regra; confirmar sem mudar só marca o tipo como confirmado.
   9. **Fora da Meta 11.** *Recomendação:* rascunho de devolutiva, revisão de amostra do feedback, feedback com o nome do professor,
      semana-padrão por grupo e ficha completa do aluno ficam para depois (a semana-padrão por aluno basta com poucos atletas).
   10. **Celular de verdade.** Três metas seguidas com o item aberto. *Recomendação:* tirar da lista de cada meta e amarrar ao ensaio com
       professor e atletas (plano, seção 9, semana 11), que precisa do app no aparelho; até lá vale a conferência no Chrome em tamanho de
       celular e as capturas da P1. Alternativa: marcar 15 minutos (Expo Go, rede de casa, dado sintético) numa data dentro da Meta 11.

- **Meta 11, "A confirmar" da ADR 0015: resolvido em 16/11 ("ok para as 7").**

- **Meta 12 (o treino inteiro na tela do atleta): respondida em 17/11 ("ok para as seis").** As seis perguntas da #430 valeram com as
  recomendações, sem mudança; a #455 também foi respondida ("sim para as quatro"; respostas só no relatório local, vira a #462). Issues #461
  a #472 e #237. Resumo em "Meta 12", "Decisões do Angelo"; as perguntas, como foram feitas:
   1. **Abrir as issues e começar a Meta 12** com a lista P1 a P10 da seção "Meta 12" (paralelas: `atencao@2` no app, #402 e a comparação
      para a Meta 13). *Recomendação:* sim. Alternativas: login e deploy agora (pede as decisões da pergunta 5 antes) ou o agente do atleta.
   2. **`linha_base@3` antes de o atleta ver o "fora do normal".** As perguntas da #455. *Recomendação:* responder na largada; com o "sim", a P1 entra e a seção do normal usa a
      `@3`; sem resposta, a P1 e a P4 saem da meta e o atleta não vê o "fora do normal" ainda (melhor do que mostrar uma leitura que a
      conferência local já mostrou frágil).
   3. **Carga na tela do atleta.** *Recomendação:* a carga do treino e a forma do dia (condicionamento, fadiga e forma, os nomes em
      português de CTL, ATL e TSB) em números, sempre como **estimativa**, com "aprendendo" quando faltar histórico; sem gráfico da série
      nesta meta. Alternativa: só a carga do treino.
   4. **Rótulo de transição corrigível pelo atleta na tela.** *Recomendação:* sim, com a rota que já existe; a correção do atleta vence a
      sugestão (decisão de 06/11); o professor continua vendo o tipo pela caixa.
   5. **Login e deploy como Meta 13.** *Recomendação:* sim; durante a Meta 12, a Duda e o Theo preparam uma comparação de opções de
      hospedagem, login e custo mensal só com documentação e preços públicos, **sem criar conta nem gastar**. Antes de planejar a Meta 13
      ficam com você: o provedor, o teto de custo mensal, o CNPJ e a consulta de LGPD (termo de consentimento e contrato com a assessoria).
   6. **Agente do atleta passa a Meta 14.** *Recomendação:* sim: o ensaio precisa do app no ar antes de o agente valer para mais alguém.

- **Meta 12, quatro perguntas do meio da meta: respondidas em 17/11 ("ok para as quatro").** Todas com a recomendação: A, B e D como já
  estão no `main` (B até o login; com o login, só o atleta dono corrige, #500); a C virou a #510, paralela da Meta 13. Detalhes em [[produto/metas/meta-12-treino-inteiro]].
   - **A. Forma do dia em "aprendendo".** *Recomendação:* esconder CTL, ATL e TSB e mostrar só o aviso. Alternativa: os números com o selo
     "ainda aprendendo".
   - **B. Quem corrige a transição sem login.** *Recomendação:* aceitar até a Meta 13; com o login, só o atleta dono do treino corrige.
   - **C. Feedback depois de corrigir a transição.** *Recomendação:* o feedback já gerado fica `desatualizado` e é refeito, como no
     check-in editado. Não implementado; com o "sim", issue pequena (paralela da Meta 13).
   - **D. Manter a `linha_base@3` ou buscar uma regra nova.** A conferência local mostrou redução pequena do "fora do normal" (números só
     em `entregas/`). *Recomendação:* manter até haver uso real para calibrar e rever depois do ensaio. Alternativa: investigar agora.

- **Meta 13 (login e deploy do piloto): respondida em 17/11 ("ok para as nove"), menos a 6, que segue em aberto.** As perguntas 1 a 5
  e 7 a 9 valeram com a recomendação; issues #496 a #510, #472 como entrada do provedor. Resumo em "Meta 13", "Decisões do Angelo". As
  perguntas, como foram feitas (nada criado nem contratado pelo time). A comparação da #472 é a entrada das perguntas 2 a 4. "Ok para todas" vale como "sim" a cada uma.
   1. **Abrir as issues e começar a Meta 13** com a lista P1 a P13 da seção "Meta 13". *Recomendação:* sim. Alternativa: uma meta curta
      sem conta (tela da evolução com a #213, ou a série da carga) enquanto as perguntas 2 a 5 amadurecem.
   2. **Provedor e teto de custo mensal.** Você cria a conta e cadastra o pagamento; o time nunca cria. *Recomendação:* a DigitalOcean
      (já é a produção prevista no AGENTS.md), com região e preço confirmados pela #472, e um teto mensal que você define; acima do teto, o
      time para e pergunta.
   3. **Como o atleta e o professor entram.** *Recomendação:* e-mail e senha na própria API (senha com hash, sem serviço novo). Link mágico
      ou login social pedem serviço de e-mail ou conta de terceiro, e voltam para você.
   4. **Domínio e e-mail.** *Recomendação:* sem domínio próprio no piloto (o endereço do provedor basta) e sem e-mail transacional; se
      quiser domínio, é custo anual seu.
   5. **CNPJ e LGPD antes do ar.** *Recomendação:* pôr no ar só com dado sintético e o seu; a consulta de LGPD (termo de consentimento,
      contrato com a assessoria, onde ficam os dados) e o CNPJ ficam como condição para o **primeiro aluno real**, não para o deploy. O
      texto do termo no app fica provisório e marcado até a consulta.
   6. **Conta no nome de quem.** A conta do provedor na pessoa física ou no CNPJ, quando houver. *Recomendação:* decisão sua; o código não
      muda.
   7. **O seu histórico real no servidor.** *Recomendação:* sim, só depois do backup testado (P9), na região escolhida, com nada no
      repositório; se "não", o servidor tem só dado sintético e você usa o celular com eles.
   8. **Celular de verdade na QA da Meta 13.** *Recomendação:* sim: 15 minutos com o Expo Go apontando para o piloto, dado sintético
      (fecha o item amarrado ao ensaio desde a Meta 11).
   9. **Ensaio com professor e atletas reais.** *Recomendação:* fica fora da Meta 13; vira a meta seguinte, depois do "sim" da pergunta 5
      (consulta de LGPD feita).

- **Meta 14 e proposta da Meta 15: respondidas em 29/11** (comentário do Theo no PR #655).
   1. **Fechar a Meta 14 com a reconferência no Groq pendente:** **não**. A meta fica aberta até a rodada no Groq real (F01, C04, L01, R01
      e K02).
   2. **Quando rodar a reconferência:** **hoje (29/11)**, uma rodada, com o sim do Angelo na hora da chamada; roda o Theo. No repositório,
      só a contagem. Feita em 29/11: 4 de 5 (L01 falhou pela fixture); a reconferência só da L01 pede outro sim na hora.
   3. **Abrir as issues da Meta 15:** **sim** ("pode criar"). Abertas: #657 a #671, com a #607 como P2.
   4. **ADR 0018:** **aceita**; libera a migração `0021` (#659). Aceite registrado no PR #656.
   5. **Ficha do aluno e rotas de leitura do professor:** **Meta 16**.
   6. **Vários professores no Início:** **uma linha resumida** ("Carlos e mais 1…"); tocar abre a lista (#663, #665).
   7. **`termo@1` provisório até a consulta de LGPD:** **sim**; o vínculo de teste do Angelo cai e ele reconecta por código (#662).

Pendentes com o Angelo (o time segue em volta delas):
1. **Celular de verdade** (Expo Go, iOS ou Android): na QA da Meta 13 (#508, decisão 8), cerca de 15 minutos com o Expo Go apontando
   para o piloto, dado sintético, quando a QA chegar.
2. ~~Antes de gerar o feedback dos treinos reais dele: ler os termos do provedor sobre o uso dos dados para treinar modelos.~~
   **Fechada em 28/11 para o uso com o dado dele** (decisão 2 da Meta 14): o Angelo aceita o risco e usa o Groq com o dado dele no
   feedback e no chat. Para aluno real, segue valendo a consulta de LGPD (item 6).
3. **Meta 13 (pausada em 28/11), pergunta 6 (em aberto):** a conta do provedor na pessoa física ou no CNPJ. Sem recomendação do time; o código não muda.
   O time segue com P1 a P7 e a preparação local da P8 e da P9.
4. **Meta 13 (pausada em 28/11: nada vai para servidor por enquanto), criar a conta na DigitalOcean e definir o teto mensal:** depois da #472 (região e preço). Só você cria a conta e cadastra
   o pagamento; é o que libera a subida da P8 (#504). Sem a conta, a meta fecha com "login local", sem o endereço.
5. **Feedback dos treinos reais com a `linha_base@3`:** refazer localmente quando você quiser (nada no repositório).
6. **Antes do primeiro aluno real:** termo de consentimento (o do app fica provisório e marcado até lá), contrato com a assessoria,
   consulta de LGPD e CNPJ (decisões 3, 4 e 7 da Meta 11; decisão 5 da Meta 13); login e deploy na Meta 13.
7. **Devolutivas e o papel do professor: decidido em 29/11 (por treino, semanal e quinzenal, todos na Meta 16).** Nasceu da frase "o professor é quem vai gerar o
   feedback". O Angelo respondeu em 28/11:
   - **sempre existe a devolutiva automática** de cada treino com check-in (o feedback de hoje, Meta 9, ADR 0013);
   - ele quer também **devolutivas semanais e quinzenais**;
   - para o professor, **duas opções em aberto**: (1) os dois fazem devolutiva, a IA e o professor; (2) a IA aprende a persona do
     professor e passa a dar as devolutivas no estilo dele;
   - ele quer **reler a proposta original** do [[produto/plano-mvp-execucao]]: as linhas 11 e 12 (os dois canais, feedback automático e
     feedback do professor), 137 (regras de envio por canal), 172 e 173 (semanal e quinzenal na tabela da cadência) e 208 (rascunho de
     devolutiva na tela do professor).

   **Ponto para discutir, não para decidir:** a opção (2) esbarra na regra da linha 137 do plano (as mensagens em nome do professor só
   saem com a aprovação dele; só o feedback automático e as respostas do agente vão direto ao aluno, porque se baseiam em fatos calculados)
   e no princípio de que **o modelo nunca fala em nome do professor sem aprovação**. Uma IA "no estilo do professor" enviando sozinha
   seria uma mensagem em nome dele; caberia discutir se ela vai assinada como automática, se passa pela aprovação dele ou se a regra muda.
   Também é preciso lembrar que o semanal do plano compara com o planejado, que hoje vem só da semana-padrão.

   **Decidido em 29/11 para o feedback por treino** (detalhe na seção "Meta 16"): o professor escreve; a IA aprende com os últimos
   feedbacks dele como exemplos no pedido, sem treinar modelo; o rascunho da IA só sai revisado e enviado pelo professor, no nome dele; o
   aluno vê o do professor em cima e o da IA só ao tocar "Gerar feedback da IA", marcado "da IA". Isso responde ao ponto da linha 137:
   nada sai em nome do professor sem o toque dele. **Acaba o feedback automático por check-in** da ADR 0013 (ADR nova na Meta 16). Até a
   Meta 16, o feedback automático segue como está. **Semanal e quinzenal (29/11):** mesma regra do feedback por treino, também na Meta 16.
8. ~~Pergunta aberta (Meta 14): a observação livre do check-in no chat.~~ **Respondida em 28/11** (ADR 0017, item 6): ela **pode** ir ao
   Groq no chat; no feedback automático continua fora. O `termo@1` (Meta 15) precisa dizer isso.
9. ~~Reconferência no Groq com o `prompt_chat@3` (Meta 14).~~ **Feita em 29/11:** a L01 passou com o `prompt_chat@4` (#672, PR #674),
   depois da correção da fixture; a Meta 14 fechou.
10. **Meta 15, banco local para a `0021`** (passo 10 de [[produto/meta-15-como-rodar]]): o seu banco está na `0020`; o Theo não mexeu
    nele. Na volta: `git pull` na `main`, `alembic upgrade head` e reiniciar a API e o Expo nas suas portas.
11. **Meta 15, reconectar o vínculo de teste por código** (também passo 10): com o `termo@1`, o vínculo antigo caiu para "sem
    consentimento"; gere um código como professor e aceite como atleta. Até lá, o professor de teste não vê os seus treinos.
12. ~~Meta 16, aprovar a proposta.~~ **Respondida em 29/11** (comentário do Theo no PR #699): 1A (dividir em Meta 16, leitura e chat do
    professor, e Meta 17, feedback do professor, semanal e quinzenal), 2A (feedbacks automáticos antigos só no toque, worker para, botão
    também sem professor), 3B (10 últimos feedbacks do professor, de qualquer tipo, sem os de alunos desconectados), 4A (semana fechada
    de segunda a domingo; quinzena = duas semanas fechadas) e 5A (rodada no Groq no fim, só fixtures, com o sim na hora). Detalhe nas
    seções "Meta 16" ([[produto/roadmap-arquivo]]) e "Meta 17". Issues da Meta 16 abertas em 29/11 (#700 a #713); **Meta 16 fechada em
    04/12** ([[produto/metas/meta-16-leitura-do-professor]]), com a rodada no Groq (#712) feita com o sim dele. Issues da Meta 17 abertas em 07/12 (#752 a #764).
13. **Meta 17, `termo@2` com novo aceite (decidido em 30/11):** a P9 entrou (PR #785): o vínculo de teste dele cai para "sem
    consentimento" até ele aceitar o `@2` localmente (junto do passo 10 da Meta 15, ainda pendente, itens 10 e 11). Para aluno real, segue
    a consulta de LGPD (item 6), agora sobre o `@2`, com as duas observações do Caio no adendo 3 da ADR 0019 (o rascunho de um resumo
    pedido pelo professor; o atleta sem professor, que não aceita termo nenhum).
14. ~~Meta 17, só se a semana apertar: levar o semanal e o quinzenal para uma Meta 18.~~ **Respondida em 07/12 ("sim" à recomendação,
    registrada pelo Theo):** os resumos semanal e quinzenal saem da Meta 17 e vão para a **Meta 18** (#756, #773 e #774); a Meta 17 fecha
    com o feedback do professor por treino, o rascunho da IA, o botão da IA e o `termo@2`. O contrato (ADR 0019 e adendo 25 da ADR 0004)
    não muda.
15. ~~Meta 17, rodada no Groq (resposta 5A).~~ **Feita em 14/12** com o sim dele (#763, PR #845): 12 chamadas, 11 aprovadas, 1
    reprovada no caso de dor do botão (a repetição é o item 21). Os resumos ganham a sua rodada na Meta 18, com outro sim na hora (desde 14/12, item 20: **duas**
    rodadas, a do rascunho de período na Meta 18, #828, e a do botão da IA de período na Meta 19, #836, cada uma com o seu sim).
16. ~~Meta 17, o `termo@2` e os resumos.~~ **Respondida em 07/12 (resposta (a), registrada pelo Theo):** o `termo@2` **já fala dos
    resumos** semanal e quinzenal (item 3 de "Consequências" da ADR 0019), com **um aceite só**, sem `termo@3`. A pergunta era: com os
    resumos na Meta 18, (a) o `@2` já descreve os resumos, ou (b) sai sem eles e a Meta 18 traz um `termo@3` com mais um aceite.
    **Proposta do Theo para a Nina** (na #760): o texto diz que os resumos **ainda vão chegar**, para não prometer o que ainda não existe.
    **Atualizado em 08/12 (item 18):** com o "sim" de princípio, o `@2` diz que os resumos levam também sono, VFC e FC de repouso, em
    vez de "sem sono", e que ainda vão chegar; antes de a Nina fechar o texto, o Caio ajusta por adendo o que a ADR 0019 diz do período
    (Risco 5 da Meta 17). Continua um aceite só, sem `termo@3`.
17. ~~Busca diária automática do Garmin.~~ **Respondida em 07/12:** "Sim, aprovo e pode entrar paralelo na meta 17". Aprova a busca
    agendada de treinos e recuperação com a sua conta Garmin (login e token só na sua máquina, fora do git, rodando sem você presente),
    como **paralela da Meta 17**, fora do critério de pronto (G1 #778 e G2 #783, as duas fechadas). Os limites da #335 continuam:
    biblioteca não oficial, só no piloto local e só na sua conta; nada dela no repositório. **Seu passo depois da G2:** cadastrar a tarefa
    no Agendador de Tarefas seguindo o guia.
18. ~~Sono, VFC e FC de repouso nos resumos semanal e quinzenal (P0 da Meta 18).~~ (a) ~~Aceita a decisão, sem código, antes da
    #756?~~ **"Aceito" em 07/12**, na Meta 18. (b) ~~Inclui ou não a recuperação nos resumos?~~ **"Sim" de princípio em 08/12**
    (registrado pelo Theo na #760). A P0 da Meta 18 decide **como** entram (medidas, mínimo de noites, comparação, frases), não **se**; a
    implementação fica numa meta depois da 18. O `termo@2` (#760) já diz isso, em vez de "sem sono", avisando que os resumos ainda vão
    chegar; antes, o Caio ajusta por adendo o que a ADR 0019 diz do período (Risco 5 da Meta 17). Se a P0 pedir algo que o `@2` não
    cobre, volta para você antes de fechar (seria `termo@3`).
19. ~~Esforço percebido e sensação do Garmin no check-in (#786): quando entra.~~ **Respondida em 14/12** (ordem direta sua na sessão
    de 14/12, registrada pelo Paulo no PR #788): **entra na Meta 17, paralela**, sem esperar a Meta 18 (a recomendação era depois da
    Meta 18). Fica fora do critério de pronto e do caminho crítico da Meta 17, com critério próprio (seção "Meta 17" do
    [[produto/roadmap-arquivo]], P14 a P18); o
    resultado da Meta 17 (#764) fecha sem ela, e ela segue como paralela até acabar, fora do critério da Meta 18. A P14 (decisão sem
    código, **#789**) foi decidida no adendo 2 da ADR 0012 (PR #790) e aceita pelo Theo em 14/12; a P15 a P18 foram abertas em 14/12 como #791 a #795 (a P15b **não abre**: você decidiu em 14/12/2026 que o esforço do relógio vale só quando o FIT trouxer, e que sem ele o atleta preenche no check-in). Enquanto a busca for o piloto local da #335
    (biblioteca não oficial), a sugestão só existe para a sua conta; para alunos, depende da API oficial (item 1 de "Em aberto"). A P14 concluiu que o `termo@2` e a exclusão da conta cobrem esse dado de saúde vindo do Garmin, então **nada mais bloqueia
    você**; só volta para você se isso mudar, e aí o código não abre antes da sua resposta. O que o time decide sem você: onde guardar (Theo), a conversão das escalas e a
    prioridade sobre a `pse_sugerida` (Caio, na P14). **Em 14/12, a P15.1 a P18 fecharam** (PRs #799, #803, #808, #809 e #811, com
    design-ok da Lia); a #786 segue aberta só pela conferência da escala nos FITs reais (item 22).
20. ~~Meta 18 passa de 1 semana: manter uma meta só ou dividir?~~ **Respondida em 14/12/2026: opção (b), dividir** (registrada pelo
    Paulo no PR da divisão, "Refs #756"). **Meta 18** = o professor escreve o feedback de semana e quinzena, com rascunho da IA (#812 a
    #820, #823, a nova #833, #773 e #826 a #829); **Meta 19** = o atleta vê os resumos (cartão no Início, Conta → Resumos, o "visto" e o
    botão "Gerar feedback da IA" de período: #821, #822, #824, #825, #774 e as novas #834 a #837). A #756 fica como guarda-chuva das
    duas e fecha com a #825. Consequências: **duas rodadas no Groq** (#828, do rascunho de período, e #836, do botão de período), **cada
    uma com o seu sim na hora da chamada**, só com fixtures sintéticas; duas QAs (#827 e #835), dois guias (`meta-18-como-rodar` e
    `meta-19-como-rodar`) e dois resultados de meta (#829 e #837). O atleta só vê o resumo do professor na Meta 19. A pergunta era: (a)
    uma meta só, de cerca de 2 semanas, ou (b) dividir; a recomendação era (b). Detalhe da fronteira nas seções "Meta 18" e "Meta 19".
21. **Repetir só o caso de dor do botão no Groq (resultado da Meta 17, #764):** na rodada da Meta 17, a única reprovação foi o F05 do
    botão (`forma_sem_verbo`, 1 em 6), o mesmo tipo das rodadas #403 e #405; com uma ocorrência e sem o texto guardado, não dá para dizer
    se é o prompt ou o modelo. **Pergunta:** dá o sim na hora para 3 a 4 chamadas só do F05 (fixture sintética)? *Recomendação:* sim,
    junto da rodada da Meta 18 (#828), para não pedir dois momentos. Se reprovar de novo, a mudança é de redação do prompt e fica com o
    Theo. **Sem resposta, nada trava:** o botão trata a reprovação como `texto_reprovado` (sem texto, nova tentativa a pedido do aluno).
22. **Conferir a escala do esforço do Garmin nos FITs reais (#786):** passo manual, na sua máquina ou na do Theo, seguindo
    [[produto/meta-17-esforco-garmin-como-conferir]]; o comando imprime **só contagens** (`distintos` e `fora` por campo) e só esses
    números vão para a #795 ou o diário, sem valores nem nomes de arquivo. É o que falta para fechar a #786. Se `fora` passar de zero, a
    regra sobe para `esforco_garmin@2` por nova decisão do Theo. **Sem a conferência, nada trava:** valor fora da escala não vira
    sugestão e o check-in fica o de sempre.

Em aberto:
1. **Próximas metas, sem pressa:** CNPJ e pedido da API da Garmin; pedido da API do TrainingPeaks com a assessoria;
   plano comercial do Open-Meteo para produção; limite de tamanho do upload no proxy, obrigatório na meta de deploy.
