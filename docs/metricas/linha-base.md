---
tipo: metrica
status: rascunho
dono: caio
atualizado: 2026-11-17
links: [[decisoes/0011-linha-de-base-e-semana-padrao]], [[decisoes/0003-fuso-da-atividade]], [[metricas/tipo-treino]], [[metricas/tipo-linha-base-oraculo]], [[metricas/carga-treino]], [[metricas/tiros-1km]], [[produto/roadmap]], [[glossario]]
---
# Linha de base pessoal e desvio robusto (`linha_base@3`)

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
88(424):1273-1283. Citações ainda a conferir nos textos. Janela, mínimo e piso: regra própria do projeto (Angelo, 09/11). `VERSAO = "linha_base@3"` (a @3 trocou o piso único de 2% pelo piso por métrica, issues #455 e #462, adendo 3 da ADR 0011; a @2 segue reproduzível por `PARAMETROS_V2`; a @1 tinha 56 dias, exclusão da transição e carga absoluta; decisão de 09/11, adendo 2 da ADR 0011); sobe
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

## Troca de versão (mapa da #930, para a #920/#931)
Subir a `linha_base@3` (folga `TOLERANCIA_Z` no `|z| >= 2,5`) **não precisa de migração, de coluna nova nem de ADR nova**: só ADR 0011 ganha um adendo curto.

**Onde a versão e o limite são lidos (nada grava).** `linha_base.VERSAO` e `PADRAO.limite_fora` não existem em nenhuma tabela nem em migração (`app/db`, `alembic`: zero ocorrências); o resultado é calculado a cada leitura.
- `metricas/linha_base.py`: `_metrica` compara `abs(z) >= limite_fora`; `PARAMETROS_V2` reproduz a @2.
- `servicos/linha_base_leitura.py`: monta o resultado por atividade e em lote (`lb.VERSAO` no `LinhaBase` e no `LinhaBaseTexto`); `rotas/atividades.py` o devolve em `GET /atividades/{id}/linha-base` (`versao` é só texto na resposta).
- `metricas/normal_treino.py` (selo `normal_treino@1`, lista de atividades e triângulo da evolução: `servicos/evolucao_serie.py`) e `servicos/fatos_periodo_banco.py` (estado por métrica dos treinos do período): leem o `estado`, não a versão.
- `metricas/atencao.py` (`atencao@3`) usa `PADRAO.limite_fora` direto (`abs(z) >= limite_fora`): muda junto; o número da `atencao` sobe junto na #931 porque o resultado pode mudar (a conta da caixa do dia não grava nada). `servicos/evolucao_serie.py` usa `FORA_DESVIOS = PADRAO.limite_fora` para a faixa do gráfico (mediana ± 2,5 desvios): a faixa não muda (a folga é de 1e-9).
- `explicacao/fatos_treino.py` grava `linha_base.versao` **dentro do pacote** de fatos do treino (`fatos_treino@3`); `explicacao/ferramentas_chat.py` (`ler_linha_base`) devolve a versão na resposta da ferramenta. O pacote não é guardado.
- Texto fixo da versão: 23 ocorrências de `linha_base@3` em `app/` (docstrings e comentários, mais o `VERSAO`), 15 em `tests/` (inclui `tests/fixtures/chat*/perguntas.json` e `feedback_professor/resumos.json`), 60 arquivos em `docs/`, e o `openapi.json` do `packages/api-client` (descrição da rota), o `CartaoNormal.tsx` e a API falsa do app (só comentário). Trocar o número é mecânico; o `openapi.json` e o `schema.d.ts` precisam ser regerados.

**O que acontece com o que já está gravado.**
- Feedback de treino (`feedback_treino`, rascunho do operador e "da IA"): fica `desatualizado` só por `versao_fatos` (`fatos_treino@N`), check-in, noite, clima, tipo ou transição (`servicos/feedback.py`, `motivos_desatualizado`). A versão da linha de base **não** entra nessa conta. Subir só a `linha_base` **não** marca nada: o texto antigo segue `pronto`, mesmo que uma métrica tenha virado de `dentro` para `fora`. Para marcar tudo, é preciso subir também `fatos_treino` (decisão do Theo; regenera por pedido, custa uso da IA).
- Feedback de período (`feedback_ia_periodo`): `pacote_visto` é o SHA-256 do pacote; o pacote do período guarda só contagens de estado por métrica, não o número da `linha_base`. Fica `desatualizado` só se alguma contagem mudar (ou seja, se algum treino cruzar o limite). Sem virada, nada acontece.
- Rascunhos e `uso_ia`: não guardam versão da linha de base; sem efeito.
- Selo, lista, evolução, caixa do dia e ferramentas do chat: calculados na leitura; passam a ter o estado novo na próxima leitura, sem nada a refazer.

**Medida com dado sintético (uma folga de 1e-9 aplicada no limite, só localmente, nada commitado).** Suíte inteira da API: 4.368 testes passaram; as duas falhas foram `test_versoes_e_parametros_da_v3_e_da_v2` (afirma `limite_fora == 2.5`; em código real a folga entra na comparação, não no parâmetro) e `test_zips_versionados_sao_os_do_gerador`, que falha igual sem a mudança. **Estados que mudam nas fixtures e nos oráculos de hoje: 0** (ADR 0011, `tipo-linha-base-oraculo`, `atencao-oraculo`, `recuperacao-oraculo`, fixtures do chat e do professor). O efeito real está só nos casos de borda exata, como os 272 sintéticos de 250 a 500 s/km da #920 (de `dentro` para `fora`).

**Plano da #931 (o que buscar na troca).** Rodar a busca por `linha_base@3` no repositório inteiro, não só em `services/api`. Além do já listado, faltam: `tests/` da raiz (`test_e2e_meta16.py:381` falha na troca; `test_e2e_meta7`, `test_e2e_meta12`, `test_fixtures_meta7`, `test_fixtures_meta9` e os oráculos de meta7 e meta9), `packages/api-client/exemplos/atividade-esforcos.json`, `apps/mobile/__fixtures__/atividades.ts` e `apps/mobile/scripts/capturas-lib.js`.

**Exceção consciente: `fatos_treino` não sobe.** O docstring de `fatos_treino.py` pede subir `VERSAO` a qualquer mudança e o pacote embute `linha_base.versao`; mesmo assim a #931 não sobe `fatos_treino`. Consequência assumida: `fatos_treino@3` passa a cobrir pacotes com duas versões da linha de base (`@3` e `@4`). Risco: só um `|z|` exatamente em 2,5 na borda, que é justamente o que a folga corrige.

**Resposta: sem migração, sem coluna nova, sem ADR nova.** Nenhum código de produção muda nesta issue.

## Testes
`services/api/tests/metricas/test_linha_base.py` (oráculo da #261 na `@3`, exemplo da ADR na `@2` e na `@3`, e bordas: 84 dias, base própria da transição, anterior à sessão, limite 2,5, piso de cada métrica, 7 amostras `aprendendo`, igual à `@2` quando o piso não age).

## Limitações
Tipo feito menos de uma vez a cada 12 semanas por 8 vezes (quinzenal ou mais raro) segue em `aprendendo`. O melhor esforço curto do intervalado fica fora. Os pisos da `@3` (4 bpm, 3%, 5%) são escolha do projeto, sem fonte; um piso não resolve a distribuição em dois grupos (mediana num grupo e valor no outro). O texto do aviso e a
formatação são da API (`servicos/linha_base_leitura.py`, #266; contrato em [[modulos/api]]).
