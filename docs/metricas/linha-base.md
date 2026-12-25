---
tipo: metrica
status: rascunho
dono: caio
atualizado: 2026-12-24
links: [[decisoes/0011-linha-de-base-e-semana-padrao]], [[decisoes/0003-fuso-da-atividade]], [[metricas/tipo-treino]], [[metricas/tipo-linha-base-oraculo]], [[metricas/carga-treino]], [[metricas/tiros-1km]], [[produto/roadmap]], [[glossario]], [[produto/metas/meta-21-checagem-de-forma-e-limites]]
---
# Linha de base pessoal e desvio robusto (`linha_base@4`)

## O que mede
Compara uma sessão com o **normal do próprio atleta**, só na **mesma modalidade e no mesmo tipo de treino**, métrica por métrica.
Função pura em `services/api/app/metricas/linha_base.py`: `linha_base(sessao, historico, parametros)`. Sem banco, sem rede, sem IA.
Quem chama calcula os valores (pace, FC, carga por hora, melhor tiro) e a data local. Decisão: [[decisoes/0011-linha-de-base-e-semana-padrao]].
Sempre uma comparação com o histórico, nunca um julgamento de que o treino foi bom ou ruim.

## Regra
- **Janela:** treinos do mesmo atleta, modalidade e `tipo_treino`, com `inicio` anterior ao da sessão e data local de
  `sessao.dia - 84 dias` (12 semanas) em diante (primeiro dia incluído). A sessão nunca entra. Ficam fora os divergentes, o
  multiesporte e os sem tipo (parâmetro do "A confirmar" 2).
- **Base própria da transição (`@2`):** a parte de treino de transição compara só com outras partes de transição (mesma modalidade e
  tipo); a isolada, só com isoladas. Sem parte anterior, `aprendendo` com `n = 0`.
- **Por métrica:** só conta o treino que tem o valor. Menos de **8** valores: `aprendendo` (sem mediana nem desvio). Sessão sem o
  valor: `sem_valor`.
- **Medida:** `mediana`; `MAD = mediana(|x - mediana|)`; `desvio = max(1,4826 x MAD, piso da métrica)`; `z = (valor - mediana) / desvio`.
  **Piso por métrica (`@3`):** FC média e FC do melhor tiro, **4 bpm**; pace médio e melhor pace, **3%** da mediana; carga por hora, **5%** da
  mediana. Métrica sem piso próprio usa 2% (`piso_rel`, só a `@2` e a recuperação).
  `fora` quando `|z| >= 2,5` ("A confirmar" 3), senão `dentro`.
- **Métricas:** corrida `intervalado`: `melhor_pace`, `fc_melhor_tiro`, `fc_media`, `carga_hora`; `leve`, `longo`, `moderado`: `pace_medio`,
  `fc_media`, `carga_hora`; `fartlek`: `fc_media`, `carga_hora`; ciclismo: `fc_media`, `carga_hora`; natação: `fc_media`.
  `carga_hora` = carga da atividade (`carga@2`) / horas de `duracao_s`: mede intensidade, não duração. Sem série de 1 km o `intervalado`
  fica com `melhor_pace` e `fc_melhor_tiro` sem valor e é comparado pela FC média e pela carga por hora (o melhor esforço curto fica fora).
- **Sem linha de base** (primeiro motivo da ordem): `multiesporte`, `modalidade_sem_metricas`, `sem_tipo`, `divergente`.

## Fontes e versão
Mediana e MAD: Leys et al. (2013), J. Exp. Soc. Psychol. 49(4):764-766 (limite 2,5). Constante 1,4826: Rousseeuw e Croux (1993), JASA
88(424):1273-1283. Citações ainda a conferir nos textos. Janela, mínimo e piso: regra própria do projeto (Angelo, 09/11). `VERSAO = "linha_base@3"` (a @4, #920/#931, só põe a folga `TOLERANCIA_Z` = 1e-9 na comparação `|z| >= 2,5`: o limite não muda e a @3 segue reproduzível por `PARAMETROS_V3`; a @3 trocou o piso único de 2% pelo piso por métrica, issues #455 e #462, adendo 3 da ADR 0011; a @2 segue reproduzível por `PARAMETROS_V2`; a @1 tinha 56 dias, exclusão da transição e carga absoluta; decisão de 09/11, adendo 2 da ADR 0011); sobe
quando mudar janela, mínimo, medida, limite, condições de entrada ou lista de métricas.

## O que mudou da `@2` para a `@3`
Só o piso do desvio: de 2% da mediana para todas as métricas, para 4 bpm (FC), 3% (pace) e 5% (carga por hora). Por quê, em termos genéricos:
com dispersão muito pequena no tipo de treino (ou valores em dois grupos, com a mediana num deles) o `z` ficava grande por uma diferença que
o atleta não percebe. Janela de 12 semanas, mínimo de 8, limite 2,5, métricas e estados não mudaram. Quando `1,4826 x MAD` já passa do piso, o
resultado é igual ao da `@2`.

## Exemplo à mão
Oito treinos de pace: 330, 324, 336, 330, 342, 318, 330, 336. Mediana 330; MAD 6; `1,4826 x MAD` = 8,8956. `@2`: desvio `max(8,8956; 6,6)` =
8,8956; sessão a 306, `z = -2,698`, fora. `@3`: desvio `max(8,8956; 0,03 x 330 = 9,9)` = 9,9; a 306, `z = -2,424`, **dentro**; a 318, `z = -1,212`,
dentro. Com 7 treinos: aprendendo. Todos iguais a 330: desvio 9,9 (piso de pace).

Exemplo sintético de carga por hora, janela 50, 50, 52, 54, 61, 62, 62, 62, 62 (mediana 61, MAD 1): sessão a 55, `@2` desvio 1,4826 e `z = -4,05`
(fora); `@3` desvio 3,05 (5% x 61) e `z = -1,97` (dentro). FC com mediana 140 e MAD 1 (`1,4826`): piso `@2` 2,8, `@3` 4; sessão a 148, `z` 2,86
(fora) na `@2` e 2,0 (dentro) na `@3`. Mais casos e as sessões-alvo das fixtures
em [[metricas/tipo-linha-base-oraculo]] (nas fixtures, as janelas de 84 dias incluem mais treinos que o exemplo acima).

## Folga no limite `|z|` (`linha_base@4`, #920 e #931)
**O que mudou.** A comparação passou a ser `|z| >= limite_fora - TOLERANCIA_Z` (`TOLERANCIA_Z = 1e-9`, uma constante só em `metricas/linha_base.py`, usada também por `recuperacao`, `recuperacao_periodo` e `atencao`). **O limite não mudou: 2,5** (decisão do Angelo de 17/11). A conta só passou a obedecer a regra: `pace_medio` com mediana 251 s e piso 3% dá desvio 7,53; o valor 269,825 tem `z` exato 2,5 (**fora**), mas em ponto flutuante sai 2,4999999999999987 e a `@3` dizia `dentro`. A folga é bem menor que qualquer diferença real (valores de 1 s, 1 bpm); um `z` de 2,499 segue `dentro`. A `@3` e a `@2` seguem reproduzíveis (`PARAMETROS_V3` e `PARAMETROS_V2` com `tolerancia_z = 0`).

**Sem migração, sem coluna nova, sem ADR nova** (adendo 4 da [[decisoes/0011-linha-de-base-e-semana-padrao]]). Nada grava a versão nem o limite: `linha_base.VERSAO` e `PADRAO.limite_fora` não existem em tabela nem em migração; o resultado é calculado a cada leitura (`servicos/linha_base_leitura.py`, `GET /atividades/{id}/linha-base`, selo `normal_treino@1`, lista, evolução, caixa do dia e ferramentas do chat passam a ter o estado novo na próxima leitura). A faixa do gráfico da evolução (`FORA_DESVIOS = limite_fora`, mediana ± 2,5 desvios) não muda. `atencao` sobe para `atencao@4` ([[metricas/atencao]]) porque o filtro do `z` usa a mesma folga.

**O que acontece com o que já está gravado.**
- Feedback de treino (`feedback_treino`): fica `desatualizado` só por `versao_fatos` (`fatos_treino@N`), check-in, noite, clima, tipo ou transição (`servicos/feedback.py`). A versão da linha de base **não** entra nessa conta; o texto antigo segue `pronto`, mesmo que uma métrica de borda exata passe de `dentro` para `fora`.
- Feedback de período: `pacote_visto` é o SHA-256 do pacote com contagens de estado por métrica; só fica `desatualizado` se uma contagem mudar (um treino cruzar o limite).
- **Exceção consciente: `fatos_treino` não sobe** (decisão do Angelo/Theo, registrada no mapa da #930). O pacote embute `linha_base.versao`, então `fatos_treino@3` passa a cobrir pacotes com `linha_base@3` e `@4`. Risco: só o `|z|` exatamente em 2,5 na borda, que é o que a folga corrige.

**Medida (#930 e #931).** Nenhum estado muda nas fixtures e nos oráculos de hoje (ADR 0011, `tipo-linha-base-oraculo`, `atencao-oraculo`, `recuperacao-oraculo`, fixtures do chat e do professor): 0 mudanças. O efeito está só nos casos de borda exata; no teste gerado (medianas inteiras de 250 a 500 s/km, valor exato `mediana x 1,075` e `x 0,925`), a `@3` classifica 201 dos 502 como `dentro` e a `@4` classifica todos como `fora`.

## Testes
`services/api/tests/metricas/test_linha_base.py` (oráculo da #261 na `@3`, exemplo da ADR na `@2` e na `@3`, e bordas: 84 dias, base própria da transição, anterior à sessão, limite 2,5, o caso da #920 (mediana 251 s, piso 3%), o limite exato nos dois lados, logo abaixo do limite e os casos de 250 a 500 s/km gerados, piso de cada métrica, 7 amostras `aprendendo`, igual à `@2` quando o piso não age).

## Limitações
Tipo feito menos de uma vez a cada 12 semanas por 8 vezes (quinzenal ou mais raro) segue em `aprendendo`. O melhor esforço curto do intervalado fica fora. Os pisos da `@3` (4 bpm, 3%, 5%) são escolha do projeto, sem fonte; um piso não resolve a distribuição em dois grupos (mediana num grupo e valor no outro). O texto do aviso e a
formatação são da API (`servicos/linha_base_leitura.py`, #266; contrato em [[modulos/api]]).
