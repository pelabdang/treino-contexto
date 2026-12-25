---
tipo: roteiro
status: em-uso
dono: paulo
atualizado: 2026-12-24
links: [[produto/roadmap-arquivo]], [[produto/metas/meta-21-checagem-de-forma-e-limites]], [[produto/plano-mvp-execucao]], [[produto/metas/meta-20-recuperacao-nos-resumos]], [[produto/meta-20-qa]], [[produto/meta-20-como-rodar]], [[produto/metas/meta-19-resumos-do-atleta]], [[metricas/recuperacao-periodo]], [[produto/metas/meta-18-resumos-semanal-quinzenal]], [[produto/termo-2-texto]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0014-recuperacao-diaria]], [[metricas/recuperacao]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[modulos/camada-llm]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/feedback-professor]], [[produto/meta-17-esforco-garmin-como-conferir]], [[produto/meta-17-busca-diaria-agendador]], [[00-inicio]]
---
# Roteiro de metas

Metas em ordem, cada uma com no máximo 1 semana de trabalho. Só se trabalha em issues da **meta atual**.
Ao fechar uma meta, o Paulo registra o resultado em `docs/produto/metas/`, revisa este roteiro e **move a meta fechada para [[produto/roadmap-arquivo]]**.
Este arquivo guarda só a meta atual, a próxima e as candidatas. Agentes: não leiam o arquivo inteiro de metas antigas.

| Meta | Tema | Situação |
|---|---|---|
| 0 a 20 | Fundação, tiros, upload FIT, clima, esforços, carga, linha de base, check-in, feedback, recuperação, caixa do dia, treino inteiro, chat, conexões, leitura do professor, feedback do professor por treino, resumos de semana e quinzena (professor e atleta), recuperação nos resumos | feitas, fechadas ou pausadas (a 13). Tabela e detalhes em [[produto/roadmap-arquivo]]. **18 e 19 fechadas em 23/12; 20 concluída com ressalvas em 24/12** ([[produto/metas/meta-20-recuperacao-nos-resumos]]) |
| **21** | **EM ANDAMENTO: checagem de forma menos heurística e limites `|z|`** ([[produto/metas/meta-21-checagem-de-forma-e-limites]]) | P1 a P6 no `main` (24/12); **P7 (#934) adiada para a meta seguinte**; faltam P8, P9, P12 (P11 opcional, só com o sim do Angelo). Ok do Angelo ao tema: item 26. As outras candidatas seguem abaixo |

---

### Meta 20: concluída com ressalvas em 24/12
Resultado em [[produto/metas/meta-20-recuperacao-nos-resumos]]; plano, issues e ordem em [[produto/roadmap-arquivo]], seção "Meta 20".
Ressalvas que seguem vivas: as `checagens_periodo@5` (hoje `@6`, Meta 21) e `checagens_rascunho@4` (#925) **não rodaram contra o modelo real** (a 3ª rodada
depende do item 26); a tela do atleta com o "da IA" que cita a recuperação e o `desatualizado` na tela não foram vistos; celular e
consulta de LGPD seguem com o Angelo.

### Meta 21 (EM ANDAMENTO; P7 adiada): checagem de forma menos heurística e limites `|z|`
Plano completo em [[produto/metas/meta-21-checagem-de-forma-e-limites]]. O Angelo disse "pode seguir" sem escolher (24/12); o Theo
pediu o plano da candidata que não muda produto, termo, prompt nem dado. **Ok do Angelo ao tema: item 26.** Versões vigentes hoje: `checagens_feedback@11`, `checagens_periodo@7`, `checagens_rascunho@4`, `forma_campos@2`, `linha_base@4`, `recuperacao@2`, `atencao@4`; prompts e termo **não mudaram**. A P7 (#934) foi **adiada para a meta seguinte** (`checagens_periodo@7` e `checagens_rascunho@5` não existem).
- **Objetivo:** a forma do texto da IA lida como **campos** (rótulo, medida, valor, contagem, direção, comparação) conferidos contra o
  pacote, no lugar da frase fixa palavra por palavra e da lista de verbos; e os limites `|z|` da `linha_base`, da `recuperacao` e da
  `atencao` obedecendo à regra na conta exata (#920).
- **Entrega visível:** corpus de forma escrito à mão com contagens antes e depois; adendo da ADR 0013; leitor de campos;
  `checagens_feedback@10` e as versões seguintes de `checagens_periodo` e `checagens_rascunho` (números indicativos); `linha_base@4` e
  `recuperacao@2` com o caso exato no oráculo; QA nos dois bancos.
- **Critério de pronto:** 0 falsos reprovados nas famílias de forma do corpus e nenhum falso aprovado novo; 0 textos aprovados de hoje
  que viram reprovados; prompts sem mudança; os 272 casos da #920 como na conta exata, sem migração; e2e verde no SQLite e no Postgres;
  notas e adendos com `docs-ok`; #873 e #920 fechadas. A 3ª rodada no Groq (P11) fica **fora do critério**, opcional, só com o sim na hora.
- **Quem:** caio-ciencia (P1, P2, P5, P6, P7, caminho crítico), duda-dados (P3, P4, P8), bia-qa (P9), nina-docs (P10), Theo (aceite
  dos adendos; P11 se houver o sim), paulo (#927, P12).
- **Fora:** resumo mensal (frase nova no termo), gráfico da carga, qualquer prompt novo, `fatos_periodo@3`, mudança de limite, piso ou
  janela, dado real, Groq sem o sim.
- **Issues** (label `meta-21`, abertas pelo Paulo em 24/12; cada uma até 1 dia; cerca de 5 dias úteis):

  | Proposta | Issue | O quê | Dono | Depende de |
  |---|---|---|---|---|
  | P0 | (item 26) | Ok do Angelo ao tema | Angelo | (aguarda) |
  | plano | #927 | Plano, roteiro e issues | paulo | (nenhuma) |
  | P1 | #928 | Corpus de forma à mão e contagens das versões de hoje | caio-ciencia | (nenhuma) |
  | P2 | #929 | Adendo da ADR 0013: leitura por campos | caio-ciencia (aceite do Theo) | #928 |
  | P3 | #930 | Mapa do impacto da troca de versão (#920), sem migração | duda-dados | (nenhuma) |
  | P4 | #931 | Folga no limite `|z|` (`linha_base@4`, `recuperacao@2`, `atencao`); fecha a #920 | duda-dados (revisão do Caio) | #930 |
  | P5 | #932 | Leitor de campos, puro, sem ligar | caio-ciencia | #928, #929 |
  | P6 | #933 | `forma_sem_verbo` por campos; F05; fecha a #873 | caio-ciencia | #932 |
  | P7 | #934 | **Adiada** para a meta seguinte: recuperação do período por campos | caio-ciencia | #932, #933 |
  | P8 | #935 | Regressão sem Groq | duda-dados | #933, #934 |
  | P9 | #936 | QA de ponta a ponta | bia-qa | #931, #935 |
  | P10 | #937 | Documentação | nina-docs | #931 |
  | P11 | #938 | **Opcional:** 3ª rodada no Groq | Theo com caio-ciencia | #935 e o sim do Angelo |
  | P12 | #939 | Resultado e roteiro | paulo | #936, #937 |

**Outras candidatas à Meta 21** (seguem valendo se o Angelo escolher outra; cada uma cabe em 1 semana):
- **Resumo mensal** (plano, seção 4.6; decisão de 29/11): o mesmo contrato da semana e da quinzena com o `escopo` `mes` (hoje dá `422`),
  com a recuperação já no pacote. Pede: o pacote e as frases do mês, o rascunho e o botão de período com o mês, as telas do professor e do
  atleta com mais uma aba, **uma frase no `termo@2`** (o mês não está no texto: volta ao Angelo como redação ou `termo@3`) e uma rodada no
  Groq. Donos: caio-ciencia, duda-dados, rafa-app com a Lia, nina-docs. Risco: o pacote do mês perto dos 3.500 caracteres.
- **Checagem de forma menos heurística** (a proposta acima; texto original da candidata): trocar as regras de frase fixa palavra por palavra e a lista de verbos
  por uma leitura mais robusta (o achado das duas rodadas da Meta 20: o modelo reescreve, corta ou junta a frase pronta). Leva junto a
  **#873** (F05 do botão de treino, fechada) e a **#920** (limite em ponto flutuante na `linha_base@3` e na `recuperacao@1`, fechada na `@4`/`@2`). Pede versões novas
  das checagens e uma rodada no Groq. **Sem mudança de produto nem de termo**; é a que menos depende do Angelo além do sim da rodada.
- **Gráfico da carga no app** (rafa-app, com a Lia): a série de CTL, ATL e TSB que a API já devolve (Meta 6; decisão 3 da Meta 12). Spec
  da Lia antes (estimativa, o aviso "aprendendo", os dias sem carga, 1 casa na tela), depois a tela. **Sem IA, sem termo, sem Groq**; pode
  levar a **#884** (Início com fonte grande) junto.

Se a escolha demorar, a 3ª rodada da Meta 20 e os passos locais do Angelo seguem independentes; nada da Meta 20 trava.

### Candidatas sem número
- **Busca automática do Garmin em servidor e para vários atletas** (duda-dados): a busca diária na máquina do Angelo é paralela da
  Meta 17 (item 17 de "PRECISA DO ANGELO"); em servidor, junto da Meta 13 (pausada); vários atletas dependem da API oficial da Garmin
  (item 1 de "Em aberto").
- **Tela dos esforços e dos treinos de transição no app** (rafa-app, com a Lia): na Meta 12 (#467). A Meta 5 entregou só a API. A tela de
  um treino (#159, feita) já existe e é onde os esforços entram; depois ela recebe o check-in (Meta 8) e o feedback (Meta 9).
  As pendências do app (#213 e #237) podem vir junto.
- **Tela da carga no app** (rafa-app, com a Lia; o gráfico é candidata à Meta 21, acima): a carga do treino e a forma do dia em números estão na Meta 12 (#466); o gráfico da série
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
- **Checagem de forma menos heurística** (caio-ciencia): **proposta como Meta 21** (acima, #927 a #939). A lista de verbos (#880) entrou na Meta 20; a
  #873 (F05 do botão de treino) **não fechou**: 3 de 4 na rodada da #901, com a linha que falha começando por um rótulo.
- **Resumo mensal** (plano, seção 4.6): candidata à Meta 21 (acima). O semanal e o quinzenal estão nas Metas 18 e 19 e ganharam a
  recuperação na 20 (decisão de 29/11).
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
- **3ª rodada no Groq da Meta 20** (Theo, com o Caio): as mesmas fixtures de rascunho e botão com as `checagens_periodo@5` e
  `checagens_rascunho@4` (#925), até 12 chamadas, processo aberto para ler o texto reprovado só na memória (o método que achou as causas
  na #923). Depende do "sim" do Angelo (item 26).
- **Limite `|z|` em ponto flutuante na `linha_base@3` e na `recuperacao@1`** (caio-ciencia, #920): o mesmo do #917; pede versões novas
  e o oráculo da ADR 0011. **Na proposta da Meta 21** (P3 #930, P4 #931).

---

## PRECISA DO ANGELO

Bloqueios e decisões que o time não toma sozinho. O time segue planejando em volta deles. **Só os itens abertos ficam aqui**, com o número
de sempre; os resolvidos (das Metas 1 a 19, inclusive os itens 2, 7, 8, 9, 12, 14 a 16 e 18 a 21) estão em [[produto/roadmap-arquivo]],
"PRECISA DO ANGELO até 23/12"; os fechados com a Meta 20 (22 e 25) ficam abaixo até o fechamento da Meta 21.

**Fechados em 23/12:** o **item 23** (a frase do `termo@2` sobre os resumos da Meta 18, aceita como redação, #869, PR #870), o **item 24**
(fechar a Meta 18 com a #828 aberta: perdeu o objeto, porque a #828 rodou, PR #872, e a #829 fecha com o PR da #837), o **sim da #836**
(rodada do botão de período, PR #876: 6 de 8), o **item 15** (a #828: 6 de 8) e o **item 21** (o F05 repetido: 2 de 3, virou a #873). Também
em 23/12, o **"sim para as 3"** à redação da Meta 19 (#888, PR #890): sem `termo@3`; o professor vê o "da IA" de semana e quinzena; o
atleta sem professor fica para a consulta de LGPD.

**Respondido em 23/12, depois do resultado da Meta 19 (fechado com a Meta 20 em 24/12):** o **item 25** (Meta 20, na largada), **"sim para as duas"**: (1) a frase "Mais adiante o resumo também poderá incluir o sono..." do `termo@2` passa ao presente, como **redação**, sem `termo@3` e sem novo aceite (#898); (2) sim na hora para **uma** rodada no Groq da Meta 20, **até 12 chamadas numa sessão só** (#901), que confirma também o prompt de período e a #880.

**Fechado em 23/12:** o **item 22** (a escala do esforço do Garmin nos FITs reais, conferida pelo Theo a pedido do Angelo, só contagens:
`fora` = 0 nos dois campos; a #786 fechou).

Abertos (o time segue em volta deles):
- **Item 26 (novo, 24/12, resultado da Meta 20).** **Atualização de 24/12: o Angelo disse "pode seguir" sem escolher; o Theo pediu o
  plano da checagem de forma menos heurística e limites `|z|`, que está como PROPOSTA na seção "Meta 21" (#927 a #939), aguarda ok do
  Angelo.** As outras candidatas seguem valendo; se ele escolher outra, as issues `meta-21` são fechadas como "não planejado". Sem o ok, o
  Theo decide se larga a P1 (#928) e a P3 (#930), que não mudam código de produção. **(a) Escolher a Meta 21** entre as três candidatas da seção "Meta 21" acima (resumo
  mensal, checagem de forma menos heurística, gráfico da carga) ou outra. Sem a escolha, o time não abre meta nova. Nota de planejamento,
  sem recomendação fechada: a checagem de forma é a que não mexe no produto nem no termo; o resumo mensal pede uma frase nova no termo; o
  gráfico da carga não usa IA. **(b) "Sim" para a 3ª rodada no Groq da Meta 20** (até 12 chamadas numa sessão, só fixtures, só
  contagens, processo aberto para ler o reprovado só na memória): confirma as `checagens_periodo@5` e `checagens_rascunho@4` (#925). Sem
  o sim, nada trava: o rascunho reprovado vira "indisponível" e o professor escreve sem ele. Se a escolhida for a checagem de forma ou o
  mensal, a rodada pode ir junto da rodada da Meta 21 (um sim só). Na proposta, é a P11 (#938), opcional e fora do critério de pronto.
- **Item 6.** **Antes do primeiro aluno real:** termo de consentimento (o `termo@2` segue provisório, com a redação de 23/12), contrato com a
  assessoria, **consulta de LGPD** e CNPJ (decisões 3, 4 e 7 da Meta 11; decisão 5 da Meta 13). Na consulta, as observações do adendo 3
  da ADR 0019: o rascunho de resumo pedido pelo professor e o **atleta sem professor**, que usa o botão sem aceitar termo nenhum e, desde a
  Meta 20, manda também o estado do sono, da VFC e da FC de repouso (achado 2 da QA da #900); e a redação "a mediana, o valor do meio",
  que com número par de noites é a média das duas do meio (achado 3) (decisão 3 da #888).
- **Itens 10, 11 e 13.** **Passos locais seus no banco de teste:** o seu banco local precisa ir até a `0024` (`git pull` na `main`, `alembic upgrade
  head`, reiniciar a API e o Expo nas suas portas) e o vínculo de teste está "sem consentimento" até você **aceitar o `termo@2`**
  localmente (gere um código como professor e aceite como atleta; [[produto/meta-17-como-rodar]], passo 13). Até lá, o professor de
  teste não vê os seus treinos.
- **Item 17.** **Seu passo da busca diária do Garmin:** cadastrar a tarefa no Agendador de Tarefas seguindo [[produto/meta-17-busca-diaria-agendador]].
- **Item 1.** **Celular de verdade** (Expo Go, iOS ou Android, com leitor de tela e `fontScale` real): sem data, amarrado ao ensaio com professor e
  atletas (decisão 10 da Meta 11) e à QA da Meta 13 (#508, decisão 8). Nenhuma tela das Metas 8 a 20 foi aberta num aparelho.
- **Item 3.** **Meta 13 (pausada em 28/11), pergunta 6:** a conta do provedor na pessoa física ou no CNPJ. Sem recomendação do time; o código não muda.
- **Item 4.** **Meta 13 (pausada: nada vai para servidor por enquanto), criar a conta na DigitalOcean e definir o teto mensal:** só você cria a conta
  e cadastra o pagamento; é o que libera a subida da P8 da Meta 13 (#504).
- **Item 5.** **Feedback dos treinos reais com a `linha_base@3`:** refazer localmente quando você quiser (nada no repositório).

Em aberto:
1. **Próximas metas, sem pressa:** CNPJ e pedido da API da Garmin; pedido da API do TrainingPeaks com a assessoria;
  plano comercial do Open-Meteo para produção; limite de tamanho do upload no proxy, obrigatório na meta de deploy.
