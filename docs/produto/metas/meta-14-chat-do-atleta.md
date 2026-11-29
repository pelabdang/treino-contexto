---
tipo: meta
status: em-uso
dono: paulo
atualizado: 2026-11-29
links: [[produto/roadmap]], [[produto/meta-14-como-rodar]], [[decisoes/0017-chat-do-atleta]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0016-login-e-deploy-do-piloto]], [[design/telas/chat]], [[design/telas/professor-e-conexoes]], [[design/telas/inicio-v5-direcoes]], [[metricas/chat-oraculo]], [[metricas/checagens-chat]], [[metricas/ferramentas-chat]], [[modulos/chat]], [[modulos/camada-llm]], [[modulos/api]], [[modulos/banco]], [[modulos/mobile]], [[produto/metas/meta-12-treino-inteiro]], [[diario/2026-11-28]], [[glossario]]
---
# Meta 14: chat do atleta, "Pergunte ao seu treino"

> **Situação: aberta até a reconferência da L01 no Groq real** (decisão 1 do Angelo, 29/11). Rodada de 29/11 (Theo, com o sim do Angelo
> na hora; `prompt_chat@3`, `main` em `b2a4a03`, só fixtures): **F01, C04, R01 e K02 passaram; L01 falhou** com `ferramenta_erro`, por
> limitação da **fixture**, não do modelo (o modelo buscou o último treino com `listar_atividades`, que a fixture da L01 não tinha). O Theo
> abre uma issue para pôr `listar_atividades` na fixture e reconferir só a L01; a #604 fecha depois disso. Fora o Groq, tudo está no `main` (PRs #608 a #654, de
> 28 a 29/11): a Bia conferiu o critério de pronto com `tests/test_e2e_meta14.py` (28 testes, **com login de verdade**, só dado sintético,
> sem rede) e seguiu o [[produto/meta-14-como-rodar]] numa worktree limpa, com a **tela viva contra a API de um banco limpo** (#603, PR
> #651). Não verificados: celular de verdade, leitor de tela real e aluno real. A Meta 15 abriu em paralelo (decisão 3; #657 a #671).

## Objetivo
O atleta pergunta, em texto livre ou por uma pergunta pronta, qualquer coisa sobre os próprios treinos e recebe uma resposta com números do
código, links para o treino e a Evolução, ou uma recusa educada quando a pergunta não é sobre treino. A IA só chama ferramentas de consulta;
os números vêm do código (seção 4.5 do [[produto/plano-mvp-execucao]], com ferramentas no lugar do catálogo fixo).

## Entrega visível
- A tela **"Pergunte ao seu treino"** no app (web): perguntas prontas vindas da API, conversa com links "Abrir treino" e para a Evolução,
  lista de conversas guardadas, apagar, **Copiar** e **👍/👎** em cada resposta ([[design/telas/chat]]).
- As rotas do chat no OpenAPI (adendos 16, 17 e 19 da [[decisoes/0004-contrato-tela-evolucao]]) e o cliente regerado.
- Ferramentas de consulta (atividades, check-ins, séries da Evolução, comparação de períodos, carga e forma, linha de base, recuperação),
  `checagens_chat@1` e o laço pela camada trocável de LLM ([[modulos/chat]], [[metricas/ferramentas-chat]]).
- Conversas e mensagens no banco (migrações 0019 e 0020), apagadas com a conta.
- Provedor falso que responde ao chat pelo `.env` e o carregador das fixtures (`python -m worker.carregar_chat`), para ver uma resposta sem
  rede e sem chave.
- Passo a passo em [[produto/meta-14-como-rodar]].

## Critério de pronto
Resultado de cada item conforme a QA da Bia na #603 (PR #651), só com dado sintético.

| Item | Onde | Resultado |
|---|---|---|
| ADR 0017 aceita pelo Theo antes da migração: ferramentas, escopo por sessão, laço e limites, checagens, o que vai ao provedor, modelo das conversas | #591 | **ok** (PR #609; aceita em 28/11, com a resposta do Angelo sobre a observação livre) |
| Toda ferramenta recebe o atleta da **sessão**; pedir dado de outro atleta não devolve nada | #593, #594, #603 | **ok**. Provado com o provedor de roteiro (o "modelo" tenta o `atleta_id` e o `atividade_id` de outro) e pelas rotas com duas sessões |
| `checagens_chat@1`: todo número do texto está nos resultados das ferramentas; linguagem proibida; texto reprovado nunca chega ao app nem ao banco | #595, #603 | **ok** (PR #614; testes de número inventado e de número do outro atleta) |
| Pedido de mudar o treino vai ao professor; pergunta fora do tema recebe a recusa fixa | #596, #603 | **ok**, com e sem professor vinculado |
| LLM só pela camada trocável; testes e CI com provedor falso, sem rede; nada da pergunta, dos resultados ou da resposta em log | #596, #603 | **ok** (guarda de rede nos e2e; teste de log) |
| Conversas no banco, apagadas com a conta | #597, #603 | **ok** (PR #613; a conta do outro atleta fica, sem mensagem órfã) |
| Tela com design-ok da Lia | #599, #600 | **ok** (spec nos PRs #621 e #626; tela nos #623, #635 e #638, com os ajustes visuais #624 e #637) |
| QA num clone limpo seguindo só o guia, com o provedor falso | #602, #603 | **ok**. Primeira QA com o provedor falso pelo `.env` e com a tela viva contra a API. Dois achados de texto no guia, corrigidos no PR #653 |
| **Uma rodada com o Groq só com fixtures** | #603, #604 | **4 de 5, falta a L01.** Rodada de 29/11 com o `prompt_chat@3` (Theo, com o sim do Angelo na hora): F01, C04, R01 e K02 passaram; L01 deu `ferramenta_erro` porque a fixture não tinha `listar_atividades`, a ferramenta que o modelo usou para achar o último treino (limitação da fixture). Reconferir só a L01 depois de corrigir a fixture (issue do Theo). Antes do `prompt_chat@3`: 18 de 25. A QA da Bia não chamou o Groq. **A meta não fecha sem este item** (decisão 1) |
| Testes | todos | `tests/test_e2e_meta14.py`: 28 verdes. No `main` em `b2a4a03` (QA): `pytest` 3632 verdes e 2 pulados; `npm test` 51 suítes, 631 verdes |

## O que foi entregue
| Issue | Entrega | PR |
|---|---|---|
| #590 | Roteiro com a Meta 14 e as decisões do Angelo de 28/11 | #608 |
| #591 | ADR 0017, chat do atleta com ferramentas de consulta | #609 |
| #592 | Fixtures sintéticas do chat e oráculo | #610, #628 |
| #611 | Discussão do feedback e do papel do professor no roteiro (sem decisão) | #612 |
| #597 | Conversas no banco (migração 0019) e exclusão da conta | #613 |
| #595 | `checagens_chat@1` | #614 |
| #593 | Ferramentas de atividades e check-ins | #615 |
| #594 | Ferramentas de séries, comparação, carga e forma, linha de base; `ler_recuperacao` | #616, #619 |
| #596 | Laço do chat e `conversar` na camada de LLM | #617 |
| #598 | Rotas das conversas, adendo 16 da ADR 0004, cliente; `espere_texto` no 429 e data nos links | #618, #622 |
| (sem issue) | Ids reais do catálogo da Evolução e glossário do chat | #620 |
| #599, #625 | Spec da tela do chat e adendo (copiar, 👍/👎, perguntas prontas da API) | #621, #626 |
| #600 | Tela "Pergunte ao seu treino" | #623 |
| #634 | Perguntas prontas da API (migração 0020, adendo 17), copiar e 👍/👎 | #629, #635 |
| (sem issue) | `provedor_limite` para o 429 do provedor (adendo 19) | #636 |
| #624, #637 | Ajustes visuais do chat | #638 |
| (sem issue) | Teste instável do chat reprovado ("99" no horário) | #633 |
| (sem issue) | `prompt_chat@3` e textos das ferramentas que não reprovam o modelo | #640 |
| (sem issue) | Chat sem a pausa do worker entre chamadas ao provedor | #642 |
| (sem issue) | Diário de 28/11, [[00-inicio]], módulo do chat e grafo | #641, #643 |
| #602 | Guia [[produto/meta-14-como-rodar]], glossário e notas do chat; achados da QA no guia | #647, #653 |
| #648 | Provedor falso que responde ao chat pelo `.env` e carregador das fixtures | #650 |
| #603 | QA de ponta a ponta, `tests/test_e2e_meta14.py` | #651 |
| #652 | Aviso de console do React na web ("does not recognize the ... prop"), achado da QA | #654 |
| #604 | Resultado da meta e roteiro (fecha com a reconferência da L01) | #655 e o PR da reconferência |

**Paralelas, fora do critério:**
| Issue | Entrega | PR |
|---|---|---|
| #589 (e #605, duplicada) | Início v5, três direções; o Angelo escolheu uma mistura | #601 |
| #627, #631 | Início v5 no app e os campos novos da API (`esta_semana.dias[]`, `apoio_curto`, `comparacao_texto`, `pergunta_texto`, adendo 18); itens 3 e 6 da #631 | #630, #632, #639, #644, #649 |
| #606 | Spec da área do professor e das conexões por código de convite, com as decisões do Angelo de 29/11 | #645 |
| #607 | ADR 0018, conexões por convite, em `proposta` | #646 |

Em aberto, fora do fechamento: **#607** (ADR 0018 **aceita** pelo Angelo em 29/11, pergunta 4; o PR #656 registra o aceite e a #607
passa a ser a P2 da Meta 15); **#631** (só o item 5, a linha "Seu professor", que vai na #665 da Meta 15); #521 e #586 (ajustes de
app); #497 e #504 a #509 (Meta 13, pausada).

## Decisões (regra de produto)
**Do Angelo (28/11):** a lista completa está no [[produto/roadmap]], seção "Meta 14". As que mais pesaram: Groq também com o dado dele
(ele aceita o risco; aluno real segue dependendo da consulta de LGPD); o chat responde qualquer pergunta sensata sobre os treinos e recusa
só o que não é treino; **a observação livre do check-in pode ir ao Groq no chat** (no feedback automático continua fora; ADR 0017, item 6);
conversas guardadas; perguntas prontas vindas da API; copiar e 👍/👎 já na primeira versão.

**Do Angelo (29/11), conexões** (na spec do #645 e na ADR 0018, entrada da Meta 15):
- desfazer pelos **dois lados**, a qualquer hora, sem aviso ao outro, e **desfazer apaga a conexão** (voltar pede código novo);
- código de **48 horas e uso único**;
- **vários professores** por atleta;
- ao encerrar, as **conversas do chat do professor** sobre aquele aluno são **apagadas**, e o aluno **some da lista** do professor;
- **etiqueta opcional** no convite, que só o professor vê;
- **"Pulso"** no texto de compartilhar o código;
- **"Evolução" fora do professor é só a tela e as séries ao longo do tempo**: carga, linha de base, recuperação e a observação livre do
  check-in aparecem ao professor.

**Do Angelo (29/11), respostas às perguntas 1 a 7 da #604:** a Meta 14 só fecha depois da rodada no Groq; a rodada é hoje, uma só, com o
sim dele na hora; as issues da Meta 15 podem abrir; a ADR 0018 está aceita (libera a migração `0021`); ficha do aluno e rotas de leitura do
professor ficam na Meta 16; vários professores no Início viram uma linha resumida ("Carlos e mais 1…") que abre a lista; `termo@1`
provisório até a consulta de LGPD (o vínculo de teste dele cai e ele reconecta por código). À parte, decidiu o feedback por treino escrito pelo professor, com rascunho da IA (Meta 16; [[produto/roadmap]], seção "Meta 16").

**Do Theo:** `prompt_chat@3` (as saídas das ferramentas passaram a ser texto que o modelo pode copiar sem reprovar nas checagens); o chat
ignora `LLM_INTERVALO_S` (a pausa do worker), porque com 65 s a pergunta com ferramenta passava do teto de 45 s; `provedor_limite` com uma
espera curta antes de desistir; na ADR 0018 (29/11), SHA-256 simples do código, o `vincular` do operador fica até o fim da Meta 15, limites
de 20 abertos, 10 por hora e 5 falhas em 15 minutos, e o `termo@1` derruba os vínculos na `@0`.

## O que não foi verificado
- **Groq com o `prompt_chat@3`, L01:** falhou por falta de `listar_atividades` na fixture; falta a reconferência com a fixture corrigida.
  O conjunto completo das 33 perguntas sintéticas não esteve na rodada de 29/11 (F01, C04, L01, R01 e K02).
- **Celular de verdade** (Expo Go, iOS, Android): amarrado ao ensaio (decisão 10 da Meta 11). Tela vista no navegador.
- **Leitor de tela real:** rótulos e ordem nos testes e na revisão da Lia; não com VoiceOver ou TalkBack. A rolagem lateral das perguntas
  prontas com teclado e leitor de tela (item 6 da #631) também não foi conferida com leitor real.
- **Aluno real:** nenhum.

## O que ficou de fora
Como planejado: o chat do professor (Meta 16; a ferramenta já respeita quem pergunta); gráfico dentro da resposta; resumos semanal,
quinzenal e mensal; a IA mudar o plano ou prescrever treino; servidor e deploy (Meta 13 pausada). Da Meta 15, adiantados só como desenho e
ADR: as conexões por convite e a linha "Seu professor".

## Limitações conhecidas
Detalhes em [[modulos/chat]], [[metricas/checagens-chat]] e no guia. Todas em texto genérico.
- **O provedor falso do `.env` não lê a pergunta:** responde sempre o mesmo tipo de texto. Serve para ver a tela e o fluxo sem rede; o
  escopo com pedido explícito ("mostre os treinos de outro atleta") foi provado com o provedor de roteiro dos testes e com duas sessões.
  Só o Groq mostra o que o modelo de verdade faz com uma pergunta difícil.
- **Cota gratuita do Groq:** cerca de 200 mil tokens por dia e cerca de 4 mil por pergunta; uma rodada inteira de 33 perguntas cabe num dia
  só se começar com a cota cheia.
- **Campo a mais no corpo da pergunta** (por exemplo, um `atleta_id`) é ignorado, não dá `422`. Seguro: a conversa nasce do atleta da
  sessão (testado).
- **A ADR 0017 ainda cita o `prompt_chat@1`**; a versão atual (`@3`) está em [[modulos/api]].

## Achados
Todos genéricos; nada do dado real.
- **O texto pronto de duas ferramentas reprovava o próprio modelo** quando ele o copiava: segundo o diário de 28/11, era a causa das falhas da rodada sintética (7 de 25).
  Corrigido com o `prompt_chat@3` e as saídas novas (#640).
- **Pausa do worker no chat:** a `LLM_INTERVALO_S` do feedback fazia a pergunta com ferramenta passar do teto (#642).
- **O guia não mostrava uma resposta sem rede:** com `LLM_PROVIDER=falso` o chat respondia sempre `erro`; e não havia carregador das
  fixtures. Viraram a #648 (PR #650), antes da QA.
- **Na QA:** o motivo sem provedor é `provedor_nao_configurado`, não `provedor_erro`; e os ids do `carregar_chat` sozinho são 1 e 2.
  Corrigidos no guia (PR #653).
- **Armadilha de teste:** o `conftest.py` da raiz desliga o login nos e2e; um teste de escopo sem o fixture `_com_login` passaria sem
  provar nada. O `test_e2e_meta14.py` devolve o login.
- **Teste instável:** "99" nos microssegundos do `criada_em` (#633).
- **Incidentes do dia 28/11** (no [[diario/2026-11-28]]): uma rodada no Groq foi feita **sem autorização**, só com dado sintético, e parada
  assim que se viu; o checkout principal foi trocado de branch; um caminho local entrou no grafo e foi refeito, com um teste que agora o
  impede (`test_docs_sem_caminho_local.py`).

## O que se aprendeu
- **Ferramenta e checagem são um par:** o texto que a ferramenta devolve tem de passar nas checagens quando o modelo o copia. Fica como
  teste de toda ferramenta nova (e das do professor, na Meta 16).
- **A fixture do caso real tem de oferecer todas as ferramentas plausíveis:** a L01 falhou no Groq porque o modelo escolheu um caminho
  sensato (`listar_atividades`) que a fixture não previa. Ao escrever caso de oráculo, listar as ferramentas que um modelo razoável usaria,
  não só a que o autor imaginou.
- **Rodada real no provedor precisa caber na cota:** planejar a rodada pelo número de perguntas e pelos tokens por pergunta, começar com a
  cota cheia, e pedir o sim do Angelo **na hora**, nunca de véspera. O script fica fora do repositório.
- **Provedor falso pelo `.env` e carregador das fixtures entram antes do guia,** não depois. Sem eles, a QA e o guia não mostram a tela
  com resposta; na Meta 14 isso custou uma issue a mais no fim (#648).
- **Desenho e ADR da meta seguinte em paralelo, com as decisões do Angelo no meio da meta,** deixaram a Meta 15 pronta para abrir sem
  espera (#606 e #607 com tudo decidido em 29/11).
- **Muitos PRs sem issue** (#619, #620, #622, #633, #636, #640, #642): todos pequenos e no tema, mas o roteiro só os vê no fechamento. Na
  Meta 15, cada correção de mais de uma hora ganha issue curta (o Paulo abre).
- **Versão nova de prompt deixa a ADR para trás:** quem sobe a versão atualiza a ADR no mesmo PR, ou deixa um adendo.

## PRECISA DO ANGELO
**Respondidas em 29/11** (comentário do Theo no PR #655; lista completa no [[produto/roadmap]], "PRECISA DO ANGELO"). As duas que tocam
esta nota:
1. **Fechar a Meta 14 com a reconferência no Groq pendente:** **não**. A meta fica aberta até a rodada no Groq real (F01, C04, L01, R01 e
   K02).
2. **Quando rodar a reconferência:** **hoje (29/11)**, uma rodada, com o sim do Angelo na hora da chamada; roda o Theo. No repositório, só
   a contagem.

Resultado da rodada: 4 de 5; a L01 falhou pela fixture. **Para o Angelo:** a reconferência só da L01 chama o Groq de novo, então pede o
sim dele na hora (decisão 2 valia para uma rodada).

## Resultado
**Meta 14 aberta até a reconferência da L01 no Groq** (rodada de 29/11: F01, C04, R01 e K02 passaram; L01 falhou pela fixture) e três itens não
verificados (celular de verdade, leitor de tela real e aluno real). Com dado sintético, o atleta abre "Pergunte ao seu treino", escolhe uma pergunta pronta ou escreve a dele e recebe
uma resposta com números das ferramentas, links para o treino e a Evolução, ou a recusa fixa; pode copiar, dar 👍/👎, ver e apagar as
conversas. Cada ferramenta lê só o atleta da sessão, o texto reprovado nunca chega ao app nem ao banco e nada vai para log. Versões no
fechamento: `prompt_chat@3`, `checagens_chat@1`, `termo@0-provisorio`; migrações até a 0020.

Próxima: Meta 15, conexões por convite, Início v5 com "Seu professor" e o `termo@1`, **aberta em 29/11** em paralelo ao fechamento desta
(issues #657 a #671 e a #607; [[produto/roadmap]], seção "Meta 15").
