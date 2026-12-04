---
tipo: roteiro
status: em-uso
dono: paulo
atualizado: 2026-12-04
links: [[produto/roadmap-arquivo]], [[produto/plano-mvp-execucao]], [[produto/metas/meta-15-conexoes-por-convite]], [[produto/meta-16-como-rodar]], [[00-inicio]]
---
# Roteiro de metas

Metas em ordem, cada uma com no máximo 1 semana de trabalho. Só se trabalha em issues da **meta atual**.
Ao fechar uma meta, o Paulo registra o resultado em `docs/produto/metas/`, revisa este roteiro e **move a meta fechada para [[produto/roadmap-arquivo]]**.
Este arquivo guarda só a meta atual, a próxima e as candidatas. Agentes: não leiam o arquivo inteiro de metas antigas.

| Meta | Tema | Situação |
|---|---|---|
| 0 a 15 | Fundação, tiros, upload FIT, clima, esforços, carga, linha de base, check-in, feedback, recuperação, caixa do dia, treino inteiro, chat, conexões | feitas, fechadas ou pausadas (13). Tabela e detalhes em [[produto/roadmap-arquivo]] |
| **16** | **Leitura do professor: ficha do aluno, rotas de leitura, caixa do dia v3 e chat do professor (com a ADR e a spec do feedback em paralelo)** | **aprovada pelo Angelo em 29/11** (respostas 1A a 5A no PR #699; P1 a P14 na seção "Meta 16"; **aberta em 29/11**, issues #700 a #713) |
| 17 | Feedback escrito pelo professor com rascunho da IA, semanal e quinzenal | aprovada em 29/11, depois da Meta 16 (P1 a P12 na seção "Meta 17"; issues não abertas) |

---

### Meta 16: leitura do professor, ficha do aluno, caixa do dia v3 e chat do professor (aberta em 29/11)
> **Proposta do Paulo (29/11, #671), aprovada pelo Angelo em 29/11** (respostas 1A a 5A no PR #699, comentário do Theo). **Issues
> #700 a #713**, abertas em 29/11 depois do merge do PR #699 (o Angelo aprovou abrir). Pela resposta 1A, a área do professor foi dividida em duas metas sem cortar nada: esta leva a
> leitura (ficha, rotas, caixa v3) e o chat do professor; a **Meta 17** leva o feedback escrito pelo professor, o semanal e o quinzenal.
> A ADR do feedback (P3) e a spec dele (P4) andam **aqui, em paralelo**, para a Meta 17 abrir sem espera. Toca **dados de alunos** e o
> que vai à IA: segue só com dado sintético e o do Angelo, sem aluno real, com o `termo@1` provisório.

- **Decisões do Angelo (29/11) que valem para as Metas 16 e 17:**
  - a ficha do aluno e as rotas de leitura do professor em `/professores/{id}/alunos/{atleta_id}/...` (item 6 da ADR 0018) ficam aqui; o
    professor vê tudo menos a Evolução (a tela e as séries ao longo do tempo) e as conversas do atleta com o chat;
  - o **chat do professor** sobre cada aluno usa as ferramentas da Meta 14 no escopo do professor (sem `ler_serie` nem
    `comparar_periodos`); a `conversa` do professor guarda o `atleta_id` e é apagada quando a conexão acaba;
  - o **professor escreve o feedback** de cada treino; a IA aprende com ele **sem treinar modelo** (os feedbacks dele vão como exemplos
    no pedido), com os exemplos vindos dos feedbacks para **todos** os alunos dele; ao desconectar, os do aluno **saem** dos exemplos;
  - **sem filtro de nomes**: aviso curto na tela do professor ("O seu texto vai à IA como exemplo; evite nomes"); ele aceita o risco;
  - o professor pode pegar o **rascunho da IA**, revisar e enviar **no nome dele**; **nada sai sem o toque dele**;
  - o aluno vê os dois: o do professor **em cima**; o da IA só quando o aluno toca **"Gerar feedback da IA"**, marcado "da IA"; o botão
    aparece mesmo quando o professor já escreveu;
  - isso **acaba com o feedback automático por check-in** da ADR 0013: ADR nova que substitui esse item;
  - feedbacks **semanal e quinzenal** com a mesma regra do feedback por treino; o mensal continua fora.
- **Respostas do Angelo à proposta (29/11, PR #699):**
  1. **A, dividir:** Meta 16 = ficha do aluno, caixa do dia v3 e chat do professor, com a ADR do feedback e a spec em paralelo; Meta 17 =
     feedback do professor por treino, semanal e quinzenal. Nada cortado.
  2. **A:** os feedbacks automáticos já gerados ficam guardados e só aparecem no toque de "Gerar feedback da IA", marcados "da IA", sem
     nova chamada ao provedor; o worker para de gerar sozinho; o atleta sem professor também ganha o botão (Meta 17).
  3. **B:** os exemplos de estilo são os **10 últimos** feedbacks do professor, **de qualquer tipo**, sem os de alunos desconectados
     (condição do Caio). O teto de tamanho por exemplo e por pedido fica para a ADR 0019 propor (os 600 caracteres eram da opção A).
  4. **A:** semana fechada de segunda a domingo; quinzena = duas semanas fechadas; o resumo compara com a semana-padrão e com o normal do
     atleta, mais carga e forma; o professor escreve quando quiser, pela ficha; sem push (Meta 17).
  5. **A:** uma rodada no Groq no fim, só com fixtures, com o sim do Angelo na hora; a meta só fecha depois dela. Vale para a Meta 16
     (chat do professor) e para a Meta 17 (rascunho), uma rodada em cada.

- **Por que esta e não outra.** É a ordem decidida em 28/11 (decisão 1 da Meta 14). Com a Meta 15 o professor já tem aluno conectado com
  consentimento, mas só o lê pela caixa do dia; a ficha e o chat vêm primeiro porque o feedback da Meta 17 é escrito **de dentro da ficha**.
- **Objetivo:** o professor abre a **ficha** de cada aluno conectado (resumo dos últimos 14 dias, treinos, check-ins com a observação
  livre, feedback, carga, linha de base, recuperação, clima e semana-padrão; sem a Evolução e sem o chat do atleta), pergunta ao **chat do
  professor** sobre aquele aluno, e a caixa do dia passa à v3, com o nome do aluno levando à ficha.
- **Entrega visível:** no app do professor, a **ficha** (`/alunos/<atleta_id>`: Resumo, Treinos, Semana), a **caixa do dia v3** e a tela
  **"Sobre <aluno>"** (chat); as rotas novas no OpenAPI; o adendo da ADR 0017; o guia `meta-16-como-rodar`. Em paralelo, como entrada da
  Meta 17: a ADR 0019 aceita e a spec do feedback. Spec da ficha, da caixa v3 e do chat do professor em [[design/telas/professor-e-conexoes]].
- **Critério de pronto:**
  - adendo da ADR 0017 (chat do professor) **aceito** antes da migração `0022`;
  - toda rota de leitura do professor fica em `/professores/{id}/alunos/{atleta_id}/...`, passa por `atleta_visivel` com o `professor_id`
    da **sessão** e reusa os serviços do atleta (mesmos textos de dado); **nenhuma** rota `/atletas/{id}/...` aceita o professor (o teste
    de cobertura da ADR 0016 segue valendo); aluno desconectado, sem consentimento ou de outro professor dá o mesmo `404`, inclusive para
    quem estava dentro da ficha;
  - nenhuma rota nem ferramenta do professor devolve a Evolução (tela e séries) nem as conversas do atleta; o chat do professor não tem
    `ler_serie` nem `comparar_periodos`; pedir dado de outro aluno não devolve nada (teste com o provedor de roteiro);
  - ao desconectar, as conversas do chat do professor sobre aquele aluno são apagadas (teste); a exclusão da conta também as apaga;
  - o texto das ferramentas do professor passa nas `checagens_chat` quando o modelo o copia (aprendizado da Meta 14); texto reprovado não
    chega ao app nem ao banco; nada da pergunta, dos resultados ou da resposta em log;
  - toda frase pronta nova da API tem tamanho máximo na spec e teste de comprimento (aprendizado da Meta 15), incluindo "Sem treino nos
    últimos 14 dias" na lista de Alunos;
  - telas com teste por estado e **design-ok da Lia na tela rodando**; QA num clone limpo seguindo só o guia, com um professor e dois
    atletas sintéticos, provedor falso, sem rede;
  - **uma rodada no Groq só com fixtures** do chat do professor, com o sim do Angelo na hora (resposta 5A);
  - entrada da Meta 17 pronta: ADR 0019 aceita (com as respostas 2A, 3B e 4A) e a spec do feedback com design-ok da Lia.
- **Issues** (cada uma até 1 dia; abertas em 29/11, #700 a #713; o critério curto de cada uma está na própria issue):

  | Proposta | Issue | Título | Dono | Depende de |
  |---|---|---|---|---|
  | P1 | #700 | Roteiro das Metas 16 e 17 com as respostas do Angelo | paulo-planejador | nenhuma (este roteiro, PR #699) |
  | P2 | #701 | Adendo da ADR 0017: chat do professor (escopo pela sessão e pelo `atleta_visivel`, ferramentas sem `ler_serie` e `comparar_periodos`, `conversa` com `atleta_id`, apagada ao desconectar, `prompt_chat_professor@1`) | duda-dados com caio-ciencia (aceite do Theo) | nenhuma |
  | P3 | #702 | ADR 0019 (paralela, entrada da Meta 17): feedback escrito pelo professor e rascunho da IA, por treino, semanal e quinzenal; substitui o item do feedback automático da ADR 0013 (quem aciona, os 10 exemplos, saída ao desconectar, teto de tamanho, o que vai ao provedor, checagens, marca "da IA", os antigos só no toque, o período fechado) | caio-ciencia com duda-dados (aceite do Theo) | nenhuma |
  | P4 | #703 | Spec (paralela, entrada da Meta 17): escrever feedback (treino, semana, quinzena) com rascunho e o aviso de nomes; vista do aluno (professor em cima, "Gerar feedback da IA", "da IA"); e o tamanho máximo das frases prontas da ficha e da lista de Alunos | lia-design | nenhuma (usa a #702 em rascunho) |
  | P5 | #704 | API: rotas de leitura da ficha (resumo de 14 dias, treinos, um treino, semana-padrão) em `/professores/{id}/alunos/{atleta_id}/...`; teste de cobertura e `404` depois de desfazer; adendo 21 da ADR 0004 e cliente regerado | duda-dados | nenhuma (ADR 0018, item 6, já aceita) |
  | P6 | #705 | Migração `0022`: `conversa` do professor com `atleta_id`, apagada ao desconectar e com a conta | duda-dados (aprovação do Theo) | #701 |
  | P7 | #706 | API: chat do professor (ferramentas no escopo do professor, rotas das conversas, apagar ao desconectar) | duda-dados com caio-ciencia | #701, #704, #705 |
  | P8 | #707 | Fixtures sintéticas e oráculo do chat do professor, com todas as ferramentas plausíveis em cada caso (aprendizado da L01) | caio-ciencia | #701 |
  | P9 | #708 | App do professor: ficha do aluno (Resumo, Treinos, Semana) e caixa do dia v3 com o nome como link | rafa-app (revisão da Lia) | contra a API falsa; liga na real com a #704 |
  | P10 | #709 | App do professor: "Sobre <aluno>", o chat do professor | rafa-app (revisão da Lia) | #708; liga na real com a #706 |
  | P11 | #710 | Documentação: `meta-16-como-rodar`, [[modulos/api]], [[modulos/banco]], [[modulos/mobile]], [[modulos/chat]], glossário, diário | nina-docs | #706, #709 |
  | P12 | #711 | QA de ponta a ponta: ficha, `404` dentro da ficha depois de desfazer, escopo do chat do professor, conversas apagadas ao desconectar e com a conta; tela viva e design-ok da Lia | bia-qa com lia-design | #710 |
  | P13 | #712 | Rodada no Groq só com fixtures do chat do professor, com o sim do Angelo na hora | Theo | #706, #707 |
  | P14 | #713 | Resultado da meta e roteiro | paulo-planejador | #711, #712 |

  **Ordem:** na largada, em paralelo: P2, P3, P4, P5 e P8; o Rafa começa a P9 contra a API falsa no primeiro dia. Com o aceite do adendo:
  P6, depois P7 e P10. **Caminho crítico:** P2 → P6 → P7 → P10 → P11 → P12 → P13 → P14.
  **Risco:** o Caio está em P2, P3, P7 e P8, e a P3 é a mais longa; se apertar, a P3 fecha no começo da Meta 17 (atrasa a Meta 17, não
  esta). **Risco 2:** a rodada no Groq depende do sim na hora e da cota cheia; planejar pelo número de perguntas.
- **Quem:** caio-ciencia, duda-dados, lia-design, rafa-app, nina-docs, bia-qa, Theo (aceites, migração, adendo, rodada no Groq), Angelo
  (sim da rodada no Groq; o passo 10 da Meta 15 antes de ver a ficha com o vínculo dele).
- **Fora:** o feedback escrito pelo professor, o rascunho da IA, o semanal e o quinzenal (Meta 17); o feedback mensal; filtro de nomes;
  a IA mudar o plano ou prescrever treino; aviso por push; e-mail ou link de convite; aluno real e a revisão jurídica do termo; servidor e
  deploy (Meta 13 pausada).

### Meta 17: feedback escrito pelo professor, rascunho da IA, semanal e quinzenal (aprovada, depois da Meta 16)
> **Aprovada pelo Angelo em 29/11** (resposta 1A no PR #699). Abre depois da Meta 16, com a ADR 0019 e a spec já prontas (P3 e P4 da Meta
> 16). Issues não abertas. As decisões e as respostas 2A, 3B, 4A e 5A estão na seção da Meta 16.

- **Objetivo:** o professor escreve o feedback de cada treino e os resumos **semanal e quinzenal**, de dentro da ficha, podendo começar
  de um **rascunho da IA** que usa os 10 últimos feedbacks dele como exemplos; o aluno vê o do professor em cima e o da IA só ao tocar
  "Gerar feedback da IA", marcado "da IA". O feedback automático por check-in acaba.
- **Entrega visível:** no app do professor, a tela de **escrever feedback** (treino, semana, quinzena) com "Usar rascunho da IA" e o
  aviso "O seu texto vai à IA como exemplo; evite nomes"; no app do atleta, o **feedback do professor** no treino e nos resumos, com o
  botão **"Gerar feedback da IA"** (também para o atleta sem professor); as rotas novas no OpenAPI; o guia `meta-17-como-rodar`.
- **Critério de pronto:**
  - ADR 0019 **aceita** (na Meta 16) antes da migração `0023`;
  - **condição 1 do Caio para o termo:** o feedback do professor para aluno desconectado **sai do conjunto de exemplos**, **com teste**
    (oráculo que reprova se o texto chegar ao `completar`); os exemplos são os 10 últimos do professor, de qualquer tipo, de todos os
    alunos conectados dele;
  - **condição 2 do Caio para o termo:** a tela de escrever feedback mostra o aviso de nomes (teste por estado e design-ok da Lia);
  - nada sai em nome do professor sem o toque dele: o rascunho só vira feedback quando ele envia; o da IA ao aluno só no toque do botão,
    marcado "da IA"; o worker **não gera mais sozinho**; os automáticos já gerados aparecem só no toque, sem nova chamada ao provedor;
  - semanal e quinzenal pelo período fechado (segunda a domingo; quinzena = duas semanas fechadas), com a semana-padrão, o normal, a carga
    e a forma;
  - rascunho e feedback da IA passam por checagens (números só dos fatos, linguagem proibida); texto reprovado não chega ao app nem ao
    banco; nada do texto do professor, dos exemplos ou da resposta em log; teto de tamanho por exemplo e por pedido (ADR 0019);
  - o `termo@1` bate com o código no fim (Nina e Caio); se algo divergir, `termo@2` com novo aceite;
  - telas com teste por estado e design-ok da Lia na tela rodando; QA num clone limpo seguindo só o guia, provedor falso, sem rede;
  - **uma rodada no Groq só com fixtures** do rascunho, com o sim do Angelo na hora (resposta 5A).
- **Issues propostas** (cada uma até 1 dia; **não abertas**):

  | Proposta | Título | Dono | Depende de |
  |---|---|---|---|
  | P1 | Roteiro da Meta 17 com o resultado da Meta 16 | paulo-planejador | Meta 16 |
  | P2 | Migração `0023`: feedback do professor por treino e por período; apagado com a conta; fora dos exemplos ao desconectar | duda-dados (aprovação do Theo) | ADR 0019 aceita (P3 da Meta 16) |
  | P3 | API: feedback do professor por treino (escrever, editar, enviar), rascunho sob pedido do professor com os 10 exemplos (sem aluno desconectado, com teste), "Gerar feedback da IA" sob pedido do atleta, os antigos só no toque; o worker para de gerar sozinho | caio-ciencia com duda-dados | P2 |
  | P4 | API: resumos semanal e quinzenal (período fechado; semana-padrão, normal, carga e forma), mesma regra da P3 | caio-ciencia com duda-dados | P3 |
  | P5 | Fixtures sintéticas e oráculo do rascunho, com nome sintético num exemplo de aluno desconectado | caio-ciencia | ADR 0019 |
  | P6 | App do professor: escrever feedback (treino, semana, quinzena), "Usar rascunho da IA" e o aviso "evite nomes" | rafa-app (revisão da Lia) | spec (P4 da Meta 16); liga na real com a P3 e a P4 |
  | P7 | App do atleta: feedback do professor em cima, "Gerar feedback da IA" (também sem professor), marca "da IA", resumos semanal e quinzenal | rafa-app (revisão da Lia) | spec; liga na real com a P3 e a P4 |
  | P8 | Termo: conferir o `termo@1` contra o código (as duas condições do Caio e a marca "da IA"); se divergir, `termo@2` | nina-docs com caio-ciencia | P3, P6 |
  | P9 | Documentação: `meta-17-como-rodar`, módulos, [[decisoes/0013-feedback-automatico]] apontando para a 0019, glossário, diário | nina-docs | P4, P6, P7 |
  | P10 | QA de ponta a ponta: escrever e enviar, rascunho, exemplos sem desconectado, aviso, botão da IA com e sem professor, antigos só no toque, semanal e quinzenal; tela viva e design-ok | bia-qa com lia-design | P9 |
  | P11 | Rodada no Groq só com fixtures do rascunho, com o sim do Angelo na hora | Theo | P3, P5 |
  | P12 | Resultado da meta e roteiro | paulo-planejador | P10, P11 |

  **Caminho crítico:** P2 → P3 → P4 → P7 → P9 → P10 → P11 → P12. **Risco:** acabar com o automático mexe no worker, no treino e no
  Início do atleta; a P3 pode passar de um dia e virar duas (rascunho e botão do atleta separados).
- **Quem:** caio-ciencia, duda-dados, lia-design, rafa-app, nina-docs, bia-qa, Theo, Angelo (sim da rodada no Groq).
- **Fora:** o feedback mensal; filtro de nomes; comparação com um **plano por data** (hoje o planejado é só a semana-padrão); aviso por
  push; aluno real.

### Candidatas sem número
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
- **Feedback: gatilho depois do `PUT` do check-in** (duda-dados): hoje o feedback fica `pendente` até alguém rodar o worker (aceito
  no piloto local, item 9 de "A confirmar" da ADR 0013).
- **Feedback: teto de tentativas para texto que sempre reprova** (Theo): hoje sem teto, contido só pelo limite por execução (item 4
  da ADR 0013).
- **Checagem de forma menos heurística** (caio-ciencia): a regra do verbo da `checagens_feedback@2` reprova verbo fora da lista e não
  pega a mesma conclusão com outras palavras.
- **Resumos semanal, quinzenal e mensal** (plano, seção 4.6): o semanal precisa do planejado; candidata depois da caixa do professor.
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
    seções "Meta 16" e "Meta 17". Issues da Meta 16 abertas em 29/11 (#700 a #713); a Meta 17 segue sem issues.

Em aberto:
1. **Próximas metas, sem pressa:** CNPJ e pedido da API da Garmin; pedido da API do TrainingPeaks com a assessoria;
   plano comercial do Open-Meteo para produção; limite de tamanho do upload no proxy, obrigatório na meta de deploy.
