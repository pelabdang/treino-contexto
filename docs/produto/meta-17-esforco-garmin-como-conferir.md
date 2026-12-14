---
tipo: guia
status: em-uso
dono: nina
atualizado: 2026-12-14
links: [[produto/meta-17-como-rodar]], [[produto/meta-17-busca-diaria-agendador]], [[produto/roadmap]], [[decisoes/0012-check-in-pos-treino]], [[decisoes/0004-contrato-tela-evolucao]], [[modulos/ingestao-garmin]], [[modulos/worker]], [[modulos/banco]], [[modulos/api]], [[modulos/mobile]], [[design/telas/checkin]], [[diario/2026-12-14]], [[glossario]]
---
# Meta 17 (paralela, #786): esforço e sensação do Garmin no check-in, como conferir

Guia curto da paralela #786 (P14 a P18). Só **dado sintético**, **sem rede**. Decisão: adendo 2 da [[decisoes/0012-check-in-pos-treino]]. Contrato: adendo 26 da [[decisoes/0004-contrato-tela-evolucao]]. Código: leitor de FIT e gravação ([[modulos/ingestao-garmin]]), tabela ([[modulos/banco]]), campo da API ([[modulos/api]]) e tela ([[modulos/mobile]], [[design/telas/checkin]]).

## O que o atleta vê
- O treino veio de um FIT que trouxe o esforço e a sensação marcados no relógio, ainda **sem check-in** e **fora do multiesporte**: o check-in abre numa tela única "Confirmar check-in", com a PSE e a sensação já preenchidas e marcadas "do Garmin".
- Só um dos dois valores veio: o bloco sem valor abre aberto, para o atleta escolher.
- O atleta pode mudar qualquer valor. **Nada é gravado até o toque em "Confirmar check-in"**. A observação segue sendo escolha dele, "Nada a relatar" inclusive.
- O FIT não trouxe nada, o valor estava fora da escala, a atividade é multiesporte ou já tem check-in: a tela é a de sempre, o passo a passo de 3 perguntas.
- Decisão do Angelo de 14/12/2026: **o esforço do relógio vale só quando o FIT trouxer; sem ele, o atleta preenche no check-in**. Não existe pedido extra ao Garmin (a P15b não abre).

## Conferir localmente com FIT sintético
Os testes montam FIT em memória (`services/api/tests/fit_esforco.py`) com valores inventados. Não precisam de rede, de conta nem de arquivo seu.
1. API e worker, em `services/api` e `services/worker` (cada um com o seu `uv run pytest`): rode os testes de [[modulos/ingestao-garmin]] (conversão `esforco_garmin@1`, gravação, multiesporte, check-in respondido, busca duas vezes) e o da rota `tests/rotas/test_atividade_sugestao_garmin.py`. O esperado é tudo verde.
2. Migração `0024` (tabela `checkin_sugestao_garmin`): `tests/test_migracao_0024.py`, nos dois bancos, como em [[modulos/banco]].
3. App, em `apps/mobile`: `npm test` roda `__tests__/TelaCheckinGarmin.test.tsx` (estado: abre preenchido, marcado "do Garmin", só grava ao confirmar, só um valor, sem sugestão).
4. Na tela rodando (opcional): suba a API e o app como em [[produto/meta-17-como-rodar]], envie na aba Conta um FIT **sintético** gerado por `fit_com_esforco` e abra o check-in do treino criado. Não use FIT seu para isso.

## Passo manual: conferir a escala nos FIT reais (é do Theo ou do Angelo)
A escala do relógio real (esforço de 10 a 100 de 10 em 10; sensação em 0, 25, 50, 75, 100) vem do adendo 2 e **ainda não foi conferida com FIT reais**. Só quem tem os FIT faz, na máquina dele. A Nina e os agentes **não rodam** este passo e **nenhum valor ou arquivo vai para o repositório**.
1. Separe uma pasta local só com FIT de **atividade** (FIT de outro tipo ou corrompido faz o leitor levantar erro).
2. Rode, em `services/api`, o comando "Conferência local da escala" de [[modulos/ingestao-garmin]] (seção "Esforço e sensação do Garmin como sugestão do check-in"), passando a pasta no fim.
3. Ele imprime **só contagens**: para esforço e para sensação, quantos valores distintos apareceram (`distintos`) e quantos caem fora da escala (`fora`).
4. Leia assim: `fora=0` nos dois campos confirma a escala; `fora` maior que zero significa que a escala real é outra.
5. Anote **só os dois números por campo** (sem valores, sem nomes de arquivo) na issue #795 ou no diário. Se a escala for outra, a regra sobe de versão (`esforco_garmin@2`) por nova decisão; isso volta ao Theo.

## Limites
- Só o que o relógio grava no FIT. Enquanto a busca do Garmin for o piloto local da #335, a sugestão só existe para a conta do Angelo.
- Atividade da exportação em lote (`worker.importar_garmin`) não gera sugestão.
