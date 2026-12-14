---
tipo: decisao
status: aceita
dono: caio
atualizado: 2026-12-14
links: [[decisoes/0013-feedback-automatico]], [[decisoes/0017-chat-do-atleta]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0011-linha-de-base-e-semana-padrao]], [[decisoes/0010-carga-de-treino]], [[decisoes/0003-fuso-da-atividade]], [[decisoes/0004-contrato-tela-evolucao]], [[produto/termo-1-texto]], [[produto/roadmap]], [[metricas/checagens-feedback]], [[modulos/camada-llm]], [[glossario]]
---
# ADR: 0019 Feedback escrito pelo professor, rascunho da IA e "Gerar feedback da IA"

> **Aceita pelo Theo em 30/11/2026**, com as respostas do Angelo de 30/11 (issue #702, Meta 16 em paralelo; entrada da Meta 17). O aceite é do Theo. **Aceite: Theo, 30/11/2026.** Os itens 11 e 12 de "A confirmar" ficam para a migração `0023` da Meta 17, com a Duda. **Nenhuma linha de código nem migração muda neste PR.**
> Todos os números, textos e exemplos são **sintéticos**. Feedback do professor, rascunho e texto da IA falam de dado pessoal e de saúde: nada disso, real, no
> repositório, em log ou em captura.
> **Substitui** da [[decisoes/0013-feedback-automatico]] o **item 2, "Quando é gerado"** (só o worker gera, depois do check-in). O resto da 0013 (pacote de
> fatos, checagens, tom, camada de LLM, o que vai ao provedor) **segue valendo** para o feedback da IA; o adendo 6 da 0013 aponta para cá.
> Dá base para a migração `0023` e as issues P2 a P5 da Meta 17. O modelo de dados (item 8) é **proposta para o Theo aprovar**, com a Duda.
> **Ordem das entregas (07/12, decisão do Angelo, item 14 de "PRECISA DO ANGELO" no [[produto/roadmap]]):** a parte de período (item 6, resumos semanal e quinzenal, `fatos_periodo@1` e `checagens_periodo@1`; a #756) sai na **Meta 18**, não na 17. O texto desta ADR não muda e continua sendo o contrato; onde ele diz "Meta 17" para os resumos, leia-se Meta 18. **O `termo@2` não muda por isso** (resposta (a) do Angelo ao item 16, 07/12): sai na Meta 17 já com o item 3 de "Consequências" (resumos), com um aceite só e sem `termo@3`; o texto diz que os resumos ainda vão chegar, para não prometer o que ainda não existe.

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

### Respostas do Angelo (30/11, comentário no PR #719) que esta ADR passa a respeitar
1. **Semanal e quinzenal num cartão no Início** quando há resumo novo (não numa lista na aba Treinos). Efeito aqui: `resumo_visto` (item 8) e a leitura do cartão (item 6).
2. **O professor edita sempre depois de enviar; o aluno vê "editado em dd/mm".** Efeito: `editado_em` e a frase pronta `editado_texto` (itens 1 e 8).
3. **O professor vê, na ficha, o feedback da IA que o aluno gerou, marcado "da IA".** Efeito: leitura do professor (item 1) e o texto **não** entra nos exemplos nem no chat do professor.
4. **O "Gerar feedback da IA" do atleta não usa o estilo do professor** (tom do app, marca "da IA"): é a regra 6 do item 3, agora decidida.
5. **O botão da IA e o rascunho existem também em treino sem check-in.** Efeito: o pacote de fatos passa a funcionar sem check-in e as checagens mudam (item 2A). O Angelo pediu à parte que o check-in não suma depois de 7 dias (issue própria, **fora desta ADR**; a janela da ADR 0012 não muda aqui).
6. **Depois de desconectar, o feedback do professor segue visível ao aluno até a exclusão da conta**; sai dos exemplos (regra 4 do item 3).
7. **`termo@2` com novo aceite, na Meta 17**; o que ele precisa dizer está em "Consequências".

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
  é só o que ele **enviou**. Editar um enviado troca o texto (**sempre pode**, decisão do Angelo): o aluno passa a ver **"editado em dd/mm"**, frase pronta da API (`editado_texto`, data local do aluno, ADR 0003); apagar retira o feedback do aluno. O texto editado é o que vale como exemplo; a **ordem** dos exemplos segue o `enviado_em` original.
- **O professor vê o "da IA" que o aluno gerou** (só depois do toque do aluno, isto é, com `exibido_em`), na ficha, **marcado "da IA"**, por rota de leitura de `/professores/{id}/alunos/{atleta_id}/...` com `atleta_visivel`. Esse texto **não vira exemplo** e **nenhuma ferramenta do chat do professor o devolve**. O aluno **não vê** o rascunho (ele nem é gravado). Os dois textos nunca se misturam: o do professor é `feedback_professor` (item 8) e o da IA é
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
- **O botão aparece sempre** (inclusive com feedback do professor, sem professor vinculado e **sem check-in**, decisão do Angelo). Só o treino **não elegível** (`multiesporte_pai` e `troca`, ADR 0012, item 4) fica sem botão e sem rascunho. A frase "Faça o check-in para ver o feedback" **deixa de existir** (item 2A).
- **A mesma regra** vale para o resumo semanal e o quinzenal (item 6): o toque gera e guarda; o professor escreve quando quiser.

### 2A. Treino sem check-in: o que sai do pacote e como as checagens ficam
A 0013 (decisão 5 e item 1) só montava o pacote com check-in. Agora o `fatos_treino` **funciona sem check-in**; sobe para **`fatos_treino@3`** (muda um estado, regra de versão da 0013). Vale para o feedback da IA do atleta **e** para o rascunho do professor.

| Bloco | Sem check-in | Observação |
|---|---|---|
| `treino`, `linha_base`, `esforcos`, `clima`, `recuperacao`, `carga` | **iguais** | não dependem do check-in |
| `checkin` | `{"estado": "sem_checkin"}` e **nada mais**: sem `pse`, `sensacao`, `nada_a_relatar` nem `atalhos` | o estado é explícito (a 0013: "todo bloco diz o seu estado") |
| `carga_pse` | `{"estado": "sem_checkin"}`, sem `valor` | a PSE vem do check-in; **sem PSE não há UA** |
| não elegível | continua sem pacote | `multiesporte_pai` e `troca` |

**Checagens** (`checagens_feedback@7` para o feedback da IA; as mesmas regras entram na `checagens_rascunho@1`). Com `checkin.estado = sem_checkin`:
- **`checkin_inexistente_citado` (nova):** reprova texto que fale de esforço, sensação (a do atleta, não a térmica do clima), PSE, UA, atalho (cansaço, sono ruim, calor, estresse), "nada a relatar" ou **dor**. Dor sem check-in não existe: a frase da decisão 7 **não** pode aparecer (`dor_regra` e `dor_nao_marcada` já reprovam; a nova pega as demais).
- **Uma frase neutra é permitida:** "Sem check-in neste treino." (uma vez, sem culpa nem conselho: não pode dizer "faça" nem "esqueceu"). Não é obrigatória.
- **Números:** a conferência de número contra o pacote não muda; como não há `pse_texto` nem `carga_pse`, qualquer "UA" reprova por `numero_fora_do_pacote`.
- **Forma:** o mínimo de linhas cai de **3 para 2** quando `sem_checkin`, só para o treino (o caso mais magro, natação sem tipo e sem carga, tem treino, "sem comparação" e "sem carga": 2 a 3 linhas); teto de 5 e 140 por linha seguem. **Teste:** a fixture sintética "natação sem tipo e sem check-in" fecha com 2 linhas e passa; um texto de 1 linha reprova.
- **Desatualizado:** o feedback gerado sem check-in fica `desatualizado` (motivo `checkin`) quando o atleta **faz o check-in depois**, e o toque seguinte gera de novo (item 2). O motivo existe hoje para o check-in editado; aqui ele vale também para "apareceu".
- **Testes:** o oráculo ganha os casos sem check-in (corrida leve, intervalado, natação) com **textos bons que passam** e **textos ruins que reprovam** (cita esforço, sensação, UA, dor, atalho); um teste confere que `fatos_treino` sem check-in **não** leva nenhum campo do check-in, nem o texto livre.
- O rascunho do professor, sem check-in, sai com os mesmos fatos e as mesmas proibições; o professor completa o que souber.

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
sobre **qualquer** semana ou quinzena fechada das **últimas 12 semanas** (a janela da linha de base). Chave do período: a **segunda-feira da primeira semana** mais o escopo. **Onde o atleta o vê:** num **cartão no Início**, não numa lista (decisão do Angelo). O cartão aparece quando há um resumo **novo**: um feedback do professor de semana ou quinzena **enviado ou editado** depois do último que o atleta abriu, **ou** a última semana fechada com treino que ele ainda não abriu (e então o cartão traz o botão "Gerar feedback da IA"; para o atleta sem professor, só essa segunda condição). "Abriu" = o toque no cartão, gravado em `resumo_visto` (item 8). A semana ou a quinzena **só entra no cartão por esse caminho**; o desenho do cartão é da Lia. Sem treino no período: **não há resumo** (a tela diz
"Sem treinos nesta semana"; o professor ainda pode escrever à mão).

**O pacote** (função pura em `app/explicacao/fatos_periodo.py`, sem banco, sem rede, sem IA; só números que o código já calcula, cada um com o **`*_texto` pronto**; nenhuma conta nova e **nenhuma causa afirmada**, como na 0013):

| Bloco | O que leva | Origem |
|---|---|---|
| `periodo` | `escopo` (`semana`, `quinzena`), número de semanas, treinos feitos, duração e distância totais em texto, por modalidade | atividades do período |
| `semana_padrao` | por semana: tipos **previstos** pela semana-padrão vigente na segunda-feira e quantos **foram feitos** (feito / previsto por tipo), ou `sem_semana_padrao` | `semana_padrao.vigente_em` (ADR 0011) |
| `normal` | por tipo de treino do período: quantas métricas ficaram `dentro`, `fora` e `aprendendo` e **o que ficou fora, em texto** (a mesma `diferenca_texto` da linha de base) | `linha_base@3` por treino |
| `carga` | soma da carga da semana (`carga@2`, pontos) **e**, em campo separado, da carga pela PSE (`carga_pse@1`, UA), **nunca somadas entre si** (0013, item 1) | carga por atividade |
| `forma` | CTL, ATL e TSB **no domingo**, com `versao = serie_carga@2`, o estado ("poucos dias de histórico") e a **diferença para o domingo anterior** em texto | `serie_carga_banco` |
| `checkins` | quantos treinos têm check-in **e quantos não têm** (os sem check-in contam no resto do pacote e saem só da parte de esforço e atalhos); **contagem** dos atalhos marcados (`dor` só como contagem, ver abaixo) | `checkin_treino`, **nunca** a observação livre |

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
| `feedback_professor` (nova) | `id`; `professor_id` FK `professor.id` `ON DELETE CASCADE`; `atleta_id` FK `atleta.id` `ON DELETE CASCADE`; `escopo` (`treino`, `semana`, `quinzena`); `atividade_id` FK `atividade.id` `ON DELETE CASCADE`, anulável (só em `treino`); `periodo_inicio` date, anulável (segunda-feira; só em `semana` e `quinzena`); `texto` (1 a 1.000); `enviado_em`; `editado_em` (anulável: preenchido quando o texto muda depois de enviado; é o que o aluno vê como "editado em dd/mm"); `atualizado_em`, **definidos pela aplicação** | `CHECK` de coerência do `escopo` (treino tem `atividade_id` e não tem `periodo_inicio`; período, o contrário); `CHECK` do tamanho (treino até 700); `UNIQUE` por alvo (professor, aluno, escopo e `atividade_id` ou `periodo_inicio`): **um feedback por alvo e professor** (editar substitui). **Só existe linha de feedback enviado**: não há `rascunho`. Sem coluna de "veio do rascunho da IA": é o texto dele |
| `feedback_ia_periodo` (nova) | `id`; `atleta_id` FK `CASCADE`; `escopo`; `periodo_inicio`; `estado` (`pronto`, `sem_feedback`); `motivo`; `texto`; `versao_fatos`, `versao_prompt`, `versao_checagens`; `provedor`; `modelo`; `tentativas`; `exibido_em`; `tentado_em` | mesmo desenho do `feedback_treino` (0013), para semana e quinzena; **sem** `checkin_atualizado_em`: fica **desatualizada** quando o pacote muda (impressão do pacote, como o `clima_visto` do adendo 4 da 0013). `UNIQUE` (atleta, escopo, `periodo_inicio`) |
| `feedback_treino` | **+ `exibido_em`** (datetime com fuso, anulável); **+ `atividade_id`** (FK `atividade.id` `ON DELETE CASCADE`, preenchida nas linhas antigas pelo check-in); **`checkin_id` passa a anulável**; **`checkin_atualizado_em` passa a anulável** | as linhas antigas ficam com `exibido_em` `NULL`: **não aparecem até o toque** (item 2). O feedback **sem check-in** (item 2A) tem `checkin_id` nulo; `UNIQUE (atividade_id)` no lugar do `UNIQUE (checkin_id)` (um feedback da IA por treino); o `CHECK` `estado_campos` e a coerência `checkin_id`/`checkin_atualizado_em` (os dois nulos ou os dois preenchidos) a Duda reescreve. Apagar o check-in **continua** apagando o feedback gerado a partir dele (a cascata deixa de ser do banco: passa a ser por código e teste, a Duda propõe; alternativa: tabela própria para o feedback sem check-in) |
| `resumo_visto` (nova) | `id`; `atleta_id` FK `CASCADE`; `escopo` (`semana`, `quinzena`); `periodo_inicio`; `visto_em` | só diz que o atleta abriu o cartão do Início daquele período (item 6); `UNIQUE` (atleta, escopo, período); apagada com a conta |
| `uso_ia` (nova) | `id`; `conta_id` FK `conta.id` `ON DELETE CASCADE`; `tipo` (`rascunho`, `feedback_ia`); `ocorrida_em` | só conta chamadas para o limite do item 9 (sem texto, sem pacote); limpeza de linhas com mais de 1 dia, no `limpar-sessoes-expiradas`, como a `tentativa_convite` |

- **Apagar com a conta:** `atleta_id` com `CASCADE` apaga o feedback que o professor escreveu para aquele aluno **e** o da IA; a conta do **professor** excluída apaga o que ele escreveu (`professor_id`). O teste que percorre as tabelas com `atleta_id` **ganha** `feedback_professor`, `feedback_ia_periodo` e `uso_ia` (por conta). **O que já foi ao provedor não se apaga por nós**, como diz o termo.
- **Desconectar** (0018, item 3): **não** apaga `feedback_professor` (item 3, regra 4); as leituras do professor dão `404`; e a transação do desfazer **não** mexe nos exemplos: eles se **filtram na leitura** (regras 2 e 3), sem trabalho de limpeza que se possa esquecer.
- **Leitura do professor:** o `GET` da ficha traz o `feedback_ia` do aluno **só com `exibido_em`**, marcado "da IA" (`origem_texto`), e o `feedback_professor` dele. Nada disso entra no chat do professor (ADR 0017, adendo 1) nem nos exemplos.
- **Leitura do atleta:** `feedback_professor` em cima, `feedback_ia` embaixo (item 2), com `origem_texto` em cada um, e `editado_texto` no do professor quando há `editado_em`. **Rotas** (contrato fino na Meta 17, adendo da ADR 0004): `PUT /professores/{id}/alunos/{atleta_id}/feedbacks` (escrever e enviar), `DELETE` (apagar), `POST .../feedbacks/rascunho` (a IA), `POST /atletas/{id}/feedback-ia` (o botão). Todas passam por `atleta_visivel` ou `atleta_da_sessao` com o `id` **da sessão**.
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
- **`termo@2` com novo aceite, na Meta 17 (decisão do Angelo, 30/11).** O `termo@1` não diz tudo o que esta ADR faz. O `termo@2` precisa dizer, **em texto simples**, e só vale quando a Meta 17 for ao ar (para não prometer o que não existe; os vínculos na `@1` caem para "sem consentimento" até o novo aceite, como na 0018):
  1. **Rascunho pedido pelo professor:** quando o professor pede o rascunho, o **resumo do treino do aluno** (números, comparação com o normal, clima, carga e, quando existem, esforço, sensação, atalhos como a dor, sono, VFC e FC de repouso) vai ao serviço de IA **a pedido do professor**, e não do aluno; sem a observação escrita e sem datas.
  2. **Treino sem check-in:** o resumo vai sem a parte do check-in, e o feedback da IA e o rascunho existem mesmo assim.
  3. **Resumos semanal e quinzenal:** vai ao serviço o resumo do período (treinos feitos, comparação com a semana-padrão e com o normal, carga, forma e a contagem dos check-ins e dos atalhos), sem datas, sem a observação e sem sono.
  4. **O professor vê o feedback da IA que o aluno gerou**, marcado "da IA", e vê **o que o aluno vê** do feedback (`ve[]`, item "O feedback de cada treino").
  5. **O professor pode editar o feedback depois de enviar**; o aluno vê "editado em dd/mm". Depois de desconectar, o feedback que ele escreveu **continua visível ao aluno** até a exclusão da conta, e **deixa de servir de exemplo**.
  6. **O feedback da IA do aluno não usa os textos do professor** como exemplo; e a frase "hoje ele é gerado sozinho depois que você registra o check-in" **sai**: o da IA só nasce no toque (os já gerados ficam e só aparecem no toque).
  7. **Continuam:** o professor não vê a Evolução nem as conversas do chat; o chat do professor não lê os feedbacks; o aviso de nomes para o professor; provisório até a consulta de LGPD.
  8. **Escopo (`ve[]`/`nao_ve[]`):** o item 4 da lista `ve[]` ("O feedback de cada treino") passa a dizer "O feedback de cada treino, o escrito por ele e o da IA que você gerou". Texto e listas mudam **juntos** ([[produto/termo-1-texto]] vira a fonte do `@2`; a Nina escreve, o Caio revisa o que vai à IA).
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

## A confirmar
### Respondidos pelo Angelo em 30/11 (comentário no PR #719)
1. **O "Gerar feedback da IA" do atleta usa o estilo do professor?** **Não.** (Resposta 4a; item 3, regra 6.)
2. **Treino sem check-in tem o botão e o rascunho?** **Sim**, também (resposta 5b; item 2A). O pacote funciona sem check-in. Semana e quinzena também não exigem.
3. **O feedback do professor continua visível ao aluno depois de desconectar?** **Sim, até a exclusão da conta**; sai dos exemplos. (Resposta 6a.)
4. **Onde o resumo semanal e o quinzenal aparecem:** **cartão no Início**, quando há resumo novo (resposta 1b; item 6).
5. **O professor pode editar depois de enviar?** **Sim, sempre**; o aluno vê "editado em dd/mm" (resposta 2a).
6. **O professor vê o feedback da IA que o aluno gerou?** **Sim**, na ficha, marcado "da IA" (resposta 3a).
7. **`termo@2` com novo aceite, na Meta 17.** **Sim** (resposta 7a; lista em "Consequências").

### Com o padrão (Caio, Theo, Duda, Lia)
8. **Aviso de nomes: texto exato.** **"O seu texto vai à IA como exemplo; evite nomes."** (decisão do Angelo, no termo). *Lia, na spec.*
9. **Os tetos** (700 e 1.000 de escrita; 500 por exemplo; 14.000 no pedido; 3.500 no pacote; 4.000 no prompt) e **os limites de 10 por hora**. **Valem como estão**; ajustam-se na rodada do Groq. *Caio e Theo.*
10. **O comando `worker.gerar_feedback` fica só para o operador ou sai?** **Fica só para o operador**, sem execução automática. *Duda e Theo.*
11. **Feedback sem check-in: tabela própria ou colunas anuláveis em `feedback_treino`** (item 8). **Colunas anuláveis**; a alternativa é uma tabela própria, que mantém a cascata do banco. **Fica para a migração `0023` da Meta 17** (Theo, 30/11). *Duda e Theo.* **Aceito no adendo 1 (colunas anuláveis), Theo, 07/12.**
12. **Mínimo de 2 linhas** no feedback da IA de treino sem check-in (item 2A). **Sim**, para a fixture mais magra. **Confirmado na migração `0023` e no oráculo da Meta 17** (Theo, 30/11). *Caio e Duda.* **Aceito no adendo 1 (sim, 2 linhas), Theo, 07/12; regra conferida pelo Caio em 07/12 (#770); a implementação ele confere na #755.**
13. **Check-in de treino antigo (sem o limite de 7 dias):** pedido do Angelo, **issue #727**, fora desta ADR; a Duda faz o adendo da ADR 0012 (`PRAZO_DIAS = 7`). *Duda.*

## Data e quem decidiu
2026-11-29. Proposta do Caio (ciência), com a Duda para o modelo de dados (item 8). Decisões do Angelo de 29/11 e respostas de 30/11 no Contexto. **Status: aceita. Aceite: Theo, 30/11/2026.** Issue #702.

## Adendo 1 (2026-12-07): itens 11 e 12 e o que a migração `0023` fixou (#753)
**Status: aceito pelo Theo em 07/12/2026** (PR #769; mudança no modelo de dados). Proposta da Duda. A FK de `checkin_id` fica **sem `ON DELETE`**, como proposto. A regra do item 12 foi conferida pelo Caio em 07/12 (abaixo); falta conferir a implementação na #755.

### Item 11: colunas anuláveis em `feedback_treino`
**Aceito: colunas anuláveis** (o padrão desta ADR), não tabela própria.
- Um treino tem **um** feedback da IA, com ou sem check-in: o `UNIQUE (atividade_id)` garante isso no banco. Com duas tabelas, não haveria como garantir, e o texto gerado sem check-in teria de mudar de tabela quando o atleta fizesse o check-in.
- Leitura, "desatualizado", exclusão da conta e `apagar_recuperacao` ficam num lugar só.
- **Preço:** a cascata do check-in sai do banco. A FK de `checkin_id` fica **sem `ON DELETE`** (nem `CASCADE` nem `SET NULL`): um caminho que apague check-in sem apagar antes o feedback **falha com erro de chave estrangeira**, em vez de deixar texto de saúde para trás. No código: `apagar_checkin` apaga pela relação do ORM e `apagar_checkins_e_feedbacks_do_atleta` e a exclusão da conta apagam o feedback antes. Há teste de cada um.
- **Alternativa não adotada** (Theo, 07/12): uma FK anulável com `ON DELETE CASCADE` manteria a cascata do banco como rede de segurança. Ficou a cascata por código, como pedem o item 8 e a #753.
- Apagar a **atividade** continua apagando tudo pelo banco (`ON DELETE CASCADE` em `atividade_id`).
- Apagar o check-in **não** apaga o feedback gerado **sem** check-in (ele não veio do check-in).

### Item 12: mínimo de 2 linhas sem check-in
**Aceito: sim**, só para o feedback da IA de **treino** com `checkin.estado = sem_checkin`; com check-in segue 3; teto de 5 linhas e 140 por linha. É regra de `checagens_feedback@7`, **não do banco** (o `CHECK` mede só caracteres, 1 a 700). Quem implementa é a Meta 17 (#755, com o oráculo da #757), com o teste do item 2A. **Não foi testado aqui:** `fatos_treino@3` e `checagens_feedback@7` ainda não existem.

**Conferência do Caio (07/12, [comentário no #770](https://github.com/pelabdang/treino-contexto/pull/770#issuecomment-7486384080)):** regra confirmada. Vale 2 linhas só no feedback da IA de treino com `sem_checkin`; não vale para período (3 a 6) nem muda o rascunho. Ele rodou a `checagens_feedback@6` sobre os textos sem check-in das fixtures, com o mínimo trocado só em memória: com 3, a boa de natação com 2 linhas reprova por `forma_linhas`; com 2, passa; o texto de 1 linha segue reprovando. **Condição:** o mínimo 2 e o `checkin_inexistente_citado` entram no mesmo PR da #755 (ADR 0004, adendo 25).

### O que a `0023` fixou além da tabela do item 8
1. `feedback_treino.atividade_id` é **`NOT NULL`** (a frase da #753 pode ser lida como "anulável"; anulável, o `UNIQUE` deixaria passar vários feedbacks sem atividade).
2. O `CHECK` `estado_campos` **não muda**; a coerência nova é o `CHECK` `checkin_par` (`checkin_id` e `checkin_atualizado_em` os dois nulos ou os dois preenchidos). Índice simples em `checkin_id` no lugar do `UNIQUE`.
3. `feedback_ia_periodo` ganha **`pacote_visto`** (`String(64)`, obrigatória): é a "impressão do pacote" da observação do item 8, que a lista de colunas não trazia.
4. `feedback_ia_periodo.motivo` aceita os de `feedback_treino` e **`pedido_grande_demais`** (item 5); o texto vai até **900** (item 7).
5. `feedback_professor`: **dois `UNIQUE`**, (professor, aluno, `atividade_id`) e (professor, aluno, escopo, `periodo_inicio`). Como `NULL` não colide, cada um vale só para o seu tipo de alvo, no SQLite e no Postgres.
6. **Fica com a aplicação, não com o banco:** `periodo_inicio` ser segunda-feira e a `atividade_id` ser do aluno da linha.
7. `uso_ia` com mais de 1 dia é apagada por `limpar_expiradas` (`worker.conta`), sem mudar a saída do comando.
8. O `downgrade` **apaga** os feedbacks sem check-in, o `exibido_em` e as quatro tabelas novas (com os textos do professor).

### Fora da `0023` (fica para as próximas issues)
- **Exemplos sem aluno desconectado:** a `0023` só garante que desconectar **não apaga** `feedback_professor`; o filtro na leitura (item 3, regras 2 e 3) e o teste da condição 1 são da #754.
- Rotas, fim do automático, `GET` sem texto antes do toque e limite por hora: #754 a #756. O `GET` de hoje e o `worker.gerar_feedback` se comportam como antes.
- **Atenção na #755:** o feedback sem check-in não aparece por `CheckinTreino.feedback`; é preciso ler por `atividade_id`, tratar `checkin_atualizado_em` nulo no "desatualizado" e decidir o que acontece com `exibido_em` ao gerar de novo. Hoje o worker, ao gerar para um treino que ganhou check-in, **substitui** a linha sem check-in.

## Adendo 2 (2026-12-14): recuperação nos resumos, só o princípio (#779)
**Status: proposto pelo Caio, para o aceite do Theo.** Só texto: nenhuma linha de código, de teste ou de migração muda neste PR.

**Decisão do Angelo (08/12, "sim" de princípio; registrada pelo Theo na #760 e no item 18 de "PRECISA DO ANGELO" no [[produto/roadmap]]):** **sono, VFC e FC de repouso entram nos resumos semanal e quinzenal.**

### O que passa a valer no lugar de "sem sono"
- No item 6, a linha "**Sem recuperação** (sono, VFC, FC de repouso) nesta versão" e, em "Consequências", o item 3 ("sem datas, sem a observação e sem sono") **deixam de ser a regra de princípio** para os resumos. A regra passa a ser: **os resumos semanal e quinzenal levam recuperação (sono, VFC e FC de repouso)**.
- Em "Fora desta ADR", "recuperação (sono, VFC) no pacote de período" deixa de estar fora **como princípio**; a forma continua fora (abaixo).
- O resto dos itens 6 e 7 não muda: períodos, cartão no Início, só números que o código calcula, nenhuma causa afirmada, sem datas reais, sem a observação livre.

### O que este adendo não faz
- **Não** define a metodologia: medidas, **mínimo de noites**, **comparação** (com o quê e em que janela) e **frases** ficam para a **P0 da Meta 18**, que decide **como** a recuperação entra, não **se**.
- **Não** muda `fatos_periodo`, `checagens_periodo` nem o `termo@2`. `fatos_periodo@1` e as checagens atuais seguem valendo, sem recuperação, até alguém implementar.

### Implementação: fora da Meta 17 e fora da Meta 18
- A implementação (mexer em `fatos_periodo`, nas checagens de período e no `termo@2` com **novo aceite** dos alunos) **não entra na Meta 17 nem na Meta 18**. Fica para uma meta depois da 18, ainda sem número. A Meta 18 entrega a P0 (a decisão escrita), não o código.
- Ao implementar, `fatos_periodo` sobe de versão (regra do item 6: sobe quando muda um campo, uma unidade, um estado ou o que fica de fora) e as checagens do item 7 ganham a parte de recuperação, com oráculo calculado à mão.

### O que vai à IA até lá
- **Nada muda.** Enquanto o `termo@2` não for **aceito pelos alunos** com a recuperação nos resumos, o pacote de período **não leva** sono, VFC nem FC de repouso ao serviço de IA. O princípio decidido não autoriza o envio: o que vai ao provedor é o que o termo aceito cobre (item 4).
- O `termo@2` da Meta 17 diz que os resumos ainda vão chegar, em vez de "sem sono" (item 18 do roadmap, #760). Se a P0 da Meta 18 pedir algo que o `@2` não cobre, o assunto volta ao Angelo antes de fechar (seria `termo@3`).
- O item 1 de "Consequências" (rascunho do **treino**, que já leva sono, VFC e FC de repouso quando existem) não é tocado.

### Em aberto
1. Quais medidas entram (por exemplo, duração do sono, VFC, FC de repouso) e em que unidade: P0 da Meta 18.
2. Mínimo de noites com dado no período, e o que dizer abaixo dele: P0 da Meta 18.
3. Comparação (com a linha de base do atleta, com o período anterior ou outra) e a janela: P0 da Meta 18.
4. Frases e o que o texto nunca afirma (a regra de "nenhuma causa afirmada" segue): P0 da Meta 18.
5. Qual meta implementa e a redação final do `termo@2` com a recuperação: depende da P0 e do aceite dos alunos.
6. Se o atleta sem professor (botão "Gerar feedback da IA" no período) segue o mesmo caminho do rascunho do professor: a decisão do Angelo não disse; fica para a P0.

**Fonte:** decisão do Angelo de 08/12 (item 18 de "PRECISA DO ANGELO", [[produto/roadmap]]); issue #779. **Aceite:** pendente (Theo).
