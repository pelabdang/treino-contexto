"""Tetos e limites do rascunho e do feedback da IA (ADR 0019, itens 5 e 9). Num lugar so: mudar um teto sobe a versao do prompt.

Numeros nossos, sem fonte.
"""

EXEMPLOS_MAX = 10  # os ultimos feedbacks enviados do professor
EXEMPLO_MAX_CARACTERES = 500  # cada exemplo no pedido; o texto guardado nao muda
PROMPT_MAX_CARACTERES = 4000  # o prompt fixo (um teste falha se passar)
PACOTE_MAX_CARACTERES = 3500  # o pacote de fatos em JSON compacto; passou, nao vai ao provedor e nunca e cortado
PEDIDO_MAX_CARACTERES = 14000  # prompt + pacote + exemplos; passou, saem os exemplos mais antigos
USOS_POR_HORA = 10  # rascunhos por professor (e pedidos a IA por atleta, #755)
