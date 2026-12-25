---
tipo: roteiro
status: em-uso
dono: paulo
atualizado: 2026-12-25
links: [[produto/roadmap-arquivo]], [[produto/metas/meta-21-checagem-de-forma-e-limites]], [[produto/meta-21-qa]], [[metricas/regressao-forma]], [[diario/2026-12-25]], [[produto/plano-mvp-execucao]], [[produto/metas/meta-20-recuperacao-nos-resumos]], [[produto/meta-20-qa]], [[produto/meta-20-como-rodar]], [[produto/metas/meta-19-resumos-do-atleta]], [[metricas/recuperacao-periodo]], [[produto/metas/meta-18-resumos-semanal-quinzenal]], [[produto/termo-2-texto]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0014-recuperacao-diaria]], [[metricas/recuperacao]], [[metricas/fatos-periodo]], [[metricas/checagens-periodo]], [[metricas/checagens-rascunho]], [[modulos/camada-llm]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/feedback-professor]], [[produto/meta-17-esforco-garmin-como-conferir]], [[produto/meta-17-busca-diaria-agendador]], [[00-inicio]]
---
# Roteiro de metas

Metas em ordem, cada uma com no máximo 1 semana de trabalho. Só se trabalha em issues da **meta atual**.
Ao fechar uma meta, o Paulo registra o resultado em `docs/produto/metas/`, revisa este roteiro e **move a meta fechada para [[produto/roadmap-arquivo]]**.
Este arquivo guarda só a meta atual, a próxima e as candidatas. Agentes: não leiam o arquivo inteiro de metas antigas.

| Meta | Tema | Situação |
|---|---|---|
| 0 a 21 | Fundação, tiros, upload FIT, clima, esforços, carga, linha de base, check-in, feedback, recuperação, caixa do dia, treino inteiro, chat, conexões, leitura do professor, feedback do professor por treino, resumos de semana e quinzena (professor e atleta), recuperação nos resumos, checagem de forma por campos e limites `|z|` | feitas, fechadas ou pausadas (a 13). Tabela e detalhes em [[produto/roadmap-arquivo]]. **20 concluída com ressalvas em 24/12; 21 concluída com ressalvas em 25/12** ([[produto/metas/meta-21-checagem-de-forma-e-limites]]) |
| **22** | **SEM TEMA: aguarda a escolha do Angelo** (item 27) | Candidatas abaixo. Nenhuma issue de meta nova aberta |

---

### Meta 21: concluída com ressalvas em 25/12
Resultado em [[produto/metas/meta-21-checagem-de-forma-e-limites]]; plano, issues e ordem em [[produto/roadmap-arquivo]], seção "Meta 21".
Entregue: forma do texto da IA lida por campos (`forma_campos@2`, `checagens_feedback@11`, `checagens_periodo@7`) e limites `|z|` na conta
exata (`linha_base@4`, `recuperacao@2`, `atencao@4`); corpus de 108 casos com 0 falsos reprovados; QA nos dois bancos; #873 e #920
fechadas; prompts, termo e modelo de dados sem mudança. Ressalvas que seguem vivas:
- **Nada rodou no modelo real.** A 3ª rodada no Groq (P11, #938) depende do sim do Angelo (item 27 (b)); validaria também o #925 da Meta 20.
- **Adiada:** a P7 (#934), recuperação do período por campos; ganho nulo hoje.
- **Limitações congeladas:** 199 mutantes que ainda passam ([[metricas/regressao-forma]]), 7 falsos aprovados de lista fechada; a parte
  de unidade e número virou a #951.
- **Não visto:** o provedor falso com os textos do corpus de ponta a ponta.

### Meta 22: sem tema, candidatas para o Angelo escolher (item 27)
Nota de planejamento, **sem recomendação fechada**. Cada candidata cabe em até 1 semana; o Paulo abre as issues quando o Angelo escolher.
Juntar candidatas pequenas na mesma meta é possível (anotado em cada uma).

| Candidata | O que é | Precisa do Angelo? | Donos | Tamanho |
|---|---|---|---|---|
| **#951: unidade e número amarrados ao campo** | Rejeitar unidade de distância e pace fora de km, /km e m (37 mutantes de unidade na conta da P6, 41 na lista de hoje) e amarrar o número ao rótulo do seu campo (2 de número); a lacuna "mais rápido que o seu normal" sem número; o elogio com fato no treino; o rótulo trocado "Sono:" por "Carga:" no `checagens_rascunho@4` | Não (sem produto, termo nem prompt; sem Groq) | caio-ciencia, revisão da Duda; QA da Bia com textos próprios | 3 a 4 dias; cabe junto da #934 |
| **#934: recuperação do período por campos (a P7 adiada)** | A frase fixa de `poucas_noites` e a recuperação do período lidas por campos, como o resto | Não | caio-ciencia, revisão da Duda | 1 a 2 dias, mais o corpus novo de recuperação do período (hoje o ganho medido é nulo: seria soma) |
| **P11 (#938): 3ª rodada no Groq** | Até 12 chamadas numa sessão, só fixtures e só contagens; confirma as `checagens_feedback@11`, `checagens_periodo@7` e `checagens_rascunho@4` (#925 da Meta 20 e #954 desta) | **Sim, na hora** (item 27 (b)) | Theo com caio-ciencia | Meio dia; vai junto de qualquer meta |
| **Resumo mensal** (plano, seção 4.6) | O contrato da semana e da quinzena com o `escopo` `mes` (hoje dá `422`), com a recuperação no pacote; telas do professor e do atleta com mais uma aba | **Sim:** uma frase no `termo@2` (redação ou `termo@3`) e uma rodada no Groq | caio-ciencia, duda-dados, rafa-app com a Lia, nina-docs | 1 semana; risco: o pacote do mês perto dos 3.500 caracteres |
| **Gráfico da carga no app** | A série de CTL, ATL e TSB que a API já devolve (Meta 6; decisão 3 da Meta 12). Spec da Lia antes (estimativa, aviso "aprendendo", dias sem carga, 1 casa na tela), depois a tela | Não (sem IA, sem termo, sem Groq) | rafa-app com a Lia | 1 semana; pode levar a #884 junto |
| **#884: Início com fonte grande** | "Pergunte ao seu treino", Conversas e números grandes do Início com fonte grande | Não | rafa-app com a Lia | 1 a 2 dias; paralela ou junto do gráfico |

Fatos para a escolha: #951 e #934 continuam a trilha da Meta 21; elas, o gráfico e a #884 não pedem nada do Angelo além da escolha; a P11
é a única que diz quanto o modelo real aprova; o mensal é o único que muda o produto e o termo; o gráfico e a #884 são as únicas sem IA e as únicas no app.
Se a escolha demorar, nada trava: o rascunho reprovado vira "indisponível" e o professor escreve sem ele.

### Candidatas sem número
- **Busca automática do Garmin em servidor e para vários atletas** (duda-dados): a busca diária na máquina do Angelo é paralela da
  Meta 17 (item 17 de "PRECISA DO ANGELO"); em servidor, junto da Meta 13 (pausada); vários atletas dependem da API oficial da Garmin
  (item 1 de "Em aberto").
- **Tela dos esforços e dos treinos de transição no app** (rafa-app, com a Lia): na Meta 12 (#467). A Meta 5 entregou só a API. A tela de
  um treino (#159, feita) já existe e é onde os esforços entram; depois ela recebe o check-in (Meta 8) e o feedback (Meta 9).
  As pendências do app (#213 e #237) podem vir junto.
- **Tela da carga no app** (rafa-app, com a Lia; o gráfico é candidata à Meta 22, acima): a carga do treino e a forma do dia em números estão na Meta 12 (#466); o gráfico da série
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
- **Checagem de forma, o que sobrou da Meta 21** (caio-ciencia): a #951 (unidade e número amarrados ao campo) e a #934 (recuperação do
  período por campos) são candidatas à Meta 22 (acima). Os 7 falsos aprovados de lista fechada (elogio, conselho, ordinal, dia da semana
  fora da lista) ficam como limitação aceita (adendo 7 da ADR 0013, seção 7); a cauda livre em linha de frase pronta (154 mutantes
  congelados) não tem issue.
- **Resumo mensal** (plano, seção 4.6): candidata à Meta 22 (acima). O semanal e o quinzenal estão nas Metas 18 e 19 e ganharam a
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
- **3ª rodada no Groq** (Theo, com o Caio; P11, #938): candidata à Meta 22 (acima). Junta a confirmação da Meta 20 (#925) e a da Meta 21
  (#954 e a forma por campos), até 12 chamadas, processo aberto para ler o texto reprovado só na memória (o método que achou as causas na
  #923). Depende do "sim" do Angelo (item 27 (b)).
- **Provedor falso com os textos do corpus de forma de ponta a ponta** (bia-qa): o que a QA da Meta 21 não viu ([[produto/meta-21-qa]],
  "O que NÃO foi visto"); aprovado chega ao app, reprovado vira "indisponível". Sem issue; o Theo decide se abre.
- **Modalidade no texto do período** (caio-ciencia): "Foram 3 treinos de natação" com pacote de corrida passa (a modalidade não é campo;
  achado da QA da Meta 21). Sem issue; pode ir junto da #951.

---

## PRECISA DO ANGELO

Bloqueios e decisões que o time não toma sozinho. O time segue planejando em volta deles. **Só os itens abertos ficam aqui**, com o número
de sempre; os resolvidos (das Metas 1 a 21, inclusive os itens 2, 7, 8, 9, 12, 14 a 16 e 18 a 26) estão em [[produto/roadmap-arquivo]],
"PRECISA DO ANGELO até 23/12" e "PRECISA DO ANGELO fechados de 23/12 a 25/12".

**Fechado em 25/12, com o resultado da Meta 21:** o **item 26**. (a) A escolha da Meta 21: o Angelo disse "pode seguir" sem escolher e o
Theo deu a largada à checagem de forma e limites `|z|`, que fechou com ressalvas. (b) O sim da 3ª rodada no Groq **não veio**; a pergunta
passa ao item 27 (b), agora valendo para as duas metas.

Abertos (o time segue em volta deles):
- **Item 27 (novo, 25/12, resultado da Meta 21).** **(a) Escolher a Meta 22** entre as candidatas da seção "Meta 22" acima: #951 (unidade
  e número amarrados ao campo), #934 (recuperação do período por campos), a 3ª rodada no Groq (P11, #938), o resumo mensal, o gráfico da
  carga, a #884 (Início com fonte grande), ou outra. Sem a escolha, o time não abre meta nova. Nota de planejamento, sem recomendação
  fechada: a #951, a #934, o gráfico e a #884 não pedem nada além da escolha; o mensal pede uma frase nova no `termo@2` e uma rodada no Groq; o gráfico e a
  #884 não usam IA. **(b) Sim ou não para a 3ª rodada no Groq** (P11, #938; até 12 chamadas numa sessão, só fixtures, só contagens,
  processo aberto para ler o reprovado só na memória): valida o **#925** da Meta 20 (`checagens_periodo@5`, hoje `@7`, e
  `checagens_rascunho@4`) e o **#954** da Meta 21 (`checagens_feedback@11`, `checagens_periodo@7`, a forma por campos). Sem o sim, nada
  trava: o rascunho reprovado vira "indisponível" e o professor escreve sem ele; a aprovação no modelo real segue desconhecida. Um sim só
  vale para as duas metas e pode ir junto de qualquer candidata.
- **Item 6.** **Antes do primeiro aluno real:** termo de consentimento (o `termo@2` segue provisório, com a redação de 23/12), contrato com a
  assessoria, **consulta de LGPD** e CNPJ (decisões 3, 4 e 7 da Meta 11; decisão 5 da Meta 13). Na consulta, as observações do adendo 3
  da ADR 0019: o rascunho de resumo pedido pelo professor e o **atleta sem professor**, que usa o botão sem aceitar termo nenhum e, desde a
  Meta 20, manda também o estado do sono, da VFC e da FC de repouso (achado 2 da QA da #900); e a redação "a mediana, o valor do meio",
  que com número par de noites é a média das duas do meio (achado 3) (decisão 3 da #888).
- **Itens 10, 11 e 13.** **Passos locais seus no banco de teste:** o seu banco local precisa ir até a `0024` (`git pull` na `main`, `alembic upgrade
  head`, reiniciar a API e o Expo nas suas portas) e o vínculo de teste está "sem consentimento" até você **aceitar o `termo@2`**
  localmente (gere um código como professor e aceite como atleta; [[produto/meta-17-como-rodar]], passo 13). Até lá, o professor de
  teste não vê os seus treinos. A Meta 21 não trouxe migração: a `0024` segue a última.
- **Item 17.** **Seu passo da busca diária do Garmin:** cadastrar a tarefa no Agendador de Tarefas seguindo [[produto/meta-17-busca-diaria-agendador]].
- **Item 1.** **Celular de verdade** (Expo Go, iOS ou Android, com leitor de tela e `fontScale` real): sem data, amarrado ao ensaio com professor e
  atletas (decisão 10 da Meta 11) e à QA da Meta 13 (#508, decisão 8). Nenhuma tela das Metas 8 a 21 foi aberta num aparelho (a 21 não mudou tela).
- **Item 3.** **Meta 13 (pausada em 28/11), pergunta 6:** a conta do provedor na pessoa física ou no CNPJ. Sem recomendação do time; o código não muda.
- **Item 4.** **Meta 13 (pausada: nada vai para servidor por enquanto), criar a conta na DigitalOcean e definir o teto mensal:** só você cria a conta
  e cadastra o pagamento; é o que libera a subida da P8 da Meta 13 (#504).
- **Item 5.** **Feedback dos treinos reais com a `linha_base@4`:** refazer localmente quando você quiser (nada no repositório). Desde a
  Meta 21, o feedback já gravado com a `@3` segue `pronto` (não fica `desatualizado`); só o 2,5 exato muda de `dentro` para `fora`.

Em aberto:
1. **Próximas metas, sem pressa:** CNPJ e pedido da API da Garmin; pedido da API do TrainingPeaks com a assessoria;
  plano comercial do Open-Meteo para produção; limite de tamanho do upload no proxy, obrigatório na meta de deploy.
