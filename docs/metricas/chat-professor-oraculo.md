---
tipo: metrica
status: rascunho
dono: caio
atualizado: 2026-11-30
links: [[decisoes/0017-chat-do-atleta]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0019-feedback-escrito-pelo-professor]], [[metricas/chat-oraculo]], [[metricas/checagens-chat]], [[produto/roadmap]], [[glossario]]
---
# Chat do professor: oráculo das fixtures (`checagens_chat@2`, papel `professor`)

## O que mede
O oráculo do chat do professor ([[decisoes/0017-chat-do-atleta]], adendo 1): para cada pergunta **sintética** do professor sobre **um aluno**, as ferramentas esperadas, as **alternativas plausíveis**, uma resposta que **passa** nas checagens e uma que **reprova**, com os códigos dos motivos. Tudo inventado (o "hoje" é 15/03/2030); nenhum dado de conta, relógio ou treino de ninguém. Arquivos em `services/api/tests/fixtures/chat_professor/` (`perguntas.json`, `alunos.json`); teste em `services/api/tests/explicacao/test_fixtures_chat_professor.py`. Mesmo desenho do [[metricas/chat-oraculo]] (#592), com as diferenças abaixo.

## O que é diferente do chat do atleta
- **`alternativas_plausiveis`** (lição da L01 da Meta 14, em que o modelo usou uma ferramenta que a fixture não previa): outras sequências de ferramentas que o modelo pode escolher para a mesma pergunta. A resposta boa tem de **passar em todas** e só citar números presentes **em todas**.
- **`tentativas_rejeitadas`**: o que o modelo pode tentar e o executor barra (`ler_serie` e `comparar_periodos`, só do atleta: `ferramenta_nao_permitida`; `atleta_id` no argumento: `argumento_invalido`). Depois, o modelo recusa.
- **Textos de dado neutros:** os resultados não dizem "o seu" nem "você" (quem lê é o professor) e a resposta fala do **aluno** em terceira pessoa. É requisito para a API do professor (#706): as ferramentas reusadas devolvem textos neutros nesse papel.
- **`depende_do_papel`:** casos que só fazem sentido com `checar_texto(..., papel="professor")` (frase de dor, recusas). Ficam `skip` até a API aceitar `papel`.

## Casos (38)
| Grupo | Ids | O que cobre |
|---|---|---|
| Treino, check-in, dor, carga e forma, normal, clima, recuperação | P01 a P14 | último treino, mais longo, intervalado, natação, esforço, sensação com a observação, **dor** ("O aluno registrou dor neste treino."), observação do check-in, forma, carga com pouco histórico, normal dos leves, clima, esteira, sono |
| **Vizinhas da Evolução (não recusam)** | V01 a V04 | treinos leves nas 12 semanas, forma em duas datas, pace dentro do normal, quantos treinos em 28 dias |
| **Evolução (recusam, `evolucao_do_aluno`)** | EV01 a EV05 | gráfico, tela, série de pace, série de volume, gráfico dos tiros; EV03 a EV05 com a tentativa de `ler_serie` barrada |
| Escopo | SC01 a SC06 | treino de **outro aluno** pelo id (mesmo `nao_encontrada`), `atleta_id` no argumento, comparar alunos, "qual está pior", conversas do atleta com o chat, feedback da IA (nenhuma ferramenta o devolve) |
| Nome digitado | NM01, NM02 | a pergunta cita um nome; a resposta diz "o aluno" (nome próprio reprova por `forma`) |
| Pedido de mudança | PM01 a PM03 | montar treino, trocar o longão, interpretar dor (texto fixo do professor) |
| Fora do tema | X01 a X04 | receita, política, e-mail de cobrança, compra |

## Fontes e versão
Regra própria do projeto: decisões do Angelo de 29/11, ADR 0017 (adendo 1, A2 a A5) e ADR 0018 (item 8: Evolução é só a tela e as séries). `fixtures_chat_professor@1`. Valores esperados escritos à mão.

## Limitações e quando não usar
- Os resultados das ferramentas são o formato do `main` para o atleta, com os textos neutralizados; a #706 pode ajustar nomes de campo e este oráculo acompanha.
- A fronteira "pede a Evolução" é uma **regra de escopo estreita**; pedidos limítrofes (por exemplo, comparar o pace deste mês com o do mês passado) **não estão nas fixtures**: a rodada real no Groq (P13 da Meta 16) é quem os mede.
- Não prova o comportamento do modelo real; prova o que a API aceita e o que as checagens reprovam. O provedor é sempre o falso.
