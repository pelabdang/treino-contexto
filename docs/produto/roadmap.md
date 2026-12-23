---
tipo: roteiro
status: em-uso
dono: paulo
atualizado: 2026-12-23
links: [[produto/roadmap-arquivo]], [[produto/plano-mvp-execucao]], [[produto/metas/meta-19-resumos-do-atleta]], [[produto/meta-19-qa]], [[produto/meta-19-como-rodar]], [[produto/metas/meta-18-resumos-semanal-quinzenal]], [[produto/termo-2-texto]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0014-recuperacao-diaria]], [[metricas/recuperacao]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[modulos/camada-llm]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/feedback-professor]], [[produto/meta-17-esforco-garmin-como-conferir]], [[produto/meta-17-busca-diaria-agendador]], [[00-inicio]]
---
# Roteiro de metas

Metas em ordem, cada uma com no máximo 1 semana de trabalho. Só se trabalha em issues da **meta atual**.
Ao fechar uma meta, o Paulo registra o resultado em `docs/produto/metas/`, revisa este roteiro e **move a meta fechada para [[produto/roadmap-arquivo]]**.
Este arquivo guarda só a meta atual, a próxima e as candidatas. Agentes: não leiam o arquivo inteiro de metas antigas.

| Meta | Tema | Situação |
|---|---|---|
| 0 a 19 | Fundação, tiros, upload FIT, clima, esforços, carga, linha de base, check-in, feedback, recuperação, caixa do dia, treino inteiro, chat, conexões, leitura do professor, feedback do professor por treino, resumos de semana e quinzena (professor e atleta) | feitas, fechadas ou pausadas (a 13). Tabela e detalhes em [[produto/roadmap-arquivo]]. **18 e 19 fechadas em 23/12** ([[produto/metas/meta-18-resumos-semanal-quinzenal]], [[produto/metas/meta-19-resumos-do-atleta]]) |
| **20** | **Sono, VFC e FC de repouso nos resumos semanal e quinzenal** | **atual desde 23/12** (sim de princípio do Angelo em 08/12, item 18; o **como** no adendo 3 da ADR 0019, aceito pelo Theo em 14/12; issues propostas abaixo, P1 a P12; pergunta da largada: item 25) |
| 21 | A definir no resultado da 20 | candidatas abaixo |

---

### Meta 20: sono, VFC e FC de repouso nos resumos semanal e quinzenal (atual desde 23/12)
> Nasce do "sim" de princípio do Angelo (08/12, item 18 (b)) e do adendo 3 da [[decisoes/0019-feedback-escrito-pelo-professor]] (aceito
> pelo Theo em 14/12), com a lista R1 a R8. O `fatos_periodo@1` já saiu pronto para receber o bloco (`fatos_periodo@2`); o banco já tem a
> `recuperacao_dia` (**sem migração**). O `termo@2` (redação de 23/12, #888) dizia "Mais adiante o resumo também poderá incluir o
> sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período"; a P8 (#898, PR #904) a trocou por uma frase
> no presente, sem números (o conteúdo cabe: adendo 3, seção 6), antes de a recuperação ir ao pedido. **Atual desde 23/12**, com o resultado da Meta 19 (#837,
> [[produto/metas/meta-19-resumos-do-atleta]]).
>
> **Revisão com o que as Metas 18 e 19 ensinaram (23/12, #837):**
> - **O termo antes do ar, no mesmo passo.** Nas duas metas a frase do termo ficou falsa por causa de um PR de código. Aqui a troca do
>   "mais adiante poderá incluir" (P8) entra **antes** do PR que liga a recuperação ao pedido a partir do banco (P4); a P4 só entra no
>   `main` depois da P8. Sem a resposta do Angelo (item 25), a P4 fica pronta na branch e nada de recuperação vai ao provedor.
> - **A pergunta e a sessão do Groq na largada.** A 18 e a 19 esperaram 8 dias por respostas e entraram num dia de PRs. O item 25 sai
>   hoje, com as duas perguntas juntas, e o Theo marca com o Angelo a sessão da rodada (P11) para quando a P7 entrar.
> - **A rodada confirma o que ficou sem Groq.** O `feedback_periodo_prompt@2` (#879) e a #880 não rodaram; a P7 sobe os prompts de
>   período de novo, e a P11 roda as versões novas (que já trazem o `@2`) e, se a P2 mudar a lista de verbos, 3 a 4 chamadas do F05 do
>   botão de treino (#873). Um sim só.
> - **Checagem antes do prompt.** A reprovação do R06 era da lista de verbos, não do modelo (#878). Antes de escrever a seção de
>   recuperação do prompt (P7), o Caio passa as frases candidatas pelas `checagens_periodo@2` em memória; a P11 guarda o trecho reprovado
>   só em memória, para ler sem gravar.
> - **Desatualizado pela noite que chega depois.** A noite sincronizada depois do fim da semana muda o pacote: o "da IA" do atleta fica
>   `desatualizado` (o `pacote_visto` já faz isso; a P4 testa com a noite chegando).
> - **Integração sem dado fixo, `400` de corpo ilegível, e2e no Postgres** (`127.0.0.1`, banco vazio e próprio), **guia conferido contra
>   o último PR de código** e **tela viva** com a Lia a 360 com fonte a 2x valem como nas Metas 18 e 19. Esta meta não cria rota nova; se
>   alguma surgir, entra com o teste do `400`.
> - **Estimativa:** cerca de **5 dias úteis**; a trilha do Caio é o caminho crítico (P1, P3, P5 e P7, mais meio dia da P2). Para
>   aliviar, a P6 (frases da tela) vai para a Duda com revisão do Caio, ao contrário da lista R1 a R8. O risco principal segue sendo a
>   decisão (item 25), não o tamanho.

- **Objetivo:** os resumos semanal e quinzenal passam a levar o sono, a VFC e a FC de repouso **do período**: a mediana das noites,
  comparada com o normal do próprio atleta (as 28 noites antes), com mínimo de noites, sem causa, sem conselho e sem julgamento. Vale para
  o rascunho do professor, o "da IA" do atleta e as frases da tela do professor.
- **Entrega visível:** na tela do professor, o cartão "Resumo do período" com uma linha por medida com dado ("Sono: 7 h 3 min por noite,
  dentro do normal."); o rascunho do professor e o "da IA" do atleta citando a recuperação do período (valor, normal, direção, contagem de
  noites), a frase fixa abaixo do mínimo e nada quando não há dado; `recuperacao_periodo@1` com nota em `docs/metricas/`;
  `fatos_periodo@2`; `checagens_periodo@2` e `checagens_rascunho@2`; prompts de período em versão nova; o `termo@2` com a frase no
  presente; o guia `meta-20-como-rodar`.
- **Critério de pronto:**
  - `recuperacao_periodo@1` pura, com oráculo à mão: os exemplos 1 a 6 do adendo 3 e as bordas (4 de 7, 8 de 14, `z` exatamente 2,0,
    número par e ímpar de noites, período antes da primeira noite gravada);
  - `fatos_periodo@2` com o bloco `recuperacao` depois de `checkins`; teste com o provedor falso que grava o pedido: **nenhuma** data, dia
    da semana, noite individual, mediana numérica, MAD, `z`, estágio do sono nem observação; pacote dentro de 3.500 (corta os tipos de
    treino, nunca a recuperação);
  - pacote a partir do banco (as 28 noites antes e as 7 ou 14 do período, pela data de acordar), sem migração, com o oráculo; a noite que
    chega depois deixa o "da IA" `desatualizado`;
  - `checagens_periodo@2` e `checagens_rascunho@2` com as sete regras da seção 4 do adendo 3, fixtures de textos bons e ruins, sem quebrar
    os textos aprovados de hoje; a decisão da **#880** registrada (ampliar ou não `VERBOS`) e aplicada;
  - frases da tela do professor até 90 caracteres, sem segunda pessoa, com teste de comprimento; prompts de período dentro de 4.000;
  - o `termo@2` com a frase da recuperação no presente **antes** de a recuperação ir ao pedido, sem `termo@3` (com a resposta do Angelo,
    item 25), conferido frase a frase pela Nina e pelo Caio contra o pedido;
  - e2e sem data fixa, verde no **SQLite e no Postgres**; QA num clone limpo seguindo só o guia, provedor falso, sem rede; design-ok da
    Lia na **tela viva** (professor com as linhas novas; atleta com o "da IA" que cita a recuperação), a 360 com fonte a 2x;
  - uma rodada no Groq só com fixtures de período com recuperação, rascunho e botão, com o sim do Angelo na hora (P11).
- **Issues propostas** (abertas pelo Paulo com o label `meta-20` quando este roteiro entrar no `main`; cada uma até 1 dia):

  | Proposta | Lista do adendo | O quê | Dono | Depende de |
  |---|---|---|---|---|
  | P0 | (sem issue) | Item 25 de "PRECISA DO ANGELO": a frase do termo e o sim da rodada | Theo leva ao Angelo | (na largada) |
  | P1 | R1 | `recuperacao_periodo@1`: função pura em `app/metricas/`, nota em `docs/metricas/`, oráculo à mão com os exemplos 1 a 6 e as bordas | caio-ciencia | adendo 3 (aceito) |
  | P2 | (#880) | Lista de verbos da `forma_sem_verbo`: decidir com o Theo (ampliar `VERBOS` com "há", "existe", "consta"... ou manter); registrar em [[modulos/camada-llm]]; se ampliar, nova versão da checagem de treino com frases de ausência e o oráculo revisto, sem quebrar as aprovadas | caio-ciencia (com o Theo) | (nenhuma) |
  | P3 | R2 | `fatos_periodo@2` com o bloco `recuperacao` (função pura); provedor falso: nenhum pedido leva data, dia, noite individual nem observação; tamanho do bloco medido contra os 3.500 | caio-ciencia | P1 |
  | P4 | R5 | Pacote a partir do banco: `recuperacao_dia` das 28 noites antes e das 7 ou 14 do período, sem migração; fixtures de banco com noites sintéticas; a noite que chega depois deixa o "da IA" `desatualizado` | duda-dados (revisão do Caio) | P1, P3; **entra no `main` só depois da P8** |
  | P5 | R3 | `checagens_periodo@2` e `checagens_rascunho@2` (período): as sete regras da seção 4 e as de forma e mistura da `recuperacao@1`; fixtures de textos bons e ruins com valores à mão | caio-ciencia | P3, P2 |
  | P6 | R4 | `resumo_periodo.frases` com a linha de cada medida (até 90 caracteres, sem segunda pessoa), teste de comprimento e a rota de captura da tela do professor com as linhas novas | duda-dados (revisão do Caio; captura com a Rafa) | P3 |
  | P7 | R6 | Prompts de período (rascunho e botão da IA) com a seção de recuperação, versão nova de cada um, dentro de 4.000; frases candidatas passadas nas checagens em memória antes | caio-ciencia (revisão da Duda) | P5 |
  | P8 | (termo) | `termo@2`: a frase da recuperação no presente e os arquivos que mudam juntos (`consentimento.py`, [[produto/termo-2-texto]], teste de consentimento, e2e das Metas 18 e 19, glossário) | nina-docs (revisão do Caio, aceite do Theo) | resposta do Angelo (item 25) |
  | P9 | R8 (docs) | Guia `meta-20-como-rodar`, notas de módulo, glossário, diário; números conferidos contra o último PR de código antes da QA | nina-docs | P4, P6, P7, P8 |
  | P10 | R8 (QA) | QA de ponta a ponta: e2e da Meta 20 (SQLite e Postgres), o que vai ao provedor, o termo contra o pedido, a noite que chega depois; tela viva e design-ok | bia-qa com lia-design | P9 |
  | P11 | R7 | Rodada no Groq: fixtures de período com recuperação, rascunho e botão (versões da P7), mais 3 a 4 do F05 de treino se a P2 mudar a lista; trecho reprovado só em memória; só contagens | Theo | P7, P8 e o sim na hora |
  | P12 | (resultado) | Resultado da meta e roteiro | paulo-planejador | P10, P11 |

  **Ordem:** *Caio:* P1 → P3 → P5 → P7, com a P2 no primeiro dia junto da P1 (meio dia). *Duda:* prepara as fixtures de banco enquanto a
  P1 sai, depois P4 (pronta na branch até a P8) e P6. *Nina:* P8 assim que o Angelo responder, depois P9. *Theo:* item 25 hoje; P11 na
  sessão marcada, quando a P7 entrar. **Caminho crítico:** P1 → P3 → P5 → P7 → P9 → P10 → P12, cerca de **5 dias úteis**. **Risco 1
  (termo):** sem resposta ao item 25, a P4 não entra e a meta não fecha; o resto segue. **Risco 2 (tamanho do pacote):** o bloco foi
  estimado em ~500 caracteres; a P3 mede, e se estourar os 3.500 corta os tipos de treino (`tipos_omitidos`), nunca a recuperação.
  **Risco 3 (Caio):** a trilha dele tem 4,5 dias; se escorregar, a P6 e as fixtures de texto da P5 passam para a Duda.
- **Paralelas, fora do critério:** **#884** (Rafa, com a Lia: "Pergunte ao seu treino", Conversas e números grandes do Início com fonte
  grande; a Rafa não tem código nesta meta); **#873** (fecha com a P2 e a P11 se a rodada confirmar); **#786** (escala do esforço do
  Garmin nos FITs reais, item 22).
- **Quem:** caio-ciencia, duda-dados, nina-docs, bia-qa, lia-design, rafa-app (só a captura da P6 e a paralela #884), Theo (P2 com o
  Caio, aceite da P8, rodada), Angelo (item 25).
- **Fora:** comparação com o período anterior (volta ao Angelo como mudança do pacote); estágios do sono, prontidão e outras métricas
  proprietárias do Garmin; a série das noites no pedido; o feedback mensal; plano por data; aviso por push; aluno real.

### Meta 21 (a definir no resultado da 20)
Sem tema fechado. As candidatas mais maduras hoje: o **resumo mensal** (mesmo contrato da semana e da quinzena, com o mês), a **checagem
de forma menos heurística** (depois da P2) e o **gráfico da carga** no app. Celular, ensaio com professor e aluno reais e deploy dependem
de itens do Angelo (1, 3, 4 e 6).

### Candidatas sem número
- **Busca automática do Garmin em servidor e para vários atletas** (duda-dados): a busca diária na máquina do Angelo é paralela da
  Meta 17 (item 17 de "PRECISA DO ANGELO"); em servidor, junto da Meta 13 (pausada); vários atletas dependem da API oficial da Garmin
  (item 1 de "Em aberto").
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
- **App em celular:** nenhuma tela foi aberta num iOS ou Android até a Meta 9; estava no critério das Metas 8 (#301) e 9 (#332)
  e não foi feito. Em 12/11 o Angelo decidiu não fazer a sessão agora: **pendência conhecida, sem data**. No lugar, a simulação no
  Chrome em tamanho de celular (#369), que não substitui o aparelho (Expo Go, iOS, Android, leitor de tela). Desde 16/11 (decisão 10 da
  Meta 11), amarrado ao ensaio com professor e atletas; sai da lista de cada meta.
- **`--reconferir`** (caio-ciencia, com a Duda): reconferir os textos prontos com as checagens atuais sem chamar o provedor; ficou fora da
  #407 ([[diario/2026-11-16]]). Sem issue.
- **Feedback anterior à migração 0015 na fila pelo clima** (duda-dados): hoje só com `--refazer` (#409). Sem issue.
- **Comando para carregar os treinos sintéticos da Meta 11** (duda-dados): o guia usa um script próprio no passo 4 (achado do guia). Sem
  issue.
- **Estado de treino, prontidão, estágios do sono e estresse** (métricas proprietárias do Garmin): sem issue. **Treinos planejados
  do Garmin Connect** (duda-dados, com o Caio): podem alimentar a semana-padrão e o motivo de falta; modelo de dados novo, sem issue.
- **Feedback: teto de tentativas para texto que sempre reprova** (Theo): hoje sem teto, contido só pelo limite por execução (item 4
  da ADR 0013).
- **Checagem de forma menos heurística** (caio-ciencia): a regra do verbo reprova verbo fora da lista e não pega a mesma conclusão
  com outras palavras. A parte da lista de verbos (#880, "há" fora de `VERBOS`) entra na Meta 20 (P2); a #873 (F05 do botão de
  treino) fecha com ela se a rodada da Meta 20 confirmar.
- **Resumo mensal** (plano, seção 4.6): o semanal e o quinzenal estão nas Metas 18 e 19 (feitas) e ganham a recuperação na 20; o
  mensal fica aqui (decisão de 29/11).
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
- **Comparação do resumo com o período anterior** (caio-ciencia): fora do adendo 3 da ADR 0019 de propósito (o `termo@2` fala só do
  normal); se um dia for útil, volta ao Angelo como mudança do pacote.
- **Rodada no Groq que guarda o trecho reprovado só em memória** (Theo, com o Caio): para ler qual linha falha sem gravar texto;
  proposta das rodadas #828 e #836; entra na P11 da Meta 20 se o Theo quiser.

---

## PRECISA DO ANGELO

Bloqueios e decisões que o time não toma sozinho. O time segue planejando em volta deles. **Só os itens abertos ficam aqui**, com o número
de sempre; os resolvidos (das Metas 1 a 19, inclusive os itens 2, 7, 8, 9, 12, 14 a 16 e 18 a 21) estão em [[produto/roadmap-arquivo]],
"PRECISA DO ANGELO até 23/12".

**Fechados em 23/12:** o **item 23** (a frase do `termo@2` sobre os resumos da Meta 18, aceita como redação, #869, PR #870), o **item 24**
(fechar a Meta 18 com a #828 aberta: perdeu o objeto, porque a #828 rodou, PR #872, e a #829 fecha com o PR da #837), o **sim da #836**
(rodada do botão de período, PR #876: 6 de 8), o **item 15** (a #828: 6 de 8) e o **item 21** (o F05 repetido: 2 de 3, virou a #873). Também
em 23/12, o **"sim para as 3"** à redação da Meta 19 (#888, PR #890): sem `termo@3`; o professor vê o "da IA" de semana e quinzena; o
atleta sem professor fica para a consulta de LGPD.

Abertos (o time segue em volta deles):
- **Item 25.** **Meta 20, na largada (novo, 23/12). Respondido em 23/12 ("sim para as duas" e "eu aprovo tudo"); a frase foi para o PR #904 (P8), redação sem números conferida pelo Caio, sem `termo@3`.** Duas perguntas juntas:
    1. **A frase da recuperação no `termo@2`.** Hoje: "Mais adiante o resumo também poderá incluir o sono, a variabilidade da frequência
       cardíaca e a frequência cardíaca de repouso do período." Com a Meta 20 a recuperação passa a ir no resumo. **Pergunta:** aceita
       trocar por uma frase no presente (por exemplo, "O resumo também leva o sono, a variabilidade da frequência cardíaca e a frequência
       cardíaca de repouso do período: o valor típico das noites e a comparação com o seu normal, sem datas e sem a noite de cada dia")
       como **redação**, sem `termo@3` e sem novo aceite? *Recomendação:* sim (Caio, adendo 3, seção 6: o conteúdo já está coberto e
       anunciado; muda o tempo verbal). A redação final é da Nina com o Caio (P8). **Sem resposta:** a P4 não entra no `main`, nada de
       recuperação vai ao provedor e a meta não fecha; o resto segue.
    2. **O sim na hora para a rodada no Groq da Meta 20 (P11)**, só fixtures sintéticas, até 12 chamadas numa sessão: rascunho e botão de
       período com recuperação nas versões novas dos prompts (que substituem o `feedback_periodo_prompt@2`, ainda sem rodada) e, se a P2
       mudar a lista de verbos (#880), 3 a 4 chamadas do F05 do botão de treino (#873). *Recomendação:* sim, numa sessão só, marcada com o
       Theo quando a P7 entrar. *Alternativa:* uma rodada curta agora, só do `@2` e da #880, e outra no fim; são dois momentos seus para
       medir quase a mesma coisa.
- **Item 22.** **Conferir a escala do esforço do Garmin nos FITs reais (#786):** passo manual, na sua máquina ou na do Theo, seguindo
  [[produto/meta-17-esforco-garmin-como-conferir]]; o comando imprime **só contagens** (`distintos` e `fora` por campo) e só esses
  números vão para a #795 ou o diário. É o que falta para fechar a #786. Se `fora` passar de zero, a regra sobe para `esforco_garmin@2`
  por nova decisão do Theo. **Sem a conferência, nada trava:** valor fora da escala não vira sugestão.
- **Item 6.** **Antes do primeiro aluno real:** termo de consentimento (o `termo@2` segue provisório, com a redação de 23/12), contrato com a
  assessoria, **consulta de LGPD** e CNPJ (decisões 3, 4 e 7 da Meta 11; decisão 5 da Meta 13). Na consulta, as observações do adendo 3
  da ADR 0019: o rascunho de resumo pedido pelo professor e o **atleta sem professor**, que usa o botão sem aceitar termo nenhum (decisão 3
  da #888).
- **Itens 10, 11 e 13.** **Passos locais seus no banco de teste:** o seu banco local precisa ir até a `0024` (`git pull` na `main`, `alembic upgrade
  head`, reiniciar a API e o Expo nas suas portas) e o vínculo de teste está "sem consentimento" até você **aceitar o `termo@2`**
  localmente (gere um código como professor e aceite como atleta; [[produto/meta-17-como-rodar]], passo 13). Até lá, o professor de
  teste não vê os seus treinos.
- **Item 17.** **Seu passo da busca diária do Garmin:** cadastrar a tarefa no Agendador de Tarefas seguindo [[produto/meta-17-busca-diaria-agendador]].
- **Item 1.** **Celular de verdade** (Expo Go, iOS ou Android, com leitor de tela e `fontScale` real): sem data, amarrado ao ensaio com professor e
  atletas (decisão 10 da Meta 11) e à QA da Meta 13 (#508, decisão 8). Nenhuma tela das Metas 8 a 19 foi aberta num aparelho.
- **Item 3.** **Meta 13 (pausada em 28/11), pergunta 6:** a conta do provedor na pessoa física ou no CNPJ. Sem recomendação do time; o código não muda.
- **Item 4.** **Meta 13 (pausada: nada vai para servidor por enquanto), criar a conta na DigitalOcean e definir o teto mensal:** só você cria a conta
  e cadastra o pagamento; é o que libera a subida da P8 da Meta 13 (#504).
- **Item 5.** **Feedback dos treinos reais com a `linha_base@3`:** refazer localmente quando você quiser (nada no repositório).

Em aberto:
1. **Próximas metas, sem pressa:** CNPJ e pedido da API da Garmin; pedido da API do TrainingPeaks com a assessoria;
  plano comercial do Open-Meteo para produção; limite de tamanho do upload no proxy, obrigatório na meta de deploy.
