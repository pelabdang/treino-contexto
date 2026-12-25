---
tipo: decisao
status: aceita
dono: caio
atualizado: 2026-12-24
links: [[decisoes/0019-feedback-escrito-pelo-professor]], [[decisoes/0004-contrato-tela-evolucao]], [[decisoes/0007-clima-da-atividade]], [[decisoes/0008-deteccao-de-esforcos]], [[decisoes/0010-carga-de-treino]], [[decisoes/0011-linha-de-base-e-semana-padrao]], [[decisoes/0012-check-in-pos-treino]], [[metricas/linha-base]], [[metricas/carga-treino]], [[metricas/carga-pse]], [[metricas/esforcos]], [[modulos/banco]], [[modulos/api]], [[modulos/worker]], [[produto/roadmap]], [[produto/plano-mvp-execucao]], [[glossario]], [[metricas/forma-campos]], [[metricas/checagens-feedback]], [[produto/metas/meta-21-checagem-de-forma-e-limites]]
---
# ADR: 0013 Feedback automático por treino (pacote de fatos, guarda, camada de LLM, checagens)

> **Parcialmente substituída pela [[decisoes/0019-feedback-escrito-pelo-professor]] (aceita em 30/11, no ar na Meta 17, #755):** o item 2, "Quando é gerado" (só o `worker.gerar_feedback`, sem toque de ninguém), **deixou de valer**: o feedback da IA só nasce no toque do atleta em "Gerar feedback da IA" e o worker só gera à mão, com `--operador`. O resto desta ADR segue valendo para o feedback da IA (ver o adendo 6 e o guia [[produto/meta-17-como-rodar]]).
> **Aceita em 10/11** (issue #322). Modelo de dados aprovado pelo Theo (PR #340, item 2, com a ordem da fila do worker); camada de LLM revisada pela Duda no mesmo PR (item 3);
> o Angelo leu os 6 exemplos de tom e respondeu "ok para as quatro" (itens 1, 2, 9 e 10 de "A confirmar"). Os itens 3, 4 e 6 foram resolvidos pelo Theo e os itens 5, 7 e 8 seguem com o padrão (Caio, Caio e Theo com a Lia).
> **Nenhuma linha de código nem migração muda neste PR.** Todos os números, textos e exemplos são **sintéticos**. Check-in e feedback são
> dado pessoal e de saúde: nada de check-in, pacote de fatos ou texto de feedback real no repositório, em log ou em captura.
> Fecha também, para a spec do cartão (PR #338, #329), a forma do campo `feedback`, quando o feedback é gerado e se existe "sem feedback possível" (item 2).
> Dá base para #323 (fixtures e oráculo), #324 (`fatos_treino@1`), #325 (checagens), #326 (camada de LLM), #327 (banco, migração 0013 e
> `worker.gerar_feedback`), #328 (API), #329 e #330 (cartão no app).

## Contexto
Na Meta 8 o atleta passou a registrar o treino em 3 toques ([[decisoes/0012-check-in-pos-treino]]). A Meta 9 devolve a ele, **depois do
check-in**, um texto de **3 a 5 linhas** sobre o treino: como foi em relação ao normal dele naquele tipo de treino e o que o check-in e o
contexto (clima, carga) mostram. É a camada 4 do [[produto/plano-mvp-execucao]] (seção 4.4) e a primeira linha da cadência da seção 4.6.

Princípio que organiza tudo: **quem calcula é o código; a IA só redige.** O modelo de linguagem recebe um **pacote de fatos** já pronto
(`fatos_treino@1`), escreve o texto, e um conjunto de **checagens em código** decide se o texto pode chegar ao atleta. Na dúvida, não há
feedback: nunca um texto de reserva escrito por regra.

### Decisões do Angelo (10/11, "ok para as oito"), que esta ADR respeita
1. Abrir as issues e começar a Meta 9.
2. **Ao provedor de LLM vai só o pacote de fatos** (números, unidades, estados e rótulos do tipo, do clima e da carga; PSE, sensação e os
   atalhos marcados). **Nunca** o texto livre da observação, nome, data real, posição ou qualquer identificador. Nada disso em log.
3. Na Meta 9 **só fixtures sintéticas** vão ao provedor de verdade, numa rodada pequena e local. Feedback dos treinos reais do Angelo só com
   um "sim" explícito dele. **O "sim" veio no mesmo dia (10/11, decisão 9 abaixo).**
4. **Só o plano gratuito** do provedor atual (Groq), sem cartão, com **limite de chamadas por execução** do `worker.gerar_feedback`.
5. **Feedback só depois do check-in.** Sem check-in: "Faça o check-in para ver o feedback". Editar o check-in deixa o feedback
   desatualizado e ele é refeito.
6. **Tom:** quem fala é o app, **sem o nome do professor** até a Meta 10; frases curtas, em segunda pessoa, sem diagnóstico, culpa,
   promessa nem causa afirmada. **Esclarecimento do Angelo:** o feedback é **texto escrito**, sem áudio. Ele lê os exemplos sintéticos desta ADR
   antes do código.
7. **Atalho "dor":** só uma frase neutra ("Você registrou dor neste treino."), sem conselho.
8. **Texto reprovado** nas checagens: sem feedback naquele treino, com o motivo na API, e nova tentativa no próximo `worker.gerar_feedback`.
   Nenhum texto de reserva escrito por regra.
9. **"Sim" explícito (10/11, depois do "ok para as oito")** para gerar o feedback dos **treinos reais** dele no provedor de LLM, com estes limites, que valem
   como regra: (a) **só localmente** (a máquina dele, nunca CI nem servidor); (b) ao provedor vai **só o pacote de fatos** (nunca o texto livre da observação, nome,
   data real, posição ou identificador); (c) **nada do pacote nem do texto gerado no repositório ou em log**: o texto real vive só no banco local; (d) **plano gratuito do Groq**,
   com limite de chamadas por execução. Os **exemplos desta ADR e as fixtures continuam sintéticos**; testes e CI seguem só com o provedor falso.

### O que o código do `main` mostra (conferido em 10/11, commit `03b7797`)
- A próxima migração é a **`0013`** (a última é a `0012_checkin_treino`).
- `CheckinTreino` (ADR 0012) já existe, com `UNIQUE (atividade_id)`, `atualizado_em` definido pela aplicação a cada `PUT` e `versao = checkin@1`.
  `Atividade.fc_media`, `distancia_m`, `duracao_s`, `tipo_treino` e `subtipo` estão no banco.
- Já são calculados por código: `linha_base@3` (`app/metricas/linha_base.py`, janela de 12 semanas, mínimo de 8 treinos, `fora` com |z| >= 2,5;
  textos prontos em `app/servicos/linha_base_leitura.py`), `carga@2`, `carga_pse@1`, `esforcos@1`, `tiros_1km@6`, clima (`clima_atividade`,
  estados `ok`, `pendente`, `falha`; `indoor` e `sem_posicao` na leitura) e `tipo_treino@1`.
- **Não existe** no código: pace ajustado por calor ou subida, estimativa de quanto cada fator pesa (motor de explicação, passo 3 da seção 4.3),
  sono, HRV, FC de repouso, séries de natação. Nada disso entra no pacote (ver "Fora desta ADR").
- `AGENTS.md` já fixa: IA do produto só por camada trocável (LiteLLM), `LLM_PROVIDER` e `LLM_MODEL` do `.env`, padrão Groq, nunca provedor direto
  no código. O `.env.example` já traz as duas variáveis (`LLM_MODEL` vazio).
- **Uma frase da ADR 0012 muda** (item 5.3): o check-in "não entra no pacote de fatos do feedback nesta meta". Era a regra da Meta 8; a decisão 2
  do Angelo a substitui: entram PSE, sensação e atalhos marcados, **nunca o texto livre**. Este PR acrescenta uma nota na ADR 0012.

## Exemplos sintéticos de feedback (para o Angelo ler o tom)
Todos inventados. Em cada um: o **pacote de fatos** (só os campos que mudam a conversa; campos nulos e blocos vazios ficam de fora, e
as métricas de linha de base aparecem em uma linha) e o **texto esperado**. O campo de cada número está explicado no item 1 da "Decisão".
Cada número do texto é um dos `*_texto` ou valores do pacote, copiado sem conta nova.

### Exemplo 1: corrida leve, dentro do normal
```json
{"versao": "fatos_treino@1",
 "treino": {"modalidade": "corrida", "tipo_treino": "leve", "duracao_s": 2820, "duracao_texto": "47 min", "distancia_m": 8200, "distancia_texto": "8,20 km", "fc_media_bpm": 146},
 "linha_base": {"versao": "linha_base@3", "estado": "ok", "janela_semanas": 12, "minimo_treinos": 8, "metricas": [
   {"chave": "pace_medio", "estado": "dentro", "valor_texto": "5:44/km", "mediana_texto": "5:48/km", "n": 11},
   {"chave": "fc_media", "estado": "dentro", "valor_texto": "146 bpm", "mediana_texto": "148 bpm", "n": 11},
   {"chave": "carga_hora", "estado": "dentro", "valor_texto": "49,1 pontos/h", "mediana_texto": "50,3 pontos/h", "n": 11}]},
 "clima": {"estado": "ok", "temperatura_c": 19, "sensacao_termica_c": 19, "umidade_pct": 62, "vento_kmh": 9},
 "carga": {"versao": "carga@2", "estado": "calculada", "valor": 38.5, "valor_texto": "38,5 pontos", "metodo": "rtss"},
 "carga_pse": {"versao": "carga_pse@1", "estado": "calculada", "valor": 188, "valor_texto": "188 UA"},
 "checkin": {"pse": 4, "pse_texto": "um pouco difícil", "sensacao_nivel": 4, "sensacao_texto": "bem", "nada_a_relatar": true, "atalhos": []}}
```
**Texto esperado**
> Seu pace médio foi 5:44/km, perto da mediana de 5:48/km nos 11 treinos leves das últimas 12 semanas.
> A FC média foi 146 bpm e a carga por hora, 49,1 pontos/h: ambas dentro do seu normal.
> Você marcou esforço 4 (um pouco difícil), sensação 4 (bem) e nada a relatar.
> Foram 47 min a 19 °C, com carga pela PSE de 188 UA.

### Exemplo 2: intervalado fora da linha de base
```json
{"versao": "fatos_treino@1",
 "treino": {"modalidade": "corrida", "tipo_treino": "intervalado", "duracao_s": 3120, "duracao_texto": "52 min", "distancia_m": 9500, "distancia_texto": "9,50 km", "fc_media_bpm": 158},
 "linha_base": {"versao": "linha_base@3", "estado": "ok", "janela_semanas": 12, "minimo_treinos": 8, "metricas": [
   {"chave": "melhor_pace", "estado": "fora", "valor_texto": "4:22/km", "mediana_texto": "4:03/km", "diferenca_texto": "19 s/km mais lento", "n": 10},
   {"chave": "fc_melhor_tiro", "estado": "dentro", "valor_texto": "171 bpm", "mediana_texto": "172 bpm", "n": 10},
   {"chave": "fc_media", "estado": "dentro", "valor_texto": "158 bpm", "mediana_texto": "157 bpm", "n": 10}]},
 "esforcos": {"versao": "esforcos@1", "treino_chave": false, "series": [{"faixa_rotulo": "1 km", "quantidade": 5}]},
 "clima": {"estado": "ok", "temperatura_c": 22, "sensacao_termica_c": 23, "umidade_pct": 55, "vento_kmh": 12},
 "carga": {"versao": "carga@2", "estado": "calculada", "valor": 61.3, "valor_texto": "61,3 pontos", "metodo": "rtss"},
 "carga_pse": {"versao": "carga_pse@1", "estado": "calculada", "valor": 416, "valor_texto": "416 UA"},
 "checkin": {"pse": 8, "pse_texto": "8", "sensacao_nivel": 3, "sensacao_texto": "normal", "nada_a_relatar": true, "atalhos": []}}
```
**Texto esperado**
> Seu melhor tiro foi 4:22/km, 19 s/km mais lento que a mediana de 4:03/km nos 10 treinos intervalados das últimas 12 semanas.
> É uma comparação com o seu histórico, não um julgamento do treino.
> A FC do melhor tiro foi 171 bpm, dentro do seu normal (mediana de 172 bpm).
> Você registrou esforço 8 e sensação 3 (normal), sem nada a relatar.
> Foram 5 tiros de 1 km e 416 UA de carga pela PSE.

### Exemplo 3: linha de base "aprendendo"
```json
{"versao": "fatos_treino@1",
 "treino": {"modalidade": "corrida", "tipo_treino": "moderado", "duracao_s": 2400, "duracao_texto": "40 min", "distancia_m": 7000, "distancia_texto": "7,00 km", "fc_media_bpm": 152},
 "linha_base": {"versao": "linha_base@3", "estado": "ok", "janela_semanas": 12, "minimo_treinos": 8, "metricas": [
   {"chave": "pace_medio", "estado": "aprendendo", "valor_texto": "5:43/km", "n": 3},
   {"chave": "fc_media", "estado": "aprendendo", "valor_texto": "152 bpm", "n": 3},
   {"chave": "carga_hora", "estado": "aprendendo", "valor_texto": "52,2 pontos/h", "n": 3}]},
 "clima": {"estado": "ok", "temperatura_c": 24, "sensacao_termica_c": 25, "umidade_pct": 60, "vento_kmh": 7},
 "carga": {"versao": "carga@2", "estado": "calculada", "valor": 34.8, "valor_texto": "34,8 pontos", "metodo": "hrtss"},
 "carga_pse": {"versao": "carga_pse@1", "estado": "calculada", "valor": 240, "valor_texto": "240 UA"},
 "checkin": {"pse": 6, "pse_texto": "6", "sensacao_nivel": 4, "sensacao_texto": "bem", "nada_a_relatar": false, "atalhos": ["sono_ruim"]}}
```
**Texto esperado**
> Ainda aprendendo o seu normal em treino moderado: 3 de 8 treinos nas últimas 12 semanas.
> Sem comparação com o seu histórico por enquanto.
> Seu pace médio foi 5:43/km e a FC média, 152 bpm.
> Você marcou esforço 6, sensação 4 (bem) e sono ruim.
> A carga pela PSE foi 240 UA em 40 min.

### Exemplo 4: com calor
```json
{"versao": "fatos_treino@1",
 "treino": {"modalidade": "corrida", "tipo_treino": "longo", "duracao_s": 5400, "duracao_texto": "90 min", "distancia_m": 15000, "distancia_texto": "15,00 km", "fc_media_bpm": 158},
 "linha_base": {"versao": "linha_base@3", "estado": "ok", "janela_semanas": 12, "minimo_treinos": 8, "metricas": [
   {"chave": "pace_medio", "estado": "fora", "valor_texto": "6:00/km", "mediana_texto": "5:34/km", "diferenca_texto": "26 s/km mais lento", "n": 9},
   {"chave": "fc_media", "estado": "fora", "valor_texto": "158 bpm", "mediana_texto": "147 bpm", "diferenca_texto": "11 bpm acima", "n": 9},
   {"chave": "carga_hora", "estado": "dentro", "valor_texto": "62,0 pontos/h", "mediana_texto": "60,5 pontos/h", "n": 9}]},
 "clima": {"estado": "ok", "temperatura_c": 33, "sensacao_termica_c": 37, "umidade_pct": 58, "vento_kmh": 6},
 "carga": {"versao": "carga@2", "estado": "calculada", "valor": 93.0, "valor_texto": "93,0 pontos", "metodo": "rtss"},
 "carga_pse": {"versao": "carga_pse@1", "estado": "calculada", "valor": 630, "valor_texto": "630 UA"},
 "checkin": {"pse": 7, "pse_texto": "muito difícil", "sensacao_nivel": 2, "sensacao_texto": "mal", "nada_a_relatar": false, "atalhos": ["calor", "cansaco"]}}
```
**Texto esperado**
> Seu pace médio foi 6:00/km, 26 s/km mais lento que a mediana de 5:34/km nos 9 treinos longos das últimas 12 semanas.
> A FC média foi 158 bpm, 11 bpm acima da mediana de 147 bpm.
> O clima registrado foi 33 °C, com sensação térmica de 37 °C e umidade de 58%.
> Você marcou calor e cansaço, esforço 7 (muito difícil) e sensação 2 (mal).
> A carga pela PSE foi 630 UA em 90 min.

Aqui o texto põe o clima e o check-in **ao lado** da comparação e **não liga** um ao outro: nada de "por causa do calor". É a regra da decisão 6.
Não há "observação positiva" porque nenhum fato do pacote a sustenta (ver "A confirmar", item 1).

### Exemplo 5: com o atalho "dor"
```json
{"versao": "fatos_treino@1",
 "treino": {"modalidade": "corrida", "tipo_treino": "leve", "duracao_s": 1800, "duracao_texto": "30 min", "distancia_m": 5000, "distancia_texto": "5,00 km", "fc_media_bpm": 139},
 "linha_base": {"versao": "linha_base@3", "estado": "ok", "janela_semanas": 12, "minimo_treinos": 8, "metricas": [
   {"chave": "pace_medio", "estado": "dentro", "valor_texto": "6:00/km", "mediana_texto": "5:56/km", "n": 10},
   {"chave": "fc_media", "estado": "dentro", "valor_texto": "139 bpm", "mediana_texto": "141 bpm", "n": 10}]},
 "clima": {"estado": "ok", "temperatura_c": 21, "sensacao_termica_c": 21, "umidade_pct": 50, "vento_kmh": 8},
 "carga_pse": {"versao": "carga_pse@1", "estado": "calculada", "valor": 90, "valor_texto": "90 UA"},
 "checkin": {"pse": 3, "pse_texto": "moderado", "sensacao_nivel": 3, "sensacao_texto": "normal", "nada_a_relatar": false, "atalhos": ["dor"]}}
```
(O check-in sintético tinha também um texto livre; ele **não aparece** no pacote, por construção.)

**Texto esperado**
> Seu pace médio foi 6:00/km, perto da mediana de 5:56/km nos 10 treinos leves das últimas 12 semanas.
> A FC média foi 139 bpm, dentro do seu normal.
> Você registrou dor neste treino.
> Esforço 3 (moderado) e sensação 3 (normal); a carga pela PSE foi 90 UA em 30 min.

Uma só frase sobre a dor, sempre esta, sem conselho, sem parte do corpo, sem elogio em volta (decisão 7).

### Exemplo 6: natação, sem tipo de treino
```json
{"versao": "fatos_treino@1",
 "treino": {"modalidade": "natacao", "tipo_treino": null, "duracao_s": 2400, "duracao_texto": "40 min", "distancia_m": 1600, "distancia_texto": "1.600 m", "fc_media_bpm": 128},
 "linha_base": {"versao": "linha_base@3", "estado": "sem_linha_base", "motivo": "sem_tipo", "metricas": []},
 "carga": {"versao": "carga@2", "estado": "sem_carga", "motivo": "modalidade_sem_carga"},
 "carga_pse": {"versao": "carga_pse@1", "estado": "calculada", "valor": 200, "valor_texto": "200 UA"},
 "checkin": {"pse": 5, "pse_texto": "difícil", "sensacao_nivel": 4, "sensacao_texto": "bem", "nada_a_relatar": true, "atalhos": []}}
```
**Texto esperado**
> Natação de 1.600 m em 40 min, com FC média de 128 bpm.
> Sem comparação com o seu histórico: o treino não tem tipo.
> A natação não tem carga do relógio; a carga pela PSE foi 200 UA.
> Você marcou esforço 5 (difícil), sensação 4 (bem) e nada a relatar.

## Decisão

### 1. Pacote de fatos `fatos_treino@1`
**O que é.** Um objeto JSON, **montado por uma função pura** (`app/explicacao/fatos_treino.py`, #324; sem banco, sem rede, sem IA) a partir do que o código
já calculou. É a **única** coisa que o provedor de LLM recebe sobre o treino. **Só números que o código já calcula**: o pacote não inventa número,
não faz conta nova e **não afirma causa**; põe os fatos lado a lado. Cada número vem em duas formas: o **valor** (para máquina) e o **texto
pronto** (`*_texto`, com as mesmas funções de formatação que a API já usa, p. ex. `formatar_pace`, `distancia_da_atividade`). O modelo de linguagem copia
os textos prontos; a checagem de números (item 4) compara contra eles.

**Nunca entra no pacote** (testado por oráculo, #323 e #324): o **texto livre** da observação do check-in (nem o fato de existir); nome do atleta;
`atleta_id`, `atividade_id` ou qualquer identificador; **data ou hora real** (só durações); posição (`inicio_lat`, `inicio_lon`) ou nome de lugar; nome de arquivo;
nome do professor; qualquer coisa fora desta lista de campos.

**Campos e de onde vêm.** Chaves sempre presentes, na ordem abaixo (ausente = `null`, nunca omitida); unidades no nome do campo ou em `*_texto`.

| Bloco e campo | Tipo e unidade | Origem |
|---|---|---|
| `versao` | texto, `fatos_treino@1` | constante; sobe quando muda um campo, uma unidade, um estado ou o que fica de fora (ver "Versão") |
| `treino.modalidade` | `corrida`, `natacao`, `ciclismo`, `outra` | `atividade.modalidade` |
| `treino.tipo_treino` | `intervalado`, `leve`, `longo`, `moderado`, `fartlek` ou `null` | `atividade.tipo_treino` (`tipo_treino@1`, semana-padrão ou confirmado). A **origem** do tipo não entra |
| `treino.parte_de_transicao` | booleano | rótulo de transição (ADR 0009); a linha de base da parte de transição é própria (`linha_base@3`) |
| `treino.ambiente` | `esteira` ou `null` | `atividade.subtipo = esteira`; os demais subtipos ficam de fora |
| `treino.duracao_s`, `duracao_texto` | s; "47 min" | `atividade.duracao_s` (cronômetro, ADR 0012 item 6) |
| `treino.distancia_m`, `distancia_texto` | m; "8,20 km" ou "1.600 m" | `atividade.distancia_m`; texto de `distancia_da_atividade` |
| `treino.fc_media_bpm` | bpm, inteiro | `atividade.fc_media` |
| `linha_base.versao`, `estado`, `motivo` | `linha_base@3`; `ok` ou `sem_linha_base`; motivo (`multiesporte`, `modalidade_sem_metricas`, `sem_tipo`, `divergente`) | `app/metricas/linha_base.py` |
| `linha_base.janela_semanas`, `minimo_treinos` | 12; 8 | `Parametros` da `linha_base@3` |
| `linha_base.metricas[]` | uma por métrica do tipo | `linha_base@3` (as chaves e unidades da ADR 0011, item 7) |
| `...metricas[].chave` | `pace_medio`, `melhor_pace`, `fc_media`, `fc_melhor_tiro`, `carga_hora` | idem |
| `...metricas[].estado` | `fora`, `dentro`, `aprendendo`, `sem_valor` | idem |
| `...metricas[].valor_texto`, `mediana_texto` | "5:44/km", "146 bpm", "49,1 pontos/h" | os mesmos textos que `linha_base_leitura.py` já monta para a API |
| `...metricas[].diferenca_texto` | "12 s/km mais lento"; só em `fora` | idem |
| `...metricas[].n` | treinos da janela com a métrica | idem |
| `...metricas[].motivo` | só em `sem_valor` (`esteira`, `sem_tiros`, `sem_fc`...) | idem |
| `esforcos.versao`, `treino_chave` | `esforcos@1`; booleano | `app/metricas/esforcos.py`, `tiros_1km@6` |
| `esforcos.series[]` | `faixa_rotulo` ("1 km", "4 min") e `quantidade` | contagem dos esforços por faixa (ADR 0008); sem pace por esforço nesta versão |
| `clima.estado` | `ok`, `pendente`, `falha`, `indoor`, `sem_posicao` | ADR 0007 |
| `clima.temperatura_c`, `sensacao_termica_c`, `umidade_pct`, `vento_kmh` | graus C, graus C, %, km/h; só em `ok` | `clima_atividade`; fonte, atribuição e posição **não** entram |
| `carga.versao`, `estado`, `valor`, `valor_texto`, `metodo`, `motivo` | `carga@2`; `calculada`, `sem_carga` ou `pendente`; pontos; `rtss`/`hrtss`; motivo da ADR 0010 | `carga_atividade` (pela mesma leitura da API) |
| `carga_pse.versao`, `estado`, `valor`, `valor_texto` | `carga_pse@1`; `calculada`, `sem_duracao`; UA | `app/metricas/carga_pse.py`, calculada na leitura. **Nunca comparada nem somada** com a `carga@2` (escalas diferentes) |
| `checkin.pse`, `pse_texto` | 0 a 10; âncora da CR-10 ou o número | `checkin_treino.pse` |
| `checkin.sensacao_nivel`, `sensacao_texto` | 1 a 5; "muito mal" a "muito bem" | `checkin_treino.sensacao` (nome do campo muda para não confundir com a sensação térmica do clima) |
| `checkin.nada_a_relatar` | booleano | `checkin_treino.nada_a_relatar` |
| `checkin.atalhos[]` | subconjunto de `dor`, `cansaco`, `sono_ruim`, `calor`, `trabalho_estresse` | `checkin_treino`; **só as chaves**, nunca o texto livre |

**Estados do pacote.** Todo bloco diz o seu estado (`sem_linha_base`, `aprendendo`, `sem_carga`, `pendente`, `sem_duracao`, clima `indoor`...), e o
texto pode dizer "sem" o que falta; não pode inventar o que falta. Sem check-in não há pacote (item 2): o feedback só nasce depois do check-in.
**Não elegível** (`multiesporte_pai` e `troca`, ADR 0012 item 4): sem pacote, sem feedback.

**O que o pacote não faz.** Não classifica fator como "provável" ou "possível", não estima quanto o calor ou a carga pesaram, não traz sono, HRV nem FC de
repouso, não traz pace ajustado por calor ou subida: nada disso existe no código hoje (seção 4.3, passos 2 e 3, ficam fora desta meta).
O calor aparece como **dois fatos separados** (a temperatura medida e o atalho "calor"), sem ligação entre eles.

**Versão.** `VERSAO = "fatos_treino@1"` em `app/explicacao/fatos_treino.py` (#324). **Sobe** quando mudar: um campo, uma unidade, um estado, a lista de
métricas ou o que fica de fora. Ao subir, os feedbacks gravados com a versão antiga ficam desatualizados e são refeitos (item 2). A `linha_base@3`, a
`carga@2` e as demais versões entram **dentro** do pacote (cada bloco carrega a sua); mudar uma delas muda o pacote, não a `fatos_treino`.

### 2. Onde o feedback fica guardado, quando é gerado e quando fica desatualizado
**Modelo de dados (para aprovação do Theo, antes de qualquer migração; a Duda opina).** Uma tabela nova, **`feedback_treino`**, na migração **`0013`**, **um
feedback por check-in**. Só existe linha depois do check-in. O pacote de fatos **não é gravado** (é recalculado a cada geração; guardá-lo duplicaria o check-in e
a linha de base).

| Coluna | Tipo | Observação |
|---|---|---|
| `id` | inteiro, chave | |
| `checkin_id` | FK `checkin_treino.id`, `ON DELETE CASCADE` | `UNIQUE`: **um feedback por check-in**. Apagar o check-in (ou a atividade, ou rodar `worker.apagar_checkin`) apaga o feedback **pelo banco**, sem código a lembrar. A atividade vem pelo check-in (sem `atividade_id` repetido) |
| `estado` | texto (20), `CHECK` | `pronto` ou `sem_feedback` |
| `motivo` | texto (30), anulável, `CHECK` | só em `sem_feedback`: `texto_reprovado`, `provedor_erro`, `provedor_tempo_limite`, `provedor_nao_configurado`, `limite_de_chamadas`. **Só o código**; nunca o texto reprovado nem o termo que reprovou |
| `texto` | texto, anulável | o feedback aprovado; `CHECK texto IS NULL OR length(texto) BETWEEN 1 AND 700`. **Nunca** o texto reprovado |
| `versao_fatos` | texto (20), não nulo | `fatos_treino@1`, com que pacote se gerou ou se tentou |
| `versao_prompt` | texto (40), não nulo | `feedback_prompt@1`, o prompt fixo do repositório (sem dado) |
| `versao_checagens` | texto (40), não nulo | `checagens_feedback@1` (números e linguagem proibida; item 4) |
| `provedor` | texto (40), anulável | de onde veio o texto: `groq`, `falso` (provedor falso dos testes)... o valor de `LLM_PROVIDER` no momento |
| `modelo` | texto (80), anulável | o valor de `LLM_MODEL` no momento |
| `tentativas` | inteiro, não nulo, padrão 1 | tentativas **sobre este mesmo check-in** (volta a 1 quando o check-in muda) |
| `checkin_atualizado_em` | datetime com fuso, não nulo | cópia de `checkin_treino.atualizado_em` no momento da geração: é o que mede se está desatualizado |
| `tentado_em` | datetime com fuso, não nulo | última tentativa; **definido pela aplicação** (`datetime.now(UTC)`), como no check-in |

**`CHECK` de coerência** (nome `estado_campos`, comparações explícitas, sem expressão que vire `NULL`):
`(estado = 'pronto' AND texto IS NOT NULL AND motivo IS NULL AND provedor IS NOT NULL AND modelo IS NOT NULL) OR (estado = 'sem_feedback' AND texto IS NULL AND motivo IS NOT NULL)`.

**Quando é gerado: só pelo `worker.gerar_feedback`, nunca dentro do `PUT` do check-in** (recomendação, ponto (b) da spec do cartão). Uma chamada de LLM dentro do `PUT` poria segundos e
uma falha de rede, de limite ou do provedor no caminho dos 3 toques (o check-in é "o produto" e não pode falhar por causa do texto); o `PUT` ficaria não determinístico e difícil de testar sem rede;
e o limite de chamadas por execução (decisão 4) só se controla num ponto único, o worker. **Custo aceito:** no piloto local o estado `pendente` **dura até alguém rodar o worker** (um comando:
`uv run python -m worker.gerar_feedback --atleta "<nome>"`), e o botão "Atualizar" do cartão basta, sem busca automática. Um gatilho de fundo depois do `PUT` fica para depois ("A confirmar", item 9).
Gera **só para atividade com check-in**. Entram na fila check-ins **sem linha** de feedback, linhas `sem_feedback` (nova tentativa, decisão 8) e linhas **desatualizadas**. **Ordem da fila de cada execução (Theo, 10/11):** primeiro quem
**nunca foi tentado** (sem linha, e o check-in editado, que volta a `tentativas = 1`); depois os demais **por menos `tentativas`** (empate: o mais recente primeiro). Assim um treino que sempre reprova não gasta o limite por execução dos outros.
Não há teto de tentativas.
Idempotente: rodar de novo sem mudança nova não faz nenhuma chamada.

**Quando fica desatualizado.** Quando `feedback_treino.checkin_atualizado_em <> checkin_treino.atualizado_em` (o check-in foi editado, inclusive um `PUT`
idêntico, que a ADR 0012 já trata como edição), **ou** quando `versao_fatos` difere da versão atual do código. **Não** fica desatualizado porque entrou um treino novo e
mudou a linha de base: o feedback descreve o treino **no momento em que foi gerado** (ver "Limitações"). Desatualizado = **o texto não é devolvido pela API** (ele pode contradizer o
check-in novo); a API diz `desatualizado` e o worker refaz. A refeita **substitui** a linha (o texto antigo se perde: menos dado guardado).

**Forma do campo `feedback` no `GET` da atividade** (fecha os pontos (a) e (c) da spec do cartão, PR #338; o contrato fino sai na #328, com adendo da ADR 0004 e cliente regerado).
O campo vem **só** no `GET` da atividade do próprio atleta, como o check-in (nunca em lista, série, exportação ou rota de professor). Atividade **não elegível** (`multiesporte_pai` e `troca`):
`feedback: null` (o cartão não aparece). Nos demais casos, **cinco estados**, que o app lê sem calcular nada:

| `estado` | quando | campos além de `estado` |
|---|---|---|
| `pronto` | linha `pronto` e não desatualizada | `texto` (3 a 5 linhas), `origem` |
| `sem_checkin` | a atividade não tem check-in | `mensagem` ("Faça o check-in para ver o feedback."), `checkin_aberto` (a janela de 7 dias da ADR 0012; falso = prazo vencido, sem botão) |
| `pendente` | tem check-in e ainda não há tentativa (o worker não rodou) | `mensagem` |
| `desatualizado` | qualquer motivo de `motivos_desatualizado()`: `checkin` (editado), `versao` (`versao_fatos` mudou), `noite` (recuperação importada depois, adendo 1), `clima` (adendo 4), `tipo` (o professor confirmou ou corrigiu o tipo, #425) e `transicao` (o atleta corrigiu ou desfez o rótulo de transição, adendo 5) | `mensagem` (varia pelo motivo); **a API não devolve o texto antigo** |
| `indisponivel` | linha `sem_feedback`, por qualquer motivo | `mensagem` e `motivo` (código fechado, só para quem cuida do app) |

- **`mensagem`**: a **frase pronta em português, escrita pela API** (como `carga_pse.texto`); o app a mostra como veio, e as frases da spec do cartão ficam só como reserva. A API pode variar a frase por `motivo`
  sem criar estado (`provedor_nao_configurado` pode dizer "O feedback automático não está ligado neste app."). Para **texto reprovado e provedor fora** (`texto_reprovado`, `provedor_erro`,
  `provedor_tempo_limite`, `limite_de_chamadas`) a frase é **a mesma**: "Ainda não foi possível gerar o feedback deste treino. Uma nova tentativa será feita mais tarde."
  O `motivo` é um **código** (nunca o texto reprovado nem o termo que reprovou) e o app **não o mostra**; vai na API porque a decisão 8 pede "o motivo na API".
- **`origem`** (só com texto): `automatico` ou `teste` (provedor falso). A API **não** devolve `provedor`, `modelo` nem `versao_fatos` (ficam no banco, para auditoria).
- **Não existe o estado "sem feedback possível"** (`sem_fatos`). Com check-in o pacote **sempre** existe e dá ao menos 3 linhas (o treino e o check-in estão nele). **Linha de base "aprendendo",
  `sem_linha_base` (sem tipo) e `sem_carga` não impedem o feedback**: viram frase no texto ("Ainda aprendendo o seu normal...", "Sem comparação..."), como nos exemplos 3 e 6. Se o modelo ou as checagens
  falharem, é `indisponivel`, como qualquer outro caso.

**Migração `0013`** (pontos da Duda para a #327, depois de `aceita`). Só cria `feedback_treino` com os `CHECK` e o `UNIQUE`; não edita tabelas anteriores. O `downgrade` apaga a tabela (e os feedbacks: texto derivado, sem
cópia). Sem índice a mais: o `UNIQUE` de `checkin_id` já indexa. A gravação é um *upsert* por `checkin_id`, **sem savepoint**, como o check-in (ADR 0012, item 3) e a semana-padrão
(#282). Testes: apagar o check-in, a atividade e `worker.apagar_checkin` apagam o feedback; reimportar a atividade (ADR 0006: atualiza no lugar) mantém check-in e feedback.
- (a) Os `CHECK` de valores fechados (`estado`, `motivo`) usam comparação explícita e nomes pela convenção do `Base`. (b) `estado_campos` já cobre `pronto` sem `provedor`/`modelo`; teste de migração de que `sem_feedback` com `texto` preenchido é **rejeitado** e de que `pronto` com `motivo` é **rejeitado**.
  (c) `datetime` com fuso volta **sem fuso** no SQLite, como no check-in: a comparação `checkin_atualizado_em <> atualizado_em` normaliza os dois lados (o mesmo cuidado do `para_utc`). (d) `alembic upgrade head` e `downgrade base` rodam no CI e continuam passando.
  (e) A fila do worker ordena por `tentativas` (nunca tentados primeiro); basta o `UNIQUE` já existente, **sem índice novo** (poucas linhas por atleta).

**Dado de saúde (a regra da Meta 6, ADR 0010 item 2 e ADR 0012 item 5, aplicada ao feedback).** O feedback **é derivado de dado de saúde** (PSE, sensação, atalhos) e
**é dado de saúde**: só no banco local; **nunca em log, exceção, captura, fixture real ou arquivo versionado**; devolvido só ao próprio atleta
(`/atletas/{atleta_id}/...`, outro atleta recebe `404`); apagado **com o check-in**; o comando `worker.apagar_checkin` passa a cobrir o feedback
pela cascata e a imprimir só contagens (`checkins: apagados=N`, `feedbacks: apagados=M`). Comandos imprimem só contagens e códigos de motivo, nunca texto.

### 3. Camada de LLM trocável e `worker.gerar_feedback`
- **Biblioteca e configuração** (revisão da Duda no PR #340, conferida no código do LiteLLM 1.108.4, a versão que o `uv` instala). **LiteLLM**, como já manda o `AGENTS.md`. `LLM_PROVIDER` e `LLM_MODEL` vêm do `.env`; a camada monta o nome
  que o LiteLLM recebe, **`<provedor>/<modelo>`** (por exemplo, `groq/<modelo>`). A chave do Groq é **`GROQ_API_KEY`**, também no `.env` (**nunca no repositório**). Duas variáveis novas, lidas em `config.py`: **`LLM_TIMEOUT_S`** (padrão 20)
  e **`LLM_LIMITE_CHAMADAS`** (padrão 20, o `--limite` do worker a sobrepõe). O `.env.example` ganha `GROQ_API_KEY`, `LLM_TIMEOUT_S` e `LLM_LIMITE_CHAMADAS`. Padrão: **Groq**, **plano gratuito, sem cartão** (decisão 4).
  Trocar de provedor ou de modelo é mudar o `.env`, sem tocar no código.
- **Onde mora e que interface tem.** `services/api/app/llm/` (infraestrutura da API; **não** em `app/explicacao/`, que é das métricas e das checagens). O resto do app **nunca** chama LiteLLM nem provedor: só
  `redigir(pacote) -> ResultadoLLM(texto, motivo, provedor, modelo)`. Os **motivos da camada** são os quatro que ela produz: `provedor_nao_configurado`, `provedor_erro`, `provedor_tempo_limite`, `limite_de_chamadas`
  (resposta vazia ou só de espaços é `provedor_erro`). **`texto_reprovado` é do worker**, depois das checagens. O contador de chamadas vive numa **instância por execução**; a chamada que passaria do limite **não vai ao provedor**.
- **Antes da importação do LiteLLM** (Duda, conferido no código): a camada define `LITELLM_MODE=PRODUCTION` e **`LITELLM_LOCAL_MODEL_COST_MAP=True`**. Sem a segunda, a importação tenta baixar a tabela de preços do GitHub,
  o que quebraria "testes sem rede" (`litellm_core_utils/get_model_cost_map.py`).
- **Provedor falso** (`LLM_PROVIDER=falso`), **obrigatório em testes e CI**: sem rede e sem chave. Devolve um texto fixo por fixture, e um modo para devolver
  **textos ruins** de propósito (número fora do pacote, linguagem proibida, 6 linhas), para provar que as checagens reprovam. O texto do provedor falso é de teste: grava
  `provedor = 'falso'` e a API o devolve em `provedor`, para nunca passar por texto de verdade. O padrão do `.env.example` continua `groq`.
- **Provedor não configurado** (`LLM_MODEL` vazio, sem chave ou provedor desconhecido): sem exceção na API; o feedback fica `sem_feedback` com `motivo = provedor_nao_configurado`.
- **Prompt.** Fixo, versionado no repositório (`feedback_prompt@1`; contém só regras e o guia de tom, **nenhum dado**). A mensagem do usuário é o pacote em JSON.
  A saída é texto simples, 3 a 5 linhas, uma frase por linha.
- **Tempo limite e erro.** Tempo limite por chamada (`LLM_TIMEOUT_S`, padrão 20 s, aprovado pelo Theo). **Sem nova tentativa dentro da chamada**: a camada passa `num_retries=0` e o tempo limite explícitos; a próxima execução do worker é a nova tentativa. O 429 do provedor (limite do plano) é `provedor_erro`.
  Qualquer erro do provedor (rede, limite do plano gratuito, resposta vazia, tempo esgotado) vira `motivo` (`provedor_erro` ou `provedor_tempo_limite`), nunca exceção na API.
- **Limite por execução.** `uv run python -m worker.gerar_feedback --atleta "<nome>" [--limite N] [--refazer]`: no máximo **N chamadas ao provedor por execução** (`LLM_LIMITE_CHAMADAS`, padrão 20, aprovado pelo Theo);
  as que sobrarem ficam sem linha ou `limite_de_chamadas` e entram na próxima execução. `--refazer` ignora o "já está pronto" e refaz o feedback do atleta (ainda dentro do limite).
  O plano gratuito tem limite de chamadas por minuto e por dia; **os números do plano não são fixados aqui** (ver "A confirmar", item 10: limites do plano gratuito **não conferidos**). 20 por execução cabem nos limites da tabela do plano Developer que a Duda leu.
  Mesma convenção dos demais comandos: nome repetido pega o menor id, nome inexistente sai com código 1, saída só com contagens (`feedback: gerados=a sem_feedback=b ignorados=c`).
- **Nada em log.** Nem o pacote, nem o texto, nem o texto reprovado, nem a mensagem de exceção do provedor (que pode repetir o corpo da requisição): captura-se a **classe** do erro, converte-se
  em `motivo` e descarta-se a mensagem. Ajustes do LiteLLM (nomes conferidos pela Duda no código, `litellm/__init__.py` e `_logging.py`): `litellm.turn_off_message_logging = True`, `litellm.redact_messages_in_exceptions = True`, `litellm.suppress_debug_info = True`, `litellm.log_raw_request_response` e as listas `input_callback`, `success_callback`, `failure_callback` e `callbacks` **vazias** (o padrão); o logger `LiteLLM` (o padrão do código é `DEBUG`, via `LITELLM_LOG`) e o `httpx` em **`CRITICAL`**, por código. `litellm.set_verbose` está obsoleto. Um teste confere os ajustes e o nível dos loggers. Teste com um texto marcador sintético
  (`MARCADOR-SINTETICO-123`) no pacote e na resposta do provedor falso, em sucesso, em reprovação e em erro: o marcador não aparece em `caplog.text` (nível DEBUG), em `stdout`, em `stderr` nem em
  mensagem de exceção. O `worker` loga só contagens e códigos de motivo.
- **O que vai ao provedor** (decisões 2, 3 e 9): o prompt fixo e o pacote de fatos do item 1, e nada mais. **O pacote é dado de saúde** (PSE, sensação, atalhos, FC). Com o "sim" do Angelo (decisão 9), o
  worker pode gerar o feedback dos **treinos reais dele**, **só na máquina dele**, no plano gratuito do Groq e com o limite por execução; o texto real vai **só para o banco local**. Em **CI, testes, fixtures,
  exemplos e capturas** o provedor é o falso ou os dados são sintéticos. O que foi e o que **não** foi conferido sobre a retenção do provedor está no "A confirmar", item 10.

### 4. Checagens e o destino do texto reprovado
Função pura (`app/explicacao/checagens.py`, #325, `checagens_feedback@1`): recebe o pacote e o texto e devolve aprovado ou o **código** do motivo. **Qualquer reprovação** descarta o texto: ele **não é gravado**,
não chega ao app, e o feedback daquele treino fica `sem_feedback` com `motivo = texto_reprovado` (decisão 8). Nova tentativa na próxima execução do worker. **Não há texto de reserva escrito por regra.**

1. **Todo número do texto está no pacote.** Extrai-se do texto cada número (inteiro, decimal com vírgula, ponto de milhar, `m:ss`, porcentagem), junto da unidade quando há; cada um precisa ser um valor do pacote ou aparecer
   num `*_texto` dele. **Nenhuma conta**: "26 s/km mais lento" só vale porque o pacote traz `diferenca_texto`; "metade" ou "o dobro" não. **Números por extenso** (dois a dez, vinte, cem, mil, metade, dobro...)
   reprovam, para o número não escapar da checagem escrito em palavras ("um" e "uma" como artigo passam). A checagem também confere que o número e a unidade andam juntos (a conferir na #325: ver "A confirmar", item 5).
2. **Linguagem proibida.** Palavras e expressões, sem acento e sem diferença de maiúscula, em **lista própria** (nota em `docs/metricas/`, #325; a lista abaixo é o ponto de partida, com os exemplos que precisam reprovar):
   - **Diagnóstico médico:** lesão, lesionado, inflamação, tendinite, fratura, distensão, overtraining, sobretreino, supertreino, doença, infecção, sintoma, diagnóstico, síndrome, arritmia, desidratação.
   - **Culpa e juízo:** falhou, fracasso, fracassou, preguiça, desleixo, culpa, fraco, decepcionante, "você deveria", "você devia", péssimo, horrível, "treino ruim", "mau treino".
   - **Promessa:** vai melhorar, "com certeza", certamente, garanto, prometo, garantido, "você vai conseguir", "na próxima será", "em breve você".
   - **Causa afirmada ou sugerida:** porque, "por causa", "por conta", devido, "graças a", "se deve", "foi por isso", causou, explica, resultado do (calor, cansaço...), "pode ter sido", "deve ter sido",
     possivelmente, provavelmente, talvez. O texto põe fatos lado a lado; quem liga um ao outro é o atleta.
   - **Conselho:** descanse, descansar, procure, consulte, evite, tente, recomendo, sugiro, "o ideal", "precisa", "não esqueça", cuide, hidrate. Vale também para a dor: sem conselho (decisão 7).
   - **Quem fala:** professor, treinador, técnico, coach (a decisão 6: o app fala; o nome do professor só na Meta 10); **primeira pessoa** ("eu", "nós", "meu", "nosso"); IA ou modelo; exclamação e emoji.
   - **Exceção por frase exata:** "sono ruim", o rótulo do atalho, não é culpa. Fora dessa frase, a palavra "ruim" reprova.
3. **Forma.** Entre **3 e 5 linhas** (uma frase por linha, linhas vazias não contam), cada uma com até **140 caracteres** (a confirmar), sem lista, sem título, sem Markdown.
4. **Dor.** Com `dor` entre os atalhos, o texto tem **exatamente** a frase "Você registrou dor neste treino." e nenhuma outra menção a dor, nem a parte do corpo.
   Sem `dor`, o texto **não** fala em dor. Idem para os outros atalhos: só se diz que foi marcado (`cansaco`: "cansaço", `sono_ruim`: "sono ruim", `calor`: "calor", `trabalho_estresse`: "trabalho ou estresse"), e só os marcados.
5. **Nada do que não está no pacote:** o texto não cita o texto livre, nome, data ou lugar (a checagem 1 pega os números; a lista pega os termos; um nome próprio fora do vocabulário do pacote reprova).

Cada checagem tem teste com **textos ruins sintéticos que precisam reprovar** e **textos bons que precisam passar** (os 6 exemplos acima são os primeiros textos bons). O número de textos e as listas são
refinados na #323 e #325; a lista de linguagem proibida tem **nota própria** e sobe a versão `checagens_feedback@N` quando muda.

### 5. Tom do texto
- **Quem fala é o app.** Sem o nome do professor (até a Meta 10), sem primeira pessoa, sem "Olá"/"Parabéns": o texto fala **do treino**, com **segunda pessoa** quando é o atleta ("Você marcou...", "Seu pace...").
- **3 a 5 linhas, frases curtas**, uma por linha. É **texto escrito**: o feedback não é áudio nem fala (o Angelo esclareceu em 10/11); este documento não usa outro termo para o texto.
- **Conteúdo, nesta ordem, só o que o pacote sustenta:** (1) como foi **contra o normal** do tipo de treino (`fora`, `dentro`, `aprendendo` ou "sem comparação" e o motivo); (2) o que o **check-in** diz (PSE, sensação, atalhos marcados);
  (3) o **contexto** (clima, carga pela PSE, carga do relógio quando existe); (4) uma **observação positiva**, **só quando um fato a sustenta** (por exemplo, todas as métricas dentro do normal). Sem fato, sem elogio.
- **Nunca julga.** `fora` é "fora do seu normal", não "pior"; a comparação é com o histórico dele. **Nunca afirma causa**: o clima e o check-in ficam ao lado da comparação, sem "porque" (lista do item 4).
- **"Dor"**: uma frase, "Você registrou dor neste treino.", sem conselho, sem parte do corpo, sem elogio em volta. Os demais atalhos são ditos como foram marcados ("Você marcou calor e cansaço").
- **Mesma regra do dado:** nenhum exemplo desta ADR é dado real.

## Alternativas consideradas
- **Gerar o feedback no `PUT` do check-in.** O atleta esperaria a rede para registrar o treino, e uma falha do provedor atrapalharia o check-in. Descartada: só o worker gera (item 2).
- **Guardar o pacote de fatos junto do feedback.** Auditável, mas duplica o check-in (dado de saúde) e a linha de base, que muda. Descartada; guardam-se só as versões e o que o texto precisa.
- **Chave do feedback em `atividade_id` em vez de `checkin_id`.** Simples, mas o feedback poderia sobreviver ao check-in apagado se alguém esquecesse a exclusão. Com `checkin_id` e cascata, "apagado com o check-in" é garantia do banco. Descartada.
- **Marcar desatualizado também quando a linha de base muda.** O feedback seria refeito a cada treino novo, gastando chamadas e trocando um texto que o atleta já leu. Descartada; o texto descreve o treino no momento da geração.
- **Texto de reserva por regra quando a checagem reprova** ("Treino registrado."). Descartada pelo Angelo (decisão 8).
- **Guardar o texto reprovado para auditoria.** É dado de saúde sem utilidade para o atleta. Descartada: só o código do motivo.
- **Chamar o provedor direto (SDK da Groq).** Proibido pelo `AGENTS.md`; a camada trocável é regra do projeto.
- **Estado próprio "sem feedback possível" (`sem_fatos`).** Com check-in o pacote sempre existe; linha de base "aprendendo" ou sem tipo entram no texto. Descartada (item 2).
- **Um estado por motivo na API** (`reprovado`, `sem_provedor`...). O app trata todos como o mesmo cartão. Descartada: um `indisponivel` com `motivo` em código e `mensagem` pronta.
- **Mostrar o texto desatualizado com um aviso.** Ele pode contradizer o check-in novo. Descartada: a API não o devolve (item 2).
- **Deixar o modelo explicar o "porquê".** Proibido pela decisão 6 e pela seção 4.3 ("o motor nunca afirma causa").

## Consequências
- O feedback chega ao atleta **só** depois de passar por checagens em código; quando não passa, aparece "sem feedback" com o motivo, e o app não tem outro texto.
- Existe um dado novo de saúde (o texto do feedback) com a mesma regra da Meta 6; `worker.apagar_checkin` apaga o feedback junto (cascata).
- A API ganha um campo `feedback` com cinco estados (`pronto`, `sem_checkin`, `pendente`, `desatualizado`, `indisponivel`; `null` se não elegível) e um adendo da ADR 0004.
- A Meta 9 depende de um provedor externo; sem rede, sem chave ou sem o plano gratuito, o resultado é `sem_feedback` e tudo mais funciona.
- Nenhuma `VERSAO` existente sobe. Nascem `fatos_treino@1`, `feedback_prompt@1` e `checagens_feedback@1`.
- A migração `0013` é aditiva e reversível; o `downgrade` apaga os feedbacks.

## Limitações
- **O pacote é dado de saúde que sai da máquina** quando o provedor é real. Com o "sim" do Angelo (decisão 9) vale para os treinos **dele**, só local. A retenção do provedor foi
  conferida em parte; o uso dos dados para treinar modelos e o plano gratuito **não foram conferidos** ("A confirmar" item 10). Para **outros atletas** o "sim" dele não vale: pediria base legal (LGPD) e consentimento de cada um (Meta 10 em diante).
- **Sem login:** "só ao próprio atleta" é o `atleta_id` da rota, como no check-in (ADR 0012, "Limitações"). Identidade é da Meta 10.
- **O texto de uma LLM pode ser inexato mesmo passando nas checagens** (o número bate, a frase interpreta mal). As checagens reduzem o risco; não o eliminam. A QA lê textos de fixtures; a revisão de uma amostra pelo professor é da Meta 10.
- **O feedback não acompanha reimportação** da atividade (mudou a duração ou a FC no arquivo): continua o texto antigo até o check-in mudar ou o `--refazer` (ver "A confirmar", item 6).
- Sem pace ajustado, sem estimativa de efeito do clima, sem sono, HRV nem FC de repouso, sem séries de natação, sem resumo semanal, quinzenal ou mensal, sem envio por WhatsApp ou e-mail.
- **LiteLLM e Groq, o que não foi conferido** (Duda, 10/11): telemetria própria do LiteLLM (não achada no código, mas ele não foi lido inteiro); o nome exato do ajuste "Scrub Logged Data" da documentação (a página não abriu; usam-se os nomes do código); o plano gratuito do Groq (a página de dados não o diferencia do pago); o uso de dados para treinar modelos; os limites do plano gratuito. Detalhes no "A confirmar", item 10.

## Fora desta ADR
Motor de explicação com estimativa de quanto cada fator pesa (seção 4.3, passo 3; o pacote só põe os fatos lado a lado); resumos semanal, quinzenal e mensal; mensagens em nome do professor e amostra para ele
revisar (Meta 10); aviso ou envio fora do app; agente com pergunta livre (Meta 11); feedback sem check-in; feedback de treino de **outros atletas** no provedor real (o "sim" da decisão 9 é só do Angelo).

## Fontes
Nenhuma fonte de literatura é nova: o pacote usa só o que as ADRs 0007, 0008, 0010, 0011 e 0012 e as notas de métrica já definem (as citações de Borg, Foster, Leys e Rousseeuw continuam **a conferir nos textos**, como nas ADRs 0011 e 0012).
Regra própria do projeto, sem artigo: o pacote de fatos, as checagens, a lista de linguagem proibida, o tom e as formas do texto (decisões do Angelo de 10/11 e propostas desta ADR). LiteLLM: conferido pela Duda no código da versão 1.108.4 (nomes e ajustes na seção 3). Groq: páginas oficiais `console.groq.com/docs/your-data` e `console.groq.com/docs/rate-limits`, lidas em 10/11 por uma ferramenta que resume, então vale o Angelo abrir a página; o que não foi conferido está no "A confirmar", item 10.

## A confirmar (itens 1, 2, 9 e 10 respondidos em 10/11)
Cada item tem o **padrão**. O Angelo respondeu "ok para as quatro" em 10/11: o tom dos 6 exemplos está aprovado como está e os itens 1, 2, 9 e 10 abaixo estão resolvidos. Os itens 3, 4 e 6 o Theo aprovou em 10/11; os itens 5, 7 e 8 seguem com o padrão e viram decisão na #325, na #327 e na #329.
1. **A "observação positiva" é obrigatória?** O plano (seção 4.6) a pede em todo texto. **Padrão:** só quando um fato do pacote a sustenta (por exemplo, métricas dentro do normal); sem fato, o texto não tem elogio. É o que os exemplos 4 e 5 mostram. *Angelo.* **Resolvido em 10/11 (Angelo: "ok para as quatro"): vale o padrão.** Observação positiva só quando um fato a sustenta.
2. **Clima e check-in podem ser ligados com "possível"?** (por exemplo, "o calor possível pesou"). **Padrão:** não: lado a lado, sem ligação (exemplo 4); a ligação entra com o motor de explicação, em outra meta. *Angelo.* **Resolvido em 10/11 (Angelo): vale o padrão.** Clima e check-in ficam lado a lado com o resultado, sem "possível" nem causa afirmada.
3. **Tempo limite e limite de chamadas** (**Theo aprovou em 10/11**). **Padrão:** 20 s por chamada e 20 chamadas por execução, ajustáveis pelo `.env` ou por `--limite`; os números do plano gratuito do Groq são conferidos na #326. *Theo e Duda.*
4. **Quantas vezes tentar de novo** (**Theo aprovou em 10/11**: sem teto, com a fila por menos `tentativas`). **Padrão:** sem teto: a cada execução, uma nova tentativa para cada `sem_feedback` (decisão 8), contida só pelo limite por execução; o `--refazer` força. Um teto (por exemplo, 3 tentativas seguidas) evitaria gastar chamadas com um texto que sempre reprova. *Theo.*
5. **Quão estrita é a checagem de unidade.** **Padrão:** número e unidade juntos ("5:44/km" não vira "5:44 bpm"); número solto (sem unidade) só passa se for um valor do pacote. A regra fina fica para a #325. *Caio.*
6. **Reimportação da atividade e feedback** (**Theo aprovou em 10/11**). **Adendo de 11/11 (Theo, #357):** quando o `--refazer` falha (provedor ou checagens), o texto pronto e em dia é mantido; e uma recusa do provedor por limite por minuto para a execução sem gravar linha. **Padrão:** o feedback **não** é refeito sozinho (descreve o treino na hora em que foi gerado); `--refazer` o refaz. A alternativa (comparar uma impressão do pacote) custa uma coluna a mais. *Theo e Duda.*
7. **Tamanho do texto.** **Padrão:** 3 a 5 linhas, até 140 caracteres por linha, até 700 no total (o `CHECK` da coluna). *Caio.*
8. **O provedor falso aparece na API?** **Padrão:** sim, como `origem = teste` (a API não manda nome de provedor nem de modelo), para um texto de teste nunca passar por texto de verdade; o cartão pode mostrar um selo "de teste" (Lia, #329). *Theo e Lia.*
9. **Gerar também depois do `PUT`, em segundo plano.** **Padrão:** não; só o worker (item 2). No piloto local o `pendente` dura até alguém rodar o comando. Se isso incomodar o Angelo, a alternativa é um gatilho de fundo depois do `PUT`
   (ainda com o limite por execução e sem atrasar a resposta), em issue própria. *Angelo e Theo.* **Resolvido em 10/11 (Angelo): vale o padrão.** O `pendente` até alguém rodar `worker.gerar_feedback` é aceito no piloto local.
10. **Antes da primeira rodada com treino real: o que foi e o que não foi conferido sobre o provedor** (Duda, 10/11; fonte: `console.groq.com/docs/your-data`). **Padrão:** o Angelo faz os dois passos abaixo e só então roda o `worker.gerar_feedback` nos treinos dele; o resultado fica só no banco local (decisão 9). *Duda e Angelo.* **Atualização de 10/11: o Angelo informou que a retenção zero (ZDR) já está ligada na conta dele do provedor.** É informação dele, não conferida por nós (ninguém abriu o console por ele). O que a Duda marcou como **não conferido** continua não conferido: (a), (b), (c) e (d) abaixo, e a leitura dos termos sobre treino de modelos (passo 2).
    - **Conferido.** "By default, Groq does not retain customer data for inference requests"; dado só é retido com recurso que exige retenção (lote, ajuste fino) ou "if needed to protect platform reliability". Para investigar falha ou abuso o Groq **pode registrar entradas e saídas por até 30 dias**
      ("These logs are retained for up to 30 days, unless legally required to retain longer"), e isso **pode ser desligado** nos controles de dados da conta. **Zero Data Retention (ZDR)**: "When ZDR is enabled, Groq will not retain customer data for system reliability and abuse monitoring"; a página diz que todos os clientes podem ligá-lo (Data Controls, no console).
      Há divergência em fontes de terceiros sobre a retenção padrão; vale a página oficial.
    - **Não conferido.** (a) Se o **plano gratuito** tem o mesmo padrão (a página não diferencia); (b) se o Groq **usa os dados para treinar modelos** (a página não diz; os termos de uso e a política de privacidade não foram abertos: é o ponto aberto mais importante); (c) os **limites do plano gratuito** (a página de limites só traz a tabela do plano Developer, por exemplo 30 req/min e 1.000 req/dia em um dos modelos, e manda ver `console.groq.com/settings/limits`); (d) a telemetria do LiteLLM e o nome do ajuste "Scrub Logged Data".
    - **Os dois passos do Angelo antes de rodar:** (1) abrir os controles de dados da conta no console do Groq e ligar o ZDR (ou desligar o registro de 30 dias); (2) ler os termos do Groq sobre treino de modelos. Sem o (1) e o (2) o pacote pode ficar guardado até 30 dias no Groq em caso de investigação. A autorização dele (só local, só o pacote de fatos) continua valendo; isto só deixa os termos claros.

## Data e quem decidiu
2026-11-10. Proposta do Caio (ciência), com revisão da Duda (modelo de dados e camada de LLM) pedida no PR. Decisões do Angelo de 10/11 ("ok para as oito", com o esclarecimento do item 6) no Contexto. Issue #322.
Modelo de dados: **aprovado pelo Theo em 2026-11-10** (comentário no PR #340: FK em `checkin_id`, desatualizado pelo `atualizado_em` e por `versao_fatos`, só o worker gera, sem teto de tentativas com a fila acima, 20 s e 20 chamadas, reimportação só com `--refazer`, cinco estados, sem `sem_fatos`).
Aceita em 2026-11-10: o Angelo aprovou o tom dos 6 exemplos e resolveu os itens 1, 2, 9 e 10 de "A confirmar" ("ok para as quatro"); a Duda revisou a camada de LLM no PR #340. Ficou decidido: tom aprovado como está; observação positiva só com fato que a sustente; clima e check-in lado a lado, sem "possível" nem causa afirmada; `pendente` aceito no piloto local; retenção zero ligada, segundo o Angelo.

## Adendo 1 (2026-11-12): recuperação no feedback (ADR 0014, aceita)
**Vale com a [[decisoes/0014-recuperacao-diaria]], aceita em 12/11** (modelo aprovado pelo Theo no PR #383). Nada do que está acima muda de lugar; mudam três coisas.
1. **Apagar (item 2, "Dado de saúde").** O texto do feedback pode conter os valores da noite (sono, VFC, FC de repouso). Por isso `worker.apagar_recuperacao` apaga, além das linhas de `recuperacao_dia`, os feedbacks do atleta com `recuperacao_importada_em IS NOT NULL`, no molde do `worker.apagar_checkin`, e imprime só contagens: `recuperacao: apagadas=N` e `feedbacks: apagados=M`. O worker gera de novo, sem a recuperação.
2. **Desatualizado (item 2).** Além do check-in editado e da `versao_fatos`, o feedback fica desatualizado quando `feedback_treino.recuperacao_importada_em` (coluna anulável nova, migração `0014`) difere do `importado_em` da noite do treino hoje. Madrugada, treino anterior à primeira noite buscada e sem linha valem `NULL` dos dois lados. `desatualizado()` ganha um argumento e o worker carrega as noites em lote.
3. **Pacote (item 1).** `fatos_treino@2` ganha o bloco `recuperacao` e manda `checkin.pse_texto: null` quando a PSE não tem âncora (só o pacote; a rota do check-in da ADR 0012 não muda).

## Adendo 2 (2026-11-14): teto de saída e esforço de raciocínio na camada (#395)
A interface do resto do app não muda (`redigir(...) -> ResultadoLLM`). Muda o que a camada passa ao provedor, pelo LiteLLM: o **teto de saída** (`max_tokens`) e o **esforço de raciocínio** (`reasoning_effort`), lidos do `.env` em `LLM_MAX_TOKENS` (padrão 1200) e `LLM_REASONING_EFFORT` (padrão `low`). Motivo: o provedor soma o teto de saída ao pedido contra o limite por minuto do plano gratuito, e sem teto o pedido passava de 8.000 tokens; o modelo de raciocínio que gasta a saída pensando devolve texto vazio (`provedor_erro`). Modelo que não aceita `reasoning_effort`: a camada manda `drop_params=True` junto, e o LiteLLM descarta o parâmetro em vez de levantar `UnsupportedParamsError` (conferido na 1.108.4). Variável vazia (ou `0` no teto) = o parâmetro não é enviado. O item 3 acima segue valendo: nenhum provedor é chamado direto.

## Adendo 3 (2026-11-16): o texto mantido no `--refazer` passa pelas checagens atuais (#407)
Completa o adendo da decisão 6 (#357). Quando o `--refazer` falha (provedor ou checagens), o texto `pronto` antigo só é mantido se passar em `checar(pacote, texto_antigo)` com o pacote da própria tentativa.
- **Passa:** fica, e `versao_checagens` da linha vira a atual (o texto foi conferido por ela). Não conta tentativa.
- **Reprova:** não fica. A linha vira `sem_feedback` com motivo `texto_reprovado` (texto apagado) e o código entra em `reprovacoes`, como um texto novo. Se o texto novo também reprovou, os dois códigos entram.
- **Limite do provedor:** continua sem gravar nada e sem conferir.
- **Relatório:** `mantidos` conta só os que passaram; `mantido_reprovado` conta os que caíram (já somados em `sem_feedback`). O worker imprime `mantido_reprovado=N` quando há algum.
- **Mudar só a `versao_checagens` não deixa o feedback desatualizado** (não entra na fila sem `--refazer`; não gasta chamada do provedor). Reconferir os textos gravados sem chamar o provedor (opção `--reconferir`) fica **fora** desta issue; se o Angelo e o Theo quiserem, abre-se issue própria.

## Adendo 4 (2026-11-16): o clima que chega depois desatualiza o feedback (#409)
Revê a decisão 6 só no clima: o feedback gerado com o clima `pendente` dizia "clima pendente" para sempre, mesmo depois de o `worker.preencher_clima` gravar o dia. Mesmo desenho da recuperação (adendo 1, item 2). **Mudança no modelo de dados, para o Theo aprovar.**
1. **Coluna `feedback_treino.clima_visto`** (migração **`0015`**, `String(64)`, **anulável**, aditiva): a **impressão** (SHA-256) do clima que o pacote viu na geração, calculada por `assinatura_clima(atividade, linha)` em `app.servicos.clima` a partir do **estado e, só em `ok`, dos quatro valores**. Natação (sem bloco de clima no pacote) tem uma impressão fixa. Escolhi a impressão e não o `consultado_em` da proposta da issue: uma nova rodada que segue `pendente` (ou `falha`) atualiza o `consultado_em` sem mudar o pacote, e refaria o feedback à toa; a impressão só muda quando o pacote mudaria (`pendente` para `ok` ou `falha`, valor novo). Não guarda temperatura nem texto: só a impressão.
2. **Desatualizado.** `clima_visto` não nulo e diferente da impressão de hoje. `desatualizado()` ganha um argumento (`clima_hoje`) e passa a vir de `motivos_desatualizado()` (`checkin`, `versao`, `noite`, `clima`). O worker lê as linhas de clima do atleta **numa consulta** (como as noites). Indoor e sem posição não têm linha que mude (estado calculado na leitura): a impressão é igual e nada entra na fila. Clima que não mudou também não.
3. **Linhas antigas.** As linhas de antes da `0015` ficam com `clima_visto` **nulo**, que **não compara**: nenhuma entra na fila de uma vez (não se sabe o que o pacote viu, e refazer todas gastaria chamadas do provedor). Preço: um feedback antigo gerado com o clima pendente continua com o texto antigo até o próximo `--refazer`; a impressão passa a ser gravada em toda geração nova. Alternativa descartada: preencher a coluna na migração com a impressão de hoje (esconderia justamente os casos que a issue quer pegar).
4. **Mensagem do `GET`** (só a `mensagem`, sem estado novo): só o clima mudou, "Os dados do clima foram atualizados. O feedback será refeito."; clima e noite juntos, "Os dados da noite anterior e do clima foram atualizados. O feedback será refeito."; check-in editado (ou versão do pacote) continua com a frase do check-in, sozinho ou junto. A frase só da versão do pacote (#402) **não** foi mudada aqui.
5. **`downgrade`** remove a coluna.

## Adendo 5 (2026-11-18): a marcação de transição que muda desatualiza o feedback (#510)
Pergunta C da Meta 12 ([[decisoes/0004-contrato-tela-evolucao]], adendo 12, e [[decisoes/0009-treino-de-transicao]]). Aprovado pelo Caio sem mudança (18/11).
1. **Motivo novo `transicao`.** O `fatos_treino@2` leva `parte_de_transicao` da própria atividade. Quando o atleta corrige ou desfaz o rótulo de transição, o valor de hoje deixa de bater com o que o pacote viu, e o feedback fica `desatualizado`; o worker o refaz como nos outros motivos. A lista completa dos motivos passa a ser: `checkin`, `versao`, `noite`, `clima`, `tipo`, `transicao`.
2. **Coluna `feedback_treino.transicao_visto`** (migração **`0018`**, booleano, **anulável**, aditiva): se o pacote viu a atividade como parte de um treino de transição. **`NULL` (linhas anteriores) não compara**, como `clima_visto` e `tipo_visto`: nenhuma linha antiga entra na fila de uma vez. É gravada em toda geração nova e na linha mantida pelo `--refazer`.
3. **Comparação no `GET`** (e no worker): `transicao_visto` contra a situação de hoje (`transicao_atual`: a atividade tem rótulo de transição ativo), sem coluna nem trabalho novo na leitura.
4. **Mensagem do `GET`:** só a transição, "A marcação de treino de transição mudou depois deste feedback. O feedback será refeito."; tipo e transição juntos, "O tipo e a marcação de transição do treino mudaram depois deste feedback. O feedback será refeito."; com noite ou clima na mesma hora vale a frase deles.
5. **A outra parte do brick não refaz.** Corrigir a transição de uma atividade não desatualiza o feedback da outra parte: o `fatos_treino@2` só leva `parte_de_transicao` da **própria** atividade, e o prompt e as checagens não citam transição. O efeito do rótulo de outra atividade sobre a linha de base é o mesmo caso de "entrou treino novo", que esta ADR (item 2) já decidiu **não** desatualizar. Por isso `fatos_treino@2` e `checagens_feedback@1` **não mudam**.
6. **`downgrade`** remove a coluna.

## Adendo 6 (2026-11-29): o que a ADR 0019 substitui (#702)
Vale desde que a [[decisoes/0019-feedback-escrito-pelo-professor]] foi aceita (30/11) e foi posto no ar pela #755 (Meta 17); conferido em 14/12 no guia [[produto/meta-17-como-rodar]]. Decisões do Angelo de 29/11 (Meta 16).
1. **Substituído: o item 2, "Quando é gerado" e "Quando fica desatualizado"** no que toca a geração automática. O feedback da IA **só nasce no toque do atleta em "Gerar feedback da IA"** (com ou sem professor), marcado "da IA". O `worker.gerar_feedback` **para de gerar sozinho** e nenhuma execução automática o chama. A fila por `tentativas` e o estado `pendente` do `GET` deixam de existir como espera pelo worker.
2. **Os feedbacks já guardados** (`feedback_treino`, estado `pronto`) **ficam**, e só aparecem no toque, sem nova chamada ao provedor, enquanto estiverem em dia; desatualizado ou ausente, o toque gera de novo. O `GET` deixa de devolver o texto sem o toque (coluna `exibido_em`, migração `0023`).
3. **Segue valendo, sem mudança:** o pacote de fatos (item 1), as checagens (item 4), o tom (item 5), a camada de LLM (item 3), o que vai ao provedor e o que nunca vai, o apagar com o check-in e a decisão 6 (o app fala, sem o nome do professor no texto da IA). Os **exemplos do professor não entram** no feedback da IA do atleta (0019, item 3, regra 6).
4. **Fora desta ADR, agora na 0019:** o feedback escrito pelo professor, o rascunho da IA, os resumos semanal e quinzenal, os exemplos de estilo e a saída dos exemplos ao desconectar.
5. **Também substituído (resposta do Angelo, 30/11):** a decisão 5 ("feedback só depois do check-in") e a frase "Faça o check-in para ver o feedback". O feedback da IA existe **também em treino sem check-in**: o pacote de fatos ganha o estado `sem_checkin` (`fatos_treino@3`) e as checagens ganham `checkin_inexistente_citado`; ver a 0019, item 2A. Só o treino não elegível (`multiesporte_pai` e `troca`) segue sem feedback.

## Adendo 7 (2026-12-24): a forma lida por campos, em vez de frase fixa e lista de verbos (#929, Meta 21, P2)
**Status do adendo: `aceito` (Theo, 24/12/2026, comentário no PR #943, com uma mudança: os 7 falsos aprovados de lista fechada ficam como limitações conhecidas; seção 7).** Proposta do Caio. Meta: [[produto/metas/meta-21-checagem-de-forma-e-limites]]. Régua: o corpus de forma da #928 (96 casos, `services/api/tests/explicacao/fixtures/forma/`; contagens em [[metricas/checagens-feedback]], "Corpus de forma"). Vale para o feedback de treino (esta ADR), os resumos de período e o rascunho ([[decisoes/0019-feedback-escrito-pelo-professor]], adendo 5). **Só documento: nenhum código, prompt, termo ou tabela muda com este adendo.**

### 1. O problema, medido
Hoje a forma é conferida por listas: `VERBOS` mais o pretérito (`_tem_verbo`, `checagens_feedback@9`), a exceção da linha de recuperação (`_LINHA_DE_RECUPERACAO`, `checagens_periodo@5`) e a frase de `poucas_noites` palavra por palavra. No corpus de hoje isso dá **13 falsos reprovados** (famílias 1 a 6) e **11 falsos aprovados** (família 1, F1-10, e família 7), os **24 `xfail`** (17 que a leitura por campos resolve e 7 de lista fechada, que ela não resolve). Os 13 reprovam texto legítimo por falta de verbo ou por rótulo escrito de outro jeito; as duas rodadas da Meta 20 reprovaram por isso, e cada correção foi um remendo de palavra (`@4`, `@5`).

### 2. A regra: ler a linha como campos
Uma linha é lida como uma sequência de **campos**; cada campo é conferido contra o pacote **da mesma medida**. Função pura, só `re` e as tabelas deste adendo (**sem dependência nova**: nada de biblioteca de linguagem nem modelo baixado).

| Campo | O que é | Confere contra |
|---|---|---|
| **rótulo** | a palavra que nomeia a medida ("Pace médio", "FC média", "Sono", "FC de repouso", "Carga", "Esforço"), pela tabela de sinônimos (seção 5) | existir no pacote com valor; medida `sem_dado` ou fora do pacote reprova |
| **medida** | a chave do pacote que o rótulo resolve (`pace`, `fc_media`, `sono`, `vfc`, `fc_repouso`, `carga_pontos`, `carga_ua`, `ctl`, `atl`, `tsb`...). "Carga" sozinha resolve pela **unidade** (`pontos` ou `UA`) | a medida tem de ser inequívoca; "FC" sem qualificador não é rótulo |
| **valor** | número com unidade (`5:44/km`, `146 bpm`, `7 h 10 min`, `188 UA`) | o `*_texto` **da própria medida**; o valor de outra medida reprova mesmo existindo no pacote |
| **contagem** | `n de T` e "N treinos/noites/semanas" | `n` e `T` do pacote **da mesma medida**, na ordem |
| **direção** | `abaixo`, `acima`, `dentro` do (seu) normal, `perto da mediana`, `fora` | igual ao `estado` da medida; `aprendendo` e `poucas_noites` não têm direção |
| **comparação** | com o que se compara (normal, mediana, previsto e feito) | só a do pacote (a regra "outra comparação" segue como está) |
| **ausência** | "Nenhuma", "Sem", "Não há", "Não consta", "Há poucos dias de histórico" | o pacote **diz** a ausência daquela medida (`sem_dado`, carga nula, `aprendendo`, `poucas_noites`) |

Leitura em quatro passos: (1) **normaliza** (`_plano`, e os sinônimos de rótulo, só para a leitura; o texto original segue para o limite de 140 caracteres); (2) **segmenta**: cada rótulo abre um grupo que vai até o próximo rótulo ou o fim da linha (separadores `:`, `;`, `,`, "e"), e os valores do grupo pertencem àquele rótulo; "ambos/ambas" distribui a direção aos rótulos anteriores da linha, e todos precisam ter o mesmo estado; (3) **confere** cada campo contra o pacote; (4) **resto**: o que sobra depois de tirar os campos.

### 3. Linha de campos: quando passa e quando reprova
Uma **linha de campos** é a que tem pelo menos um rótulo da tabela e cujo resto é só **conectivo** de uma lista fechada e curta (artigos, preposições, "e", "com", "em", "de", "a", "sobre", "nesta/neste", as unidades, a expressão fixa "nada a relatar" do check-in, e os verbos de ligação já em `VERBOS` quando houver). Ela **passa sem verbo** quando as cinco condições valem:
1. **abre com um rótulo** ou com um **quantificador de ausência** ligado a um rótulo, e não com texto livre: "Carga: ...", "Leves: previsto 1, feito 2", "Sobre o sono: ..." (F3-03), "Nenhuma carga em pontos neste treino" (F6-10) e "FC de repouso com 4 de 7 noites..." (F3-04) abrem assim; o rótulo pode vir depois de "Sobre", de artigo ou de "Nenhuma/Sem";
2. **todo valor, contagem e direção** vem do pacote e da medida do rótulo;
3. **nada sobra**: nenhuma palavra de conteúdo fora dos campos e do conectivo;
4. a medida existe no pacote (rótulo de recuperação num treino sem o bloco `recuperacao` reprova como hoje, `recuperacao_sem_pacote`);
5. as **regras de conteúdo** (seção 6) rodam sobre a linha e não acham nada.

**Reprova** se: sobra palavra de conteúdo ("Pace: 5:44/km, bem lento": `lento` sobra); número sem rótulo, ou com o rótulo de outra medida (valor da ATL escrito como CTL; `esforço 11`); unidade trocada; contagem que não bate com `n` e `T`; direção diferente do estado, ou direção em medida `aprendendo`/`poucas_noites`; ausência afirmada que o pacote não sustenta ("Nenhuma carga" com carga no pacote); rótulo fora da tabela ("Resumo:", "Destaque:"); **linha com rótulo e texto livre**, que **não é linha de campos**: cai no caminho de hoje (precisa de verbo e passa pelas listas). Dor **não** é campo: a frase exata da decisão 7 segue obrigatória ("Dor: 2 treinos." reprova, F1-08).

**A conferência por campo também roda nas linhas COM verbo.** Toda linha que tem rótulo é conferida campo a campo (valor, contagem, direção e ausência contra o pacote), tenha verbo ou não: é assim que F7-01 (CTL e ATL trocados), F7-02 (contagem), F7-06 (`esforço 11`) e F7-07 (direção contra o estado), todos com verbo, entram nos 17. O que a ausência de verbo muda é só **a aprovação de forma** (esta seção, condições 1 a 5).

**Caminho de hoje fica.** Linha com verbo e prosa livre continua conferida pelas listas e pelas regras de conteúdo; a leitura por campos **soma** um caminho de aprovação para a linha sem verbo e **acrescenta** a conferência campo a campo, não troca as listas de linguagem. O código `forma_sem_verbo` passa a significar "linha sem verbo que **não** é linha de campos". Códigos novos (nomes finais na P5, o resto do desenho não depende deles): um para "sobra fora dos campos" e um para "campo que o pacote não sustenta" (valor, contagem, direção ou ausência).

### 4. Ausência, "Há poucos dias de histórico" e FC de repouso
- **Ausência** é um campo, não um verbo. "Nenhuma carga em pontos neste treino." (F6-10) passa se o pacote traz `carga_pontos` nula; a mesma linha com carga no pacote reprova. "Nenhuma", "Sem", "Não há", "Não consta" são sinônimos do quantificador de ausência; o resto da frase vale por campos (rótulo da medida, "neste treino").
- **"Há poucos dias de histórico"** (F6-12): o "há" deixa de ser decidido por palavra. Se a unidade de tempo é seguida de "de histórico" ou "de dado", é **haver** (contagem de histórico, o pacote em `aprendendo` ou com poucos dias); a exceção do "há 3 dias" de tempo decorrido (`_HA_DE_TEMPO`) fica só para "Última ... há N dias" e parecidos, onde a linha tem outro campo de data. Dúvida entre os dois: reprova, como hoje.
- **FC de repouso.** "FC de repouso", "FC repouso" e "FC em repouso" são **o mesmo rótulo**, em treino e em período (a `@5` do período já faz; o treino herda). É só leitura, como hoje. Num treino a medida só existe com o bloco `recuperacao` do `fatos_treino` (ADR 0014); sem ele reprova por `recuperacao_sem_pacote`. "FC" sem "média" nem "de repouso" não é rótulo (F5-15 e F5-17 passam a aprovar; "FC 58" solto reprova).
- **A frase fixa de `poucas_noites`** (adendo 3 da 0019, seção 2; a cortada; a da `@4`) vira **um caso** da leitura (rótulo + contagem `n de T` + ausência de comparação) e **continua aprovada**. A P7 troca a conferência palavra por palavra por esta leitura; a frase fixa nunca passa a reprovar.

### 5. Tabela de sinônimos de rótulo (ponto de partida; mudar a tabela sobe a versão)
| Medida | Rótulos aceitos (sem acento e sem diferença de maiúscula) | Vale em |
|---|---|---|
| `pace` | pace, pace médio | treino |
| `fc_media` | FC média | treino |
| `fc_repouso` | FC de repouso, FC repouso, FC em repouso | treino (com recuperação), período |
| `vfc` | VFC | idem |
| `sono` | sono, dormiu, dormiram (e o rótulo do atalho `sono ruim` segue sendo do check-in, não da medida) | idem |
| `carga_pontos` | carga, carga em pontos, pontos (pela unidade `pontos`) | treino, período |
| `carga_ua` | carga pela PSE, UA pela PSE, carga (pela unidade `UA`) | treino, período |
| `carga_por_hora` | carga por hora | treino |
| `esforco`, `sensacao` | esforço, sensação, com o rótulo do pacote entre parênteses ou depois da vírgula (regras de "Rótulos do check-in" mantidas) | treino |
| `ctl`, `atl`, `tsb` | CTL, ATL, TSB (as siglas já aceitas no período) | período |
| mediana | mediana, perto da mediana | treino |
| `leves` | Leves, treinos leves (com "previsto" e "feito"; F1-03) | período |
| contagens | treinos, treinos leves, noites, semanas, "previsto" e "feito" | treino, período |

Sinônimo vale só como **palavra inteira**. Não entram palavras de outro sentido (por exemplo "ritmo", "frequência"): quem aparecer num texto legítimo entra na tabela com a versão nova, e o corpus ganha um caso.

### 6. O que NÃO muda
- **Prompts**: `feedback_prompt@10`, `feedback_periodo_prompt@4`, `rascunho_prompt@4` (os de período estão a 2 e 11 caracteres do teto de 4.000). Se uma checagem nova exigir prompt novo, **para e avisa o Theo**.
- **Termo** (`termo@2`) e **produto**: nada muda na tela nem no texto que o atleta lê.
- **Modelo de dados**: nenhuma coluna, migração ou tabela; a leitura não grava nada. Se a P3 achar que precisa de coluna, ADR e aprovação do Theo.
- **Regras de conteúdo**, todas como estão e rodando sobre a linha mascarada: número no pacote, causa, conselho, julgamento e elogio, dor (frase exata), mistura de medidas, outro dia, outra comparação, clima por estado, atalhos, nome fora do pacote, linguagem proibida e as listas. A leitura por campos só decide **a forma** e **o vínculo campo-valor**.
- **Limites**: 3 a 5 linhas, 140 caracteres e 700 no treino; 3 a 6, 140 e 900 no período; a regra de uma conclusão por texto (`conclusao_repetida`).
- **Groq**: nada nesta meta o usa (a P11, opcional, só com o "sim" do Angelo na hora).

### 7. O corpus como régua: o que cada versão zera
Números reais de versão são os **próximos livres no `main`** (as de baixo são indicativas, lição da #880).
- **P5 (#932), leitor de campos, ainda não ligado.** Nenhuma versão sobe, nenhum `xfail` muda. Teste do leitor contra o corpus: nos 50 textos aprovados, toda linha é lida sem sobra; nos reprovados de forma, o leitor aponta o campo ou a sobra certa.
- **P6 (#933), `checagens_feedback@10` e `checagens_periodo@6` juntas** (a forma é compartilhada: `fb._tem_verbo` e `cp.forma`). Deve **zerar os 17 `xfail` que a leitura por campos resolve** e **não criar nenhum falso aprovado novo**:
  - **por campos (17, a meta da P6):** os 13 falsos reprovados: F1-01 a F1-06 (linha de rótulo), F3-03 e F3-04 (reescrita sem verbo), F4-11 (duas medidas, "ambos"), F5-15 e F5-17 (FC repouso no treino), F6-10 (Nenhuma...), F6-12 (Há poucos dias); mais **4 falsos aprovados** que o vínculo campo-valor pega: F7-01 (CTL e ATL trocados), F7-02 (contagem de treinos que não bate), F7-06 (`esforço 11`) e F7-07 (direção contra o estado).
  - **por lista (7), fora da meta (decisão do Theo, 24/12):** F1-10 (`ótimo`), F7-03 (`gostei`), F7-04 (dia da semana), F7-05 (ordinal), F7-08 (conselho fora da lista), F7-09 (promessa fora da lista) e F7-10 (`Você disse` sem check-in). São palavras fora de lista fechada; a leitura por campos **não** as resolve (a frase é prosa com verbo). **Não se amplia lista para zerá-las** (seria remendo de palavra, do tipo que esta meta quer reduzir): ficam como **limitações conhecidas**, `xfail` estrito com o motivo, e continuam descritas em "Limitações" de [[metricas/checagens-feedback]]. Depois da P6 restam exatamente 7 `xfail`, e o critério é o da meta: nenhum falso aprovado novo.
  - Os casos que passam hoje (família 2, os controles F7-11 e F7-12, família 8) seguem passando; as **12 mutações da família 8 e as 17 do #925 não podem aprovar**.
- **P7 (#934), `checagens_periodo@7` e `checagens_rascunho@5`.** Nenhum `xfail` do corpus depende só dela. Troca a frase fixa de `poucas_noites` pela leitura por campos na recuperação do período; **exige** o corpus todo verde e as famílias 3, 5, 6 e 8 sem regressão; a P7 acrescenta ao corpus os casos da recuperação por campos (reescritas de `poucas_noites`, `aprendendo` e direção invertida) antes de mudar o código.
- **Regressão (P8, #935):** 0 texto aprovado de hoje que vira reprovado (oráculos, `resumos.json`, fixtures das Metas 17 a 20, frases dos prompts).

### 8. Conferido contra o corpus, no papel
- **Resolve:** as famílias 1 a 6 (os 13 falsos reprovados) e 4 das limitações da família 7 (valor, contagem, `esforço 11`, direção). Não muda o que já passa: as famílias 2, 7 (controles) e 8.
- **Risco de falso aprovado que a leitura abre (e a defesa de cada um):**
  1. *Conectivo como porta dos fundos:* a lista de conectivos é fechada, curta e sem palavra de conteúdo (nada de adjetivo, advérbio ou verbo de opinião); entrar nela sobe a versão.
  2. *Valor no rótulo errado em linha com dois rótulos:* o grupo vai até o próximo rótulo; valor fora do `*_texto` da própria medida reprova (F7-01 e F7-06 são os casos).
  3. *"Ambos/ambas" escondendo uma direção errada:* todos os rótulos anteriores precisam do mesmo estado.
  4. *Ausência dita sem o pacote dizer:* a ausência é conferida contra o estado, nunca aceita pela forma (hoje "Sem ..." passa por exceção de forma, não por análise).
  5. *Rótulo que engana ("Sono ruim", "Calor"):* rótulo de atalho do check-in não é rótulo de medida; as regras de atalho e de linguagem rodam como hoje.
  6. *Linha de rótulo com conclusão por fora (`Pace: 5:44/km; ótimo`):* `ótimo` sobra e reprova; elogio sem fato segue pela lista.
  7. *Leitura mais permissiva abre brecha nova:* defesa: as famílias 7 e 8 (inclusive as 17 mutações do #925) são **critério de saída**, não só contagem.
- **Não resolve:** a prosa livre com verbo (a lista de linguagem continua fechada), a conclusão contra o estado dita **fora** de uma linha de campos, e o texto inexato que passa em todas as checagens (ADR 0013, "Limitações"). O corpus não mede o modelo real: o ganho de aprovação no modelo real **só se confirma na P11** (Groq, com o "sim" do Angelo na hora); sem ela, não é confirmado (mesma ressalva da Meta 20).

### 9. Alternativas
- **Analisador de linguagem** (biblioteca de português ou modelo baixado): reconheceria verbos de verdade. **Não adotada**: dependência nova e nada na regra do projeto pede isso; se o Theo achar que precisa, é decisão dele e este adendo fica como a alternativa sem dependência.
- **Mais verbos na lista** (o caminho das `@8` e `@9`): barato, mas cada texto legítimo novo reprova uma vez antes de entrar. **Não adotada como regra**; segue valendo para a lista de linguagem (as 7 da P6).
- **Vocabulário permitido em toda linha** (aprovar só palavra conhecida, também na prosa): fecharia as 7 de lista, mas reprovaria prosa legítima nova com frequência e quebraria a regressão da P8. **Não adotada**; vale só dentro da linha de campos (seção 3).
- **Pacote com a frase pronta** (`fatos_periodo@3`): fora da meta (mudaria pacote e prompt).
- **Checar com modelo (Groq ou outro):** proibido nesta meta; números e forma são sempre calculados por código.

### 10. Versões e ordem
`P5` (leitor, sem versão) → `P6` (`checagens_feedback@10`, `checagens_periodo@6`) → `P7` (`checagens_periodo@7`, `checagens_rascunho@5`). **A P6 vem antes da P7**: a P7 reaproveita o leitor já ligado na forma e o corpus já zerado. Versões gravadas (`versao_checagens`) **não deixam o feedback desatualizado** (adendo 3, item 4). Sem migração.

### 11. Quem decide
Aceite: **Theo, 24/12/2026** (PR #943). Decisões: (1) os 7 falsos aprovados de lista fechada **não** são zerados por ampliação de lista: ficam como limitações conhecidas (`xfail` estrito); a P6 zera os 17 da leitura por campos; (2) nomes finais dos códigos novos na P5; (3) o ganho no modelo real só se confirma na P11.

### 12. Andamento em 24/12 (Nina, P10, #937)
- **Feito no `main`:** P5 (#932, `forma_campos@1`, [[metricas/forma-campos]]) e P6 (#933, `checagens_feedback@10` e `checagens_periodo@6`, fecha a #873). Restam 7 `xfail` de lista fechada, como a seção 7 previa.
- **P7 (#934) adiada para a meta seguinte.** As versões `checagens_periodo@7` e `checagens_rascunho@5` **não existem**; as seções 2 (frase fixa de `poucas_noites`), 7 e 10 descrevem o plano, não o estado. Hoje a frase fixa de `poucas_noites` (inteira ou cortada) segue pela regra da `checagens_periodo@5`, e o rascunho fica na `checagens_rascunho@4`. Nenhum `xfail` depende da P7.
- **Ainda não confirmado no modelo real** (P11, opcional, só com o "sim" do Angelo na hora).
