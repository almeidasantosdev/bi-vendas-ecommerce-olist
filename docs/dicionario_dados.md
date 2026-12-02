# Dicionário de dados

## fato_vendas (1 linha por item de pedido)

| Coluna | Tipo | Descrição | Origem (Olist) |
|---|---|---|---|
| id_pedido | texto | Identificador do pedido | orders.order_id |
| item_pedido | inteiro | Número sequencial do item no pedido | order_items.order_item_id |
| sk_data | inteiro (AAAAMMDD) | Data da compra, chave para `dim_calendario` | orders.order_purchase_timestamp |
| sk_cliente | inteiro | Chave para `dim_cliente` | customers.customer_unique_id |
| sk_produto | inteiro | Chave para `dim_produto` | order_items.product_id |
| sk_vendedor | inteiro | Chave para `dim_vendedor` | order_items.seller_id |
| status_pedido | texto | Status traduzido (Entregue, Enviado, Cancelado...) | orders.order_status |
| venda_valida | 0/1 | 0 quando o pedido foi cancelado ou ficou indisponível | derivado |
| tipo_pagamento | texto | Forma de pagamento de maior valor no pedido | order_payments.payment_type |
| parcelas | inteiro | Maior número de parcelas do pedido | order_payments.payment_installments |
| valor_produto | decimal (R$) | Preço do item | order_items.price |
| valor_frete | decimal (R$) | Frete rateado para o item | order_items.freight_value |
| valor_total | decimal (R$) | valor_produto + valor_frete | derivado |
| dias_entrega | inteiro | Dias entre a compra e a entrega ao cliente | derivado |
| entregue_no_prazo | 0/1 | 1 se a entrega ocorreu até a data estimada (vazio se não entregue) | derivado |
| nota_avaliacao | 1 a 5 | Nota da avaliação mais recente do pedido | order_reviews.review_score |

## dim_calendario

`sk_data`, `data`, `ano`, `trimestre` (T1–T4), `mes_num`, `mes_nome` (Janeiro...),
`mes_abrev` (Jan...), `ano_mes` (2018-01), `mes_ano` (Jan/2018), `ano_mes_num`
(201801), `dia`, `dia_semana_num` (1 = segunda), `dia_semana`, `fim_de_semana`.

## dim_cliente / dim_vendedor

`sk_*` (chave substituta), `id_*` (identificador original), `cep_prefixo` (5 dígitos),
`cidade` (padronizada sem acentos, formato Título), `uf`, `regiao` (Norte, Nordeste,
Centro-Oeste, Sudeste, Sul).

## dim_produto

`sk_produto`, `id_produto`, `categoria` (legível, ex.: "Cama Mesa Banho"),
`categoria_original` (como veio na base, ex.: `cama_mesa_banho`), `peso_g`,
`volume_cm3`, `qtd_fotos`.
