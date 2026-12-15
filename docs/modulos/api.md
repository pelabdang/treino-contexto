---
tipo: modulo
status: em-uso
dono: theo
atualizado: 2026-12-14
links: [[produto/termo-2-texto]], [[produto/termo-1-texto]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0017-chat-do-atleta]], [[produto/meta-14-como-rodar]], [[metricas/frase-forma]], [[decisoes/0015-caixa-do-dia-do-professor]], [[decisoes/0013-feedback-automatico]], [[decisoes/0012-check-in-pos-treino]], [[decisoes/0011-linha-de-base-e-semana-padrao]], [[metricas/serie-carga]], [[decisoes/0010-carga-de-treino]], [[decisoes/0001-modelo-de-dados-minimo]], [[decisoes/0003-fuso-da-atividade]], [[decisoes/0004-contrato-tela-evolucao]], [[metricas/tiros-1km]], [[modulos/grafico-tiros]], [[modulos/banco]], [[modulos/worker]], [[modulos/infra]], [[modulos/api-client]], [[decisoes/0006-upload-de-fit]], [[produto/meta-2-como-rodar]], [[decisoes/0007-clima-da-atividade]], [[modulos/clima]], [[produto/meta-4-como-rodar]], [[decisoes/0008-deteccao-de-esforcos]], [[metricas/esforcos]], [[decisoes/0009-treino-de-transicao]], [[produto/meta-16-como-rodar]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[metricas/checagens-rascunho]]
---
# Módulo: api

## Para que serve
API HTTP do produto (FastAPI). Hoje expõe `/health`, a evolução dos tiros de 1 km, o upload de FIT e a atividade com o clima. É a dona do modelo de dados e das migrações.
Futuramente recebe a importação Garmin e serve métricas ao [[modulos/mobile]].

## Entradas e saídas
- Entrada: variável `DATABASE_URL` (ver `.env.example`).
- Entrada: variável `CORS_ORIGENS` (ver "CORS" abaixo) e `FIT_DIR` (pasta dos FIT do upload, ver [[modulos/ingestao-garmin]]).
- Saída: `GET /health` devolve `{"status": "ok"}`.
- Saída: `GET /atletas/{atleta_id}/evolucao/tiros-1km` (ver "Endpoint" abaixo).
- Entrada e saída: `POST /atletas/{atleta_id}/atividades/fit` (ver "Upload de FIT" abaixo).
- Saída: `GET /atletas/{atleta_id}/atividades/{atividade_id}` (ver "Atividade e clima" abaixo).
- Entrada e saída: `/atletas/{atleta_id}/treinos-de-transicao` e `PUT`/`DELETE .../atividades/{id}/transicao` (#170, ver "Treino de transição" abaixo).
- Saída: `GET /atletas/{atleta_id}/carga` e o objeto `carga` da atividade (#142, ver "Carga" abaixo).
- Saída: `GET /atletas/{atleta_id}/checkins/pendentes` e `checkin` no `GET` da atividade (#298, ver "Check-in" abaixo).
- Entrada e saída: `PUT`, `GET` e `DELETE /atletas/{atleta_id}/atividades/{atividade_id}/checkin` (#296, ver "Check-in" abaixo).
- Entrada e saída: `GET` e `PUT /atletas/{atleta_id}/semana-padrao` (#264, ver "Semana-padrão" abaixo).

## Arquivos principais
- `services/api/app/main.py`: app FastAPI.
- `services/api/app/rotas/evolucao.py`: roteador e modelos Pydantic da evolução dos tiros (aparecem em `/openapi.json`).
- `services/api/app/rotas/atividades.py`: roteador do upload de FIT (`UploadFitOut`) e da atividade com clima (`AtividadeOut`, `ClimaOut`).
- `services/api/app/config.py`: configuração via pydantic-settings.
- `services/api/app/db/`: modelos, sessão e base. Veja [[modulos/banco]].
- `services/api/app/metricas/`: funções puras das métricas (tiros de 1 km, [[metricas/tiros-1km]]).
- `services/api/app/graficos/`: desenho do gráfico e do CSV da série ([[modulos/grafico-tiros]]).
- `services/api/app/servicos/fuso.py`: `data_local(inicio, fuso_min)`, a data local da sessão ([[decisoes/0003-fuso-da-atividade]]).
- `services/api/app/ingestao/garmin/`: parser da exportação Garmin e do FIT (`ler_exportacao`, `ler_atividade_fit`), sem banco; o worker importa daqui ([[modulos/ingestao-garmin]], [[decisoes/0006-upload-de-fit]]).
- `services/api/app/ingestao/importacao.py` e `fit_guardado.py`: gravação da exportação e do upload (`importar`, `importar_fit`) e guarda dos FIT em `FIT_DIR`. O endpoint de upload está em `app/rotas/atividades.py` (#95).
- `services/api/app/rotas/transicao.py` e `servicos/transicao_grupos.py`: listar, comparar e corrigir treinos de transição (#170). O rótulo e a regra estão em `servicos/transicao.py` ([[modulos/banco]], #157).
- `services/api/app/servicos/esforcos_leitura.py`: lê os blocos gravados para a resposta da atividade (#167).
- `services/api/app/servicos/evolucao_tiros.py`: liga as métricas ao banco (ver abaixo).
- `services/api/app/explicacao/`: pacote reservado.
- `services/api/app/chat/` (#593, [[decisoes/0017-chat-do-atleta]], itens 1 e 2): ferramentas de consulta do chat. `registro.py` (registro, `Consulta`, `Quem` e executor), `esquema.py` (validador de argumentos, `additionalProperties: false`), `periodo.py` (lista fechada de períodos) e `ferramentas_atividades.py` (`listar_atividades`, `ver_atividade`, `listar_checkins`). Só leem. O `atleta_id` vem da sessão, nunca do argumento; id de outro atleta e id inexistente dão o mesmo `nao_encontrada`. Nada de argumento ou resultado vai a log. Testes: `tests/chat/`. Ainda sem rota: o laço e as rotas vêm nas #596 e #598.
- `services/api/app/chat/laco.py`, `recusa.py` e `prompt.py` (#596, [[decisoes/0017-chat-do-atleta]], itens 3 e 4): o laço do chat. O modelo escolhe as ferramentas, o servidor as roda no escopo da sessão, o modelo redige e a `checagens_chat@1` confere. Limites: 6 chamadas de ferramenta e 8 ao provedor por pergunta, 20 s por chamada e 45 s no total, 1 correção de erro de ferramenta e 1 regeneração (só com os **códigos** do motivo; texto reprovado nunca volta ao provedor nem é gravado). `recusar` só decide se recusa; o texto é fixo do código. **Prompt atual: `prompt_chat@4`** (a ADR cita a `@1`; a `@2` mandou citar datas e números exatamente como no resultado; a `@3`, da rodada real com o Groq, traz regras explícitas de dor, culpa e comparação, com as palavras proibidas tiradas das mesmas listas das checagens, e as saídas novas de `ler_carga_forma`, `ler_serie` e `ler_linha_base` em [[metricas/ferramentas-chat]]; a `@4` manda abrir o `ver_atividade` antes de dizer que falta clima, check-in ou detalhe, e a descrição de `listar_atividades` diz que ela não traz isso, #672). A camada de LLM ganhou `conversar(mensagens, ferramentas, timeout_s)` ao lado do `completar`, que não mudou (ver [[modulos/camada-llm]]). Nada de pergunta, argumento, resultado ou resposta vai a log. Testes: `tests/chat/test_laco.py` e `tests/llm/test_conversar.py`.
- `services/api/app/chat/perguntas_prontas.py` e as rotas `GET /atletas/{id}/chat/perguntas-prontas` e `PUT .../mensagens/{mensagem_id}/avaliacao` (adendo 17 da [[decisoes/0004-contrato-tela-evolucao]]): 3 a 6 perguntas prontas com texto fixo no código, escolhidas só por contagem e em ordem estável (`perguntas_prontas@2`), e o 👍/👎 da resposta (`1`, `-1` ou `null`; só mensagem `respondida`). Testes: `tests/rotas/test_chat_perguntas_e_avaliacao.py` e `tests/test_migracao_0020.py`.
- `services/api/app/rotas/chat_professor.py` (#706, adendo 1 da [[decisoes/0017-chat-do-atleta]] e adendo 23 da [[decisoes/0004-contrato-tela-evolucao]]): o chat do professor sobre um aluno, em `/professores/{id}/alunos/{atleta_id}/conversas` (`POST` cria e responde, `GET` lista; `.../{conversa_id}` `GET` e `DELETE`; `.../mensagens` `POST`) e `.../chat/perguntas-prontas`. Professor pela sessão (`professor_da_rota`); o aluno passa por `atleta_visivel` **a cada pergunta e de novo antes de gravar** (se a conexão acabou no meio, descarta e dá o `404` uniforme). Mesma camada e mesmas ferramentas, no papel `professor` (`prompt_chat_professor@1`, `checagens_chat@3`; sem `ler_serie` e `comparar_periodos`, com `ler_recuperacao`; resultados em forma neutra via `texto_professor.neutralizar`; nenhuma ferramenta lê conversa, mensagem ou feedback). Cota própria: 20 por hora por conta do professor (a do atleta conta só `dono_papel = 'atleta'`). Log só com `conta_id`. Apagada ao desfazer a conexão e com a conta. Testes: `tests/rotas/test_chat_professor.py` e `tests/chat/test_chat_professor_papel.py`.

## CORS
O app web roda em outra porta (`http://localhost:8081`), então a API libera as origens de `CORS_ORIGENS` (lista
separada por vírgula, lida em `app/config.py`; middleware em `criar_app` de `app/main.py`).
- Padrão local: `http://localhost:8081`. `GET`, `POST` (upload de FIT, #95), `PUT` e `DELETE` (correção da transição, #170; ampliam o item 7 da [[decisoes/0004-contrato-tela-evolucao]]) e o preflight deles; sem cookies (`allow_credentials=False`). **Cabeçalhos liberados: `Authorization` (o Bearer do login, ADR 0016) e `Content-Type` (o JSON)**, e só esses; o Starlette soma sozinho `Accept`, `Accept-Language` e `Content-Language`. Sem eles o navegador bloqueia o preflight e o login na web não funciona (#527). Nunca `*` nos cabeçalhos.
- Nunca `*`: com `*` na lista a API não sobe (`ValueError`). Variável vazia não libera nenhuma origem.
- Origem fora da lista recebe a resposta normal, sem `Access-Control-Allow-Origin` (o navegador bloqueia).
- Exemplo para mais de uma origem: `CORS_ORIGENS=http://localhost:8081,https://app.exemplo.com`.
- Testes: `services/api/tests/test_cors.py`. Variável em [[modulos/infra]].

## Série de tiros no banco (`servicos/evolucao_tiros.py`)
- `classificar_atividades(session, atleta_id)`: primeiro roda `detectar_esforcos` (blocos em `bloco_atividade`, [[metricas/esforcos]]); depois, para cada corrida, aplica a visão de tiros de 1 km ([[metricas/tiros-1km]], `tiros_1km@6`) e marca
  os segmentos como `tiro`, `recuperacao` ou `volta`, gravando `versao_deteccao` (ex.: `tiros_1km@6`) em todos os
  segmentos da corrida. Idempotente. A importação ([[modulos/ingestao-garmin]]) chama no fim.
- **Tipo do treino (desde a #265, [[decisoes/0011-linha-de-base-e-semana-padrao]]):** o `_classificar` só marca os segmentos; o tipo de
  **todas** as atividades do atleta (qualquer modalidade) vem de `servicos/tipo_treino.aplicar_tipos`, que chama a `tipo_treino@1`
  ([[metricas/tipo-treino]]) no fim de `classificar_atividades`: tipo confirmado, `professor` e `trainingpeaks` não mudam; depois a
  semana-padrão vigente na data local (`tipo_origem = semana_padrao`, com `tipo_divergencia` quando o formato contradiz o plano); por
  último a regra de reserva (`sugestao`: `intervalado` por 2 ou mais tiros, como antes, e agora `leve`/`longo` por duração em corrida
  sem esforço). Grava `tipo_treino`, `tipo_origem`, `tipo_versao` e `tipo_divergencia` só quando mudam; se o plano ou a regra deixam de
  valer, o tipo cai para a reserva ou `NULL`. A série de tiros (`sessoes_tiros_1km`) continua lendo só os blocos, nunca `tipo_treino`.
- `sessoes_tiros_1km(session, atleta_id, inicio=None, fim=None)`: o que a rota usa. Por sessão, o `PontoSessao`, o `inicio` em UTC e os tiros (`ordem`, `distancia_m`, `duracao_s`, `fc_media`). Desde a `@5` lê `bloco_atividade`: o tiro é um bloco `esforco` `d1000` e `ordem` é a `segmento.ordem` da primeira volta dele. `distancia_m` `None` segue possível no contrato, mas um bloco sem distância não é tiro.
- `reclassificacao_pendente(session, atleta_id, inicio=None, fim=None)`: `True` se alguma atividade (de qualquer modalidade, no período) tem `tipo_origem` `sugestao` ou `semana_padrao`, não confirmada, com `tipo_versao` diferente de `tipo_treino@1` (inclui o `sugestao` antigo de `tipo_versao` nulo), ou se algum segmento das corridas da série (fora a esteira, dentro do período) tem `versao_deteccao` diferente de `VERSAO`, inclusive `NULL` (nunca classificado), ou se algum bloco foi gravado por outra versão dos esforços. Só lê.
- `serie_tiros_1km(session, atleta_id, inicio=None, fim=None)` (só os pontos, sobre a mesma consulta): um `PontoSessao` por sessão intervalada
  (2 ou mais tiros), por data crescente. Lê os blocos já gravados (precisa de `classificar_atividades` ou
  `detectar_esforcos` antes). Uma sessão do professor marcada com outro tipo continua na série se tiver 2 ou mais tiros: a série
  segue a detecção, não o rótulo.
  Desde a `tiros_1km@3`, a série só aceita a sessão cujo pace médio dos tiros é pelo menos 10% (desde a `@4`; era 5% na `@3`) mais rápido que o ritmo
  habitual do atleta (mediana das corridas de mais de 3 km, sem esteira, das 12 semanas anteriores; ver [[metricas/tiros-1km]]).
  O histórico usa todas as corridas do atleta, mesmo fora de `inicio`/`fim`. A `@5` mudou a fonte e a regra: é preciso rodar `classificar_atividades` (ou `worker.reclassificar`) para recriar os blocos e regravar `tipo` e `versao_deteccao` dos segmentos já gravados.
- **O que entra na série:** corridas com 2 ou mais tiros de 1 km. Atividades de `subtipo = "esteira"` ficam **de fora** da série, do JSON, do PNG e do CSV (decisão do Angelo, issue #51), mas continuam no banco e são classificadas normalmente. A regra está em `SUBTIPOS_FORA_DA_SERIE`, usada por `sessoes_tiros_1km` e `serie_tiros_1km`.
- **Data da sessão:** a data local do início (`inicio + fuso_min`, ou `America/Sao_Paulo` se `fuso_min` é `NULL`).
  `inicio` e `fim` do filtro também são datas locais, inclusivas.
- Testes: `services/api/tests/servicos/test_evolucao_tiros.py` (com as tabelas das fixtures e o oráculo da #30) e `test_serie_pace_habitual.py` (filtro do ritmo habitual).

## Blocos e esforços no banco (`servicos/esforcos.py`)
- `detectar_esforcos(session, atleta_id, atividade_ids=None)` (#166, [[decisoes/0008-deteccao-de-esforcos]]): para cada corrida e
  pedalada monta os blocos com `app.metricas.esforcos` ([[metricas/esforcos]]) e grava em `bloco_atividade` ([[modulos/banco]]),
  com a faixa de cada esforço e o `treino_chave` (os esforços da sequência contínua). Idempotente: só regrava a atividade
  cujos blocos mudaram (ou cuja `versao_deteccao` é outra). Devolve um `RelatorioEsforcos`. Sem rede. A API só lê o que isto grava (#167, abaixo).
- `velocidade_habitual(historico, data)`: a referência do ciclismo (mediana da velocidade das pedaladas de mais de 30 min,
  fora do trainer e do `virtual`, nas 12 semanas antes; todo o histórico anterior com menos de 10). A da corrida é a `pace_habitual`.
- A importação e o upload de FIT chamam `detectar_esforcos` para as atividades que entraram ou mudaram. Comando: `worker.detectar_esforcos` ([[modulos/worker]]).
- Testes: `services/api/tests/servicos/test_esforcos_banco.py` (oráculo da #161 no banco, idempotência, versão nova, voltas que mudam, relatório).

## Endpoint: `GET /atletas/{atleta_id}/evolucao/tiros-1km`
Query opcional `inicio` e `fim` (`AAAA-MM-DD`, datas **locais**, inclusivas; ver [[decisoes/0003-fuso-da-atividade]]).
Usa só `sessoes_tiros_1km` (serviço acima). Exemplo (ids e valores das fixtures):
```
curl "http://localhost:8000/atletas/1/evolucao/tiros-1km?inicio=2025-03-01"
```
```json
{"atleta_id": 1, "metrica": "tiros_1km", "versao_calculo": "tiros_1km@6", "reclassificacao_pendente": false,
 "unidades": {"pace": "s/km", "fc": "bpm", "distancia": "m", "duracao": "s"},
 "periodo": {"inicio": "2025-03-01", "fim": null},
 "eixos": {"pace": {"min_s_km": 226.0, "max_s_km": 256.0, "invertido": true,
                    "marcas": [{"valor_s_km": 230.0, "rotulo": "3:50"}, {"valor_s_km": 240.0, "rotulo": "4:00"}, {"valor_s_km": 250.0, "rotulo": "4:10"}]},
           "fc": {"min_bpm": 173.5, "max_bpm": 178.5,
                  "marcas": [{"valor_bpm": 174.0, "rotulo": "174"}, {"valor_bpm": 175.0, "rotulo": "175"}, {"valor_bpm": 176.0, "rotulo": "176"}, {"valor_bpm": 177.0, "rotulo": "177"}, {"valor_bpm": 178.0, "rotulo": "178"}]}},
 "sessoes": [{"atividade_id": 1, "data": "2025-03-04", "inicio": "2025-03-04T09:00:00Z", "n_tiros": 6,
              "pace_medio_s_km": 250.8, "pace_medio": "4:11", "fc_media": 170.3,
              "pace_melhor_s_km": 248.0, "pace_melhor": "4:08", "fc_melhor_tiro": 175.0, "ordem_melhor_tiro": 11,
              "tiros": [{"ordem": 1, "distancia_m": 1000.0, "duracao_s": 255.0, "pace_s_km": 255.0, "pace": "4:15", "fc_media": 165.0}]}]}
```
- `versao_calculo` é sempre a `VERSAO` da regra atual (não vem do banco). `reclassificacao_pendente` é `true` quando algum segmento foi gravado com outra versão; o `GET` nunca reclassifica nem escreve. Para voltar a `false`, veja "Reclassificar".
- `metrica` é sempre `"tiros_1km"` (`Literal` no OpenAPI). Todos os campos de `unidades` são obrigatórios no schema.
- Todo decimal sai com 1 casa, inclusive os do tiro. `distancia_m` do tiro é `null` (e `pace_s_km` e `pace` também) quando o segmento não tem distância, nunca `0`.
- **Melhor tiro (#152, [[decisoes/0004-contrato-tela-evolucao]], adendo 1):** `pace_melhor_s_km`, `pace_melhor` (`m:ss` de `formatar_pace`), `fc_melhor_tiro` (`null` se o melhor tiro não tem FC; não troca de tiro) e `ordem_melhor_tiro`. É o valor principal do gráfico e do painel de FC; `pace_medio*` e `fc_media` ficam como secundários.
- O texto de pace (`pace_medio` da sessão, `pace` do tiro) é feito por `formatar_pace` a partir do valor **sem arredondar**; formatar o número de 1 casa pode dar outro resultado (239,46 s/km: texto `3:59`, número `239.5`). O app não formata pace.
- `eixos` (#66): faixa e marcas prontas para o app desenhar, calculadas por `escala_pace` e `escala_fc` (`app/graficos/escala.py`, #63), pelo **valor principal** (`pace_melhor_s_km` e `fc_melhor_tiro`, adendo 1 da ADR 0004; o PNG e o CSV seguem na média e não têm mais a mesma faixa), sobre os valores sem arredondar (1 casa só na saída). Escala mínima de 30 s/km no pace e 5 bpm na FC. `rotulo` do pace é `formatar_pace(valor_s_km)`; o da FC é o inteiro em texto. `invertido: true` no pace (mais rápido no alto). `eixos` é `null` sem sessões; `eixos.fc` é `null` se nenhum melhor tiro tem FC. O app não escolhe escala nem formata pace. O exemplo acima usa as fixtures (as duas sessões).
- `sessoes` por `data` crescente; `fc_media` pode ser `null`; valores com 1 casa; `pace_medio` vem de `formatar_pace` ([[metricas/tiros-1km]]).
- `periodo` é `null` sem filtro; com algum filtro, os dois campos, `null` no que não veio.
- Atleta inexistente: `404` `{"detail": "atleta não encontrado"}`, declarado no OpenAPI com o modelo `Erro` nos dois endpoints. Sem sessões: `200` com `"sessoes": []`. Data inválida ou `inicio` depois de `fim`: `422` (formato do FastAPI, `detail` é lista).
- `operationId`: `evolucaoTiros1km` (JSON) e `evolucaoTiros1kmPng` (PNG).
- **PNG:** `GET /atletas/{atleta_id}/evolucao/tiros-1km.png`, mesmos filtros; `200` com `Content-Type: image/png` (1600 x 1000),
  o mesmo desenho de `render_png` ([[modulos/grafico-tiros]]) que o comando `worker.grafico_tiros_1km` (`entregas/`, ver [[modulos/worker]]) usa. Sem sessões gera o PNG com o aviso;
  atleta inexistente `404`; data inválida ou `inicio` > `fim` `422`.
  ```
  curl -o tiros.png "http://localhost:8000/atletas/1/evolucao/tiros-1km.png"
  ```
- Testes: `services/api/tests/rotas/test_evolucao_tiros.py` (banco com as fixtures importadas).

## Catálogo de séries da Evolução: `GET /atletas/{atleta_id}/evolucao/series` (#573, adendo 15 da [[decisoes/0004-contrato-tela-evolucao]], [[metricas/evolucao-series]])
Só o atleta dono (sessão). `series[]`: `id` (estável: `corrida.pace.leve`, `corrida.fc.moderado`, `corrida.tiros`, `corrida.volume_km`, `natacao.ritmo`, `ciclismo.velocidade.rua|casa`, `geral.ctl`...), `titulo`, `descricao` (uma linha), `modalidade` (`corrida`, `natacao`, `ciclismo`, `geral`), `grupo` (`Ritmo`, `Coração`, `Esforço e volume`, `Marcas`), `n_pontos`, `disponivel` e `motivo` (texto pronto, só quando indisponível). `serie_padrao`: a do último treino entre as disponíveis (`null` sem nenhuma). A série só aparece se o atleta tem ao menos um treino dela; indisponível vem com o motivo, nunca some.
- **Disponível:** 8 pontos nas últimas 12 semanas **ou** o mínimo (3; 2 nos tiros) em cada janela da frase (28 dias até ontem e os 28 anteriores). Volume: 3 semanas com volume nas últimas 12. Condicionamento: 8 dias. Escolha de engenharia do Caio, sem calibração.
- **O que entra:** pace só de corrida do tipo, fora a esteira; ritmo da natação só na piscina ("com pausas", não é pace); ciclismo separa **na rua** (ar livre) e **em casa** (`subtipo` `virtual` e `esteira`, o rolo), duas séries por decisão do Angelo; volume e FC contam a esteira. `multiesporte_pai` e `troca` ficam fora. Treino sem tipo só entra no volume.
- **Custo:** uma consulta de colunas das atividades, uma das sessões de tiros e a série de carga: sem N+1, qualquer que seja o número de séries (teste conta as consultas).
- Código: `app/servicos/evolucao_series.py` (definições e leitura), rota em `app/rotas/evolucao.py`. Testes: `tests/rotas/test_evolucao_catalogo.py`. A rota da série (pontos, janela, frase) é a #574.

## Série da Evolução: `GET /atletas/{atleta_id}/evolucao/series/{serie_id}?periodo=12s|6m|1a` (#574, adendo 15 da [[decisoes/0004-contrato-tela-evolucao]])
Só o atleta dono. `serie_id` fora do catálogo é `404` (`série não encontrada`); série do catálogo sem treino do atleta é `200` com `pontos` vazios e a frase "sem treino" (a tela mostra o vazio). `periodo` inválido é `422`. Resposta: `id`, `titulo`, `descricao`, `modalidade`, `grupo`, `periodo`, `inicio`, `fim` (hoje do atleta), `unidade` (`/km`, `/100 m`, `bpm`, `km/h`, `km`, `h`, `m`), `versao_calculo` (`evolucao_serie@1`), `pontos`, `ultimo_valor_texto` (o número grande) e `ultimo_rotulo` ("último treino, ter 18/03"), `referencia`, `aprendendo_texto`, `eixo` e `frase`.
- **`pontos`** (do mais antigo ao mais recente): `atividade_id` (**null** onde o ponto não é um treino: volume por semana e condicionamento, sem "Abrir treino"), `data`, `data_texto` ("ter 18/03"; "semana de 10/03"), `valor` (1 casa, só para desenhar), `valor_texto` pronto ("5:42", "150", "25,3"; a unidade vai em `unidade`; `null` sem valor e no condicionamento que ainda aprende), `melhor` (losango; só pace, ritmo e velocidade), `fora_do_normal` (`null` sem faixa), `aprendendo`, `parcial` (volume: a semana em curso) e `rotulo` (a frase do leitor de tela: "Treino de 18/03, 5:42 por quilômetro, dentro do seu normal"). Volume: uma barra por semana, semanas sem treino valem 0; o "último" é a última semana completa.
- **Período:** 12 semanas (84 dias), 6 meses (182) ou 1 ano (365) até hoje, data local. O volume traz as últimas 12, 26 ou 52 semanas.
- **`frase`** (`frase_evolucao@1`, [[metricas/evolucao-series]]): as 4 semanas até ontem contra as 4 anteriores, **igual em qualquer período**. Campos: `versao`, `tipo` (`comparada`, `poucos`, `sem_treino`, `so_valor`, `sem_dado`), `mudanca`, `a_favor` (só ícone), `texto`, `valor_atual`, `valor_anterior`, `n_atual`, `n_anterior`. Nos tiros o mínimo é 2 por janela.
- **`referencia`** (a faixa do normal de **agora**, só nas séries de treino e de tiros; contexto visual): mediana e desvio robusto (`linha_base@3`, mesmos pisos) dos pontos das 12 semanas até ontem; faixa = mediana ± 2,5 desvios (o `limite_fora` da linha de base). Com menos de 8 pontos `referencia` é `null` e `aprendendo_texto` diz quantos faltam.
- **`fora_do_normal` e `normal_estado` (o triângulo)** são o **selo do próprio treino**: `normal_treino@1` sobre a `linha_base@3` dele (84 dias **antes** dele), a mesma da lista (`normal_estado`) e da tela do treino, em lote (`linha_base_resultados`, sem N+1). Gráfico, lista e treino nunca discordam. A faixa é o normal de agora; o triângulo é o estado do treino no dia dele, então um ponto antigo pode estar fora da faixa de hoje e "dentro" (ou o contrário). O selo é do treino inteiro (qualquer métrica fora). `fora_do_normal` é `null` com selo `aprendendo` ou sem selo; volume e condicionamento não têm.
- **`eixo`:** `minimo`, `maximo`, `invertido` (pace e ritmo: menor no alto) e `marcas` com rótulo pronto; pela regra de `escala_eixo`, cobrindo pontos e faixa (volume parte do zero). Fora do v1: `marcas` de calor e de recorde (as séries de clima e de marcas ainda não existem).
- Código: `app/servicos/evolucao_serie.py` (e `evolucao_series.py`, `frase_evolucao.py`). Testes: `tests/rotas/test_evolucao_serie.py` (o oráculo à mão da nota do Caio, a faixa, os períodos, volume, FC, esteira, condicionamento, 404/422, consultas).

## Cartões do início: `GET /atletas/{atleta_id}/inicio/cartoes` (#575, adendo 15 da [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/inicio-v4]])
Só o atleta dono. `cartoes[]` traz **só os que têm dado**, na ordem fixa (a lista vazia = a seção some); `data` é o hoje do atleta (calculado por dia). Cada cartão: `id`, `formato` (`pequeno`, `largo`), `rotulo`, `valor` (o número grande, texto pronto), `apoio`, `texto` (a frase inteira), `barras` (só no volume), `destino` (`tela` `evolucao` com `serie_id` do catálogo, `semana_padrao` ou `treino` com `atividade_id`) e `rotulo_acessivel`. O app não soma, compara nem arredonda.
1. **`esta_semana`:** treinos desde a segunda (data local, até hoje) e o tempo; apoio com a semana passada ("30 min · semana passada: 4" ou "· sem semana anterior"). Some sem treino na semana. Destino: o volume da modalidade de mais tempo nas últimas 8 semanas.
2. **`hoje_na_semana`:** o que a semana-padrão vigente prevê para hoje ("Corrida leve", "da sua rotina"). Some sem semana-padrão ou sem item hoje. Destino `semana_padrao`.
3. **`volume_4_semanas`:** 4 barras (as 4 semanas completas, segunda a domingo; cada barra traz `altura_pct`, 0 a 100 relativo à maior das 4, meio para cima, para o app só desenhar) da modalidade de mais tempo, a mediana e a diferença para as 4 anteriores, da `frase_evolucao@1`. Some com menos de 3 das 4 semanas com volume, sem as 4 anteriores ou sem comparação.
4. **`em_movimento`:** entre as séries de treino e de tiros disponíveis, a de maior `|mediana atual - anterior| / piso` (o piso da frase; mínimo 1,0; empate: a primeira do catálogo). `valor` é o sujeito ("Pace dos seus treinos leves"), `texto` a frase. Volume e condicionamento ficam de fora.
5. **`melhor_marca`:** recorde do relógio (`recorde_pessoal`, unidade `s`, só os tipos de **tempo** da Garmin, no formato `Best <N><km|m|mile> <Run|Cycle|Pool Swim>` (qualquer distância), `Best Half Marathon` e `Best Marathon`; distância, potência e passos ficam fora) cujo vigente (o último batido na categoria) caiu nos últimos 30 dias. "novo recorde" quando a categoria tem registro anterior, senão "recorde do relógio". Com `atividade_fonte_id` que bate com um treino do atleta, o destino é o treino; senão a Evolução (**ainda sem série "Marcas"**: o destino não traz `serie_id`).
- Custo: uma leitura das atividades, a semana-padrão e os recordes (sem N+1; teste conta). Código: `app/servicos/inicio_cartoes.py`, `app/rotas/inicio.py`. Testes: `tests/rotas/test_inicio_cartoes.py`. Fora (decisões do Angelo, 27/11): regularidade, mistura, CTL em 6 meses, limiar, clima; a "Noite" fica para depois.

## Upload de FIT: `POST /atletas/{atleta_id}/atividades/fit`
Regras na [[decisoes/0006-upload-de-fit]] (itens 4 e 5). Multipart com um campo `arquivo`; só nome terminado em `.fit`
(maiúsculas valem). Usa `importar_fit` e as exceções de `app/ingestao/importacao.py`; o nome enviado nunca vai para o disco.
```
curl -F "arquivo=@treino.fit" http://localhost:8000/atletas/1/atividades/fit
```
```json
{"resultado": "inserida", "atividade_id": 7, "avisos": []}
```
| Status | Quando |
|---|---|
| `201` | atividade inserida |
| `200` | atividade que já existia (`atualizada` ou `ignorada`) |
| `400` | FIT corrompido, truncado ou sem início/duração; FIT que não é atividade; nome sem `.fit` |
| `404` | atleta inexistente (checado antes de ler o arquivo) |
| `413` | mais de 10 MB (10 485 760 bytes), contado pelos bytes realmente lidos (em pedaços de 64 KB, para em 10 MB + 1) |
| `422` | campo `arquivo` ausente (formato do FastAPI) |

- Erros `400`, `404` e `413` têm o corpo `Erro {detail}`; a mensagem não repete dado do arquivo. `operationId`: `enviarAtividadeFit`.
- Resposta de sucesso no modelo `UploadFitOut`; o tipo `RespostaUploadFit` está em [[modulos/api-client]].
- A pasta vem de `FIT_DIR`; a dependência `get_fit_dir` existe para os testes apontarem para um diretório temporário.
- Sem login: só para uso local (ADR 0006, item 6). `python-multipart` é dependência do `treino-api`.
- Testes: `services/api/tests/rotas/test_upload_fit.py` (um por resposta, o `413` com arquivo sintético gerado no teste, e o OpenAPI).

## Atividade e clima: `GET /atletas/{atleta_id}/atividades/{atividade_id}`
Item 5 da [[decisoes/0007-clima-da-atividade]]. Devolve a atividade (`atividade_id`, `modalidade`, `subtipo`, `inicio` em UTC,
`duracao_s`, `distancia_m`, `fc_media`) com o objeto `clima`, calculado por `clima_da_atividade` (`app/servicos/clima.py`).
`operationId`: `buscarAtividade`.
```json
{"estado": "ok", "temperatura_c": 24.3, "sensacao_c": 25.1, "umidade_pct": 61, "vento_kmh": 8.2}
{"estado": "indoor"}
```
- **Campos prontos para a tela (#158, [[decisoes/0004-contrato-tela-evolucao]], adendo 2):** a regra "a API formata, o app mostra" vale aqui também.
  `data_local` (`AAAA-MM-DD`) e `hora_local` (`HH:MM`): início no fuso da atividade (`fuso_min`; sem ele, `America/Sao_Paulo`, [[decisoes/0003-fuso-da-atividade]]), por `inicio_local` em `app/servicos/fuso.py`. `duracao` em `h:mm:ss` (horas sem limite; segundos arredondados com meio para cima). `pace_medio` em `m:ss` (`formatar_pace` sobre duração / km, sem arredondar antes): só para `corrida` com distância e duração maiores que zero, senão `null`. `distancia` (#216, adendo 3 da ADR 0004): texto pronto; `natacao` em metros arredondados com ponto de milhar ("1.800 m"), as outras modalidades em km com 2 casas e vírgula ("10,00 km"); `null` sem distância ou com zero (`distancia_da_atividade`, em `app/servicos/distancia_texto.py`, que a lista de treinos de transição também usa). `clima.atribuicao` = "Weather data by Open-Meteo.com" só quando `estado` é `ok` (ADR 0007, item 4); nos outros estados a chave nem vem. `inicio` em UTC e os campos numéricos continuam. O objeto `carga` (#142) vem na mesma resposta (ver "Carga" abaixo).
- **`esforcos` (#167, [[decisoes/0008-deteccao-de-esforcos]]):** objeto opcional (`null` fora de corrida e ciclismo) com os blocos que
  `detectar_esforcos` gravou. A API **não detecta** na leitura (`servicos/esforcos_leitura.py`). Campos: `versao` (`esforcos@1`, a gravada; sem
  blocos, a atual), `referencia_da_atividade` (`true` quando não havia histórico e a referência foi a da própria atividade: a tela avisa),
  `treino_chave` (algum esforço é de um treino-chave contínuo) e `blocos` em ordem. Cada bloco: `ordem`, `categoria`
  (`esforco`, `recuperacao`, `aquecimento`, `desaquecimento`, `leve`), `faixa` e `faixa_rotulo` (`d400` / "400 m", `t4` / "4 min"; `null`
  fora de faixa), `treino_chave`, números com 1 casa (`inicio_offset_s`, `duracao_s`, `distancia_m`, `parada_apos_s`, `fc_media`,
  `pace_s_km` só na corrida, `velocidade_kmh` só no ciclismo) e **textos prontos** (ADR 0004): `duracao` e `parada_apos` em `m:ss`
  (`formatar_pace`; `parada_apos` é `null` sem parada), `distancia` ("400 m" ou "1,50 km"), `pace` (`m:ss`, só corrida) e
  `velocidade` ("25,3 km/h", só ciclismo). Chaves de pace/velocidade da outra modalidade nem vêm.
- `ref_origem` não é gravado ([[decisoes/0008-deteccao-de-esforcos]], decisões da #166): `origem_da_referencia` recalcula na leitura com
  `pace_habitual` / `velocidade_habitual` (uma consulta leve ao histórico da modalidade; só colunas, sem blocos). Limite: atividade antiga importada
  depois da detecção pode mudar a origem recalculada em relação à usada; `detectar_esforcos` não regrava sozinho nesse caso.
- Exemplo de contrato: `packages/api-client/exemplos/atividade-esforcos.json` ([[modulos/api-client]]). Testes: `services/api/tests/rotas/test_atividade_distancia.py` (`distancia` por modalidade, #216) e `services/api/tests/rotas/test_atividade_esforcos.py`
  (oráculo da #161, textos, aviso de referência, lista vazia com a versão, `404`, modalidade sem detecção, a leitura não detecta, OpenAPI).
- `estado` é `ok`, `indoor`, `sem_posicao`, `pendente` ou `falha`. Os quatro valores só aparecem em `ok`; nos outros estados
  a chave nem vem. O texto do erro da consulta (`erro` da tabela) nunca sai.
- **`recente` e textos em inteiro (#569):** `clima.recente` (`bool`, em todo estado) é `true` quando o **fim** do treino (início + duração) tem menos de 7 dias, a mesma regra de `preencher_clima` (`fim_recente`, `app/servicos/clima.py`): nesse caso `pendente` é espera, não erro. Em `ok` vêm também `temperatura_texto` ("24 °C"), `sensacao_texto`, `umidade_texto` ("61 %") e `vento_texto` ("8 km/h"): inteiros, meio para longe do zero, sem "-0" (23,5 → 24; -3,5 → -4; -0,4 → 0); a chave nem vem quando o valor é `null`. O app não calcula nem arredonda. Os decimais (`temperatura_c`...) continuam.
- `clima` é campo opcional no schema. A posição de início (`inicio_lat/lon`) nunca está na resposta nem no OpenAPI.
- `404` com `Erro {detail}`: atleta inexistente (`atleta não encontrado`) ou atividade inexistente ou de outro atleta
  (`atividade não encontrada`).
- Por que aqui: é o lugar mais simples para "o clima de cada atividade". O contrato da evolução de tiros
  ([[decisoes/0004-contrato-tela-evolucao]]) não mudou, então o app e o exemplo de contrato continuam iguais.
  Se a tela precisar do clima por sessão, basta acrescentar um `clima` opcional em `SessaoOut`.
- Testes: `services/api/tests/rotas/test_atividade_clima.py` (um por estado, os `404`, a posição fora da resposta, os campos prontos e o OpenAPI).

## Lista de treinos: `GET /atletas/{atleta_id}/atividades` (#537, adendo 13 da [[decisoes/0004-contrato-tela-evolucao]])
Código em `app/rotas/lista_atividades.py` e `app/servicos/lista_atividades.py`; testes em `tests/rotas/test_lista_atividades.py`. Só o atleta dono. Mais recente primeiro, `limite` de 1 a 100 (padrão 20), paginação por cursor (`antes_de` recebe o `proximo` da página anterior; `null` = acabou; cursor ruim, `422 cursor_invalido`), filtros `modalidade` e `checkin_pendente`. Cada item é enxuto (data e hora locais, modalidade, tipo, duração e distância em texto, `destaque`, `checkin_estado`, `feedback_estado` (sempre `null` desde a #755) e `normal_estado`: `fora`/`dentro`/`aprendendo`/`null`, [[metricas/normal-treino]]), sem nenhum texto de saúde. **A noite e o clima não entram no `feedback_estado` da lista**: pode estar `pronto` aqui e `desatualizado` no detalhe. Uma consulta por página, sem N+1 (o histórico da linha de base também vem numa só: `linha_base_resultados`).

## Treino de transição (#170, [[decisoes/0009-treino-de-transicao]])
Listar, comparar e corrigir o rótulo. O grupo **não é guardado**: sai dos rótulos finais (`transicao = true`, por linha `sugerido` ou
`atleta`) em `servicos/transicao_grupos.py`: atividades rotuladas em sequência, cada uma começando até `INTERVALO_MAX_S` (30 min) depois do
fim da anterior. O **fim** e o **intervalo** são **estimados** (`inicio + duracao_s` é tempo em movimento; o intervalo real pode ser menor).
Textos prontos pela [[decisoes/0004-contrato-tela-evolucao]] (a API formata, o app mostra).
- `GET /atletas/{id}/treinos-de-transicao?inicio=&fim=` (`listarTreinosDeTransicao`): `grupos`, mais recentes primeiro; `inicio`/`fim` (AAAA-MM-DD) são datas locais da primeira parte, inclusivas; `422` se `inicio` > `fim`. Cada grupo: `grupo_id` (o `id` da primeira atividade; **derivado**, muda quando uma correção parte ou junta o grupo, o app não deve guardá-lo), `forma` (`ciclismo>corrida`), `incompleto` (uma parte só: o atleta marcou "sim" avulso), `inicio`/`fim_estimado` (UTC), `data_local`, `hora_local`, `partes` e `transicoes`.
  - parte: `ordem`, `atividade_id`, `modalidade`, `duracao_s`/`duracao` (`h:mm:ss`), `distancia_m`/`distancia` (natação em metros, o resto em km, igual ao da atividade), `fc_media`, `ritmo_valor`/`ritmo_unidade`/`ritmo`: corrida `s/km` ("5:00 /km"), natação `s/100m` ("1:40 /100 m"), ciclismo `km/h` ("30,0 km/h"); ritmo `null` sem distância. A distância não se soma entre partes.
  - `transicoes[]` (uma a menos que as partes): `de_atividade_id`, `para_atividade_id`, `intervalo_estimado_s`/`intervalo_estimado` (`m:ss`, mínimo 0: a diferença do início da seguinte para o maior fim já visto).
  - totais: `soma_duracoes`, `soma_intervalos_estimados`, `tempo_total` (início da primeira ao fim estimado da última) com o `_s` ao lado, e `fc_media` ponderada pela duração só entre as partes com FC.
- `GET /atletas/{id}/treinos-de-transicao/comparar?a=&b=` (`compararTreinosDeTransicao`): `a` e `b` são `grupo_id` da listagem. Só compara a **mesma sequência de modalidades**: `400` com `detail` dizendo a forma de cada um; `404` para grupo inexistente, de outro atleta ou um `id` que é parte e não o início do grupo. Devolve `forma`, os dois grupos e a diferença **B menos A**, sem nota e sem "melhor": por parte (`duracao_dif`, `ritmo_dif` e texto, `fc_dif` e texto, `null` se faltar distância ou FC em um dos lados) e no total (`soma_duracoes_dif`, `soma_intervalos_estimados_dif`, `tempo_total_dif`, `fc_dif`). O intervalo estimado aparece mas **não ranqueia**.
- `PUT /atletas/{id}/atividades/{atividade_id}/transicao` (`corrigirTransicao`), corpo `{"transicao": true|false}`: grava (ou troca) a linha `origem = atleta`, `versao_regra` nulo; devolve `{"valor", "origem": "atleta"}`. Vale para qualquer atividade do atleta, sugerida ou não. A regra (`worker.sugerir_transicao`) nunca mexe nela.
- `DELETE` no mesmo caminho (`desfazerCorrecaoDeTransicao`): apaga só a linha `atleta`, roda `aplicar_sugestao` para o atleta (a mesma regra do `worker.sugerir_transicao`) e devolve `200` com `{valor, origem}` reais: `sugerido` se a regra sugere a atividade, senão `valor = false`, `origem = null`. Sem correção só devolve o estado; nunca apaga uma linha `sugerido`.
- `AtividadeOut.transicao` = `{"valor": bool, "origem": "sugerido"|"atleta"|null, "editavel": bool}`; sem linha é `valor = false`, `origem = null`. **`editavel`** (Meta 12, #464, adendo 12 da [[decisoes/0004-contrato-tela-evolucao]]) é `true` para corrida, natação e ciclismo e `false` para `outra`, `multiesporte_pai` e `troca`; sai também na resposta do `PUT` e do `DELETE`. Com `editavel = false` o `PUT` e o `DELETE` respondem **`409`** (`detail`: "Este treino não tem rótulo de transição.") e não gravam nada. O "Vale para qualquer atividade do atleta" acima vale só até o adendo 12.
- `404` (atleta ou atividade, inclusive de outro atleta) e `422` (corpo inválido) como nas outras rotas.
- Testes: `services/api/tests/rotas/test_treinos_de_transicao.py` (dois treinos inventados com contas à mão: intervalos de 120 s e 180 s, ritmos, FC ponderada 145,9, diferenças; corrigir para "não" e rodar a regra de novo; sim avulso `incompleto`; formas diferentes; 404/422). Exemplo de contrato: `packages/api-client/exemplos/treinos-de-transicao.json` ([[modulos/api-client]]).

## Rodar localmente com as fixtures
Passo a passo de ponta a ponta (Postgres, migrações, fixtures, API com `CORS_ORIGENS` e app web) em [[produto/meta-2-como-rodar]]; o do upload de FIT, com como forçar cada status, em [[produto/meta-3-como-rodar]]; o do clima (`GET` da atividade em cada estado), em [[produto/meta-4-como-rodar]]. Resumo: a API demora alguns segundos para subir; `docker compose` sem `-p` reusa o volume `treino-contexto_pgdata`.

## Reclassificar
Quando uma regra nova de detecção sobe a `VERSAO` ([[metricas/tiros-1km]]), os segmentos já gravados ficam com a
versão velha e o JSON traz `reclassificacao_pendente: true` ([[decisoes/0004-contrato-tela-evolucao]]). A API não
reclassifica na leitura. Passo a passo, com o banco do `DATABASE_URL` no ar:
```
uv run python -m worker.reclassificar --atleta-id 1
```
O comando chama `classificar_atividades` e imprime `reclassificadas N corridas do atleta 1` (atleta inexistente: erro
em stderr e saída 1). É idempotente: rodar de novo dá o mesmo resultado. Depois, `reclassificacao_pendente` volta a
`false`. Reimportar a exportação Garmin ([[modulos/ingestao-garmin]]) tem o mesmo efeito. Ver [[modulos/worker]].

## Carga: `GET /atletas/{atleta_id}/carga` e `carga` na atividade (#142, [[decisoes/0010-carga-de-treino]] itens 5 a 7)
`operationId`: `cargaDoAtleta`. Código: `app/rotas/carga.py` e `app/servicos/carga_leitura.py`. A API **não calcula carga por
atividade**: lê `carga_atividade`, gravada por `worker.calcular_carga` (#141). A série ([[metricas/serie-carga]],
`serie_carga@2`) é calculada na leitura por `calcular_serie`; o serviço faz o dia local ([[decisoes/0003-fuso-da-atividade]]) e
passa `ignoradas_multiesporte`.
- Resposta: `versao` (`serie_carga@2`), `versao_carga` (`carga@1`), `periodo` (o filtro pedido, ou `null`), `aviso`
  (`sem_carga_calculada` quando `dias` está vazio) e `dias`: `data` (dia local), `carga`, `ctl`, `atl`, `tsb`, `aprendendo`,
  `atividades`, `calculadas`, `sem_carga` (dia com `sem_carga > 0` não é descanso), `ctl_texto` e `atl_texto` (inteiros em texto; `null` enquanto `aprendendo`). A série termina em `max(ontem, última atividade)` (#541). `?ultimos=N` recorta os N últimos dias. `frase_forma` (`{versao, tipo, tendencia, texto}`, [[metricas/frase-forma]]) vale sempre para os 14 últimos dias da série inteira (ignora `inicio`, `fim` e `ultimos`); `null` na série vazia. O schema da lista de atividades chama-se `ListaAtividadesItemOut` (o `ItemOut` é o da semana-padrão).
- `totais` (do atleta todo, não do período): `atividades_importadas`, `calculadas`, `sem_carga_total`, `por_motivo` (os seis
  motivos, sempre todos), `ignoradas_multiesporte` e `pendentes` (elegíveis sem linha **ou com linha de `versao` diferente da `carga@` atual**: desatualizadas até o `calcular_carga` rodar; ficam fora da série, e `atividades_importadas` fecha com a soma).
- `inicio` e `fim` (datas locais, inclusivas) só recortam `dias`; CTL e ATL partem sempre do primeiro dia com carga. `inicio` > `fim`
  é `422`; atleta inexistente é `404` (`Erro`). Atleta sem carga calculada: `dias` vazio com `aviso`.
- **Sem arredondar**: `carga`, `ctl`, `atl` e `tsb` saem com a precisão do cálculo; a tela mostra 1 casa (proposta do Caio).
- `GET .../atividades/{id}` ganha `carga`: `{estado, carga, metodo, cobertura_pct, motivo, versao, valor_texto, metodo_texto, texto}` (`calculada` traz carga e método;
  `sem_carga` traz o motivo). `estado: "pendente"` (demais campos `null`, `versao: null`) para atividade elegível sem linha ou com versão antiga; `carga: null` só para `multiesporte_pai` e `troca`.
- **Textos prontos da carga (Meta 12, #464, `app/servicos/carga_textos.py`):** `valor_texto` (1 casa, vírgula: "87,4"; só em `calculada`), `metodo_texto` ("Estimada pelo pace." para `rtss`, "Estimada pela FC." para `hrtss`) e `texto` (a frase do motivo em `sem_carga`, uma por motivo; "A carga deste treino ainda não foi calculada." em `pendente`; `null` em `calculada`). O número `carga` continua sem arredondar.
- **`forma_do_dia` no `GET` da atividade (#464):** CTL, ATL e TSB do **fim do dia local do treino**, pela mesma `calcular_serie` do `GET /carga`, calculada na leitura (só o dia do treino, não a série). `estado`: `calculada`, `aprendendo` (menos de 42 dias desde o primeiro dia da série: **os três textos não saem**, vem `texto_aprendendo` com os dias que faltam) ou `sem_serie` (o dia não está na série). Campos: `data_local`, `ctl_texto`, `atl_texto`, `tsb_texto` (1 casa e vírgula; sinal explícito com o menos U+2212: "+3,2", "\u221211,6", "0,0"), `sem_carga_no_dia` e `texto_sem_carga` (`null` se 0). `null` só em `multiesporte_pai` e `troca`. Testes: `tests/rotas/test_atividade_carga_forma.py`.
- **Privacidade:** a API nunca devolve limiar, zonas, recordes nem a carga do Garmin: só carga, método, motivo e cobertura.
- Testes: `tests/rotas/test_carga.py` (oráculo da #137: `SERIE`, `TOTAIS`, `ESPERADO`). Exemplo: `packages/api-client/exemplos/carga.json`.

## Semana-padrão: `GET` e `PUT /atletas/{atleta_id}/semana-padrao` (#264, [[decisoes/0011-linha-de-base-e-semana-padrao]] itens 1, 8 e 9)
`operationId`: `semanaPadraoDoAtleta` e `gravarSemanaPadrao`. Código: `app/rotas/semana_padrao.py` e `app/servicos/semana_padrao.py`. Tabelas em [[modulos/banco]].
- **`GET ?em=AAAA-MM-DD`** (padrão: hoje em `America/Sao_Paulo`): `{atleta_id, em, vigente, vigencias}`. `vigente` é a linha de maior `vigente_desde <= em`, com `vigente_desde`, `definido_por`, `definido_em` (em `America/Sao_Paulo`) e `itens` (`dia_semana` 1 a 7, `dia_semana_texto`, `modalidade`, `tipo_treino` ou `null`), em ordem de dia e modalidade. **`vigente` é `null` só quando nenhuma vigência começou até `em`**; uma vigência vazia (encerra o plano) vem com `itens: []`. `vigencias` traz todas, da mais nova para a mais antiga, com `total_itens`. `404` atleta inexistente; `422` para `em` inválido.
- **`PUT`** `{vigente_desde, definido_por, itens}` cria ou substitui a vigência numa transação (reenviar é idempotente, `itens: []` é válido, `vigente_desde` no futuro é aceito, não há `DELETE`). Resposta `200`: o objeto `vigente` mais `atividades_reaplicadas`. `422` para `dia_semana` fora de 1 a 7, modalidade fora de `corrida`/`natacao`/`ciclismo`, tipo fora dos cinco, `definido_por` fora de `atleta`/`professor` ou ausente, `vigente_desde` inválido ou ausente, `itens` ausente ou repetindo (`dia_semana`, `modalidade`); `404` atleta inexistente.
- **Concorrência:** o upsert do cabeçalho usa `INSERT ... ON CONFLICT DO NOTHING` seguido de busca (dois `PUT` da mesma vigência, como um clique duplo, viram um insert e uma atualização, sem `500`), e atualiza o cabeçalho antes de trocar os itens para serializar os dois. Sem savepoint de propósito (no pysqlite o `RELEASE` commita a transação externa).
- **Reaplicação do tipo (#265).** Depois de gravar, o `PUT` chama `servicos.semana_padrao.reaplicar_tipos(session, atleta_id, vigente_desde)`, que roda a `tipo_treino@1` ([[metricas/tipo-treino]]) por dia nas atividades com **data local >= `vigente_desde`** (as anteriores não são lidas nem regravadas), usando os blocos já gravados (não roda `detectar_esforcos`), sem tocar tipo confirmado, `professor` nem `trainingpeaks`. `atividades_reaplicadas` é quantas mudaram de tipo, origem, versão ou divergência (reenviar o mesmo `PUT` dá 0). Tudo na mesma transação: se a reaplicação falhar, o `PUT` inteiro volta atrás.
- `definido_por` é rótulo declarado, não verificado: não há login (ADR 0011, "A confirmar" 1 e 7). Plano de treino é dado pessoal: não vai para log.
- Testes: `tests/rotas/test_semana_padrao.py` (vigência no dia, vigência vazia, antes da primeira vigência, `em` padrão em São Paulo, `422`/`404`, rollback, concorrência simulada e, no Postgres, duas sessões de verdade) e `tests/test_migracoes.py`.

## Tipo, divergência e linha de base no `GET /atletas/{atleta_id}/atividades/{atividade_id}` (#266, [[decisoes/0011-linha-de-base-e-semana-padrao]] itens 6, 7 e 9)
Código: `app/servicos/linha_base_leitura.py` (monta os valores e os textos) sobre a função pura `app/metricas/linha_base.py` ([[metricas/linha-base]]);
modelos Pydantic em `app/rotas/atividades.py`. **Calculada na leitura, nada é gravado.** Campos novos, sem remover nenhum (adendo 6 da [[decisoes/0004-contrato-tela-evolucao]]):
- `tipo_treino`, `tipo_origem` (`sugestao`, `professor`, `trainingpeaks`, `semana_padrao`), `tipo_confirmado` e `tipo_divergencia` (`null` ou `{motivo, texto}`;
  `sem_esforco`: "O plano diz intervalado, mas o treino não teve esforço detectado."; `tem_tiros`: "O plano diz leve, mas o treino teve 6 tiros de 1 km.").
- `linha_base`: `versao`, `estado` (`ok` ou `sem_linha_base`), `motivo`, `texto` (só em `sem_linha_base`), `modalidade`, `tipo_treino`, `janela_semanas`, `minimo_treinos` e `metricas`.
  Sem linha de base, o `motivo` é o primeiro de `multiesporte`, `modalidade_sem_metricas`, `sem_tipo`, `divergente`, com `metricas: []` (a parte de treino de transição tem base própria desde a `linha_base@2`).
  Por métrica (as do tipo, ADR 0011 item 7): `chave` (`pace_medio`, `melhor_pace`, `fc_media`, `fc_melhor_tiro`, `carga_hora`), `rotulo`, `unidade`, `estado`
  (`fora`, `dentro`, `aprendendo`, `sem_valor`), `motivo` (em `sem_valor`: `esteira`, `sem_tiros`, `sem_fc`, `sem_distancia`, `carga_pendente` ou o motivo da carga), `valor`,
  `valor_texto`, `mediana`, `mediana_texto`, `desvio`, `z`, `n`, `diferenca_texto` (só em `fora`) e `texto` pronto. Os números brutos saem **sem arredondar**; em `aprendendo` e `sem_valor` não há mediana, desvio nem z.
- Formato dos textos (a API formata, o app só mostra). `pontos/h` é só o **nome da unidade da carga por hora na tela** (a carga não tem unidade física); aparece igual em `valor_texto`, `mediana_texto` e `diferenca_texto`.

  | `chave` | `rotulo` | `unidade` | `valor_texto` / `mediana_texto` | `diferenca_texto` |
  |---|---|---|---|---|
  | `pace_medio` | Pace médio | `s/km` | `5:06/km` | `24 s/km mais rápido` ou `mais lento` |
  | `melhor_pace` | Pace do melhor tiro | `s/km` | `4:09/km` | `13 s/km mais rápido` ou `mais lento` |
  | `fc_media` | FC média | `bpm` | `148 bpm` | `5 bpm acima` ou `abaixo` |
  | `fc_melhor_tiro` | FC do melhor tiro | `bpm` | `172 bpm` | `4 bpm acima` ou `abaixo` |
  | `carga_hora` | Carga por hora | `pontos/h` | `55,0 pontos/h` | `13,0 pontos/h maior` ou `menor` |

  No texto de `sem_valor` o rótulo vai para minúsculas, mantendo a sigla `FC` ("Sem FC média neste treino: ...").
- Valores: `pace_medio` = duração / distância (corrida, fora a esteira); `melhor_pace` e `fc_melhor_tiro` = o melhor tiro da série `tiros_1km@6` (a FC dele, sem trocar de tiro; a esteira fica sem `melhor_pace`); `fc_media` = `atividade.fc_media`; `carga_hora` = a `carga@2` calculada dividida pelas horas de `duracao_s` (sem linha ou de versão antiga: `carga_pendente`; sem duração: `sem_duracao`).
- Janela: mesmo atleta, modalidade e tipo, 84 dias (12 semanas) antes da sessão pela data local, só treinos anteriores, sem divergentes e sem multiesporte; a parte de treino de transição compara só com partes de transição e a isolada só com isoladas (`linha_base@3`). Uma consulta por atividade, da ordem de dezenas de linhas.
- Testes: `tests/rotas/test_linha_base_atividade.py` (oráculo das fixtures de `tests/fixtures/meta7/` passando pelo banco e pela rota: `LINHA_BASE_ESPERADA`, `SEM_LINHA_BASE`, textos, esteira, sem FC). Exemplo: `packages/api-client/exemplos/atividade-esforcos.json`.

## Check-in pós-treino: `PUT`, `GET` e `DELETE /atletas/{atleta_id}/atividades/{atividade_id}/checkin` (#296, [[decisoes/0012-check-in-pos-treino]])
`operationId`: `registrarCheckin`, `checkinDaAtividade`, `apagarCheckin`. Código: `app/rotas/checkin.py` (modelos e rotas) e `app/servicos/checkin.py` (prazo, elegibilidade, upsert). Tabela `checkin_treino` em [[modulos/banco]]. **Dado pessoal e de saúde**: só nestas rotas, do próprio atleta (`/atletas/{id}/...`; atividade de outro atleta é `404`, nas três rotas, inclusive no `DELETE`).
- **`PUT`** `{pse, sensacao, nada_a_relatar, atalhos, texto}` cria ou **substitui** o check-in (um por atividade; `200` nos dois casos; atalho que não vier fica desligado). `pse` inteiro de 0 a 10 (CR-10), `sensacao` inteiro de 1 a 5, `atalhos` entre `dor`, `cansaco`, `sono_ruim`, `calor`, `trabalho_estresse` (sem repetir), `texto` até 500 caracteres (aparado; vazio vira `NULL`). Ou `nada_a_relatar = true` **sem** atalho e sem texto, ou `false` com ao menos um atalho ou texto. Resposta `CheckinOut`: `pse_texto` (âncora: repouso, muito leve, leve, moderado, um pouco difícil, difícil, muito difícil, máximo; 6, 8 e 9 só o número), `sensacao_texto` (muito mal ... muito bem), `atalhos` (`chave` e `texto`), `versao` (`checkin@1`), `registrado_em` e `atualizado_em` (`America/Sao_Paulo`; `registrado_em` não muda na edição).
- **`GET`**: o `CheckinOut`, ou `404` "sem check-in". **`DELETE`**: remove a linha (sem prazo), `204` também quando já não havia.
- **Prazo e elegibilidade (parâmetros de produto, "A confirmar" 1 e 2 da ADR):** `PRAZO_DIAS = 7` e `SUBTIPOS_SEM_CHECKIN = {multiesporte_pai, troca}` em `servicos/checkin.py`. **Sem prazo para criar desde a #727** ([[decisoes/0012-check-in-pos-treino]], adendo 1): treino de qualquer idade aceita o check-in e não existe mais `422` `fora_do_prazo`; `PRAZO_DIAS = 7` é só a janela **recente** do Início (`recente`, `checkin_tardio`; `dias_ate_hoje`, "hoje" em `America/Sao_Paulo`). Editar e apagar também não têm prazo. Pai e troca: `422` `atividade_sem_checkin`; cada parte do multiesporte tem o seu check-in.
- **`422` sem eco da entrada:** uma `APIRoute` própria (`RotaCheckin`), só neste router, devolve só `loc`, `msg` e `type` (nem `input`, nem `ctx`); os `422` de domínio usam o mesmo formato com o código em `type`. Mensagens do validador de coerência são fixas. Erro inesperado vira `500` com texto fixo e o log leva só o tipo da exceção e a rota (a mensagem de um erro de banco pode trazer os parâmetros). O `PUT` feliz loga só ids e a contagem de atalhos. As outras rotas da API mantêm o `422` padrão.
- **Upsert:** busca a linha; se não há, `INSERT ... ON CONFLICT DO NOTHING` em `atividade_id` (SQLite e Postgres), nova busca e `UPDATE` (sem `id` nem `registrado_em`). Sem savepoint (o do pysqlite commita a transação externa no `RELEASE`), como na semana-padrão.
- Sem login (ADR 0012, "A confirmar" 5): quem conhece o `atleta_id` lê, grava e apaga. Comando para apagar todos: `worker.apagar_checkin` ([[modulos/worker]]).
- **No `GET` da atividade e a lista de pendentes (#298):** `GET /atletas/{atleta_id}/atividades/{atividade_id}` ganha `checkin` (o `CheckinOut` ou `null`; carregado com `LEFT JOIN` na mesma consulta da atividade), `checkin_aberto` (`false` só em `multiesporte_pai`/`troca`; `true` nos demais, de qualquer idade, desde a #727) e `pse_sugerida` (numa parte de multiesporte, a PSE do check-in da parte anterior: a atividade elegível de `inicio` imediatamente menor dentro do intervalo do `multiesporte_pai` do atleta; `null` fora de multiesporte, na primeira parte ou sem check-in na anterior). `GET /atletas/{atleta_id}/checkins/pendentes?dias=7` (`listarCheckinsPendentes`) lista as atividades **sem check-in** com data local em `[hoje - dias, hoje]` (`hoje` em `America/Sao_Paulo`), mais recentes primeiro, toda modalidade menos pai e troca; cada item: `atividade_id`, `modalidade`, `data_local`, `hora_local`, `duracao`, `titulo` ("Corrida, 45 min"), **nenhum campo do check-in**; `dias` de 1 a 7 (padrão 7), fora disso `422` sem eco. `LEFT JOIN checkin_treino ... WHERE checkin_treino.id IS NULL` com `subtipo IS NULL OR subtipo NOT IN (...)`. O `GET` da atividade ganha também `carga_pse` ([[metricas/carga-pse]], `carga_pse@1`): `null` em pai e troca; senão `{versao, estado, pse, minutos, valor, valor_texto, texto}` com `estado` `calculada` (`valor` em UA sem arredondar, `valor_texto` "270 UA" ou "272,5 UA", 1 casa quando não é inteiro, `texto` "Carga pela PSE: 6 x 45 min = 270 UA." ou, com duração não inteira em minutos, "Carga pela PSE: 6 x 45 min 25 s = 272,5 UA.", para a conta fechar à mão), `sem_checkin` (`pse`, `valor` e `valor_texto` nulos; texto "Sem check-in: a carga pela PSE precisa da PSE do treino.") ou `sem_duracao` (check-in com `duracao_s <= 0`). Calculada na leitura pela função pura `metricas/carga_pse.py`; os textos ficam em `servicos/carga_pse_leitura.py`. Separada da `carga` (`carga@2`): escalas diferentes, não se somam. Testes: `tests/rotas/test_checkin_get_pendentes.py` contra o oráculo inteiro de `tests/fixtures/meta8/oraculo.py` passando pelo banco e pela API: `CARGA_PSE_ESPERADA` (18 atividades), `PRAZO_CRIAR` (pelo `PUT` e por `checkin_aberto`), `PENDENTES` (relógio e `dias`, subtipo nulo), `NAO_ELEGIVEIS`, `VALIDACAO` (21 corpos do `PUT`), e marcador sintético no check-in fora do log (`caplog`) e da lista de pendentes.
- **`sugestao_garmin` no `GET` da atividade (#793, adendo 26 da [[decisoes/0004-contrato-tela-evolucao]], adendo 2 da [[decisoes/0012-check-in-pos-treino]]):** `{pse, pse_texto, sensacao, sensacao_texto, texto}` ou `null`. Lê `checkin_sugestao_garmin` (gravada pelo `importar_fit`, #792) em `servicos/checkin.sugestao_garmin` e formata em `rotas/atividades.py` com os textos do check-in; `texto` é "do Garmin". Só vem enquanto não há check-in e a atividade é elegível (fora de pai, troca e parte de multiesporte); com check-in (e depois de apagá-lo, volta), sem linha ou inelegível, `null`. Nunca valor sem o seu texto (PSE 6, 8 e 9: só o número). Limites de comprimento testados: `texto` 24, `pse_texto` 16, `sensacao_texto` 10, sem emoji, quebra de linha nem ponto final. **Não entra** em lista, pendentes, `treinoDoAluno` do professor (a chave nem sai), fatos do feedback, ferramentas do chat nem exportação. O e2e `test_e2e_meta6::test_17` libera só a chave `sugestao_garmin` (comentada no teste; ADR 0004, adendo 26). Testes: `tests/rotas/test_atividade_sugestao_garmin.py`.
- **`feedback` no `GET` da atividade (histórico: desde a #755 chega sempre `null`; ver a seção seguinte) (#328, [[decisoes/0013-feedback-automatico]], adendo 10 da [[decisoes/0004-contrato-tela-evolucao]]):** `null` em `multiesporte_pai` e `troca`; senão `estado` (`pronto`, `sem_checkin`, `pendente`, `desatualizado`, `indisponivel`) e, conforme o estado, `texto` e `origem` (`automatico` ou `teste`), `mensagem` (frase pronta em português), `checkin_aberto` (só em `sem_checkin`) e `motivo` (só em `indisponivel`, código; o app não o mostra). Só lê o que o `worker.gerar_feedback` gravou ([[modulos/worker]]): nunca gera nem chama o provedor (`app/servicos/feedback_leitura.py`). Feedback desatualizado (check-in editado ou versão dos fatos nova) não devolve o texto antigo. A `mensagem` do `desatualizado` depende do motivo (#396): "Você editou o check-in. O feedback será refeito." quando o check-in mudou, inclusive junto com outro motivo; "O feedback será refeito." quando só a versão dos fatos mudou (#402; junto com a noite, o clima ou o tipo vale a frase desse outro motivo); "Os dados da noite anterior foram atualizados. O feedback será refeito." só quando a noite do treino chegou ou mudou. Sem estado novo no contrato. Nunca devolve provedor, modelo, versões nem o texto reprovado. Só no `GET` da própria atividade (outro atleta recebe `404`), nunca em lista. Testes: `tests/rotas/test_atividade_feedback.py`.
- Testes: `tests/rotas/test_checkin.py` (gravar, ler, editar, apagar, "nada a relatar", `422` em 14 entradas, marcador sintético fora da resposta e do `caplog`, `404`, prazo nas bordas 23:00/00:00 locais, concorrência simulada e, no Postgres, duas sessões de verdade).

## Feedback da IA sob pedido e as chaves `feedback_professor` e `feedback_ia` (#755, [[decisoes/0019-feedback-escrito-pelo-professor]], adendo 25 da [[decisoes/0004-contrato-tela-evolucao]])
- **`POST /atletas/{atleta_id}/feedback-ia`** (`app/rotas/feedback_ia.py`, serviço `app/servicos/feedback_ia.py`), corpo `{"escopo": "treino", "atividade_id": n}`. Só o próprio atleta, com ou sem professor
  e com ou sem check-in. Guardado em dia: devolve sem chamar o provedor. Senão, **uma** chamada, checagens `@7`, teto de 700 caracteres. Período é da #756.
- **Limite:** 10 pedidos que chegam ao provedor por hora e por conta (`uso_ia`, `app/servicos/uso_ia.py`; o teto vem de `llm/limites_feedback.py`); o guardado em dia e o app sem provedor não contam. 429 com `espere_s`, `espere_texto` e `Retry-After`.
- **Leituras:** `feedback_professor` (lista) e `feedback_ia` no `GET` da atividade, no treino da ficha e no `detalhe` da caixa do dia (modelos em `app/rotas/feedback_objetos.py`, composição em `app/rotas/feedback_leituras.py`). O professor vê só o próprio texto e,
  da IA, só o `pronto`, em dia e já mostrado ao aluno. `feedback`, `detalhe.feedback` e o `feedback_estado` da lista chegam sempre `null`. `Cache-Control: no-store`. Nada de texto em log.
- **`exibido_em` (decisão da #755):** quer dizer "o aluno recebeu **este** texto". O botão preenche na entrega e não move em novos toques. Todo texto novo zera o campo, inclusive o do operador. Regeração que
  falha **não** apaga o `pronto` guardado (o `GET` o mostra como `desatualizado`, sem texto). Check-in apagado durante a chamada: nada é gravado e a resposta é `indisponivel`.
- **Linha antiga:** lida por `atividade_id` (existe linha sem check-in, com `checkin_atualizado_em` nulo; um check-in criado depois a desatualiza). `fatos_treino@2` com check-in continua em dia ([[metricas/fatos-treino]]).
- O item do `feedback` automático acima (#328) descreve a leitura que ficou só no código (`servicos/feedback_leitura.py`), usada em testes; a API não a mostra mais.
- Testes: `tests/rotas/test_feedback_ia.py` (caminhos BT01 a BT21 da #757 e o oráculo de que nenhum texto de professor vai ao provedor).

## Professor do piloto e filtro de vínculo e consentimento (#423, [[decisoes/0015-caixa-do-dia-do-professor]] itens 2 e 3)
**Desde a #500 o professor vem da sessão** ([[decisoes/0016-login-e-deploy-do-piloto]], item 5; adendo 3 da [[decisoes/0015-caixa-do-dia-do-professor]]). A API **ignora** o `PROFESSOR_ID`; `Settings.professor_id` e a linha comentada do `.env.example` ficam só até a #504 (o `worker.carregar_professor` ainda imprime a linha, informativa). Antes, na Meta 11, o professor era o `PROFESSOR_ID` do `.env` local. Código em `app/servicos/professor.py`:
- `professor_da_rota`: dependência das rotas `/professores/{professor_id}/...`, agora sobre `professor_da_sessao` (`app/autenticacao.py`). O id do caminho tem de ser o `professor_id` da conta da sessão; qualquer outro (inclusive conta de atleta) dá `404` com o mesmo corpo (`professor_inexistente`, `loc` `["path", "professor_id"]`), byte a byte, e sem log do motivo. Sem sessão `401`; com troca de senha pendente `403`. Devolve o id **da sessão**.
- `atletas_do_professor(professor_id, agora)`: a única entrada de leitura de atleta para o professor. Devolve uma **expressão SQL** (subconsulta de `atleta_id`): vínculo com `consentimento_em` não nulo e `<= agora` (`agora` com fuso, um por requisição, dependência `agora_utc`; nunca `now()` no SQL). Sem atalho por `assessoria_id`. Desde a #501 o filtro também exige `consentimento_revogado_em IS NULL` e `termo_versao = TERMO_VIGENTE` (constante em `app/servicos/consentimento.py`). Consentimento no futuro não vale até a hora chegar; revogar ou mudar a versão do termo some o atleta na leitura seguinte.
- `atleta_visivel` (`404 atleta_nao_encontrado`, nunca `403`, igual ao atleta inexistente) e `so_atletas_visiveis(consulta, coluna, professor_id, agora)` (a condição entra na consulta, não é filtro depois de ler).
Testes: `tests/rotas/test_professor_filtro.py` (matriz rota x situação: consentido, consentimento nulo, no futuro, só de outro professor, sem vínculo; 404 uniforme; configuração ausente e vazia). As rotas da #424 e da #425 entram na mesma matriz. A carga sintética é `worker.carregar_professor` ([[modulos/worker]]).

## Professor: `GET /professores/{professor_id}/caixa-do-dia` (#424, [[decisoes/0015-caixa-do-dia-do-professor]], [[metricas/atencao]])
Calculada a cada leitura, nada guardado. `app/rotas/caixa_do_dia.py`: o único filtro de atleta é `atletas_do_professor` (vínculo e consentimento até `agora`); lê os treinos de `hoje - 14` a `hoje` (data local), monta a entrada da `atencao@3` (#454 e #727; `dor` do check-in, métricas `fora` da `linha_base@3` só dentro de 7 dias, divergência, dias desde o treino sem check-in) e devolve `alunos[]` (com motivo na ordem da regra, depois os sem motivo) e `novos[]` (tipo sugerido a confirmar, mais recente primeiro). Campos no adendo 11 da [[decisoes/0004-contrato-tela-evolucao]]. A observação livre só sai em `detalhe.checkin.observacao`; a rota não chama modelo de linguagem; o log leva só `professor_id` e contagens; `Cache-Control: no-store`. **Fuso do "hoje" (#458):** o `hoje` da caixa, as janelas de 7 e 14 dias, os dias desde o treino sem check-in (`checkin_vencendo`, "há 5 dias") e a mensagem do `detalhe.feedback` são sempre a **data local de `America/Sao_Paulo`** do instante da requisição (`agora_utc` convertido), nunca o dia UTC; o dia vira à meia-noite de Brasília, não às 21h. A data de cada treino segue a regra do fuso da atividade (ADR 0003). Testes: `tests/rotas/test_caixa_do_dia.py` (matriz rota x situação do GET incluída). `tests/rotas/test_caixa_do_dia_fuso.py` fixa o horário às 20h, 23h e 01h locais (texto exato).

## Consentimento pelo atleta e o termo (#501, [[decisoes/0016-login-e-deploy-do-piloto]] item 7)
> Desde a #661, retirar o consentimento (`DELETE`) **apaga o vínculo** em vez de mantê-lo revogado; ver "Desfazer e listas das conexões" abaixo.
Código em `app/rotas/consentimento.py` e `app/servicos/consentimento.py`. Rotas do atleta dono (`atleta_da_sessao`): `GET /atletas/{id}/professores` (vínculos com `nome`, `consentimento` ativo, `termo_versao`, `termo_desatualizado`), `PUT /atletas/{id}/professores/{professor_id}/consentimento` (corpo `{termo_versao}`; `409` se não for a vigente; `404` sem vínculo; só o convite cria vínculo desde a #670) e `DELETE` no mesmo caminho (`204`). `GET /termo-de-consentimento` (qualquer conta com sessão) devolve `{versao, provisorio, texto, escopo}`; a versão de hoje é `termo@2` (#760, texto conferido pela Nina e pelo Caio no PR #785; os vínculos aceitos na `termo@1` valem como sem consentimento até o novo aceite), com `provisorio: true` (até a consulta de LGPD), e o corpo traz também `escopo: {ve[], nao_ve[]}` (#662; texto e listas da nota [[produto/termo-2-texto]], copiados sem reinterpretar). Vínculo aceito na `termo@0-provisorio` fica `termo_desatualizado` até o novo aceite. O aceite grava `consentimento_em` e `termo_versao` juntos, limpa a revogação e acrescenta um `consentimento_evento`; revogar grava `consentimento_revogado_em` e o evento. Repetir o mesmo pedido não grava nada novo, nem evento. Revogar mantém o vínculo, os dados do atleta e o tipo que o professor confirmou; aceitar de novo devolve o histórico todo. Testes: `tests/rotas/test_consentimento.py`. O professor não usa estas rotas.

## Professor: `PUT /professores/{professor_id}/tipos-de-treino` (#425, [[decisoes/0015-caixa-do-dia-do-professor]] item 5)
Corpo: lista de `{atividade_id, tipo_treino}` (1 a 200; `tipo_treino` é um dos cinco ou ausente para confirmar o tipo atual). Resposta `200 {confirmados, corrigidos}`. Entra por `professor_da_rota` e lê só pelo filtro de vínculo e consentimento (`servicos/tipo_professor.py`). **Tudo ou nada**, uma transação. Ordem das recusas: `404` do professor (uniforme) antes de tudo; `422` de forma (vazio, mais de 200, `atividade_id` repetido, tipo fora dos cinco) sem tocar no banco e sem repetir o enviado; `404 atividade_nao_encontrada` (inexistente **ou** fora do filtro, mesmo corpo, sem dizer quais ids); só então `422 atividade_sem_tipo` (multiesporte/troca, ou sem tipo para confirmar).
- **Corrigir** (tipo diferente do atual): grava `tipo_treino`, `tipo_origem = professor`, `tipo_confirmado`, `tipo_confirmado_por`/`_em` e zera `tipo_versao` e `tipo_divergencia` na mesma gravação (o `CHECK tipo_divergencia_origem` exige).
- **Confirmar** (mesmo tipo): só `tipo_confirmado`, `_por` e `_em`; origem, versão e divergência ficam. Repetir não renova `_em`.
- A reimportação do FIT, a reaplicação da semana-padrão e a regra nova não mexem no tipo corrigido; a irmã do mesmo dia não ganha o item do dia. `ORIGENS_PROTEGIDAS` é uma só (`metricas/tipo_treino.py`).
- **Feedback:** `motivos_desatualizado` ganhou o motivo `tipo` (`tipo_hoje` = `tipo_atual(atividade)`; `tipo_visto` nulo não compara); a geração grava `tipo_visto`; o cartão diz "O tipo do treino mudou depois deste feedback. O feedback será refeito.".

## Professor: convites em `/professores/{professor_id}/convites` (#659, [[decisoes/0018-conexoes-professor-atleta-por-convite]] itens 1, 5 e 8)
Passo a passo com professor e atletas sintéticos (gerar, consultar, aceitar, 404 igual, 429, `termo@0` e desfazer): [[produto/meta-15-como-rodar]].
Código em `app/rotas/convites.py` e `app/servicos/convite.py`; testes em `tests/rotas/test_convites_professor.py`. Entra por `professor_da_rota` (404 uniforme); conta de atleta recebe o 404 de sempre.
- `POST` (corpo opcional `{etiqueta}`, até 40 caracteres): `201 {convite_id, codigo, expira_em}`. O `codigo` (`XXXX-XXXX`, 8 caracteres de `23456789ABCDEFGHJKMNPQRSTUVWXYZ`, de `secrets.choice`) **só vem nesta resposta**; o banco guarda o SHA-256 do código normalizado (sem hífen e espaço, maiúsculas), sem pepper. Vale 48 h e uso único. Nunca vai a log, caminho nem query string (teste confere).
- Limites: 20 convites **abertos** (`409 limite_de_convites_abertos`) e 10 **criados na última hora** (`429` com `espere_s`, `espere_texto` e `Retry-After`; cancelar não zera a contagem da hora). Os dois são por professor.
- `GET`: lista com `convite_id`, `estado` (`aberto`, `usado`, `cancelado`, `vencido`, derivado das colunas), `criado_em`, `expira_em`, `expira_texto` (pronto, horário de São Paulo: "Vale até 30/11, 14:20", "Venceu em ..." nos vencidos, nulo nos outros; o `POST` também o traz) e `etiqueta` (só nos abertos). Nunca traz o código. `?estado=aberto` filtra.
- `DELETE /{convite_id}`: cancela convite aberto (`204`, grava `cancelado_em` e apaga a etiqueta). Convite de outro professor ou inexistente: o mesmo `404 convite_inexistente`; convite que não está aberto: `409 convite_nao_aberto`.
- `hash_do_codigo` e `normalizar` (em `servicos/convite.py`) são a função única para o aceite do atleta. A limpeza da etiqueta de convite vencido fica para o comando de limpeza (a lista já a omite).

## Atleta: consulta e aceite do código de convite (#660, [[decisoes/0018-conexoes-professor-atleta-por-convite]] itens 2 e 5)
Código em `app/rotas/conexoes.py` e `app/servicos/conexao.py`; testes em `tests/rotas/test_conexoes_convite.py`. Entram por `atleta_da_sessao` (atleta de outro ou conta de professor: o 404 `atleta não encontrado` de sempre). O `atleta_id` vem da sessão.
- `POST /atletas/{id}/convites/consulta` `{codigo}`: `200 {professor: {nome}, termo: {versao, provisorio, texto, escopo: {ve[], nao_ve[]}}}`. Não cria nem consome nada. O `escopo` vem de `TERMO_ESCOPO`, a mesma constante e versão do `GET /termo-de-consentimento` (`termo@1`, #662).
- `POST /atletas/{id}/conexoes` `{codigo, termo_versao}`: `201 {professor_id, nome, consentimento_em, termo_versao}`. **Uma transação**: `UPDATE` condicional do convite (`usado_em IS NULL AND cancelado_em IS NULL AND expira_em > agora`; só uma linha muda, então dois aceites do mesmo código ao mesmo tempo têm um só vencedor), vínculo criado (ou preenchido, se o operador já tinha criado um sem consentimento ou o termo é antigo) com `consentimento_em`, `termo_versao`, `convite_id`, e o evento `aceito` com `convite_id`. A etiqueta é apagada.
- **Formato dos erros** (o app lê `detail[0].type`): `{"detail": [{"loc": ["body","codigo"], "msg": "...", "type": "<codigo>"}]}` para `404 convite_invalido`, `409 ja_conectado` (consentimento ativo com esse professor; **não gasta** o código) e `409 termo_desatualizado` (não gasta o código; refazer a consulta). O `404 convite_invalido` é o mesmo, byte a byte, para código inexistente, vencido, usado, cancelado, de professor sem conta ativa ou perdido numa corrida. `429`: `{detail: "muitas tentativas", espere_s, espere_texto}` mais `Retry-After`.
- **Ordem:** `401`, `404` do papel, `422`, `429`, `404 convite_invalido`, `409 ja_conectado`, `409 termo_desatualizado`.
- **Força bruta:** só as falhas (`convite_invalido`) vão a `tentativa_convite`, por **conta** da sessão. Com 5 falhas em 15 minutos a consulta e o aceite dão `429` **antes** de olhar o código, mesmo com o certo; os dois somam na mesma janela. O 409 e o sucesso não contam.
- O código nunca vai a log, caminho nem query string (testes conferem). Convites do professor: `expira_texto` pronto no `POST` e no `GET` (ver acima).

## Desfazer e listas das conexões (#661, [[decisoes/0018-conexoes-professor-atleta-por-convite]] itens 3 e 8)
Código em `app/servicos/conexoes_vivas.py`, `app/rotas/alunos.py`, `app/rotas/conexoes.py` e `app/rotas/consentimento.py`; testes em `tests/rotas/test_desfazer_e_listas.py`. **Isto muda o parágrafo do #501 acima:** retirar o consentimento não mantém mais o vínculo; **apaga a linha**, e reconectar é com código novo (#660).
- **Desfazer, pelos dois lados, sem aviso ao outro.** Atleta: `DELETE /atletas/{id}/conexoes/{professor_id}` (`204`; o `DELETE .../professores/{professor_id}/consentimento` é o apelido, mesmo efeito). Professor: `DELETE /professores/{id}/alunos/{atleta_id}` (`204`). Na mesma transação: apaga o vínculo, acrescenta o `consentimento_evento` (`revogado` pelo atleta, `desfeito_pelo_professor` pelo professor, com `termo_versao` e `convite_id` do vínculo) e apaga as conversas do chat do professor sobre o aluno (`conversa` com `dono_papel = professor` e `atleta_id` do aluno, e as mensagens; a tabela já existe). Só o evento guarda quem desfez. Os dados do atleta e o tipo que o professor confirmou ficam.
- **404:** sem conexão, `404` (atleta: `vínculo não encontrado`; professor: o `404 atleta_nao_encontrado` uniforme, igual para aluno inexistente, de outro professor ou sem aceite). Repetir dá `404`. Vínculo antigo do operador ainda sem aceite (o comando `vincular` saiu na #670, ficam só os que já existiam): o atleta o desfaz sem evento (nada foi consentido); o professor não o enxerga.
- **`GET /professores/{id}/alunos`:** lista **direta** (sem envelope), ordenada por nome, só pelo filtro único (`atletas_do_professor`). Cada item: `atleta_id`, `nome`, `conectado_desde` (o `consentimento_em`), `conectado_texto` (pronto: "Conectado desde 10/11/26", data local) e `ultimo_treino_texto`, **sempre preenchido**: "Último treino: qua, 25/11" (data local do treino) ou "Sem treino em 14 dias" (último treino com 14 dias ou mais, ou nenhum). Sem rotas de leitura do aluno (ficha, treinos): Meta 16.
- **`GET /atletas/{id}/professores`:** só as conexões que existem (as desfeitas não têm mais linha), em ordem de nome, cada uma com `conectado_texto` ("Conectado desde 10/11/26"; nulo se não `ativo`) e `estado` (`ativo`, `aguardando` = vínculo antigo do operador sem aceite, `termo_desatualizado`, `revogado` = linha legada de antes do desfazer apagar), mais a linha `seu_professor` pronta: `{texto, rotulo_falado, quantidade, acao}`. `texto` curto (cabe em 390 pt, #691): "Carlos vê seus treinos" (1), "Carlos e mais N veem seus treinos" (2 ou mais), "Tem um código do professor?" (sem conexão ativa, com `acao` "Digitar"); `rotulo_falado` **completo**, com todos os nomes: "Carlos Exemplo vê seus treinos e check-ins. Abre suas conexões.", "... veem seus treinos e check-ins. Abre suas conexões." e "Tem um código do seu professor? Digitar o código.". Só conexões `ativo` contam; o app não monta frase.
- **Exclusão da conta:** `exclusao.py` já apaga os `convite` usados pelo atleta, as `tentativa_convite` (pela conta) e os eventos; o teste que percorre as tabelas com `atleta_id` cobre as duas tabelas novas.

## Ficha do aluno: rotas de leitura do professor (#704, [[decisoes/0018-conexoes-professor-atleta-por-convite]] item 6)
Código em `app/rotas/ficha.py`; testes em `tests/rotas/test_ficha_professor.py`. Todas `GET`, sob `/professores/{professor_id}/alunos/{atleta_id}/...`: `resumo`, `treinos`, `treinos/{atividade_id}` e `semana-padrao`. O professor vale pela sessão e o aluno pelo filtro único (`atleta_visivel`): aluno inexistente, de outro professor, sem consentimento, na `termo@0` ou desfeito dá o mesmo `404` `atleta_nao_encontrado`. Reusam os serviços e os corpos do atleta (mesmos textos de dado). **Sem** Evolução e **sem** conversas do atleta: não há rota para elas. Os textos prontos saem em forma **neutra** para o professor (`servicos/texto_professor.py`, #723: "o normal do aluno", "O aluno registrou dor neste treino."), sem mudar os do atleta nem os números. Contrato completo no adendo 21 da ADR 0004; textos novos com tamanho máximo conferido em teste. Corrigir o tipo segue em `PUT .../tipos-de-treino`.

## Check-in sem prazo (#727, [[decisoes/0012-check-in-pos-treino]] adendo 1)
O prazo de 7 dias para criar o check-in acabou (decisão do Angelo, 30/11): `PUT .../checkin` aceita treino de qualquer idade (sem `fora_do_prazo`), `checkin_aberto` é `true` em todo treino elegível e `PRAZO_DIAS` virou a janela **recente** do Início (`recente`, `checkin_tardio`, `registrado_tardio` em `servicos/checkin.py`). `GET .../checkins/pendentes` tem `dias` até 3650, `limite` e `antes_de`; `GET .../atividades` traz `sem_checkin_total` e `sem_checkin_texto`; o treino e a pendente trazem `checkin_tardio` e `checkin_tardio_texto`; o `CheckinOut` traz `tardio`. A carga pela PSE é calculada na leitura e não entra na série CTL/ATL; o feedback do check-in tardio é gerado como o dos outros e nada já gerado é refeito. A caixa do professor passa a `atencao@3` (texto do `checkin_vencendo` sem "prazo"). Contrato no adendo 22 da ADR 0004; testes em `test_checkin.py`, `test_checkin_get_pendentes.py`, `test_lista_atividades.py` e `test_atividade_feedback.py`.

## Verificação da Meta 16 (#710)
O guia [[produto/meta-16-como-rodar]] rodou a ficha, os textos neutros, o `404` único, o chat do professor e o check-in antigo sobre um Postgres próprio e o provedor falso (30/11, `main` em `4854dfc`). Dois pontos que o guia mostrou e que ficam aqui:
- **Logs sem par (#725):** o aceite do convite, o desfazer (pelos dois lados) e o consentimento logam só `conta=<id>` (ex.: "aluno desfeito pelo professor: conta=1"); nenhuma linha traz `professor=` e `atleta=` juntos. O log INFO não sai com o `uvicorn` padrão; o teste `tests/rotas/test_logs_sem_par.py` cobre.
- **Dois `404` de professor:** o aluno que não é dele (inexistente, de outro, sem consentimento ou desfeito) dá `atleta_nao_encontrado`; o `professor_id` da URL diferente do da sessão dá `professor_inexistente`. A cota do chat do professor (20 por hora) é da **conta**, vale para todos os alunos dele e não gasta a do atleta.

## Feedback do professor por treino e rascunho da IA (#754, [[decisoes/0019-feedback-escrito-pelo-professor]], adendo 25 da [[decisoes/0004-contrato-tela-evolucao]])
Código em `app/rotas/feedback_professor.py`, `app/servicos/feedback_professor.py`, `app/servicos/rascunho.py` e `app/servicos/uso_ia.py`; testes em `tests/rotas/test_feedback_professor.py` e `tests/servicos/test_rascunho_pedido.py` (este liga a montagem do pedido ao oráculo, [[metricas/feedback-professor-oraculo]]). Rotas sob `/professores/{professor_id}/alunos/{atleta_id}/feedbacks`, com o professor da sessão e o aluno pelo `atleta_visivel` (o `404` uniforme); treino de outro aluno dá `404` "atividade não encontrada". Todas respondem `Cache-Control: no-store`.

| Rota | `operationId` | O que faz |
|---|---|---|
| `GET ?escopo=treino&atividade_id=` | `feedbackDoAluno` | a tela de escrever: `alvo_texto`, `aviso_nomes`, `limite_caracteres` (700), `rascunho_disponivel`, `sem_exemplos_texto` e o `feedback_professor` (lista, 0 ou 1) |
| `PUT` (corpo: alvo e `texto`) | `enviarFeedbackDoAluno` | envia ou edita (treino, semana ou quinzena); apara as pontas, quebra de linha conta 1. Mesmo texto não muda `editado_em`; `enviado_em` nunca muda. `422` `alvo_invalido`, `periodo_invalido`, `texto_vazio` ou `texto_longo` |
| `DELETE ?escopo=treino&atividade_id=` ou `?escopo=semana\|quinzena&periodo_inicio=` | `apagarFeedbackDoAluno` | `204`, também sem texto |
| `POST /rascunho` (corpo: alvo) | `gerarRascunhoDoAluno` | `{texto, mensagem, motivo, sem_exemplos_texto}`; `429` na 11ª vez em uma hora |

- **Rascunho sem texto:** responde `200` com `texto` nulo, uma frase pronta em `mensagem` e o código em `motivo` (`texto_reprovado`, `pedido_grande_demais`, `limite_de_chamadas`, `provedor_erro`, `provedor_tempo_limite` ou `provedor_nao_configurado`).
- **`multiesporte_pai` e `troca`:** escreve, edita e apaga; `rascunho_disponivel = false` e o rascunho dá `422 atividade_sem_rascunho`.
- **Semana e quinzena (#819, Meta 18):** `PUT` e `DELETE` com `escopo` `semana` ou `quinzena` e `periodo_inicio` (a segunda), sem `atividade_id`. O `GET` e o rascunho de período ainda dão `422 alvo_invalido` (#820 e #823); `periodos`, `periodos_enviados` e `resumo_periodo` seguem vazios no treino.
  - Limite de **1.000** caracteres (700 no treino). Ordem das checagens: vínculo e consentimento (o `404` uniforme), `alvo_invalido`, `periodo_invalido`, `texto_vazio`, `texto_longo`. O `422` nunca repete o texto nem a data enviados.
  - `periodo_invalido`: não começa na segunda, ainda em curso (`domingo >= hoje` do aluno), ou, **só no primeiro texto**, fora das últimas 12 semanas (`servicos/periodo.py`). Editar e apagar texto que já existe não têm prazo; apagado um texto fora da janela, não se escreve outro no lugar. Em curso nunca passa, nem no `DELETE`.
  - Mesma idempotência do treino: mesmo texto não muda `editado_em`; `DELETE` repetido ou sem texto dá `204`. Semana e quinzena do mesmo `periodo_inicio` são textos separados. Texto de outro professor não conta nem abre a janela.
  - `servicos/feedback_professor.periodos_enviados(session, professor_id, atleta_id, escopo)`: as segundas dos períodos do escopo com texto **deste professor** para o aluno, de qualquer idade, o mais recente primeiro, sem paginação (`[]` no treino). É o que a #820 usa para montar `periodos_enviados[]` (com `periodo_texto`); reconectado e com o aceite valendo, os antigos voltam, porque o texto nunca é apagado ao desconectar.
  - Log: só `conta`; nunca texto, aluno, professor ou data. Testes: `tests/rotas/test_feedback_professor_periodo.py`.
- **`feedback_ia` nessa tela:** só o que o aluno já pediu e continua `pronto` e em dia, com o rodapé do professor; senão `null` (a mesma regra da ficha e da caixa do dia, na seção do feedback da IA).
- **Limite:** 10 por hora por conta do professor, por `uso_ia.reservar` (o mesmo do botão da IA, que trava a linha da conta no Postgres para pedidos simultâneos não passarem). A reserva vem antes da primeira chamada; `429` com `detail`, `espere_s`, `espere_texto` e `Retry-After`. Sem provedor ou com `pedido_grande_demais` nada chama o provedor: não conta e não dá `429`.
- **Rascunho:** [[modulos/camada-llm]] (pedido e tetos) e [[metricas/checagens-rascunho]] (o que reprova). Nada é gravado além de uma linha em `uso_ia` (um uso por toque que chama o provedor). Se a conexão acaba durante a chamada, a resposta é descartada (`404`). Exemplos e acesso são conferidos de novo antes da segunda tentativa.
- **Logs:** só `conta`, código do motivo, número de chamadas e de exemplos e a duração; nunca professor e aluno juntos, nem texto.
- **Guia rodado:** [[produto/meta-17-como-rodar]] (14/12, Postgres próprio, provedor falso, sem rede): escrever, editar e apagar; o aviso de nomes; o rascunho e o `429` na 11ª; os 10 exemplos (7 depois de desconectar um aluno, e o texto antigo não volta ao reconectar); o botão da IA com professor, sem professor e sem check-in; o `termo@2`. Os resumos semanal e quinzenal não entram (Meta 18).

## Período fechado dos resumos (#814, Meta 18, [[decisoes/0019-feedback-escrito-pelo-professor]] item 6, adendo 25 da [[decisoes/0004-contrato-tela-evolucao]])
Código em `app/servicos/periodo.py`; testes em `tests/test_periodo.py` (casos E01 a E08 e R04 a R06 do `resumos.json`). Funções puras, sem banco, rede, IA nem relógio: o "hoje" é argumento (`hoje_do_atleta`, ADR 0003). Ainda não há rota; as da #819, #820 e #818 usam este módulo.
- **Semana** de segunda a domingo, `fechada` quando `domingo < hoje`. **Quinzena** = duas semanas fechadas, chave = segunda da primeira. **Janela:** a 12ª segunda para trás a partir da semana em curso (hoje 15/03/2030 -> 17/12/2029); a quinzena só vale com as duas semanas dentro.
- `estado_do_periodo` devolve `fechada`, `em_curso`, `fora_da_janela` ou `chave_invalida` (a chave que não é segunda vence as outras). `periodos_fechados(escopo, hoje)` é a lista de `periodos[]` (12 semanas ou 11 quinzenas, a mais recente primeiro) e `ultimo_periodo_fechado` o do `GET` sem `periodo_inicio`.
- **Filtro de atividades:** `semanas_do_periodo` dá as datas locais de início e fim; `atividade_no_periodo` compara `fuso.data_local(inicio, fuso_min)` da própria atividade, então a troca do horário de verão não desloca treino de semana.
- `periodo_texto` e `alvo_texto`: "Semana de 17/11 a 23/11", "Quinzena de 10/11 a 23/11"; com o ano ("17/11/25") quando alguma data do período não é do ano de `hoje` (formato proposto, a Lia confere na #773 e só as constantes mudam). No máximo 31 caracteres.
- **`treino` e escopo desconhecido:** `periodos_fechados` devolve `[]` (o `periodos[] = []` do treino), `ultimo_periodo_fechado` devolve `None`, e as funções que precisam das semanas (`estado_do_periodo`, `semanas_do_periodo`, `validar_periodo`) levantam `alvo_invalido` em vez de `KeyError` (nunca `500`).
- **Erros:** `validar_periodo` levanta `ErroDePeriodo` com `type` `periodo_invalido` (não começa na segunda, em curso, fora da janela; `permitir_fora_da_janela` é para o `GET` do professor com texto guardado) e `validar_alvo` com `alvo_invalido` (alvo incompleto ou misturado). A mensagem não repete o que foi enviado.

## Contrato da tela de evolução (Meta 2)
O contrato que o app consome está em [[decisoes/0004-contrato-tela-evolucao]], com a lista "antes e depois".
Já valem aqui (#64): D2 a D11 (erro `404` declarado, `versao_calculo` fixa mais `reclassificacao_pendente`, `Unidades`
obrigatória, 1 casa decimal, `pace` do tiro, distância `null`, `inicio` > `fim` com `422`, `operationId`, `metrica`
literal). O cliente gerado (#68) está em [[modulos/api-client]]: depois de mudar o schema ou a resposta, regere com
`uv run python services/api/scripts/exportar_openapi.py` e `cd packages/api-client && npm run gerar`; o teste
`services/api/tests/test_contrato_cliente.py` falha enquanto estiver desatualizado.

## Depende de
- [[modulos/banco]] (Postgres 16 via [[modulos/infra]]).

## Como testar
`uv run pytest -q` na raiz. Roda em SQLite local e em Postgres no CI. Chat: `tests/chat/`, `tests/rotas/test_chat*.py` e `tests/llm/test_conversar.py` (429 testes, sem rede); passo a passo com banco e contas em [[produto/meta-14-como-rodar]]. Com `LLM_PROVIDER=falso` no ambiente o chat responde sempre `erro` (`provedor_erro`): o provedor falso só responde ao chat com o roteiro dos testes.

## Pendências
- Contrato da Meta 2 em [[decisoes/0004-contrato-tela-evolucao]]; cliente TypeScript em [[modulos/api-client]]. Ver [[produto/roadmap]].
- Passo a passo para reproduzir a Meta 1: [[produto/meta-1-como-reproduzir]].
- Cada métrica nova ganha nota em [[metricas/]].
