---
tipo: decisao
status: proposta
dono: duda
atualizado: 2026-11-28
links: [[design/telas/professor-e-conexoes]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0015-caixa-do-dia-do-professor]], [[decisoes/0016-login-e-deploy-do-piloto]], [[decisoes/0017-chat-do-atleta]], [[produto/roadmap]], [[modulos/api]], [[modulos/banco]], [[glossario]]
---
# ADR: 0018 Conexões professor e atleta por código de convite

> **Proposta** (issue #607, Meta 14 em paralelo; implementação na Meta 15), para o Theo revisar e o Angelo aceitar antes da Meta 15.
> **Nenhuma linha de código nem migração muda neste PR.** Todos os códigos, nomes e números abaixo são **sintéticos**.
> Consentimento e vínculo falam de dado pessoal e de saúde: nada disso, real, no repositório, em log, em captura ou em fixture.
> A Lia desenhou as telas em [[design/telas/professor-e-conexoes]] (#606, PR #645) e deixou dúvidas de contrato A a H: o item 9 responde uma a uma.
> O que o Angelo precisa decidir está em "A confirmar", cada ponto com opções e uma recomendação (itens 1 a 8 mudam o produto).

## Contexto
Hoje o vínculo professor-atleta é criado **pelo operador**, por comando, sem consentimento; o atleta aceita depois, em "Aguardando você" (ADR 0016, itens 7 e 9, decisões 7 e 9 do Theo). Isso serviu ao piloto de 1 professor e 10 atletas sintéticos, mas não escala e põe o operador no meio de uma relação que é entre os dois.

### Decisões do Angelo (28/11) que esta ADR respeita
- **Decisão 5:** a conexão é por **código de convite gerado pelo professor**; o **aceite do atleta vale também como consentimento**.
- **Decisão 6:** um papel por conta (ADR 0016). Professor e atleta são contas diferentes.
- **Decisão 7:** o professor vê **tudo, menos a Evolução e as conversas do atleta com o chat**, e terá chat próprio sobre cada aluno (Meta 16). Contexto dado por ele: o professor passa o treino em outra plataforma e aqui só fazemos o check-in; por isso, sem restrições ao professor. O termo muda (Meta 15, com a Nina).
- Fora desta meta: e-mail de convite, aluno real (consulta de LGPD).

### O que o código do `main` mostra (conferido em 28/11)
- `vinculo_professor_atleta` tem chave `(professor_id, atleta_id)`, `consentimento_em`, `termo_versao` e `consentimento_revogado_em`. `atletas_do_professor(professor_id, agora)` (em `servicos/professor.py`) é **a única** função que decide **quem** o professor vê: consentimento dado até `agora`, não revogado, na versão vigente do termo (`TERMO_VIGENTE = "termo@0-provisorio"`).
- `servicos/consentimento.py` aceita e revoga e grava `consentimento_evento` (`acao` só `aceito` ou `revogado`, por `CHECK`).
- A última migração é `0020`; a desta ADR seria a `0021`.
- Hoje o professor só lê o aluno pela **caixa do dia** (ADR 0016, "A confirmar" 9): a decisão 7 pede mais rotas, e é isso que o item 6 trata.

## Decisão

### 1. O código de convite
| Pergunta | Proposta (recomendada) | Alternativa |
|---|---|---|
| **Quem gera** | só o **professor**, na própria sessão (`POST /professores/{id}/convites`). O atleta não gera, o operador só em emergência (item 7) | professor ou atleta gera, e o outro aceita (dobra as telas e o risco de pedido não solicitado) |
| **Formato** | **8 caracteres** de um alfabeto de **31 símbolos**: letras maiúsculas e dígitos **sem `0`, `O`, `1`, `I` e `L`** (`23456789ABCDEFGHJKMNPQRSTUVWXYZ`), mostrado como `XXXX-XXXX` (pedido da Lia). 31⁸ ≈ 8,5 × 10¹¹ (cerca de 39,6 bits), de `secrets.choice`. Na entrada, o servidor ignora hífen e espaço e passa para maiúsculas; não corrige `0` em `O`: o que o alfabeto não emite não vale | 6 caracteres (cerca de 30 bits): mais fácil de digitar, quase 1000 vezes mais fácil de adivinhar |
| **Validade** | **48 horas** desde a criação (`expira_em` gravado, comparado com `agora` com fuso; o app só formata a data) | 7 dias: o atleta tem mais tempo de ver a mensagem, e um código vazado vale por mais tempo. Ver "A confirmar", 1 |
| **Uso único?** | **Sim**: um código liga **um** atleta e morre (`usado_em`). Para outro aluno, outro código | Uso múltiplo (um código para a turma): qualquer pessoa que veja o código entra na lista do professor e passa a ser vista por ele. Recusado |
| **Limites do professor** | até **20 convites abertos** ao mesmo tempo (`409` `limite_de_convites_abertos`; a faixa da Lia aceita `409` ou `429`, fica o `409`: não há tempo a esperar, é cancelar um) e **10 criados por hora** (`429` com `espere_s` e `espere_texto`) | sem limite: abre porta para lixo e para força bruta mais barata |
| **Cancelar** | o professor cancela um convite aberto (`DELETE /professores/{id}/convites/{convite_id}`, vira `cancelado_em`) | só esperar expirar |
| **Etiqueta** | `etiqueta` **opcional**, até 40 caracteres, que o professor digita ao gerar ("Ana") só para se achar na lista de abertos. **Nunca** vai ao atleta nem à consulta; é **apagada** quando o convite é usado, cancelado ou vence (comando de limpeza) | sem etiqueta: o professor com vários abertos não distingue um do outro. Ver "A confirmar", 6 |
| **Como o professor vê** | o código aparece **uma vez**, na resposta da criação (o cartão "Seu código" da Lia); depois a lista mostra só `estado` (`aberto`, `usado`, `cancelado`, `vencido`), `expira_em` e a etiqueta | guardar o código em claro para reexibir: um vazamento do banco entregaria convites ativos |

**No banco só o hash** (SHA-256 do código normalizado). Registrado como limite: 40 bits dá para quebrar offline com GPU se alguém tiver o banco, mas a janela é de 48 horas, o código é de uso único e quem tem o banco já tem coisa pior; um `pepper` em segredo do provedor seria possível, mas a ADR 0016 evitou segredo de assinatura (ver "A confirmar", 9). O código **nunca** vai em log, em caminho nem em query string: só no corpo do `POST`.

**Entrega do código:** fora do app (o professor copia e manda por onde já conversa com o aluno). Sem e-mail (fora desta meta).

### 2. O aceite que cria vínculo e consentimento juntos
Dois passos, para o atleta **ver o termo e o professor antes** de consentir (consentimento de dado de saúde tem de ser informado; um botão que aceita sem mostrar o texto não serve):

1. `POST /atletas/{id}/convites/consulta`, corpo `{codigo}`: **não cria nada e não consome**. `200` com `{professor: {nome}, termo: {versao, provisorio, texto, escopo: {ve[], nao_ve[]}}}`; qualquer código que não valha dá o mesmo `404` `convite_invalido` (a spec pensou num campo `valido`; fica o `404`, para a resposta não ensinar a adivinhar). Falha conta na janela do item 5, e o `429` traz `espere_s` **e** `espere_texto` pronto (como o chat), para o app não calcular o tempo.
2. `POST /atletas/{id}/conexoes`, corpo `{codigo, termo_versao}`: numa **única transação**,
   - marca o convite (`usado_em`, `atleta_id`) com `UPDATE ... WHERE usado_em IS NULL AND cancelado_em IS NULL AND expira_em > :agora` e confere que **uma** linha mudou (duas pessoas usando o mesmo código ao mesmo tempo: só uma ganha, a outra recebe o erro uniforme);
   - cria o vínculo, ou **reativa** o existente (criado pelo operador, ou desfeito antes): `consentimento_em = agora`, `termo_versao = TERMO_VIGENTE`, `consentimento_revogado_em = NULL`, `desfeito_em = NULL`, `convite_id` do convite;
   - acrescenta `consentimento_evento` `aceito` (mesma regra do item 7 da ADR 0016) e um evento de conexão (item 3);
   - recusa com `409` `termo_desatualizado` se `termo_versao` não for a vigente (o app refaz a consulta e mostra o termo novo).
   - Se o atleta **já tem** esse professor com consentimento ativo: `409` `ja_conectado`, **sem gastar** o código.

O `atleta_id` vem da **sessão** (como em todo o resto da ADR 0016): atleta cujo id não é o da sessão recebe o `404` de sempre. O professor não é avisado por push nem e-mail; o aluno aparece na lista dele (item 4).

### 3. Desfazer, pelos dois lados
- **Atleta desconecta** (`DELETE /atletas/{id}/conexoes/{professor_id}`): grava `consentimento_revogado_em = agora`, `desfeito_em = agora`, `desfeito_por = 'atleta'`. **Efeito imediato**: o professor deixa de ver o atleta na próxima leitura (o filtro é calculado a cada leitura). Dados do atleta **não** são apagados (apagar é a exclusão de conta, ADR 0016, item 9). O tipo que o professor confirmou no treino **continua** (como no item 7 da ADR 0016).
- **Professor desfaz** (`DELETE /professores/{id}/alunos/{atleta_id}`): grava `desfeito_em = agora`, `desfeito_por = 'professor'`. Não mexe no consentimento do atleta (ele não revogou nada), mas sem vínculo o professor não vê mais nada. Aluno que não está no filtro: o mesmo `404` de aluno inexistente.
- **Reconectar** é sempre com **código novo** (o aceite reativa a mesma linha do vínculo, ver item 2). Assim ninguém é religado por engano e o consentimento é sempre um ato novo, com a versão do termo vigente.
- **Evento:** `consentimento_evento` ganha as ações `desfeito_pelo_professor` (o `CHECK` passa a `aceito`, `revogado`, `desfeito_pelo_professor`) e a coluna `convite_id` anulável. Continua **só acrescenta, nunca altera**.
- **O que cada lado vê depois:** a conexão **some das duas listas** (a spec da Lia: sem tela morta). A linha do vínculo fica no banco como **registro** (`desfeito_em`, `desfeito_por`, nunca devolvidos por rota) para a trilha de LGPD. O professor que estava dentro da ficha recebe, na leitura seguinte, o mesmo `404` de aluno inexistente (**não `403`**: não confirma que existiu) e o app mostra "Esta conexão foi desfeita", sem dizer quem desfez. Sem aviso por push a nenhum lado (ver "A confirmar", 7).
- **Conversas do chat do professor sobre aquele aluno** (Meta 16): **apagadas na mesma transação** do desfazer (são perguntas sobre dado que ele deixou de poder ver). Reconectar não as traz de volta. Alternativa em "A confirmar", 5. Isso exige que a `conversa` do professor guarde o `atleta_id` do aluno (ADR 0017, item 7, a confirmar na Meta 16).

### 4. O que muda nos itens 7 e 9 da ADR 0016 (se esta ADR for aceita)
| ADR 0016 | Hoje | Depois |
|---|---|---|
| **Decisão 7 do Theo** (vínculo criado pelo operador, sem convite por e-mail) | operador cria | o **aceite do convite** cria o vínculo; o comando `vincular` do operador **fica** como válvula de emergência durante o piloto e sai quando a Meta 15 fechar (ver "A confirmar", 10). Continua **sem e-mail** |
| **Item 7, "o vínculo é do operador, o consentimento é do atleta e só dele"** | duas ações | **uma** ação do atleta cria os dois. O consentimento continua sendo **só dele**: quem gera o código não consente por ele |
| **Item 7, rotas `GET`, `PUT` e `DELETE` de consentimento** | `PUT` aceita, `DELETE` revoga e mantém o vínculo | `GET /atletas/{id}/professores` vira a lista de conexões, **só as vivas** (sem `desfeito_*`). O `PUT .../consentimento` **fica só para aceitar de novo uma versão nova do termo** num vínculo vivo. O `DELETE .../consentimento` **passa a ser o desconectar** do item 3 (mesmo efeito, mesmo caminho antigo como apelido, para o app antigo não quebrar) |
| **Decisão 9 do Theo** (revogar **mantém** o vínculo e volta a "Aguardando você", sem aviso) | mantém | **muda**: desconectar encerra o vínculo e ele some das listas (o "Aguardando você" deixa de nascer do aceite, porque o vínculo já nasce consentido); o sem-aviso **continua**. Vínculos antigos criados pelo operador sem consentimento continuam "Aguardando você" até o atleta aceitar ou desfazer |
| **Item 7, "reaceite devolve o histórico todo"** | vale | **vale**, e agora fica explícito no termo e na tela do aceite (o atleta que reconecta com código novo é visto desde o começo do histórico) |
| **Item 7, termo e versão** | `termo@0-provisorio` | `termo@1` (item 6); vínculos na `@0` valem como sem consentimento até o novo aceite |
| **Item 9, exclusão de conta** | apaga vínculos e eventos do atleta | **soma** os `convite` usados pelo atleta (e os do professor, se o professor for excluído); o teste que percorre as tabelas com `atleta_id` ganha a tabela nova |
| **A confirmar 9** (professor lê o treino só pela caixa) | sim | **muda** pela decisão 7 (item 6) |

### 5. Segurança
- **Força bruta no código.** cerca de 40 bits, uso único, 48 horas: com no máximo 20 convites abertos por professor, a chance de um chute acertar algum é da ordem de 20 / 8,5 × 10¹¹ (cerca de 2 × 10⁻¹⁰), e o limite abaixo faz um atacante tentar poucas dezenas por dia. Mesmo assim, defesa em camadas:
  - `tentativa_convite` guarda **só as falhas** (`conta_id`, `ocorrida_em`). Depois de **5 falhas em 15 minutos** para a mesma conta, `POST .../convites/consulta` e `POST .../conexoes` respondem **`429`** com `espere_s` (e `Retry-After`), **até com o código certo** (mesmo desenho do login, ADR 0016, item 3), com `espere_s`, `espere_texto` e `Retry-After`. A chave é a **conta da sessão** (o IP não é confiável atrás do proxy), e quem chama já está logado, então não existe "chutar sem conta".
  - A consulta e o aceite **somam** na mesma janela (senão a consulta viraria atalho para chutar sem custo).
  - Limpeza: o comando `limpar-sessoes-expiradas` apaga as tentativas com mais de **1 dia** (não guardam dado de saúde, mas são trilha de comportamento).
- **Resposta uniforme.** Código que não existe, vencido, usado, cancelado ou de professor sem conta ativa: **o mesmo `404` e os mesmos bytes** (`convite_invalido`), nunca `403` nem um motivo (não confirma que o código existiu). O atleta alheio no caminho (`/atletas/{outro}/...`) é `404` como no resto. Convite de **outro professor** no `DELETE /professores/{id}/convites/{convite_id}`: `404` com o corpo de "convite inexistente".
- **Ordem das respostas** (sem mexer na da ADR 0016): `401`, `403` de troca de senha, `404`, `422`, `409`, e o `429` vem **antes** da checagem do código (para não ser um oráculo).
- **Quem pode o quê:** gerar e cancelar código, só o professor dono; consultar e aceitar, só o atleta dono da sessão; desfazer, cada parte o seu lado. Rota nova entra no teste que percorre o OpenAPI (`401` sem sessão).
- **Papel errado:** conta de professor chamando `/atletas/{id}/...` (aceite, consulta) e conta de atleta chamando `/professores/{id}/...` (gerar) recebem o `404` de sempre da ADR 0016, item 5, não `403`; o app trata como "sem acesso".
- **Sem enumerar contas:** a consulta devolve só o **nome do professor** a quem tem o código; não confirma e-mail nem lista professores.
- **Logs:** nunca o código, o nome, nem o corpo. Só método, caminho com ids, status, duração e `conta_id`. Um teste com código sintético confere que ele não aparece na saída capturada.
- **O professor não escolhe o atleta:** o convite não leva `atleta_id`; quem liga o atleta é o aceite dele. Não existe rota para o professor "adicionar" alguém.
- **Uma assessoria não vale como vínculo:** continua **sem atalho por `assessoria_id`** (ADR 0015, item 3).

### 6. O novo escopo do professor (decisão 7) e o impacto no filtro
**Distinção importante:** `atletas_do_professor` decide **quem** o professor vê. A decisão 7 muda **o quê**. Por isso o filtro quase não muda; o que cresce é a lista de rotas que o professor pode chamar.

**No filtro `atletas_do_professor`** (a única mudança):
- ganha `AND desfeito_em IS NULL` (item 3). A assinatura, o `agora` com fuso e o uso único na caixa, no `detalhe`, na lista, na contagem e em `checkin_vencendo` ficam como estão. O teste da #501 continua: depois de desconectar, **nenhuma** resposta traz o atleta nem muda uma contagem.

**Nas rotas** (o novo escopo, mapa `recurso x papel`):
| Recurso | Atleta dono | Professor com vínculo ativo |
|---|---|---|
| Treinos (lista, detalhe, séries do treino, esforços, clima do treino) | sim | **sim** (novo: hoje só a caixa) |
| Check-in, incluindo a observação livre | sim | **sim** |
| Feedback do treino | sim | **sim** |
| Carga, forma do dia, linha de base, recuperação (sono, VFC, FC de repouso) | sim | **sim** (novo: o termo atual diz que **não**) |
| Semana-padrão | sim | **sim** para ler; quem grava segue sendo só o atleta (ADR 0016, "A confirmar" 10) |
| Confirmar ou corrigir o **tipo** | não | **sim** (como hoje) |
| **Evolução** (`/atletas/{id}/evolucao/...`: `tiros-1km`, `series`, `series/{serie_id}`) | sim | **não** (`404`) |
| **Conversas do atleta com o chat** (ADR 0017) | sim | **não** (`404`); o professor terá a **dele**, `dono_papel = 'professor'` (Meta 16) |
| Corrigir a transição, upload de FIT, responder check-in | sim | **não** |

Como será feito: as rotas de leitura que o professor ganha ficam sob `/professores/{id}/alunos/{atleta_id}/...`, reusam os **mesmos serviços** do atleta e passam por `atleta_visivel` (o filtro, sempre com o `professor_id` da sessão). **Nenhuma** rota `/atletas/{id}/...` passa a aceitar o professor: o contrato "só o dono" da ADR 0016 (item 5) segue como está. O `professor_da_sessao` e o teste de cobertura valem como antes. As ferramentas do chat do professor (Meta 16) não recebem `ler_serie` nem `comparar_periodos` (ADR 0017, item 2), o que bate com o "sem a Evolução".

**Pontos que o Angelo precisa confirmar** (A confirmar, 8): o que conta como "Evolução" (a tela e as séries ao longo do tempo, **sim**; a carga do dia e a linha de base como **número** no treino, **não**, porque senão a "ficha do aluno" da Meta 16 fica sem carga e sem normal) e se o professor vê a **observação livre** do check-in (hoje vê; a decisão 7 não a exclui, e o termo precisa dizer).

**Impacto no termo de consentimento.** O texto é da **Nina, na Meta 15** (o rascunho de hoje é provisório e fica marcado). O que o novo termo (`termo@1`) precisa cobrir, e que **não** está no `@0`:
1. o professor passa a ver também **carga em números, recuperação, clima e semana-padrão** (o `@0` diz o contrário);
2. o professor **não** vê a Evolução nem as conversas do atleta com o chat;
3. o **chat do professor** sobre o aluno envia dados do aluno a um serviço de IA de terceiros, fora do Brasil (Groq), a partir de uma pergunta do **professor**, não do atleta: é fluxo novo e precisa estar dito;
4. o aceite do código **é** o consentimento, e o texto aparece **antes** do botão (item 2);
5. desconectar tira o acesso na hora, não apaga dados e não desfaz o que o professor já confirmou;
6. reconectar devolve o histórico todo;
7. a revisão jurídica (LGPD) e o aceite do termo definitivo continuam condição do **primeiro aluno real**.
Subir para `termo@1` **derruba** os vínculos na `@0` para "sem consentimento" até o novo aceite (efeito já previsto no item 7 da ADR 0016). No piloto isso só atinge o Angelo e os dados sintéticos.

### 7. Modelo de dados (para aprovação)
Uma migração `0021`, **aditiva** (tabelas novas e colunas anuláveis; nenhuma linha existente muda). Sem dado real.

| Tabela | Colunas | Observações |
|---|---|---|
| `convite` (nova) | `id`; `professor_id` FK `professor.id`; `codigo_hash` (texto 64, **único**); `etiqueta` (texto 40, anulável); `criado_em`; `expira_em`; `usado_em` anulável; `atleta_id` FK `atleta.id` anulável; `cancelado_em` anulável | `CHECK ((usado_em IS NULL) = (atleta_id IS NULL))`. Índice em `(professor_id, criado_em)`. O código em claro **não** existe aqui. Estado derivado (`aberto`, `usado`, `cancelado`, `vencido`), nunca guardado |
| `tentativa_convite` (nova) | `id`; `conta_id` FK `conta.id` `ON DELETE CASCADE`; `ocorrida_em` | só falhas; limpeza do item 5; índice em `(conta_id, ocorrida_em)` |
| `vinculo_professor_atleta` | **+** `convite_id` FK `convite.id` anulável; **+** `desfeito_em` datetime com fuso anulável; **+** `desfeito_por` texto 10 anulável | `CHECK ((desfeito_em IS NULL) = (desfeito_por IS NULL))` e `CHECK (desfeito_por IN ('atleta','professor'))`. `desfeito_em` entra no `atletas_do_professor` |
| `consentimento_evento` | `CHECK` de `acao` passa a `('aceito','revogado','desfeito_pelo_professor')`; **+** `convite_id` anulável | continua só acrescentando |

**Reversão:** `downgrade` apaga as colunas e as tabelas novas e volta o `CHECK` (no SQLite dos testes, com `batch_alter_table`). **Exclusão:** `excluir_atleta` apaga os `convite` com `atleta_id` dele e as tentativas pela conta; `excluir professor`, quando existir, apaga os convites dele. O teste que percorre as tabelas com `atleta_id` falha se `convite` ficar de fora.
**Na API:** `desfeito_em` e `desfeito_por` **não saem** em nenhuma rota. A lista do atleta mostra `estado` `ativa` ou `aguardando_voce` (só para vínculos antigos do operador).

### 8. Rotas novas e alteradas (contrato, para o OpenAPI)
| Rota | Quem | O que faz |
|---|---|---|
| `POST /professores/{id}/convites` | professor | cria; `201` com `{convite_id, codigo, expira_em}` (o `codigo` só aqui) |
| `GET /professores/{id}/convites` | professor | os convites com `estado`, `expira_em` e `etiqueta`, sem código; `?estado=aberto` lista os abertos |
| `DELETE /professores/{id}/convites/{convite_id}` | professor | cancela; `204` |
| `GET /professores/{id}/alunos` | professor | só as conexões vivas: `atleta_id`, `nome`, `conectado_desde` (o `consentimento_em`), `ultimo_treino_texto` pronto (textos de dado iguais aos do atleta; o app não recalcula) |
| `DELETE /professores/{id}/alunos/{atleta_id}` | professor | desfaz; `204` |
| `POST /atletas/{id}/convites/consulta` | atleta | item 2, passo 1 |
| `POST /atletas/{id}/conexoes` | atleta | item 2, passo 2; `201` |
| `GET /atletas/{id}/professores` | atleta | já existe; ganha `estado` e só traz as vivas |
| `DELETE /atletas/{id}/conexoes/{professor_id}` | atleta | desconecta; `204` (o `DELETE .../consentimento` antigo fica como apelido) |

### 9. Respostas às dúvidas de contrato A a H da spec da Lia (#606, PR #645)
| | Dúvida | Resposta |
|---|---|---|
| A | Escopo no termo | `GET /termo-de-consentimento` e a consulta do item 2 devolvem `escopo: {ve: [texto...], nao_ve: [texto...]}`, textos prontos, na **mesma constante e versão** do `TERMO_TEXTO` (a Nina escreve os três juntos; um teste confere que toda versão tem texto e as duas listas, para a tela nunca divergir do termo). O app não decide permissão |
| B | Consulta antes de aceitar | `POST /atletas/{id}/convites/consulta` (item 2): só `professor.nome` e o termo, sem criar nada; inválido é `404` uniforme em vez de `valido: false`; `429` com `espere_s` e `espere_texto` |
| C | Convite | campos `codigo` (só na criação), `expira_em`, `estado` (`aberto`, `usado`, `cancelado`, `vencido`), `etiqueta`; lista dos abertos; `DELETE` cancela; limite de 20 abertos (`409`); alfabeto sem `0 O 1 I L`, 8 caracteres (item 1) |
| D | Aceitar | `POST /atletas/{id}/conexoes`: cria o vínculo e grava `termo_versao` e a hora **na mesma transação**; `409` `termo_desatualizado`; conta de professor recebe `404` (item 5), não `403` |
| E | Desfazer | `DELETE` pelos **dois** lados (item 3); depois, as leituras do professor dão o `404` de aluno inexistente; **conversas do chat do professor** sobre o aluno **apagadas** (item 3; alternativa em "A confirmar", 5) |
| F | Ficha | `GET /professores/{id}/alunos` (item 8) e as rotas da ficha em `/professores/{id}/alunos/{atleta_id}/...` com o contrato dos treinos do atleta, **sem** Evolução e **sem** chat (item 6) |
| G | Papel na sessão | **já existe**: `POST /sessao` e `GET /sessao` devolvem `papel` (`atleta` ou `professor`) desde a ADR 0016, item 4. Nada novo |
| H | Textos de dado | os serviços do atleta são reusados, então pace `m:ss`, FC em bpm e carga com 1 casa saem **iguais**; o app não recalcula (item 6) |

## Alternativas descartadas
- **Código de uso múltiplo (turma).** Qualquer pessoa que veja o código entra na lista; dado de saúde não combina com isso.
- **Atleta gera o código e o professor aceita.** Inverte o consentimento: quem consente passaria a ser o professor.
- **Vínculo no aceite, consentimento depois (como hoje).** Mantém o "Aguardando você" e o professor com vínculo sem poder ver nada; é o que a decisão 5 quis tirar.
- **Link com o token em vez de código digitado.** Exigiria domínio e esquema de link no app; sem domínio próprio (decisão 3 do Angelo, ADR 0016) fica para depois.
- **Apagar de vez a linha do vínculo ao desconectar.** A conexão some para os dois lados de qualquer jeito (item 3); a linha fica só como registro de auditoria, pequena, e some com a exclusão da conta.

## A confirmar (cada ponto com opções e **recomendação**; sem resposta, vale a recomendação)
Os itens 1 a 8 são os que o Theo leva ao Angelo (a numeração da pergunta da Lia está entre parênteses).

1. **Validade e uso único do código** (Lia 3). Opções: **(a) 48 horas, uso único** (recomendada: tempo de o aluno ver a mensagem, e um código vazado serve a uma pessoa por pouco tempo); (b) 7 dias, uso único (mais folga, mais exposição); (c) uso múltiplo (recusada, item 1).
2. **Quem pode desfazer** (Lia 1). Opções: **(a) os dois lados, a qualquer hora** (recomendada: é a proteção do atleta e libera o professor); (b) só o atleta (o professor ficaria preso a alunos que não quer, com a lista cheia).
3. **Desfazer apaga ou só revoga o consentimento** (Lia 2; muda a decisão 9 do Theo). Opções: **(a) encerra a conexão** (recomendada: some das listas e voltar exige código novo; no banco fica só o registro de auditoria, sem rota); (b) manter o vínculo e o "Aguardando você" e acrescentar um "remover" (duas ações para o atleta entender, tela de estado morto).
4. **Mais de um professor por atleta** (Lia 4). Opções: **(a) permitir** (recomendada: multisporte é o público; já é a chave composta, o custo é só a lista); (b) um por vez (obriga a desfazer um para conectar outro).
5. **Conversas do chat do professor quando a conexão acaba** (Lia 5 e dúvida E). Opções: **(a) apagar na mesma transação** (recomendada: são perguntas sobre dado que ele deixou de poder ver); (b) guardar com o professor (o texto da resposta pode repetir dado do aluno que ele já não pode ler).
6. **Etiqueta no convite** (Lia 6). Opções: **(a) opcional, até 40 caracteres, só do professor, apagada ao usar, cancelar ou vencer** (recomendada); (b) sem etiqueta (menos dado de pessoa, lista de abertos sem como distinguir).
7. **Aluno some ou fica "desconectado"** (Lia 7; muda a decisão 9 do Theo). Opções: **(a) some das duas listas, sem aviso por push** (recomendada: não deixa nome nem dado para trás; o professor dentro da ficha vê "Esta conexão foi desfeita", sem quem); (b) fica "desconectado" por um tempo, com data e quem desfez (o professor entende o que houve, mas guarda o nome de quem o desligou).
8. **O que é "Evolução" para o professor, e a observação livre do check-in** (Angelo). Opções: **(a) Evolução = a tela e as séries ao longo do tempo (`/evolucao/...`); carga, linha de base e recuperação como número no treino e no dia aparecem; a observação do check-in também** (recomendada: a ficha do aluno da Meta 16 precisa desses números, e a observação ele já vê hoje); (b) o professor também não vê carga nem linha de base; (c) esconder a observação do professor e do chat dele.

Os demais pontos, com a recomendação e quem confirma:
9. **Hash do código** (Theo). **SHA-256 simples**, sem segredo novo (a ADR 0016 evitou segredo de assinatura). Alternativa: HMAC com segredo do provedor, mais seguro se o banco vazar, um segredo a mais para rotacionar.
10. **Comando `vincular` do operador** (Theo). **Fica durante o piloto** e sai ao fechar a Meta 15. Alternativa: sai já.
11. **Limites** (Theo): 8 caracteres, 20 abertos, 10 criados por hora, 5 falhas em 15 minutos (valores nossos, sem fonte; o de falhas segue o do login). **Sim.**
12. **Nome do app no texto de compartilhar** (Lia 8): **sem o nome** até a marca ser confirmada. Não depende da API (a frase é do app).
13. **Texto do termo** (Nina, Meta 15): os sete pontos do item 6 e o `escopo` do item 9 são o escopo; a redação e a revisão jurídica ficam com ela e com a consulta de LGPD.

## Consequências
- **Bom:** vínculo e consentimento num ato só do atleta, com o texto à frente; o operador sai do meio; o desfazer é imediato e por qualquer lado; o filtro continua único.
- **Custo:** uma migração, quatro rotas de professor a mais para ler o aluno (a maior parte do trabalho da Meta 16 já nasce aqui), um termo novo que pede novo aceite, e mudar duas decisões do Theo sobre a ADR 0016 (itens 7 e 9).
- **Risco aceito:** o código viaja por mensageiro (quem vê a conversa vê o código, com 48 horas e uso único limitando o estrago); cerca de 40 bits com hash simples; o professor passa a ver bem mais do aluno do que o termo atual diz, e isso só vale com o `termo@1` aceito.
