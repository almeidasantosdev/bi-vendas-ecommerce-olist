# Modelo de dados (esquema estrela)

O modelo segue o padrão **estrela (star schema)**: uma tabela fato no centro, com os
valores numéricos de cada item vendido, e dimensões ao redor, com os atributos usados
nos filtros e eixos dos gráficos.

```mermaid
erDiagram
    dim_calendario ||--o{ fato_vendas : "sk_data"
    dim_cliente    ||--o{ fato_vendas : "sk_cliente"
    dim_produto    ||--o{ fato_vendas : "sk_produto"
    dim_vendedor   ||--o{ fato_vendas : "sk_vendedor"

    fato_vendas {
        text id_pedido
        int item_pedido
        int sk_data FK
        int sk_cliente FK
        int sk_produto FK
        int sk_vendedor FK
        text status_pedido
        int venda_valida
        text tipo_pagamento
        int parcelas
        decimal valor_produto
        decimal valor_frete
        decimal valor_total
        int dias_entrega
        int entregue_no_prazo
        int nota_avaliacao
    }
    dim_calendario {
        int sk_data PK
        date data
        int ano
        text trimestre
        int mes_num
        text mes_nome
        text ano_mes
        text mes_ano
        text dia_semana
    }
    dim_cliente {
        int sk_cliente PK
        text id_cliente
        text cidade
        text uf
        text regiao
    }
    dim_produto {
        int sk_produto PK
        text id_produto
        text categoria
        decimal peso_g
        decimal volume_cm3
    }
    dim_vendedor {
        int sk_vendedor PK
        text id_vendedor
        text cidade
        text uf
        text regiao
    }
```

## Tabelas

| Tabela | Grão (1 linha =) | Linhas |
|---|---|---|
| `fato_vendas` | 1 item de pedido | 112.650 |
| `dim_calendario` | 1 dia (01/01/2016 a 31/12/2018) | 1.096 |
| `dim_cliente` | 1 cliente único (`customer_unique_id`) | 96.096 |
| `dim_produto` | 1 produto | 32.951 |
| `dim_vendedor` | 1 vendedor | 3.095 |

## Relacionamentos no Power BI

| De (muitos) | Para (um) | Cardinalidade | Direção do filtro |
|---|---|---|---|
| `fato_vendas[sk_data]` | `dim_calendario[sk_data]` | Muitos para um | Única |
| `fato_vendas[sk_cliente]` | `dim_cliente[sk_cliente]` | Muitos para um | Única |
| `fato_vendas[sk_produto]` | `dim_produto[sk_produto]` | Muitos para um | Única |
| `fato_vendas[sk_vendedor]` | `dim_vendedor[sk_vendedor]` | Muitos para um | Única |

Configurações importantes:

- Marque `dim_calendario` como **tabela de datas** (Ferramentas de tabela > Marcar como
  tabela de datas > coluna `data`). Sem isso as funções de inteligência de tempo
  (`SAMEPERIODLASTYEAR`, `DATEADD`, `TOTALYTD`) não funcionam corretamente.
- Classifique `mes_nome`, `mes_abrev` e `mes_ano` pela coluna numérica correspondente
  (`mes_num` ou `ano_mes_num`), senão os meses aparecem em ordem alfabética.
- Oculte as chaves `sk_*` no modo de exibição de relatório.
- Em `dim_cliente[uf]`, defina a categoria de dados como **Estado ou província**.

## Decisões de modelagem

- **Grão no item do pedido**: permite analisar categoria e vendedor, que variam
  dentro de um mesmo pedido. Indicadores do pedido (nota, prazo, dias de entrega) se
  repetem nos itens e por isso as medidas DAX calculam a média no nível do pedido.
- **`venda_valida`**: 0 para pedidos cancelados ou indisponíveis. As medidas de
  receita consideram só `venda_valida = 1`.
- **Cliente único**: no Olist o `customer_id` muda a cada pedido. A dimensão usa
  `customer_unique_id`, o que permite medir recompra.
- **Receita** = soma de `valor_produto` (preço dos itens, sem frete). O frete é
  analisado separadamente.
