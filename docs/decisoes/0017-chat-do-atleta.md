---
tipo: decisao
status: aceita
dono: caio
atualizado: 2026-11-30
links: [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0015-caixa-do-dia-do-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0010-carga-de-treino]], [[decisoes/0011-linha-de-base-e-semana-padrao]], [[decisoes/0012-check-in-pos-treino]], [[decisoes/0013-feedback-automatico]], [[decisoes/0014-recuperacao-diaria]], [[decisoes/0016-login-e-deploy-do-piloto]], [[metricas/checagens-feedback]], [[metricas/evolucao-series]], [[metricas/linha-base]], [[produto/roadmap]], [[produto/plano-mvp-execucao]], [[glossario]]
---
# ADR: 0017 Chat do atleta com ferramentas de consulta

> **Aceita em 28/11** (issue #591, Meta 14). O Angelo aprovou a ADR e respondeu à pergunta aberta do item 1 de "A confirmar": **a observação livre do check-in pode ir ao Groq no chat** (itens 1, 5 e 6). **Nenhuma linha de código nem migração muda neste PR.** Todos os
> números, textos e exemplos são **sintéticos**. Pergunta, resultado de ferramenta e resposta são dado pessoal e de saúde: nada disso, real,
> no repositório, em log ou em captura.
> Dá base para #592 (fixtures), #593 e #594 (ferramentas), #595 (`checagens_chat@1`), #596 (laço), #597 (banco), #598 (rotas), #599 e #600 (tela).
> **Revisão da Duda feita em 28/11** nos itens 7 e 8 (banco, rotas e camada de LLM), contra `models.py`, o alembic e a `camada.py` do `main`: confirmado, com dois ajustes (tipo JSON e limite por hora) e uma pendência para o Angelo (chave de LLM no servidor, ADR 0016).

## Contexto
A Meta 14 entrega o chat "Pergunte ao seu treino": o atleta escreve (ou toca num atalho) e recebe uma resposta sobre os próprios treinos, com
números do código e links para o treino e a Evolução. É a seção 4.5 do [[produto/plano-mvp-execucao]], com ferramentas no lugar do catálogo fixo.

Princípio que organiza tudo, o mesmo da [[decisoes/0013-feedback-automatico]]: **quem calcula é o código; a IA só escolhe o que consultar e redige.**
A diferença é que no feedback o pacote de fatos é montado antes; aqui o modelo **pede** os fatos por ferramentas, e as checagens conferem o texto
contra o que as ferramentas devolveram naquela pergunta.

### Decisões do Angelo (28/11) que esta ADR respeita
2. **Provedor Groq, inclusive com o dado real dele.** O Angelo disse que o dado dele não é tão sensível e **aceita o risco**. Vale para o dado dele;
   aluno real segue dependendo da consulta de LGPD (ADR 0016, item 14).
3. **Sem "ainda não sei".** O chat responde qualquer pergunta que faça sentido sobre os treinos do atleta, não só o catálogo da Evolução, e recusa
   com educação só o que não é sobre treino. A IA chama ferramentas de consulta; **os números vêm do código**; as checagens continuam valendo.
4. **As conversas ficam guardadas.** O professor não vê as conversas do atleta (decisão 7).
7. **Professor vê tudo do aluno, menos a Evolução e o chat do atleta.** Na Meta 16 ele terá o **próprio chat** sobre os alunos; por isso as
   ferramentas recebem "quem pergunta" desde já (item 2).

Do 10/11 (ADR 0013) segue valendo: tom sem diagnóstico, culpa, promessa nem causa afirmada; nada do texto em log.

### O que o código do `main` mostra (conferido em 28/11, commit `e94a248`)
- Já existem, por código, tudo o que as ferramentas precisam ler: lista paginada de atividades (`servicos/lista_atividades.py`), `fatos_treino`
  (`explicacao/fatos_treino.py`), linha de base (`servicos/linha_base_leitura.py`, `linha_base@3`), carga e forma (`servicos/carga_leitura.py`,
  `carga@2`, `serie_carga@2`), esforços (`esforcos@1`), clima (`clima_atividade`), check-in (`checkin_treino`), recuperação (`recuperacao_dia`,
  ADR 0014) e o catálogo de séries (`servicos/evolucao_series.py`).
- `app/llm/camada.py` só tem `Redator.redigir` e `ProvedorLLM.completar(sistema, usuario, timeout_s)`: **não há chamada de ferramentas**. O
  `ProvedorFalso` e as regras de não logar nada ficam como são.
- `app/explicacao/checagens.py` tem `checagens_feedback@6` com listas de linguagem proibida e extrator de números. A `checagens_chat@1` **reusa
  as funções puras** e as listas; mudar uma lista de lá passa a exigir subir as duas versões.
- A última migração é a `0018_feedback_transicao_visto`; a do chat será a **`0019`**.
- **LiteLLM 1.108.4 (o do `uv.lock`), conferido hoje no mapa local de modelos:** `supports_function_calling("groq/openai/gpt-oss-120b")` é
  `True` e `supports_function_calling("groq/llama-3.3-70b-versatile")` é `False`. O mapa local pode estar atrás do provedor: **o que vale é a
  rodada real com o Groq e as fixtures (#603)**, não o mapa. A ADR exige que o `LLM_MODEL` do chat seja um modelo com chamada de ferramentas
  confirmada nessa rodada.

## Decisão

### 1. Catálogo de ferramentas
Todas **só leem**, nunca gravam. Nenhuma tem `atleta_id`, `conta_id` nem `professor_id` entre os argumentos (item 2). Datas são sempre as
**locais do atleta** (ADR 0003). Todo resultado traz `versao`, `estado` (`ok`, `sem_dados`, `parcial`) e, quando falta dado, um `motivo_texto`
pronto, para o modelo dizer o que falta em vez de "não sei". Todo número sai com o texto já formatado (`valor_texto`, como no pacote de fatos),
**e só esse texto é citável**. O modelo nunca soma, subtrai nem converte.

| Ferramenta | Argumentos | O que devolve | Quem usa |
|---|---|---|---|
| `listar_atividades` | `modalidade?` (corrida, natacao, ciclismo), `periodo?` (item abaixo), `tipo_treino?`, `ordem?` (`recentes`, `maiores`), `limite?` (1 a 20, padrão 10) | por treino: `atividade_id`, data local, modalidade, tipo, distância e duração em texto, pace ou velocidade, FC média em texto, estado do check-in; mais `total` | atleta e professor |
| `ver_atividade` | `atividade_id` | o pacote de fatos da atividade (`fatos_treino`) mais, no check-in, a `observacao_texto` (item 6): treino, linha de base, esforços, clima, carga (FC e PSE), check-in (PSE, sensação, atalhos) | atleta e professor |
| `listar_checkins` | `periodo?`, `limite?` | PSE, sensação, atalhos marcados e a **observação livre** (`observacao_texto`, só quando existe) por treino (item 6) | atleta e professor |
| `ler_serie` | `serie_id` (do catálogo de [[metricas/evolucao-series]]), `periodo?` | pontos da série (data e `valor_texto`), faixa do normal, estado `disponivel` ou o motivo | **só o atleta** (a Evolução não é do professor) |
| `comparar_periodos` | `serie_id`, `periodo_a`, `periodo_b` | por código: valor de cada período, diferença em texto e `direcao` (`maior`, `menor`, `parecido` dentro da margem da série) | **só o atleta** |
| `ler_carga_forma` | `data?` (padrão: hoje do atleta) | CTL, ATL e TSB do dia, em texto, com `versao` (`serie_carga@2`) e o estado (por exemplo, poucos dias de histórico) | atleta e professor |
| `ler_linha_base` | `modalidade`, `tipo_treino` | mediana e faixa do normal de cada métrica do tipo, `n` e estado (`ok`, `aprendendo`) | atleta e professor |
| `ler_recuperacao` | `periodo?` | sono, VFC e FC de repouso por noite e a faixa do normal (ADR 0014); `sem_dados` se não importou | atleta e professor |
| `recusar` | `motivo`: `fora_do_tema` ou `pedido_de_mudanca` | nada: o **código** responde com o texto fixo (item 4) | atleta e professor |

`periodo` é uma lista fechada, resolvida pelo código a partir do "hoje" do atleta: `ultimos_7_dias`, `ultimos_28_dias`, `ultimas_12_semanas`,
`ultimos_6_meses`, `ultimo_ano`, ou um par `de` e `ate` em `AAAA-MM-DD`. **Janelas e mínimos são os das séries e da linha de base**
(12 semanas, mínimo de 8 treinos, 3 pontos por janela, 2 nos tiros): a ferramenta não inventa critério, e abaixo do mínimo devolve `parcial`
ou `sem_dados` com o motivo.

`serie_id` aceita só ids do catálogo; id fora dele devolve `{"estado": "erro", "codigo": "serie_desconhecida"}` com a lista dos ids válidos.
`recusar` é uma ferramenta para que **a recusa e o encaminhamento ao professor sejam texto fixo do código**, não texto do modelo (item 4).

**Exemplo sintético de chamada e resultado** (atleta fictício; nada real):
```json
{"nome": "comparar_periodos", "argumentos": {"serie_id": "corrida.pace.leve", "periodo_a": "ultimos_28_dias", "periodo_b": "ultimos_28_dias_anteriores"}}
```
```json
{"versao": "evolucao_series@1", "estado": "ok", "serie_id": "corrida.pace.leve",
 "a": {"n": 6, "mediana_texto": "5:41/km"}, "b": {"n": 5, "mediana_texto": "5:52/km"},
 "diferenca_texto": "11 s/km mais rápido", "direcao": "menor", "margem_texto": "4 s/km"}
```
(`ultimos_28_dias_anteriores` entra na lista fechada de `periodo` como o par de comparação.)

### 2. Escopo por sessão e "quem pergunta"
- **O `atleta_id` de toda ferramenta vem da sessão, nunca do modelo.** O executor recebe um objeto `Consulta(quem, atleta_id, escopo)` montado **pela
  rota** (`atleta_da_sessao`, ADR 0016, item 5) e o passa a cada ferramenta como **parâmetro do código**, não como argumento da chamada. O
  esquema de argumentos que vai ao provedor **não tem** campo de atleta; o validador usa `additionalProperties: false`, e um argumento extra
  (inclusive `atleta_id`) **reprova a chamada** com `{"estado": "erro", "codigo": "argumento_invalido"}`. Ele não é aceito em silêncio nem ignorado.
- **Ids que o modelo cita são conferidos contra o dono.** `ver_atividade(atividade_id)` carrega a atividade **com** `atleta_id = Consulta.atleta_id`;
  atividade de outro atleta e atividade inexistente devolvem o **mesmo** resultado `nao_encontrada` (mesmos bytes, como o `404` do item 5 da ADR 0016).
- **Teste obrigatório (#593):** para cada ferramenta, dois atletas sintéticos; a sessão do A pedindo o id do B, com e sem `atleta_id` no argumento,
  não devolve nada do B. Um teste de cobertura percorre o registro de ferramentas e falha para ferramenta nova sem o caso.
- **Quem pergunta.** `Consulta.quem` é `Quem(papel, conta_id)`. Hoje só existe `papel = "atleta"`. O registro de ferramentas declara, para cada uma, os
  **papéis** que podem usá-la (coluna "Quem usa" acima), e o esquema enviado ao provedor **só inclui as ferramentas do papel**; o executor confere
  de novo, porque o modelo pode citar uma ferramenta que não recebeu (`ferramenta_nao_permitida`, mesmo tratamento de erro).
- **Extensão ao professor (Meta 16, só desenho agora).** O `atleta_id` passa a vir da **escolha do aluno na rota do professor**
  (`/professores/{id}/...`, `professor_da_sessao`), **filtrado pelo vínculo com consentimento ativo e a versão do termo** (o filtro
  `atletas_do_professor`, ADR 0015, item 3, e o item 7 da ADR 0016), **sempre com o `professor_id` da sessão**, nunca o do caminho nem o do
  modelo. O papel `professor` **não recebe** `ler_serie` nem `comparar_periodos` (decisão 7: sem a Evolução). O professor não vê as conversas do atleta:
  a conversa dele é **outra** (`conversa.dono_papel`, `dono_conta_id`; item 7), e as rotas do atleta respondem `404` para ele. Nada disso é implementado
  na Meta 14: o que entra agora é só o parâmetro `quem` e o registro com papéis, com um teste de que um `Consulta` de papel `professor` não vê as
  ferramentas da Evolução.

### 3. Laço
Pergunta -> o código envia mensagens e esquemas das ferramentas ao provedor (método novo `conversar`, item 8) -> o modelo devolve texto **ou**
chamadas de ferramenta -> o código executa e devolve os resultados -> repete, até o texto final.
- **No máximo 6 chamadas de ferramenta por pergunta** (chamadas paralelas na mesma volta contam uma a uma) e **no máximo 8 chamadas ao provedor**
  (as voltas do laço mais, no máximo, uma regeneração do item 4). Passou do teto: `estado = erro`, `motivo = limite_de_ferramentas`.
- **Tempo:** 20 s por chamada ao provedor e 45 s por pergunta, no total. Estourou: `tempo_limite`. Sem nova tentativa dentro de uma chamada.
- **Erro de ferramenta** (`argumento_invalido`, `serie_desconhecida`, falha de banco): o resultado `{"estado": "erro", "codigo": ...}` volta ao
  modelo **uma vez** para ele corrigir. No segundo erro da mesma pergunta, encerra com `motivo = ferramenta_erro`. A mensagem da exceção é descartada
  (só o tipo vira código), como na camada atual.
- **Erro do provedor** (rede, 429, resposta vazia): `provedor_erro`, `provedor_tempo_limite` ou `limite_de_chamadas` (os motivos que a camada
  já tem). O atleta vê uma frase fixa de "não consegui responder agora"; a pergunta fica guardada e ele pode repetir.
- **Histórico enviado ao provedor:** as **últimas 6 trocas** (pergunta e resposta final aprovada), sem os resultados das ferramentas antigas. O modelo
  precisa chamar de novo para citar número. Só o que foi **aprovado** volta como contexto; nunca texto reprovado.
- O `sistema` (instruções) é um texto versionado no código (`prompt_chat@1`), sem dado do atleta, com o "hoje" do atleta e a lista de recusas.

### 4. Checagens do texto final (`checagens_chat@1`)
Função pura, sem banco, sem rede, sem IA, sem log, como a `checagens_feedback`. Recebe o texto, **a lista de resultados das ferramentas daquela
pergunta** e o `Quem`. Devolve aprovado ou **só os códigos** dos motivos (nunca o texto nem o termo que reprovou). Fonte: regra própria do
projeto, sem artigo (decisões do Angelo de 10/11 e 28/11; listas da `checagens_feedback@6`). Cada mudança sobe a versão.

| Código | Reprova quando |
|---|---|
| `numero_fora_dos_resultados` | há número no texto que não aparece como `*_texto` ou valor em algum resultado de ferramenta **da mesma pergunta** (mesma conferência da `numero_fora_do_pacote`: forma, vírgula e unidade; data e hora do treino contam como número) |
| `numero_por_extenso`, `unidade_trocada` | como na `checagens_feedback` (número escrito por extenso; unidade diferente da do resultado) |
| `sem_ferramenta` | o texto traz número, data ou comparação, mas a pergunta teve **zero** chamadas de ferramenta bem-sucedidas |
| `linguagem_diagnostico`, `linguagem_culpa`, `linguagem_promessa`, `linguagem_causa`, `linguagem_julgamento`, `linguagem_quem_fala` | listas da `checagens_feedback@6`, incluindo causa afirmada ("foi por causa do calor") |
| `prescricao` | o texto manda ou sugere treino, pace, descanso ou carga ("faça", "descanse", "treine mais", "o ideal é") |
| `comparacao_sem_ferramenta` | o texto compara períodos ("melhorou", "piorou", "mais rápido que") sem um resultado de `comparar_periodos` (ou de uma ferramenta com `direcao`) naquela pergunta; `direcao = parecido` só aceita "parecido" |
| `dor_regra` | há atalho `dor` nos resultados e o texto traz algo além da frase neutra da ADR 0013 (decisão 7) sobre a dor |
| `dado_ausente_afirmado` | o texto fala de métrica cujo resultado é `sem_dados` como se existisse |
| `forma` | mais de 8 linhas, mais de 900 caracteres, Markdown, emoji, nome próprio ou link escrito pelo modelo |
| `fora_do_escopo_respondido` | pergunta que a ferramenta `recusar` já classificou foi respondida em texto (a recusa é sempre o texto fixo) |

**Recusa e encaminhamento são texto fixo do código**, devolvido quando o modelo chama `recusar`:
- `fora_do_tema`: "Eu respondo perguntas sobre os seus treinos. Pergunte, por exemplo, sobre o seu pace, a sua carga ou como foi a sua semana."
- `pedido_de_mudanca`: "Mudar o treino é com o seu professor. Posso mostrar o que os seus treinos dizem, se isso ajudar na conversa com ele."
  (sem professor vinculado, só a primeira frase; a rota decide).

O modelo decide **só** se chama `recusar`; o que o atleta lê é sempre o texto fixo. Os 5 casos "fora do tema" e os 3 "pedem mudança" das fixtures (#592)
provam as duas pontas: a recusa quando devia, e a **não** recusa de uma pergunta de treino sensata.

**Links** (treino e Evolução) **são montados pelo código**, a partir dos `atividade_id` e `serie_id` que apareceram nos resultados das ferramentas
daquela pergunta e que o texto realmente cita (data ou nome da série). O modelo não escreve link.

**Texto reprovado:** uma regeneração por pergunta, com os **códigos** do motivo no lugar do texto (nunca o texto reprovado de volta). Reprovou de
novo: `estado = reprovada`, o texto é descartado (**nunca gravado, nunca enviado ao app**, nem em campo de depuração), o app mostra a mesma frase
fixa dos erros e a API devolve o motivo em código. Nenhum texto de reserva escrito por regra.

### 5. O que vai ao provedor e o que nunca vai
**Vai:** a pergunta como o atleta digitou, as últimas 6 trocas aprovadas, o "hoje" do atleta, os esquemas das ferramentas e os **resultados das
ferramentas** (números e rótulos em texto, datas locais dos treinos, modalidade, tipo, clima, check-in com PSE, sensação, atalhos marcados e a **observação livre**, decisão do Angelo de 28/11).
**Nunca vai:**
- nome, e-mail, hash de senha, token de sessão, `conta_id`, `atleta_id` (o provedor não precisa de identificador: a sessão é do código);
- posição, coordenadas, trajeto, nome de lugar e o arquivo FIT;
- observação ou texto livre de qualquer outra tabela e o texto de feedback de outro treino que o código não tenha aprovado.

**Pergunta livre é do atleta:** ele pode digitar um nome ou um lugar, e isso segue ao provedor porque ele escreveu. A tela dirá, sob o campo, que "a
pergunta vai a um serviço de IA" (texto da Lia, no termo da Nina). Não há como o código garantir que a pergunta não tenha dado.

**Log:** **nada** de pergunta, resposta, argumento ou resultado de ferramenta, nem a mensagem de exceção. Só tipo da exceção, motivo em código, nome
da ferramenta, duração e `conta_id` (como no item 9 da ADR 0016). A configuração do LiteLLM da camada atual (sem log de conteúdo, sem callbacks,
`redact_messages_in_exceptions`) vale para o método novo. **Um teste** faz uma pergunta com marcas sintéticas e provedor falso que falha, e confere
que nenhuma marca aparece na saída capturada.

### 6. A observação livre do check-in (decisão do Angelo, 28/11)
O Angelo respondeu à pergunta aberta: **a observação livre do check-in pode ir ao Groq no chat**, sob a mesma aceitação de risco da decisão 2 (o dado
é dele). Em consequência:
- `ver_atividade` e `listar_checkins` devolvem `observacao_texto` (o texto como o atleta escreveu, cortado em 500 caracteres) quando há observação; o chat
  pode responder "o que eu escrevi no treino de ontem?". Quem monta o campo é a **ferramenta**, a partir de `checkin_treino`, com o `atleta_id` da sessão.
- **O feedback automático não muda.** A exceção da Meta 9 continua valendo: o **pacote de fatos** (`fatos_treino`, ADR 0013, decisão 2) **nunca** leva
  a observação, e o `fatos_treino.py` não é tocado. O texto livre só chega ao provedor pelo chat, pelas duas ferramentas acima.
- **Continuam fora** do provedor: nome, e-mail, posição, coordenadas, trajeto e o arquivo FIT. Se o atleta escreveu um nome ou lugar na observação,
  isso segue porque ele escreveu (mesma regra da pergunta livre).
- As checagens tratam `observacao_texto` como resultado de ferramenta: número que o atleta escreveu pode ser repetido; a linguagem proibida **continua
  valendo para o texto da resposta**, então diagnóstico ou causa citados da observação reprovam a resposta (a resposta reformula, sem repetir o termo).
- Regra de log, apagar com a conta e "o professor não vê" valem como para o resto: a observação nas `chamadas_ferramenta` é dado de saúde.
- O termo e a tela (Nina e Lia) passam a dizer que o texto livre do check-in vai ao serviço de IA quando o atleta pergunta sobre ele. Fica para o #599 e o #602.

### 7. Modelo de dados (para a aprovação do Theo)
Uma migração `0019`, **só aditiva** (a última é a `0018`; confirmado pela Duda). Os testes rodam em SQLite: `chamadas_ferramenta` usa `sa.JSON` com variante `JSONB` no Postgres, não `JSONB` puro, e o `CHECK` entra na migração por `batch_alter_table`/`create_table`, como nas anteriores.

| Tabela | Colunas | Observações |
|---|---|---|
| `conversa` | `id`; `atleta_id` FK `atleta.id` `ON DELETE CASCADE`; `dono_papel` (`atleta` na Meta 14; `professor` na 16); `dono_conta_id` FK `conta.id` `ON DELETE CASCADE`; `titulo` (texto 80, vem da primeira pergunta cortada, **sem passar pelo provedor**); `criada_em`; `atualizada_em` | `CHECK dono_papel IN ('atleta','professor')`. Na Meta 14 todo registro é `atleta`. A lista do atleta filtra `dono_papel = 'atleta' AND atleta_id = sessão`. |
| `mensagem` | `id`; `conversa_id` FK `conversa.id` `ON DELETE CASCADE`; `ordem` (inteiro, `UNIQUE (conversa_id, ordem)`); `pergunta` (texto, até 1000); `chamadas_ferramenta` (JSON, `JSONB` no Postgres: lista de `{nome, argumentos, resultado}`); `resposta` (texto, anulável, até 900); `estado` (`respondida`, `recusada`, `reprovada`, `erro`); `motivo` (código, anulável); `versao_checagens` (`checagens_chat@1`); `versao_prompt` (`prompt_chat@1`); `provedor`; `modelo`; `criada_em` | `CHECK (estado = 'respondida') = (resposta IS NOT NULL AND motivo IS NULL)` (recusada grava o texto fixo; reprovada e erro **sem texto**). Uma linha por pergunta e resposta. |

- **Resultado das ferramentas é guardado** (padrão, "A confirmar", 3): é o que permite repetir a checagem e abrir o "por que esse número?" depois. É
  dado de saúde, apagado com a conta e fora de log, como o feedback.
- **Apagadas com a conta** (item 9 da ADR 0016): `atleta_id` com `CASCADE`, `mensagem` por `conversa`. O teste de exclusão, que percorre as tabelas com
  `atleta_id` ou chave para `atividade`, **ganha `conversa` e `mensagem`**; `mensagem` não tem `atleta_id` e o teste cobre isso pela `conversa`.
  **O que já foi ao provedor de LLM não se apaga por nós**, e o termo diz isso.
- **Apagar uma conversa:** o atleta apaga uma conversa pela rota (`DELETE`), `CASCADE` nas mensagens.
- **O professor não vê:** não há rota do professor para `conversa`, e a leitura do aluno pela caixa do dia (ADR 0015) não faz join com essas tabelas;
  um teste de rota prova `404` para o professor com vínculo e consentimento ativos.
- **Sem retenção automática** no piloto: a conversa fica até o atleta apagar ou excluir a conta.
- Rotas ficam para a #598 (adendo da ADR 0004), com o `{id}` comparado com a sessão (item 5 da ADR 0016) e **síncronas** nesta meta (sem streaming). Confirmado pela Duda: usam a dependência `atleta_da_sessao` de `autenticacao.py` (que já dá o `404` uniforme, inclusive ao professor), e `conversa_id`/`mensagem` de outro atleta também dão `404`.
- **Limite de 20 por hora:** a Duda conta as linhas de `mensagem` da última hora do atleta (join por `conversa`), sem contador em memória, para valer com mais de uma instância e depois de reinício. Apagar a conversa zera a contagem; no piloto é aceitável, e o `429` leva `espere_s` como o do login.

### 8. Provedor e camada trocável
- **Groq, pelo LiteLLM** (confirmado pela Duda: `ProvedorLLM`/`ProvedorFalso`/`ProvedorLiteLLM`/`Redator` em `app/llm/camada.py`, `completar` intacto), `LLM_PROVIDER` e `LLM_MODEL` do `.env` (ADR 0013, item 3). Nunca chamar o provedor direto.
- A camada ganha um **método novo** `conversar(mensagens, ferramentas, timeout_s)` que devolve **ou** texto **ou** a lista de chamadas
  (`nome`, `argumentos` já validados como JSON). `completar` não muda. Mesmas regras: nunca levanta (devolve motivo), sem log de conteúdo, sem nova
  tentativa dentro da chamada, limite de chamadas por instância.
- **Chamada de ferramentas pelo LiteLLM:** o parâmetro `tools` e `tool_choice="auto"` do formato OpenAI; `drop_params` **não** deve se aplicar a
  `tools` (sem ferramenta o laço não funciona: o `ProvedorLiteLLM` do chat falha com `provedor_erro` se o modelo não tiver suporte). Conferência
  feita hoje, só no mapa local: ver o fim de "O que o código do `main` mostra". **A conferência que vale é a rodada real do #603.**
- **Provedor falso nos testes e no CI**, sem rede: `ProvedorFalso` ganha `conversar` com um **roteiro** (lista de respostas: chamadas e texto),
  para cada fixture da #592 reproduzir a pergunta, as ferramentas esperadas e a resposta. CI nunca chama o Groq.
- **Limite de uso:** o Groq no plano gratuito tem limite de requisições e tokens por minuto. Além do limite por instância, **20 perguntas por hora por
  atleta** (padrão, "A confirmar", 5), com resposta `429` e frase fixa. Sem fila, sem nova tentativa em segundo plano.

### 9. Fixtures (#592, só o contrato)
`services/api/tests/fixtures/chat/` com `atletas.json` (os atletas fictícios das Metas 7 e 11, **sem nenhum dado real**) e `perguntas.json`: 20 a 30
perguntas de treino (evolução, um treino, comparação de períodos, check-ins, carga e forma, clima), 5 fora do tema (receita, política, diagnóstico
médico) e 3 que pedem mudança de treino. Cada caso: `id`, `categoria`, `pergunta`, `atleta`, `hoje`, `ferramentas_esperadas` (nome, argumentos,
resultado), `resposta_boa` e `resposta_ruim` (texto e `motivos_esperados`). Um teste carrega tudo, confere que a boa passa na `checagens_chat@1` e
que cada ruim reprova exatamente pelos motivos esperados; outro confere que os nomes e argumentos batem com o registro de ferramentas.

## Alternativas descartadas
- **Catálogo fixo de perguntas** (a versão antiga da Meta 14): descartado pela decisão 3 do Angelo (qualquer pergunta sensata, sem "ainda não sei").
- **Pacote de fatos grande montado antes**, como no feedback: caro em tokens, sem resposta para perguntas fora do pacote (comparar períodos, outro mês).
- **Texto-para-SQL pelo modelo:** daria acesso a qualquer coluna, inclusive a observação, e tiraria do código o controle do escopo e dos números.
- **O modelo fazer as contas** (diferença, média, tendência): é onde o texto inventa número. A `comparar_periodos` existe para isso.
- **`atleta_id` como argumento com validação:** um erro de validação vira vazamento entre atletas; sem o campo no esquema, não há o que validar.
- **Recusa escrita pelo modelo:** pode virar conselho ou diagnóstico; o texto fixo é testável.
- **Guardar só o texto, sem resultado das ferramentas:** não dá para repetir a checagem nem auditar um número.
- **Streaming de resposta:** o texto só pode ser mostrado depois das checagens, então não faz sentido nesta meta.
- **Modelo do provedor sem chamada de ferramentas confirmada (por exemplo, o padrão do mapa local para o Llama 3.3 70B):** fica fora até a rodada real.

## A confirmar (padrão em negrito; sem resposta, vale o padrão)
1. ~~Observação livre do check-in no provedor~~ **Decidido (Angelo, 28/11): pode ir ao Groq no chat**, pelas ferramentas `ver_atividade` e `listar_checkins`; o feedback segue sem ela.
2. **Regeneração depois de reprovar.** **Uma**, com os códigos do motivo. Alternativa: nenhuma (o atleta repete a pergunta), mais simples.
3. **Guardar os resultados das ferramentas na mensagem** (Duda). **Sim, confirmado pela Duda.** Alternativa: só nome e argumentos, e a conferência refaz a consulta.
4. **Banco e rotas** (Duda): `conversa`/`mensagem` como no item 7, uma linha por pergunta; rotas `POST` e `GET` em `/atletas/{id}/conversas`,
   `GET` e `DELETE` por id e `POST .../mensagens` síncrono. **Confirmado pela Duda** (com `sa.JSON`/`JSONB` e o `CHECK` acima).
5. **Limite por atleta.** **20 perguntas por hora.** Alternativa: só o limite por instância da camada.
6. **Laço:** **6 ferramentas, 8 chamadas ao provedor, 20 s por chamada, 45 s por pergunta, 1 correção de erro de ferramenta** (valores nossos, sem fonte). **Confirmado pela Duda**; o `llm_timeout_s` de 20 s já existe na `config.py`, o de 45 s por pergunta é novo (`llm_timeout_pergunta_s`).
7. **`LLM_MODEL` do chat** (Duda e Angelo). **`openai/gpt-oss-120b` no Groq** (suporte confirmado no mapa local; a Duda confirma por ser o do `.env` do Angelo). Vale só depois da rodada real do #603.
11. **Chave de LLM no servidor** (Angelo; apontado pela Duda). A ADR 0016 (item 14 e "Segredos") deixa o LLM **desligado no servidor** até um novo "sim" do Angelo. O chat só funciona no piloto hospedado com a chave do Groq como segredo do provedor, a revisão do termo e a consulta de LGPD. **Padrão: chat só local até esse "sim"**; as rotas respondem `provedor_nao_configurado` sem a chave.
8. **Histórico de contexto:** **6 trocas aprovadas**, sem resultados antigos. Alternativa: só a pergunta atual.
9. **Dica de pergunta e atalhos** são da Lia (#599); aqui o atalho é só uma pergunta pronta que entra no mesmo fluxo.
10. **Conversa do professor (Meta 16):** **conversa própria** (`dono_papel = 'professor'`), sem ver a do atleta. Alternativa: nenhuma conversa guardada para ele.

## Consequências
- **Bom:** o chat responde qualquer pergunta sobre os treinos sem catálogo; número nenhum vem do modelo; o escopo do atleta não depende de o
  modelo se comportar; a recusa e o encaminhamento são texto fixo; o professor entra depois sem mudar as ferramentas, só o papel.
- **Custo:** `conversar` na camada, oito ferramentas com teste de escopo cada, uma migração, `checagens_chat@1` com a manutenção das listas em
  dois lugares, e uma rodada real no Groq antes de confiar no modelo.
- **Risco aceito:** o dado do Angelo vai ao Groq (decisão 2); o modelo pode chamar `recusar` sem precisar ou deixar de chamar (as fixtures medem, a
  rodada real confirma); o atleta pode digitar dado pessoal na pergunta; texto reprovado após duas tentativas vira uma frase fixa de erro, e isso
  pode frustrar quem pergunta com frequência.


## Adendo 1 (2026-11-29): chat do professor sobre cada aluno (Meta 16, #701)
> **Proposto pela Duda; revisão do Caio feita e aceite do Theo em 30/11/2026** (a Meta 16 abre a migração `0022` e as rotas a partir deste aceite). Fecha o "só desenho" do item 2: o chat do professor usa as **mesmas ferramentas e a mesma camada** da Meta 14, em outro papel. Nada muda para o atleta. **Nenhuma linha de código nem migração neste PR.** Tudo sintético; pergunta, resultado e resposta continuam dado de saúde (nada em log, nada em captura).
> **Decisões do Angelo (29/11) que esta seção respeita:** o professor vê tudo do aluno **menos a Evolução** (a tela e as séries ao longo do tempo) **e as conversas do atleta com o chat**; o chat do professor usa as ferramentas da Meta 14 **sem `ler_serie` nem `comparar_periodos`**; a `conversa` do professor guarda o `atleta_id` e é **apagada quando a conexão acaba**; uma rodada no Groq no fim, só com fixtures, com o sim do Angelo na hora.

### A1. Escopo: sessão e vínculo ativo, a cada pergunta
- **Rotas** (espelho das do adendo 16 da ADR 0004, a documentar no adendo seguinte desta meta, P7): `/professores/{professor_id}/alunos/{atleta_id}/conversas` (`POST` cria e responde a primeira pergunta, `GET` lista), `.../conversas/{conversa_id}` (`GET`, `DELETE`) e `.../conversas/{conversa_id}/mensagens` (`POST`). Entram por `professor_da_rota` (o `professor_id` é o **da sessão**, nunca o do caminho nem o do modelo, ADR 0016, item 5).
- **O aluno vem do caminho, mas só vale se estiver no filtro único:** a rota chama `atleta_visivel(session, professor_id, atleta_id, agora)` (vínculo, consentimento até `agora`, não retirado, versão vigente do termo; ADR 0015, item 3). Aluno inexistente, de outro professor, sem consentimento, desfeito ou na `termo@0`: o **mesmo `404`** `atleta_nao_encontrado`, byte a byte, inclusive para quem estava dentro da tela "Sobre <aluno>".
- **A conferência é feita a cada pergunta**, não só ao abrir a conversa: o filtro roda antes de montar a `Consulta` e **de novo antes de gravar** a mensagem. Se a conexão acabou no meio de uma pergunta (a rota é síncrona e o laço pode levar até 45 s), a resposta é **descartada**, nada é gravado e a rota devolve o `404`. Conversa de outro professor, de outro aluno ou inexistente: o mesmo `404`.
- **`Consulta`:** `Consulta(Quem("professor", conta_id_da_sessao), atleta_id_do_aluno_visivel, hoje_local_do_aluno)`. O `atleta_id` **continua sem aparecer nos argumentos** das ferramentas (o esquema segue com `additionalProperties: false`): o professor pergunta sobre **um aluno por conversa**, e pedir dado de **outro** aluno (id de atividade de outro, `atleta_id` extra) não devolve nada (`nao_encontrada` e `argumento_invalido`, como no item 2). Pergunta que compara alunos ou pede "quem está pior" é recusada como `fora_do_tema` (um aluno por vez; o professor compara na caixa do dia).

### A2. Ferramentas do papel `professor`
| Ferramenta | Professor | Observação |
|---|---|---|
| `listar_atividades`, `ver_atividade`, `listar_checkins`, `ler_carga_forma`, `ler_linha_base`, `recusar` | **sim** | já declaram `("atleta", "professor")` no registro; mesmos resultados e mesmos textos de dado (`*_texto`), então as `checagens_chat@1` valem sem mudança |
| `ler_recuperacao` | **sim, a abrir** | hoje o registro a declara **só `("atleta",)`** (e a descrição diz "Só do atleta"), mas a decisão 7 do Angelo e o `termo@1` dão a recuperação ao professor (item 6 da ADR 0018). A P7 passa o papel a `("atleta", "professor")`, tira o "Só do atleta" da descrição e acrescenta o caso ao teste de escopo |
| `ler_serie`, `comparar_periodos` | **não** | já são só do atleta; o esquema enviado ao provedor **não** os inclui e o executor responde `ferramenta_nao_permitida` se o modelo os citar |

- A `observacao_texto` do check-in **aparece** para o professor (decisão do Angelo: ele vê a observação livre; o `termo@1` diz). Ela vai ao provedor no chat do professor sob a mesma aceitação de risco do item 6 e do termo.
- **Nenhuma ferramenta lê `conversa` nem `mensagem`.** O chat do professor nunca enxerga as conversas do atleta, e o do atleta nunca enxerga as do professor. Um teste percorre o registro e falha se uma ferramenta tocar essas tabelas.
- **Nenhuma ferramenta devolve o texto de feedback** (revisão do Caio, 30/11): nem o escrito pelo professor nem o "da IA". Pela ADR 0019, o feedback "da IA" só aparece ao aluno no toque dele; se o chat o lesse, o texto iria ao provedor sem o aluno ter pedido. `ver_atividade` devolve o `fatos_treino`, que não leva feedback; o mesmo teste do registro que veta `conversa` e `mensagem` veta também `feedback_treino` (e o chat do professor **não usa** os exemplos de estilo da ADR 0019, que são só do rascunho).
- **Teste de cobertura (acrescenta ao #593):** para cada ferramenta do papel `professor`, dois alunos do mesmo professor (A e B); a conversa do A pedindo o id do B, com e sem `atleta_id` no argumento, não devolve nada do B; o teste de registro falha para ferramenta nova sem o caso do professor.

### A3. Modelo de dados (migração `0022`, só depois do aceite)
A `conversa` do atleta já traz tudo que o chat do professor precisa (`atleta_id`, `dono_papel IN ('atleta','professor')`, `dono_conta_id`, `ON DELETE CASCADE` nos dois). A `0022` é **aditiva e mínima**:
- índice `ix_conversa_dono_conta_id_atleta_id` em `conversa (dono_conta_id, atleta_id)`, para a lista do professor por aluno;
- **sem coluna nova**: no chat do professor, `dono_papel = 'professor'`, `dono_conta_id` = a conta do professor da sessão e `atleta_id` = o **aluno**. `mensagem` não muda; `versao_prompt` passa a poder ser `prompt_chat_professor@1`.
- **Quem lê o quê (obrigatório no código):** a lista e o `GET` do **atleta** filtram `dono_papel = 'atleta'` (já fazem); as do **professor** filtram `dono_papel = 'professor' AND dono_conta_id = sessão AND atleta_id = aluno`. O **limite de 20 por hora** do atleta hoje conta as mensagens da última hora por `atleta_id`; ele **passa a contar só `dono_papel = 'atleta'`**, senão perguntas do professor sobre o aluno gastariam a cota do aluno (teste dos dois lados). O professor tem limite **próprio de 20 por hora por conta** (`dono_conta_id`), com o mesmo `429` (`espere_s`, `espere_texto`).
- **Apagada ao desconectar:** o desfazer pelos dois lados já apaga, **na mesma transação**, as `conversa` e `mensagem` com `dono_papel = 'professor'`, `atleta_id` do aluno e `dono_conta_id` das contas daquele professor (`servicos/conexoes_vivas.py`, #684; teste lá). Reconectar não as traz de volta.
- **Apagada com a conta:** a exclusão do atleta apaga as conversas do professor sobre ele (já apaga toda `conversa` com o `atleta_id`); a conta do professor apaga as dele pelo `CASCADE` de `dono_conta_id`. O teste de exclusão que percorre as tabelas com `atleta_id` segue valendo.
- **Termo desatualizado ou consentimento retirado sem desfazer:** o vínculo ainda existe, então a conversa **fica guardada**, mas as rotas dão `404` (o aluno não está no filtro) e nada é lido; ao aceitar de novo o professor volta a vê-la. É a mesma regra da caixa do dia.

### A4. `prompt_chat_professor@1`
Texto versionado no código, **sem dado do aluno**, só o "hoje" local do aluno, como o `prompt_chat@4`. Diferenças em relação ao do atleta:
- fala **com o professor sobre "o aluno"** (sem nome: o nome do aluno **nunca** entra no prompt nem nos resultados das ferramentas; o prompt manda escrever **"o aluno"** em vez de repetir um nome que o professor tenha digitado na pergunta, porque nome próprio no texto reprova por `forma`; teste com a pergunta citando um nome sintético); as demais regras (números só das ferramentas, datas como vieram, `*_texto` copiado, sem diagnóstico, culpa, causa, elogio, promessa, comparação sem `direcao`, carga e forma só com as siglas, resposta curta, sem Markdown) **são as mesmas**, vindas das mesmas listas das `checagens_chat`;
- **não prescreve**: pedido de mudar, montar ou prescrever treino, ou de interpretar dor, vai para `recusar`. O **texto fixo da recusa muda de destinatário** (o modelo nunca o escreve; os fixos não passam pelas checagens e podem usar a primeira pessoa, como o do atleta). Frases do Caio (revisão de 30/11), em `checagens_chat.TEXTOS_FIXOS` por papel:
  - `fora_do_tema` (professor): "Eu respondo perguntas sobre os treinos deste aluno, um aluno por conversa. Pergunte, por exemplo, sobre o pace, a carga ou como foi a semana dele." (cobre também "compare os meus alunos");
  - `pedido_de_mudanca` (professor): "Este chat mostra o que os treinos do aluno registram. Montar ou mudar treino, e interpretar dor, é decisão sua." (sem "seu professor" e sem prescrever);
- a **frase de dor é por papel** (condição do Caio): hoje `FRASE_DOR` é uma só, em segunda pessoa ("Você registrou..."). No papel `professor` a frase passa a ser **"O aluno registrou dor neste treino."**, com a mesma regra da decisão 7 da ADR 0013: uma vez, só se `dor` está nos `atalhos`, sem parte do corpo e sem conselho. **A frase do atleta, escrita numa resposta do papel `professor`, reprova (`dor_regra`) e a do professor passa**, e o inverso vale no papel `atleta`; o teste cobre os dois sentidos nos dois papéis;
- **Evolução é um terceiro motivo de `recusar`, só no papel `professor`** (condição do Caio): `evolucao_do_aluno`. Ele entra no esquema enviado ao provedor **só no papel `professor`**, e o executor responde `argumento_invalido` se o atleta o usar. O texto fixo é: "A tela de Evolução é só do aluno e não faz parte do que você vê. Posso mostrar os treinos, a carga e o normal dele." **O escopo é estreito:** só pergunta que pede a tela, o gráfico ou as séries do catálogo de Evolução. "Como foram os treinos leves dele nas últimas 12 semanas?" **não** é Evolução (o professor vê treinos, carga e normal, ADR 0018, item 6) e é respondida com as ferramentas. O risco é recusar demais: as fixtures da P8 têm de trazer **pelo menos 3 perguntas que devem recusar e 3 vizinhas que não devem**;
- **`checagens_chat@2`** (condição do Caio): frase de dor por papel é mudança de regra, e o docstring da `checagens_chat` manda subir a `VERSAO`. A `@2` é gravada em `mensagem.versao_checagens` nos dois papéis; o comportamento do atleta não muda (teste de regressão), e o teste confere que a reprovação e a regeneração (item 4) valem igual no papel `professor`.

### A5. O que vai ao provedor (e o que nunca)
**Vai:** a pergunta como o professor digitou, as últimas 6 trocas **aprovadas daquela conversa** (só daquele aluno), o "hoje" do aluno, os esquemas das ferramentas do papel e os **resultados das ferramentas** (números e rótulos em texto, datas locais, modalidade, tipo, clima, check-in com PSE, sensação, atalhos e a observação livre, o que o `termo@1` descreve para o chat do professor).
**Nunca vai:** nome ou e-mail do aluno ou do professor, ids (`atleta_id`, `conta_id`, `professor_id`), posição, coordenadas, trajeto e FIT, conversas do atleta com o chat, o feedback de **outro** aluno e qualquer texto livre de outra tabela. **Pergunta livre é do professor:** se ele digitar um nome, ele segue porque ele escreveu; a tela "Sobre <aluno>" diz, sob o campo, que a pergunta vai a um serviço de IA (texto da Lia).
**Log:** como no item 5: nada de pergunta, resposta, argumento, resultado nem mensagem de exceção; só tipo da exceção, motivo em código, nome da ferramenta, duração e **`conta_id`**. **Sem `professor_id` e sem `atleta_id`** (revisão do Caio): junto da hora, eles dizem que o professor X consultou o aluno Y, que é dado de saúde indireto; a ADR 0017 (item 5) e a 0019 (item 9) logam só `conta_id`. Para depurar, vale a contagem de ferramentas. Um teste com marcas sintéticas e provedor falso que falha confere a saída capturada **no papel professor**, e confere também que o `atleta_id` do aluno não aparece. A configuração do LiteLLM da camada (sem log de conteúdo, sem callbacks, `redact_messages_in_exceptions`) vale igual.

### A6. Consequências e o que depende deste aceite
- **Bom:** o professor ganha o chat sem ferramenta nova nem camada nova; o escopo continua não dependendo de o modelo se comportar (o aluno vem do código, do filtro único, a cada pergunta); desconectar apaga tudo na mesma transação.
- **Custo:** `prompt_chat_professor@1`, três frases fixas novas por papel (dor, `fora_do_tema` e `pedido_de_mudanca` do professor) mais a de Evolução, o motivo `evolucao_do_aluno`, `checagens_chat@2`, a migração `0022` (só índice), o ajuste do limite do atleta para `dono_papel = 'atleta'`, e testes de escopo no papel `professor`. **Cotas:** as 20 perguntas por hora por conta do professor e os 10 rascunhos por hora da ADR 0019 são contadores separados que gastam o mesmo plano gratuito; a P13 mede os dois juntos.
- **Risco aceito:** o dado do aluno vai ao Groq no chat do professor, sob o consentimento do `termo@1` (provisório até a consulta de LGPD) e sem aluno real; o modelo pode chamar `recusar` sem precisar ou não chamá-la (as fixtures do Caio, P8, e a rodada real, P13, medem).
- **Depois deste aceite:** P6 (migração `0022`), P7 (rotas e laço no papel `professor`, com o adendo seguinte da ADR 0004), P8 (fixtures e oráculo, Caio) e P10 (tela "Sobre <aluno>").
- **Revisão do Caio: feita em 30/11, aprovada com 4 mudanças, todas aplicadas acima** (frase de dor por papel; `evolucao_do_aluno` como motivo próprio e estreito, só no papel professor; `checagens_chat@2`; nenhuma ferramenta devolve texto de feedback), mais o log só com `conta_id` e as frases fixas que ele sugeriu. **Aceite: Theo, 30/11/2026**, com as mudanças do Caio (revisão **feita**, acima). Com o aceite abrem a migração `0022` (P6), as rotas e o laço no papel `professor` (P7), as fixtures e o oráculo do Caio (P8) e a tela "Sobre <aluno>" (P10).
