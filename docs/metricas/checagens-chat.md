---
tipo: metrica
status: rascunho
dono: caio
atualizado: 2026-12-07
links: [[decisoes/0017-chat-do-atleta]], [[decisoes/0013-feedback-automatico]], [[metricas/checagens-feedback]], [[metricas/chat-oraculo]], [[produto/meta-14-como-rodar]], [[produto/roadmap]], [[glossario]]
---
# Checagens do texto do chat (`checagens_chat@3`)

## O que mede
Se o texto final que o modelo escreveu para o atleta pode chegar ao app. É uma função pura (`app/explicacao/checagens_chat.py`): recebe o texto e a **lista
de ferramentas chamadas naquela pergunta** (nome, argumentos, resultado) e devolve aprovado ou **só os códigos** dos motivos, nunca o texto nem o termo que
reprovou. Texto reprovado é descartado e o atleta recebe uma frase fixa ([[decisoes/0017-chat-do-atleta]], item 4).

## Regras (códigos)
| Código | Reprova quando |
|---|---|
| `numero_fora_dos_resultados` | número, com a unidade escrita, que não está em nenhum resultado das ferramentas da pergunta (mesma conta da `numero_fora_do_pacote`; "1 h 30 min" só se for texto composto do resultado) |
| `unidade_trocada`, `numero_por_extenso` | número do resultado com outra unidade; número escrito por extenso |
| `sem_ferramenta` | o texto traz número e nenhuma ferramenta de consulta devolveu resultado sem erro |
| `dado_ausente_afirmado` | todo resultado diz `sem_dados` (ou clima `indoor`) e o texto traz valor fora dos resultados |
| `linguagem_diagnostico`, `_culpa`, `_promessa`, `_causa` | as listas da [[metricas/checagens-feedback]] (`checagens_feedback@7`), com o rótulo da sensação do resultado ("mal") e a frase "sono ruim" mascarados |
| `linguagem_julgamento` | elogio e juízo de valor (lista do feedback sem os verbos de comparação, mais "em forma", "muito melhor") |
| `linguagem_quem_fala` | o modelo fala em primeira pessoa, cita professor, treinador ou IA, ou usa "!" (a fala entre aspas da observação do atleta é tirada antes) |
| `prescricao` | conselho, ordem ou plano (lista de conselho do feedback, que inclui "treine", mais "faça", "troque", "siga", "deveria", "monte", "plano de"...) |
| `comparacao_sem_ferramenta` | palavra de comparação ("melhorou", "mais rápido", "subiu", "a mais") sem resultado com `direcao` maior ou menor; o `diferenca_texto` do resultado, citado, é permitido |
| `dor_regra` | com atalho `dor` nos resultados, o texto não é só a frase neutra da ADR 0013; sem atalho, qualquer menção a dor |
| `forma` | mais de 8 linhas, mais de 900 caracteres, Markdown, link, emoji ou nome próprio (siglas FC, PSE, UA, CTL, ATL, TSB e VFC e a observação citada entre aspas ficam de fora). **Nome próprio** é toda palavra capitalizada fora do começo de frase, igual nos dois papéis e **sem lista de nomes**; não pega um nome no começo da frase nem em minúsculas (limite conhecido, coberto por teste, #740; a rodada real no Groq mede, e uma lista com o nome do aluno subiria a versão, decisão do Caio) |
| `fora_do_escopo_respondido` | o modelo chamou `recusar`: o atleta lê só o texto fixo (`TEXTOS_FIXOS`), nunca o do modelo |

## O prompt (`prompt_chat@4`)
As palavras proibidas do prompt saem das **mesmas listas** das checagens (nenhuma cópia): diagnóstico, culpa e comparação, e a frase da dor é a `FRASE_DOR`. Regras explícitas de dor (a frase igual, uma vez, mais a data; interpretação da dor vai para `recusar`), de culpa e julgamento ("em vez de 'pior treino', liste o dado"), de comparação (só com `direcao`) e de carga e forma (só as siglas e a `leitura_texto`). Um teste confere que cada lista está no prompt.

## Fontes e versão
Regra própria do projeto, sem artigo: decisões do Angelo de 10/11 e 28/11 e as listas da `checagens_feedback@7`. Hoje `checagens_chat@3`. Mudar uma lista de lá
obriga a rever esta e a subir as duas versões ([[decisoes/0017-chat-do-atleta]]); qualquer mudança de regra sobe a versão (gravada em `mensagem.versao_checagens`).

## Casos
O oráculo é [[metricas/chat-oraculo]]: as 24 respostas boas de treino passam e as 32 ruins reprovam **exatamente** pelos motivos declarados. O teste é
`services/api/tests/explicacao/test_checagens_chat.py`.

## Limitações e quando não usar
É lista de palavras: não entende o sentido (uma causa dita sem palavra da lista passa). A rodada real com o Groq (#603) é que mede isso; o passo está descrito, sem ter sido rodado, em [[produto/meta-14-como-rodar]] (passo 9). A observação do atleta
citada entre aspas vale como fala dele para `forma` e `linguagem_quem_fala`, mas diagnóstico, causa e prescrição dentro dela ainda reprovam (ADR 0017, item 6).

## `checagens_chat@3` (Meta 17, #755)
Só a versão: "treine" passou à lista de conselho do feedback, reusada aqui. O que o chat reprova **não muda** (o termo já estava na lista própria de `prescricao`). `mensagem.versao_checagens`
passa a gravar `@3`; mensagens antigas continuam com a versão que as conferiu.

## `checagens_chat@2` (Meta 16, #706)
Muda só o que depende do papel: `checar_texto(ferramentas, texto, papel="atleta")` e `texto_da_recusa(motivo, papel)`. A frase de dor é por papel (atleta: "Você registrou dor neste treino."; professor: "O aluno registrou dor neste treino."), e a do outro papel reprova com `dor_regra`. Os textos fixos do professor (`fora_do_tema`, `pedido_de_mudanca`, `evolucao_do_aluno`) ficam em `TEXTOS_FIXOS_POR_PAPEL`. Para o atleta nada muda (teste de regressão). Ver [[decisoes/0017-chat-do-atleta]], adendo 1.

