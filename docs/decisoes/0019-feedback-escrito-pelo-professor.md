---
tipo: decisao
status: proposta
dono: caio
atualizado: 2026-11-29
links: [[decisoes/0013-feedback-automatico]], [[decisoes/0017-chat-do-atleta]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0011-linha-de-base-e-semana-padrao]], [[decisoes/0010-carga-de-treino]], [[decisoes/0003-fuso-da-atividade]], [[decisoes/0004-contrato-tela-evolucao]], [[produto/termo-1-texto]], [[produto/roadmap]], [[metricas/checagens-feedback]], [[modulos/camada-llm]], [[glossario]]
---
# ADR: 0019 Feedback escrito pelo professor, rascunho da IA e "Gerar feedback da IA"

> **Proposta** (issue #702, Meta 16 em paralelo; entrada da Meta 17). O aceite é do Theo. **Nenhuma linha de código nem migração muda neste PR.**
> Todos os números, textos e exemplos são **sintéticos**. Feedback do professor, rascunho e texto da IA falam de dado pessoal e de saúde: nada disso, real, no
> repositório, em log ou em captura.
> **Substitui** da [[decisoes/0013-feedback-automatico]] o **item 2, "Quando é gerado"** (só o worker gera, depois do check-in). O resto da 0013 (pacote de
> fatos, checagens, tom, camada de LLM, o que vai ao provedor) **segue valendo** para o feedback da IA; o adendo 6 da 0013 aponta para cá.
> Dá base para a migração `0023` e as issues P2 a P5 da Meta 17. O modelo de dados (item 8) é **proposta para o Theo aprovar**, com a Duda.

## Contexto
Até a Meta 15 o feedback de cada treino é **automático**: depois do check-in, o `worker.gerar_feedback` pede o texto à IA e o atleta o lê num cartão. A Meta 16
muda o autor: **quem escreve é o professor**. A IA vira ajuda dele (rascunho) e um botão do atleta ("Gerar feedback da IA"). O princípio das ADRs 0013 e 0017
continua: **quem calcula é o código; a IA só redige**, e as checagens em código decidem o que chega a alguém.

### Decisões do Angelo (29/11) que esta ADR respeita
1. O professor escreve o feedback. A IA aprende com os **10 últimos** feedbacks dele, **de qualquer tipo de treino**, **sem os de alunos desconectados**; só como
   **exemplos no pedido**, sem treinar modelo.
2. O professor pode usar um **rascunho da IA**, revisa e envia **no nome dele**. **Nada sai no nome dele sem o toque.**
3. O aluno vê o feedback do professor **em cima**; o da IA **só ao tocar "Gerar feedback da IA"**, marcado **"da IA"**.
4. Os feedbacks automáticos **já gerados ficam guardados** e só aparecem no toque, **sem nova chamada ao provedor**; o worker **para de gerar sozinho**; o
   atleta **sem professor também ganha o botão**.
5. **Semanal e quinzenal** seguem a mesma regra: **semana fechada de segunda a domingo**, quinzena = **duas semanas fechadas**, comparando com a
   **semana-padrão** e com o **normal**, mais **carga e forma**. Sem push; o professor escreve quando quiser, pela ficha. O mensal continua fora.
6. **Sem filtro de nomes** no texto do professor: aviso curto na tela; ele aceita o risco.

### Condições que o Caio deixou para o `termo@1` (29/11), cumpridas aqui
- **Condição 1:** o feedback de **aluno desconectado sai dos exemplos**, **com teste** (item 3).
- **Condição 2:** a tela de escrever mostra o aviso **"O seu texto vai à IA como exemplo; evite nomes."** (item 7).

### O que o código do `main` mostra (conferido em 29/11, commit `7b0da4e`)
- `feedback_treino` (migração `0013`, com adendos até a `0018`) guarda **um feedback por check-in**; `servicos/feedback.py` e `worker.gerar_feedback` o geram;
  `servicos/feedback_leitura.py` o devolve no `GET` da atividade com cinco estados. `texto` até **700** caracteres (o `CHECK`).
- `checagens_feedback@6` (`app/explicacao/checagens.py`) tem as listas de linguagem proibida, o extrator de números e `nome_fora_do_pacote`;
  `feedback_prompt@9` (`app/llm/prompt_feedback.py`) tem **cerca de 7.800 caracteres de regras e 8.000 de exemplos**: um prompt desse tamanho **não cabe** com
  10 exemplos do professor dentro do limite por minuto do plano gratuito (adendo 2 da 0013: pedidos de mais de 8.000 tokens já falharam). Por isso o rascunho tem **prompt próprio**, menor (item 5).
- `atletas_do_professor` (`servicos/professor.py`) decide **quem** o professor vê; é o filtro que os exemplos usam (item 3).
- Existem: carga e forma (`serie_carga@2`, CTL, ATL, TSB), semana-padrão com vigências (`servicos/semana_padrao.py`, `vigente_em`), linha de base (`linha_base@3`),
  `hoje_do_atleta` e as datas locais (ADR 0003). **Não existe** "plano por data": o planejado é só a semana-padrão (fora desta ADR).
- A última migração é a `0021`; a `0022` é do chat do professor (Meta 16). Esta seria a **`0023`**.

## Decisão

### 1. Quem aciona o quê, e o que nunca acontece sozinho
| Ação | Quem toca | O que acontece | O que **nunca** acontece |
|---|---|---|---|
| **Escrever e enviar** feedback (treino, semana ou quinzena) | professor, na ficha do aluno | grava o texto como `enviado`; o aluno o vê **em cima** | o texto sair sem o toque de "Enviar" |
| **Usar rascunho da IA** | professor | **uma** chamada à IA com os exemplos dele (itens 3 a 5); o texto volta **só para a tela dele**, para ele editar | o rascunho ser gravado, enviado ou visto pelo aluno antes de o professor tocar em "Enviar" |
| **Gerar feedback da IA** | atleta (com ou sem professor), no treino ou no resumo | mostra o guardado (item 2) ou **gera agora**; texto marcado **"da IA"** | gerar sem o toque; usar os exemplos do professor (item 3, regra 6) |
| `worker.gerar_feedback` | ninguém | **deixa de gerar sozinho** (item 2) | chamar o provedor por conta própria |

- **Nada sai no nome do professor sem o toque dele.** O rascunho **não é gravado** pelo servidor (a tela o guarda): o que existe no banco como feedback do professor
  é só o que ele **enviou**. Editar um enviado troca o texto; apagar retira o feedback do aluno.
- O professor **não vê** o "da IA" do aluno e o aluno **não vê** o rascunho. Os dois textos nunca se misturam: o do professor é `feedback_professor` (item 8) e o da IA é
  `feedback_ia`, com a **marca "da IA"** vinda da API (`origem_texto = "ia"`), não do app.
- Apagar o feedback do professor, desconectar e excluir a conta: item 3, regra 4, e item 8.

### 2. Os feedbacks automáticos antigos e o botão do atleta
- **O worker para de gerar sozinho.** O comando `worker.gerar_feedback` sai da rotina (a Duda decide se o comando fica só para o operador regerar um caso ou sai de vez; **nenhuma execução
  automática** o chama). Nenhum gatilho de fundo.
- **O que já está em `feedback_treino` fica guardado** (estado `pronto`, texto, versões), sem apagar e sem refazer. A API **deixa de devolver o texto no `GET`**: só diz, pelo
  campo `feedback_ia`, se o aluno **já pediu** (`exibido_em` preenchido) e, se sim, o texto com a marca "da IA".
- **O toque** (`POST .../feedback-ia`, do atleta dono; o `atleta_id` vem da sessão, ADR 0016): 
  1. há linha `pronto` **em dia** (as regras de "desatualizado" da 0013 valem) → **devolve o texto guardado, sem chamar o provedor**, e grava `exibido_em`;
  2. não há linha, ou a linha está `sem_feedback`, ou está **desatualizada** → **gera agora**, com o pacote de fatos, as checagens atuais e o limite do item 6; o texto aprovado é guardado e `exibido_em` gravado;
  3. falha ou texto reprovado → `indisponivel` com a frase pronta da 0013 ("Ainda não foi possível gerar..."), sem texto, e o atleta pode tocar de novo.
- Depois do primeiro toque, o texto aparece nas leituras seguintes sem novo toque (o atleta já pediu). Não existe "gerar de novo" quando o texto está em dia.
- **O botão aparece sempre** (inclusive com feedback do professor e sem professor vinculado). **Condição:** o treino tem **check-in** (o pacote de fatos é o da 0013 e exige check-in);
  sem check-in o botão não aparece e a tela mostra a frase "Faça o check-in..." (o item 2 de "A confirmar" pede o "sim" do Angelo a isso).
- **A mesma regra** vale para o resumo semanal e o quinzenal (item 6): o toque gera e guarda; o professor escreve quando quiser.

### 3. Os exemplos de estilo (os 10 últimos) e a saída ao desconectar
**Regras, todas com teste:**
1. **Quais:** os **10 últimos feedbacks `enviados`** do professor da **sessão**, **de qualquer escopo** (treino, semana, quinzena), ordenados por `enviado_em` (o mais novo por último no pedido). Menos de 10: vão os que existem. **Nenhum:** o rascunho sai só com o prompt fixo e a tela diz "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo."
2. **De quais alunos:** só de **alunos com vínculo vivo, consentimento ativo e na versão vigente do termo** (o filtro `atletas_do_professor`, com o `professor_id` **da sessão**), calculado **no momento do pedido**. Feedback de aluno desconectado, sem consentimento, de termo velho ou cuja conta foi excluída **não entra**.
3. **Só depois do vínculo atual:** o feedback conta como exemplo só se `enviado_em >= consentimento_em` do vínculo **vivo**. Quem desconecta e reconecta com código novo (ADR 0018, item 3) **não** traz de volta o que foi escrito antes: o consentimento novo é um ato novo.
4. **O que acontece com o feedback ao desconectar:** **sai dos exemplos**; o professor **deixa de vê-lo** (não vê mais o aluno); **segue guardado para o aluno** (é o histórico dele; apagado com a conta). Ver "A confirmar", 3.
5. **O exemplo é só o texto.** Cada exemplo vai com um rótulo de escopo (`treino`, `semana` ou `quinzena`) e, no de treino, a modalidade e o tipo (`corrida`, `leve`). **Nunca** vai o pacote de fatos, o `atleta_id`, o nome do aluno, a data ou o aluno de origem: os fatos de um aluno **não** vão ao pedido sobre outro.
6. **Só o rascunho do professor usa exemplos.** O **"Gerar feedback da IA" do atleta não usa** os feedbacks do professor: usa o prompt e as checagens da 0013, como hoje. Motivos: o texto do professor sobre **outros alunos** não pode chegar ao pedido de um atleta; o atleta pode não ter professor; e o texto "da IA" tem de ter o tom do app, não passar por ser do professor. ("A confirmar", 1: o termo diz "rascunhos e feedbacks no estilo dele"; o Angelo confirma.)
7. **Cópia literal reprova** (item 7): o rascunho que repete um trecho de exemplo não chega à tela.

**Teste da condição 1 (Meta 17, P3 e P5).** Oráculo com um professor, três alunos sintéticos (A e B conectados, **C desconectado**) e provedor falso que **grava os pedidos**.
O feedback de C leva um **marcador sintético** (`MARCADOR-ALUNO-DESCONECTADO-123`). O teste **reprova** se o marcador aparecer em **qualquer** mensagem enviada ao `completar` (ou `conversar`), em qualquer
ordem de criação, depois de: desconectar C pelo atleta; desconectar C pelo professor; consentimento revogado; termo desatualizado; reconexão de C (o texto antigo continua fora, regra 3); conta de C excluída.
Um segundo caso prova a **entrada**: com A e B conectados, os marcadores deles **aparecem**, para o teste não passar vazio. O rascunho de outro professor **nunca** usa os exemplos deste.

### 4. O que vai ao provedor e o que nunca vai
**Rascunho do professor — vai:**
- o **prompt fixo** `rascunho_prompt@1` (regras e guia de tom, **nenhum dado**);
- o **pacote de fatos do alvo**: `fatos_treino@N` (a versão vigente da 0013) para um treino, ou `fatos_periodo@1` (item 6) para semana ou quinzena, **sem** a observação livre do check-in, sem nome, sem identificador, sem data nem hora reais, sem posição (as mesmas proibições da 0013, item 1);
- os **exemplos** (item 3): só texto e rótulo, **como o professor escreveu, sem filtro de nomes** (decisão do Angelo; o termo diz isso).

**Feedback da IA do atleta — vai:** o prompt e o pacote da 0013, **nada mais** (sem exemplos, item 3 regra 6).

**Nunca vai, em nenhum dos dois:** nome do atleta, do professor, e-mail, `conta_id`, `atleta_id`, `atividade_id`, token; posição, trajeto, arquivo FIT; a observação livre do check-in (a exceção da 0017 é só do chat); o feedback de aluno desconectado (item 3); o rascunho anterior.
O que o professor **digitou** num exemplo, nome ou lugar incluídos, vai como ele escreveu: a ADR não consegue impedir (decisão do Angelo, aviso do item 7).

**Retenção e dado de saúde.** Valem a "Limitações" e o "A confirmar", item 10, da 0013 (provedor, ZDR segundo o Angelo, o que não foi conferido). O texto do professor sobre um aluno **é dado de saúde do aluno** e vai a um provedor de fora do Brasil **a pedido do professor**, não do aluno. O termo o diz ("Feedback do professor como exemplo"), mas **não diz** que o pedido de rascunho envia ao serviço o **resumo do treino do aluno** (o termo só descreve esse resumo no "Gerar feedback da IA"). Ver "Divergência com o `termo@1`" em "Consequências".

### 5. Tamanhos: o teto de cada exemplo e do pedido
Números **nossos, sem fonte**; os tokens são estimativa (cerca de **3,5 caracteres por token** em português), a conferir na rodada do Groq da Meta 17.

| O quê | Teto | Quando passa |
|---|---|---|
| Feedback do professor, **treino** | **700 caracteres** (o mesmo `CHECK` do `feedback_treino`) | a API recusa com `422` e a tela mostra o contador; nada é cortado em silêncio |
| Feedback do professor, **semana ou quinzena** | **1.000 caracteres** | idem |
| **Cada exemplo** no pedido | **500 caracteres** | o texto guardado **não muda**; no pedido, corta-se no **fim da última frase inteira** que caiba (se nenhuma, na última palavra), sem reticências |
| **Quantos exemplos** | **10** | o 11º e os mais antigos nunca entram |
| **Prompt fixo** `rascunho_prompt@1` | **4.000 caracteres** | teste do repositório falha se passar (o `feedback_prompt@9` tem 7.800: não serve) |
| **Pacote de fatos** (treino ou período) | **3.500 caracteres** em JSON compacto | passou: **não vai ao provedor** (`motivo = pedido_grande_demais`); o pacote **nunca** é cortado |
| **Pedido inteiro** (prompt + pacote + exemplos) | **14.000 caracteres** (cerca de 4.000 tokens) | antes de chamar, tira-se os exemplos **mais antigos, um a um**, até caber; se prompt e pacote sozinhos passam, não chama |
| **Saída** | `LLM_MAX_TOKENS` (1.200, adendo 2 da 0013) | como hoje |

A soma do pedido (cerca de 4.000 tokens) mais a saída (1.200) fica em **cerca de 5.200 tokens**, abaixo dos 8.000 por minuto que já derrubaram o pedido da 0013. **Um teste** monta o pior caso (10 exemplos de 700
caracteres, o maior pacote do oráculo) e confere que o pedido **fecha em 14.000 ou menos** e que o corte do exemplo cai no fim de uma frase. Os tetos são constantes em um só lugar (`app/llm/limites_feedback.py`) e sobem a versão do prompt quando mudam.

### 6. Resumos semanal e quinzenal (`fatos_periodo@1`)
**O período fechado.** Datas **locais do atleta** (ADR 0003; `hoje_do_atleta`, o mesmo fuso das séries). **Semana** = de **segunda a domingo**, **fechada** quando o domingo já passou (`domingo < hoje`). A
semana em curso **não** tem resumo. **Quinzena** = **duas semanas fechadas seguidas**, escolhidas pelo **fim** (a quinzena "terminada na semana S" é S e a semana anterior); **não há calendário fixo de quinzenas**. Pode-se escrever
sobre **qualquer** semana ou quinzena fechada das **últimas 12 semanas** (a janela da linha de base). Chave do período: a **segunda-feira da primeira semana** mais o escopo. Sem treino no período: **não há resumo** (a tela diz
"Sem treinos nesta semana"; o professor ainda pode escrever à mão).

**O pacote** (função pura em `app/explicacao/fatos_periodo.py`, sem banco, sem rede, sem IA; só números que o código já calcula, cada um com o **`*_texto` pronto**; nenhuma conta nova e **nenhuma causa afirmada**, como na 0013):

| Bloco | O que leva | Origem |
|---|---|---|
| `periodo` | `escopo` (`semana`, `quinzena`), número de semanas, treinos feitos, duração e distância totais em texto, por modalidade | atividades do período |
| `semana_padrao` | por semana: tipos **previstos** pela semana-padrão vigente na segunda-feira e quantos **foram feitos** (feito / previsto por tipo), ou `sem_semana_padrao` | `semana_padrao.vigente_em` (ADR 0011) |
| `normal` | por tipo de treino do período: quantas métricas ficaram `dentro`, `fora` e `aprendendo` e **o que ficou fora, em texto** (a mesma `diferenca_texto` da linha de base) | `linha_base@3` por treino |
| `carga` | soma da carga da semana (`carga@2`, pontos) **e**, em campo separado, da carga pela PSE (`carga_pse@1`, UA), **nunca somadas entre si** (0013, item 1) | carga por atividade |
| `forma` | CTL, ATL e TSB **no domingo**, com `versao = serie_carga@2`, o estado ("poucos dias de histórico") e a **diferença para o domingo anterior** em texto | `serie_carga_banco` |
| `checkins` | quantos treinos têm check-in; **contagem** dos atalhos marcados (`dor` só como contagem, ver abaixo) | `checkin_treino`, **nunca** a observação livre |

- **Sem datas reais**: os treinos aparecem como "semana 1" e "semana 2" da quinzena; sem nomes, ids, posição ou arquivo. **Sem recuperação** (sono, VFC, FC de repouso) nesta versão: o pedido não a fez e o pacote fica menor.
- **Dor:** só a frase neutra da 0013 (decisão 7), no plural, **fixa**: "Você registrou dor em N treinos." para o atleta, e sem conselho. O texto do **professor** sobre dor é dele.
- **Limite:** o pacote tem até 3.500 caracteres (item 5): se um período trouxer mais tipos do que cabem, entram os **3 tipos com mais treinos**, e o pacote diz `tipos_omitidos = N` (o texto pode dizer que há mais).
- **Versão:** `fatos_periodo@1`. Sobe quando muda um campo, uma unidade, um estado ou o que fica de fora.
- **Oráculo e testes (Meta 17, P4 e P5):** semana com treino em cada dia, semana com buraco, semana sem semana-padrão, semana que cruza uma mudança de vigência, quinzena que cruza o fim de um mês e de um ano, mudança de horário de verão do fuso, semana em curso (sem resumo), valores esperados **calculados à mão**.
- **Quem gera:** o **rascunho** (professor) e o **"Gerar feedback da IA"** (atleta) usam o **mesmo** pacote; muda o prompt (rascunho tem exemplos e `rascunho_prompt@1`; a IA do atleta, `feedback_prompt` do período) e as checagens (item 7).

### 7. Checagens e o aviso de nomes
**Feedback da IA do atleta (treino).** As **mesmas** `checagens_feedback@N` da 0013, sem relaxar nada: texto reprovado **não é gravado** nem chega ao app.
**Feedback da IA do atleta (semana e quinzena).** `checagens_periodo@1`, nova, **reusando** as funções puras e as listas da `checagens_feedback`: números só do pacote (com unidade), números por extenso, diagnóstico, culpa, promessa, causa afirmada, conselho, quem fala, nome fora do pacote; a **forma** muda para **3 a 6 linhas**, até 140 caracteres cada, até **900** no total. Mudar uma lista de lá sobe as duas versões (a regra da 0017).
**Rascunho do professor.** `checagens_rascunho@1`, também sobre as funções puras, **menos estrita onde o texto é do professor** e igual onde a IA poderia inventar:

| Regra | Rascunho |
|---|---|
| Número só do pacote, com a unidade; número por extenso | **vale** (e pega número copiado de um exemplo: o exemplo **não** é fonte de fato) |
| Diagnóstico, promessa, causa afirmada, julgamento, culpa | **vale** |
| Conselho e prescrição ("descanse", "treine", "o ideal é"): a IA não prescreve (Fora da Meta 16) | **vale**; o professor acrescenta o dele |
| `nome_fora_do_pacote`: nome próprio que o pacote não traz | **vale**; **pega o nome que veio de um exemplo** |
| **Cópia literal de exemplo**: 8 palavras seguidas (sem acento e sem diferença de maiúscula) iguais a um trecho de qualquer exemplo do pedido | **nova, reprova** (`copia_de_exemplo`); protege o texto de **outro aluno** de aparecer neste |
| Primeira pessoa, "professor" e "treinador" (o professor fala; é o estilo dele) | **liberados** |
| Forma: 3 a 5 linhas, 140 por linha | trocada: **até 700** caracteres (treino) ou 1.000 (período), **sem Markdown nem emoji**, linhas livres |
| Dor | só a frase neutra e **só se `dor` estiver marcado**; sem parte do corpo |

- **Reprovou:** **uma** nova tentativa, com os **códigos** do motivo no lugar do texto (nunca o texto reprovado de volta, como na 0017). Reprovou de novo: **sem rascunho** (a tela diz "Não consegui preparar o rascunho; escreva você" ou frase da Lia), **nada gravado**, código do motivo na API. Nenhum texto de reserva escrito por regra.
- **O texto do professor não é checado.** Ele é o autor; a API **não** barra o que ele escreve, só o tamanho (item 5) e o formato. Não há filtro de nomes (decisão do Angelo).
- **O aviso de nomes (condição 2).** A tela de escrever (treino, semana e quinzena) mostra, **sempre visível, acima do campo**, o texto **"O seu texto vai à IA como exemplo; evite nomes."** (47 caracteres, texto da Lia na spec; **o texto exato é o desta ADR** até a spec dizer outro, e aí as duas mudam juntas). **Teste por estado** (vazio, digitando, com rascunho, enviado, erro, sem exemplos) confere que o aviso aparece em todos. A API devolve o aviso como **frase pronta** no contrato da tela (`aviso_nomes`), para o app não escrever o texto.
- **O que o texto da IA mostra ao aluno.** Marca **"da IA"** vinda da API (`origem_texto`), em **cada** texto de IA (treino, semana, quinzena, e os antigos mostrados no toque). Sem a marca o texto **não** é entregue.

### 8. Modelo de dados (proposta para o Theo aprovar; a Duda confirma antes da migração `0023`)
Migração **`0023`**, aditiva e reversível. Esta é a **forma**, não o SQL final (nomes, `CHECK` e índices ficam com a Duda, pela convenção do `Base`).

| Tabela | Colunas | Observações |
|---|---|---|
| `feedback_professor` (nova) | `id`; `professor_id` FK `professor.id` `ON DELETE CASCADE`; `atleta_id` FK `atleta.id` `ON DELETE CASCADE`; `escopo` (`treino`, `semana`, `quinzena`); `atividade_id` FK `atividade.id` `ON DELETE CASCADE`, anulável (só em `treino`); `periodo_inicio` date, anulável (segunda-feira; só em `semana` e `quinzena`); `texto` (1 a 1.000); `enviado_em`; `atualizado_em`, **definidos pela aplicação** | `CHECK` de coerência do `escopo` (treino tem `atividade_id` e não tem `periodo_inicio`; período, o contrário); `CHECK` do tamanho (treino até 700); `UNIQUE` por alvo (professor, aluno, escopo e `atividade_id` ou `periodo_inicio`): **um feedback por alvo e professor** (editar substitui). **Só existe linha de feedback enviado**: não há `rascunho`. Sem coluna de "veio do rascunho da IA": é o texto dele |
| `feedback_ia_periodo` (nova) | `id`; `atleta_id` FK `CASCADE`; `escopo`; `periodo_inicio`; `estado` (`pronto`, `sem_feedback`); `motivo`; `texto`; `versao_fatos`, `versao_prompt`, `versao_checagens`; `provedor`; `modelo`; `tentativas`; `exibido_em`; `tentado_em` | mesmo desenho do `feedback_treino` (0013), para semana e quinzena; **sem** `checkin_atualizado_em`: fica **desatualizada** quando o pacote muda (impressão do pacote, como o `clima_visto` do adendo 4 da 0013). `UNIQUE` (atleta, escopo, `periodo_inicio`) |
| `feedback_treino` | **+ `exibido_em`** (datetime com fuso, anulável) | as linhas antigas ficam com `NULL`: **não aparecem até o toque** (item 2). Nada mais muda |
| `uso_ia` (nova) | `id`; `conta_id` FK `conta.id` `ON DELETE CASCADE`; `tipo` (`rascunho`, `feedback_ia`); `ocorrida_em` | só conta chamadas para o limite do item 9 (sem texto, sem pacote); limpeza de linhas com mais de 1 dia, no `limpar-sessoes-expiradas`, como a `tentativa_convite` |

- **Apagar com a conta:** `atleta_id` com `CASCADE` apaga o feedback que o professor escreveu para aquele aluno **e** o da IA; a conta do **professor** excluída apaga o que ele escreveu (`professor_id`). O teste que percorre as tabelas com `atleta_id` **ganha** `feedback_professor`, `feedback_ia_periodo` e `uso_ia` (por conta). **O que já foi ao provedor não se apaga por nós**, como diz o termo.
- **Desconectar** (0018, item 3): **não** apaga `feedback_professor` (item 3, regra 4); as leituras do professor dão `404`; e a transação do desfazer **não** mexe nos exemplos: eles se **filtram na leitura** (regras 2 e 3), sem trabalho de limpeza que se possa esquecer.
- **Leitura do atleta:** `feedback_professor` em cima, `feedback_ia` embaixo (item 2), com `origem_texto` em cada um. **Rotas** (contrato fino na Meta 17, adendo da ADR 0004): `PUT /professores/{id}/alunos/{atleta_id}/feedbacks` (escrever e enviar), `DELETE` (apagar), `POST .../feedbacks/rascunho` (a IA), `POST /atletas/{id}/feedback-ia` (o botão). Todas passam por `atleta_visivel` ou `atleta_da_sessao` com o `id` **da sessão**.
- **Quem escreve só escreve para aluno visível:** professor sem vínculo vivo com consentimento recebe o `404` uniforme da 0018; e **não** pode escrever para alvo de outro aluno (a `atividade_id` é conferida contra o `atleta_id` do caminho).

### 9. Limites de uso e logs
- **Rascunho:** até **10 por hora por professor**; **"Gerar feedback da IA":** até **10 por hora por atleta** (só conta quando **chama** o provedor; mostrar o guardado não conta). `429` com `espere_s` e `espere_texto`, como o chat. Números nossos, sem fonte (o plano gratuito tem limite por minuto e por dia, 0013 item 3); contados pela tabela `uso_ia`, sem contador em memória.
- **Nada em log:** nem o texto do professor, nem os exemplos, nem o pacote, nem o rascunho, nem o texto reprovado, nem a mensagem de exceção. Só o **tipo** da exceção, o `motivo` em código, a duração e a **contagem** de exemplos usados. **Teste** com marcadores sintéticos no texto do professor, no exemplo e na resposta do provedor falso, em sucesso, reprovação e erro: nenhum marcador em `caplog` (nível DEBUG), `stdout`, `stderr` nem mensagem de exceção (o mesmo desenho da 0013, item 3).
- **LLM sempre pela camada trocável** (`app/llm`, `LLM_PROVIDER`, `LLM_MODEL`, LiteLLM): nenhum código novo chama provedor direto. Testes e CI **só com o provedor falso**; a rodada no Groq da Meta 17 é só com fixtures e com o "sim" do Angelo na hora (resposta 5A). **Esta ADR não chamou o Groq.**

## Alternativas consideradas
- **Gerar o rascunho sozinho, ao abrir a tela.** Sairia a pedido de ninguém e gastaria chamadas; descartada: o rascunho é sob o toque do professor (decisão 2).
- **Gravar o rascunho no servidor.** Teria o texto da IA em tabela, a um passo de "enviado no nome dele" por engano; descartada: o rascunho vive na tela, só o enviado é gravado.
- **Usar os exemplos do professor também no "Gerar feedback da IA" do atleta.** Mandaria texto sobre outros alunos ao pedido de um atleta (e atleta sem professor não teria exemplos); descartada (item 3, regra 6; "A confirmar", 1).
- **Mandar o pacote de fatos junto de cada exemplo** (para a IA ver "o que o professor disse diante de que dados"). Melhoraria o estilo, mas levaria fatos de **outros alunos** ao pedido e **dobraria** o tamanho; descartada: só o texto (item 3, regra 5). Reabrir se a rodada do Groq mostrar rascunhos fracos.
- **Filtro de nomes no texto do professor.** O Angelo decidiu pelo aviso (decisão 6); descartada.
- **Apagar os exemplos do aluno ao desconectar** (em vez de filtrar na leitura). Exige lembrar de apagar em cada caminho (atleta, professor, termo velho, conta); descartada: o filtro na leitura vale para todos.
- **Truncar o exemplo com reticências ou resumir por IA.** Reticências viram ruído no estilo; resumir é outra chamada. Descartadas: corta-se no fim da frase.
- **Calendário fixo de quinzenas** (1ª e 3ª semana do mês). Cria casos de borda de mês e de ano e tira a escolha do professor; descartada pela quinzena "terminada na semana S".
- **Regerar os automáticos antigos em lote** para tê-los em dia. Gasta o plano gratuito sem o atleta pedir; descartada pela resposta 2A do Angelo.

## Consequências
- O atleta deixa de receber feedback sem pedir; o professor passa a ser o autor, e a IA fica **visível como IA** e **só por toque**.
- Um dado novo de saúde (o texto do professor, `feedback_professor`) e um de IA por período (`feedback_ia_periodo`), com as regras de dado de saúde das Metas 6 e 9: só no banco, nunca em log, apagado com a conta.
- Os textos de professor viajam ao provedor **como exemplo**, em pedidos sobre **outros** alunos. É risco **aceito** pelo Angelo (sem filtro de nomes) e **contido** pelo teto de 500 caracteres, pela regra de só alunos conectados, pela cópia literal reprovada e pelo `nome_fora_do_pacote`.
- Nascem `rascunho_prompt@1`, `checagens_rascunho@1`, `checagens_periodo@1`, `fatos_periodo@1` e o módulo de limites. **Nenhuma `VERSAO` existente sobe** por esta ADR; mudar uma lista de linguagem sobe as versões ligadas (regra da 0017).
- **Divergência com o `termo@1` (para o Theo e a Nina).** O termo cobre: o feedback do professor como exemplo, vindo de todos os alunos dele e saindo ao desconectar, sem filtro de nomes; o da IA só ao toque e marcado; a mesma regra para os resumos. Ele **não diz** que, quando o **professor** pede o rascunho, o **resumo do treino do aluno** (números, comparação com o normal, clima, carga, esforço, atalhos como a dor) vai ao serviço de IA **a pedido do professor**, e não do aluno; e **não cobre** o pacote do período (carga, forma, semana-padrão). Recomendo **uma frase a mais** no tópico "Feedback do professor como exemplo", dizendo isso. Como o `termo@1` já vale no `main`, a mudança é **`termo@2`**, com novo aceite (a Meta 17 P8). Se o Theo decidir que o texto atual basta, registre-se aqui.
- O **adendo da 0013** (adendo 6) marca o item substituído; o `meta-17-como-rodar` e o glossário (Nina) passam a dizer "feedback do professor" e "da IA".

## Limitações
- **O rascunho não é gravado:** se o professor fechar a tela antes de enviar, perde o texto e pede outro (custa uma chamada do limite de 10 por hora).
- **O estilo é só texto:** sem os fatos do exemplo, a IA imita o tom e o tamanho, não o raciocínio ("dado X, então digo Y"). É o preço de não mandar dado de outro aluno.
- **O texto de uma LLM pode ser inexato mesmo passando nas checagens** (o número bate, a frase interpreta mal); no rascunho **o professor revisa**, no "da IA" **o atleta lê sem revisão**: por isso o da IA segue com as checagens estritas da 0013.
- **A cópia literal de 8 palavras é uma heurística:** não pega paráfrase. Não existe como garantir que a IA não reproduza o sentido de um exemplo; o aviso de nomes e o corte de 500 caracteres reduzem, não eliminam.
- **Semana-padrão é o único "planejado":** sem plano por data, o resumo compara o feito com a semana-padrão vigente, nunca com um treino marcado.
- **O pacote de período omite tipos** quando passa de 3.500 caracteres (item 6); o texto pode dizer que há mais.
- Os limites de 10 por hora e os tamanhos são **números nossos**, a conferir com a rodada do Groq e o uso do piloto.
- Sem aluno real: o `termo@1` é provisório (ADR 0018) e esta ADR só vale para dados sintéticos e o do Angelo até a consulta de LGPD.

## Fora desta ADR
Feedback **mensal**; filtro de nomes; plano por data; a IA mudar o plano ou prescrever treino; aviso por push; recuperação (sono, VFC) no pacote de período; **o feedback do professor visível a outro professor** do mesmo aluno (cada um vê o que escreveu); editar o texto **da IA** (ele é gerado e fica marcado); aluno real e a revisão jurídica do termo; a tela (spec da Lia, P4 da Meta 16); o contrato fino das rotas (adendo da ADR 0004, Meta 17).

## Fontes
Nenhuma fonte de literatura é nova: o pacote de período usa só o que as ADRs 0003, 0010 e 0011 e as notas de métrica já definem (`carga@2`, `serie_carga@2`, `linha_base@3`, semana-padrão). Regra própria do projeto, sem artigo: os tetos de tamanho, a cópia literal de 8 palavras, o corte de exemplo, os limites por hora e as checagens do rascunho (propostas desta ADR; números nossos). A estimativa de **3,5 caracteres por token** é nossa, a conferir. Decisões do Angelo de 29/11 (respostas 1A a 5A no PR #699 e comentário na #658) no Contexto; LiteLLM e Groq como na 0013 e na 0017.

## A confirmar (padrão em negrito; sem resposta, vale o padrão)
1. **O "Gerar feedback da IA" do atleta usa o estilo do professor?** **Não** (item 3, regra 6). *Angelo.*
2. **Treino sem check-in tem o botão e o rascunho?** **Não para a IA do treino e para o rascunho de treino** (o pacote da 0013 exige check-in); **semana e quinzena não exigem** check-in (os treinos sem check-in entram sem a parte do esforço). O professor escreve à mão em qualquer caso. *Angelo.*
3. **O feedback que o professor escreveu continua visível ao aluno depois de desconectar?** **Sim**, só sai dos exemplos e some para o professor (item 3, regra 4). *Angelo.*
4. **Aviso de nomes: texto exato.** **"O seu texto vai à IA como exemplo; evite nomes."** (decisão do Angelo, no termo). *Lia, na spec.*
5. **Os tetos** (700 e 1.000 de escrita; 500 por exemplo; 14.000 no pedido; 3.500 no pacote; 4.000 no prompt) e **os limites de 10 por hora**. **Valem como estão**; ajustam-se na rodada do Groq. *Caio e Theo.*
6. **`termo@2` por causa do rascunho pedido pelo professor.** **Sim**, uma frase a mais (ver "Consequências"). *Theo e Nina.*
7. **O comando `worker.gerar_feedback` fica só para o operador ou sai?** **Fica só para o operador**, sem execução automática. *Duda e Theo.*

## Data e quem decidiu
2026-11-29. Proposta do Caio (ciência), com a Duda para o modelo de dados (item 8). Decisões do Angelo de 29/11 no Contexto. **Status: proposta; o aceite é do Theo.** Issue #702.
