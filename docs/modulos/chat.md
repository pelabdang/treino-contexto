---
tipo: modulo
status: em-uso
dono: nina
atualizado: 2026-12-07
links: [[decisoes/0017-chat-do-atleta]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0016-login-e-deploy-do-piloto]], [[modulos/api]], [[modulos/banco]], [[modulos/camada-llm]], [[modulos/mobile]], [[metricas/checagens-chat]], [[metricas/ferramentas-chat]], [[metricas/chat-oraculo]], [[produto/meta-14-como-rodar]], [[design/telas/chat]], [[produto/roadmap]], [[glossario]], [[produto/meta-16-como-rodar]]
---
# Módulo: chat do atleta

Mapa do chat "Pergunte ao seu treino" (Meta 14). Esta nota só aponta; o detalhe de cada parte está nas notas ligadas. Dados e exemplos reais nunca entram aqui.

## Para que serve
O atleta pergunta em texto livre, ou por uma pergunta pronta, qualquer coisa sensata sobre os próprios treinos. O modelo escolhe quais **ferramentas de consulta** chamar e redige; **os números vêm do código** e as checagens conferem o texto ([[decisoes/0017-chat-do-atleta]]). O que não é sobre treino recebe uma recusa de texto fixo.

## Entradas e saídas
- **Entrada:** a pergunta (até 1000 caracteres) e a sessão do atleta. Rotas em [[decisoes/0004-contrato-tela-evolucao]] (adendos 16, 17, 18 e 19): conversas, mensagens, avaliação 👍/👎 e perguntas prontas.
- **Saída:** `MensagemOut` com `estado` (`respondida`, `recusada`, `reprovada`, `erro`), `texto` pronto, `links[]` e `avaliacao`. Texto reprovado nunca é gravado nem devolvido.

## Arquivos principais
- `services/api/app/chat/`: registro e executor das ferramentas (`registro.py`, `esquema.py`, `periodo.py`), ferramentas de atividades e check-ins, o laço (`laco.py`), a recusa (`recusa.py`), o prompt (`prompt.py`, hoje `prompt_chat@4`) e as perguntas prontas. Ver [[modulos/api]].
- `services/api/app/explicacao/`: `checagens_chat.py` ([[metricas/checagens-chat]]) e `ferramentas_chat.py` ([[metricas/ferramentas-chat]]).
- `services/api/app/llm/camada.py`: método `conversar`, com o provedor falso nos testes ([[modulos/camada-llm]]).
- Tabelas `conversa` e `mensagem` (migrações 0019 e 0020, [[modulos/banco]]), apagadas com a conta.
- App: telas `/chat`, `/chat/<id>` e `/chat/conversas`, e o bloco do chat no Início ([[modulos/mobile]], spec em [[design/telas/chat]]).

## Depende de
O provedor de LLM pela camada trocável (Groq por padrão; nada de pergunta, resultado ou resposta em log), o escopo por sessão da [[decisoes/0016-login-e-deploy-do-piloto]] e as métricas já calculadas pelo código (séries, carga, linha de base, recuperação).

## Como testar
`services/api/tests/chat/`, `tests/rotas/test_chat*.py`, `tests/llm/test_conversar.py` e as fixtures de [[metricas/chat-oraculo]]. CI sem rede, com o provedor falso. Passo a passo com banco, contas e rotas: [[produto/meta-14-como-rodar]]. Chat do professor, com roteiro de recusa, dor e cota: [[produto/meta-16-como-rodar]]. Nele, o provedor falso ligado pelo `.env` só mostra o estado `erro`; a resposta vem dos testes ou do Groq.

## Pendências
- Rodada de 29/11 no Groq (só fixtures): F01, C04, R01 e K02 passaram com o `prompt_chat@3`. A L01 parou na lista de treinos e disse que não havia clima; a `@4` manda abrir o `ver_atividade` antes de dizer que falta dado (#672). O conjunto completo (33 perguntas) ainda não rodou.
- QA (#603) e resultado da meta ([[produto/roadmap]]). Guia pronto: [[produto/meta-14-como-rodar]] (passo do Groq descrito, não rodado). Sugestão: um modo do provedor falso que responda ao chat sem roteiro de teste.
- Termo de consentimento novo, com o aviso fixo "A sua pergunta vai a um serviço de IA." e o texto livre do check-in.
- Chat do professor (Meta 16): código no `main` e verificado em 30/11 com o provedor falso ([[produto/meta-16-como-rodar]]); falta a rodada no Groq só com fixtures (#712) e a QA (#711). O provedor falso do `.env` responde ao professor em segunda pessoa ("Seu treino mais recente...") e não faz recusa nem frase de dor: para isso, o roteiro do guia.

## Chat do professor (Meta 16, #706)
O professor pergunta sobre **um aluno por conversa**, no mesmo laço e com as mesmas ferramentas do atleta, no papel `professor` (adendo 1 da [[decisoes/0017-chat-do-atleta]]). Rotas em `/professores/{id}/alunos/{atleta_id}/conversas` e `.../chat/perguntas-prontas` ([[modulos/api]]). `prompt_chat_professor@1` fala do "aluno" sem nome; `checagens_chat@3` traz a frase de dor por papel ("O aluno registrou dor neste treino.") e os textos fixos do professor, com o motivo `evolucao_do_aluno` (a tela de Evolução não é do professor) só nesse papel. Sem `ler_serie` e `comparar_periodos`; `ler_recuperacao` aberta. O aluno vem sempre do filtro `atleta_visivel`, nunca do modelo. A conversa é do professor (`dono_papel = 'professor'`, índice da migração 0022, [[modulos/banco]]) e some ao desfazer a conexão. O dado vai ao provedor sob o `termo@1`; o log leva só o `conta_id`.

**Verificado (#710, 30/11):** sobre o banco do guia, com roteiro: pergunta com ferramenta `respondida`; `recusar` com `evolucao_do_aluno` `recusada` com o texto fixo do professor; `ler_serie` e `atleta_id` no argumento sem efeito (`ferramenta_nao_permitida` e `argumento_invalido` gravados); a frase "Você registrou dor neste treino." `reprovada` (`dor_regra`) no professor e `respondida` no atleta, e a do aluno ("O aluno registrou...") `respondida` no professor; `429` no pico de 20 por hora, só na conta do professor; conversas do professor apagadas ao desfazer (20 para 0) com as 3 do atleta preservadas.
