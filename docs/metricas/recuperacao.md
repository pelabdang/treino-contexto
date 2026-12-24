---
tipo: metrica
status: rascunho
dono: caio
atualizado: 2026-12-23
links: [[metricas/recuperacao-periodo]], [[decisoes/0014-recuperacao-diaria]], [[decisoes/0011-linha-de-base-e-semana-padrao]], [[decisoes/0003-fuso-da-atividade]], [[metricas/linha-base]], [[metricas/recuperacao-oraculo]], [[produto/roadmap]], [[glossario]]
---
# Recuperação da noite anterior (`recuperacao@1`)

> **Para semana e quinzena** existe a `recuperacao_periodo@1` ([[metricas/recuperacao-periodo]], Meta 20): a mesma conta (mediana, MAD, piso e limite 2,0), mas sobre a **mediana das noites do período**, com mínimo de noites. Passo a passo: [[produto/meta-20-como-rodar]].

## O que mede
Compara a **noite anterior ao treino** (duração do sono, VFC noturna e FC de repouso) com o **normal do próprio atleta**, medida por medida.
Função pura em `services/api/app/metricas/recuperacao.py`: `recuperacao(dia, hora, noites, parametros)`. Sem banco, sem rede, sem IA. Quem chama
carrega as linhas de `recuperacao_dia` (a tabela é da #372) e passa a data e a hora locais do treino ([[decisoes/0003-fuso-da-atividade]]).
Decisão: [[decisoes/0014-recuperacao-diaria]]. É só uma comparação com o histórico: "abaixo" e "acima" são **direção**, nunca bom ou ruim, e não há limiar clínico.

## Regra
- **Noite do treino** (`noite_do_treino`): a linha com `noite = dia` (data local de acordar), se o treino começa **às 06:00 ou depois**. Antes das 06:00:
  `sem_dado` / `treino_de_madrugada`. Treino anterior à noite mais antiga gravada: `sem_dado` / `fora_do_periodo` (o banco passa essa noite no argumento `primeira_noite`, pois as noites lidas podem ser só a janela; omitido, vale a mais antiga da lista). Noite ausente ou sem nenhuma medida (ou
  nenhuma noite gravada): `sem_dado` / `sem_noite`. A ordem é essa. Dois treinos no mesmo dia usam a mesma noite.
- **Janela:** as noites de `dia - 28` a `dia - 1` (extremos incluídos); a noite do treino **não entra** no próprio normal.
- **Por medida:** só conta a noite que tem o valor. Menos de **14** valores: `aprendendo` (traz o valor e `n`, sem mediana nem desvio). Noite sem o valor da
  medida: `sem_dado`.
- **Medida:** `mediana`; `MAD = mediana(|x - mediana|)`; `desvio = max(1,4826 x MAD, 0,05 x |mediana|)`; `z = (valor - mediana) / desvio`.
  `abaixo` quando `z <= -2,0`, `acima` quando `z >= 2,0` (o limite pertence ao estado), senão `dentro`.
- **Bloco:** `ok` quando a noite tem ao menos uma medida; as três medidas sempre voltam, na ordem `sono`, `vfc`, `fc_repouso`. `aprendendo` é estado da medida:
  o bloco com as três `aprendendo` continua `ok`.
- **Unidades de entrada:** `sono_s` em segundos, `vfc_ms` em ms, `fc_repouso_bpm` em bpm. Os textos ("5 h 40 min", "1 h 30 min abaixo") são da API (#374), não da função.

## Referência e versão
Mediana e MAD: Leys et al. (2013), J. Exp. Soc. Psychol. 49(4):764-766. Constante 1,4826: Rousseeuw e Croux (1993), JASA 88(424):1273-1283. Citações
**ainda a conferir nos textos** (a mesma pendência da [[metricas/linha-base]]). Janela de 28 noites, mínimo de 14, piso de 0,05, limite 2,0 e corte das 06:00 são
**escolha nossa**, sem artigo e sem calibração (Angelo, 12/11, "ok para as cinco"; rever depois de uns 30 dias olhando só contagens). `VERSAO = "recuperacao@1"`;
sobe quando mudar janela, mínimo, piso, limite, medida ou a regra da noite do treino.

## Troca de versão (mapa da #930, para a #920/#931)
Subir a `recuperacao@1` (folga `TOLERANCIA_Z` em `z <= -2,0` e `z >= 2,0`) **não precisa de migração, de coluna nova nem de ADR nova** (adendo curto à ADR 0014).

**Onde a versão e o limite são lidos.** Só em memória: `recuperacao.VERSAO` e `limite_fora` não estão em nenhuma coluna. A tabela `recuperacao_dia` guarda as medidas da noite e a `versao_leitura` do **leitor do Garmin** (`saude_garmin@N`), que é outra versão e não muda.
- `metricas/recuperacao.py`: o estado `abaixo`/`acima`/`dentro` (`z <= -limite` / `z >= limite`).
- `servicos/recuperacao_pacote.py` e `recuperacao_banco.py`: banco para a função pura, a cada leitura.
- `explicacao/fatos_treino.py`: o bloco `recuperacao` do pacote do treino leva `versao` (`r.versao`); `explicacao/ferramentas_chat.py` (`ler_recuperacao`) devolve `rc.VERSAO`.
- `recuperacao_periodo@1` (`metricas/recuperacao_periodo.py`) já tem a folga desde a #917 e tem versão própria; a `recuperacao@1` fica igual a ele depois da troca.
- Texto fixo: 9 ocorrências de `recuperacao@1` em `app/`, 10 em `tests/`, 48 arquivos em `docs/`.

**O que acontece com o que já está gravado.** Igual à linha de base: a versão da recuperação não entra em `motivos_desatualizado`; o feedback de treino muda para `desatualizado` pelo motivo `noite` só quando o `importado_em` da noite muda (ADR 0014, item 4b), não por troca de versão. Feedback de período só muda se a contagem de noites `abaixo`/`acima` mudar (`pacote_visto`). Sem coluna a migrar.

**Medida.** Mesma execução da [[metricas/linha-base]] (folga de 1e-9 só local): **0 estados mudam** nas fixtures e no `recuperacao-oraculo` (inclui o caso de limite exato de 391,5 e 478,5 min do oráculo, que já cai do lado certo); os 4.368 testes passaram, com as exceções descritas lá.

**Resposta: sem migração, sem coluna nova, sem ADR nova.** Nenhum código de produção muda nesta issue.

## Exemplo à mão
Sono em minutos, 14 noites: 400, 410, 420, 420, 425, 430, 435, 435, 440, 440, 445, 450, 460, 470. Mediana 435; MAD 12,5; desvio `max(18,5325; 21,75) = 21,75`.
Noite de 345 min: `z = -4,138`, abaixo. A de 420 min: `z = -0,690`, dentro. Com 13 noites: aprendendo. Todos os casos, com a conta, em [[metricas/recuperacao-oraculo]].

## Código e teste
- Código: `services/api/app/metricas/recuperacao.py`.
- Teste: `services/api/tests/metricas/test_recuperacao.py` (19 testes: o oráculo à mão, os limites 2,0, o piso, as bordas da janela, as regras da noite do treino).

## Limitações e quando não usar
Os parâmetros são escolhas nossas, não calibradas. A janela de 28 noites acompanha mudanças lentas de rotina (uma fase longa fora do padrão vira o normal). Início
frio de cerca de duas semanas com o relógio no pulso. A função não sabe se uma noite foi recalculada pelo Garmin: isso é do `importado_em` (#372, #374).

### Conferência local (#379)
A conferência com a conta real do atleta foi feita só no computador dele, com o relatório fora do git. As regras da `recuperacao@1` **ficaram como estão**: corte das 06:00, noite da manhã para treino noturno, mesma noite para dois treinos no mesmo dia e mínimo de 14 noites em 28. A versão não mudou. Três limitações genéricas apareceram:
1. **O corte das 06:00 é aproximado.** A hora real do fim do sono não é guardada, só o dia em que o atleta acordou. Um treino logo depois das 06:00 pode ter vindo antes de a noite terminar, ou o contrário.
2. **O normal exige metade das noites da janela com valor.** Numa conta com muitos buracos, a medida alterna entre `aprendendo` e normal de uma semana para outra.
3. **Em medida muito estável, o piso relativo domina o desvio.** O limite de 2 desvios fica largo, e a leitura serve só como direção ("acima" ou "abaixo"), não como tamanho do desvio.

Nenhuma data, número nem resposta da conta entra no repositório (ver [[decisoes/0014-recuperacao-diaria]]).
