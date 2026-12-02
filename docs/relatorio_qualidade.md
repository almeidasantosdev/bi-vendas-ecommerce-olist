# Relatório de qualidade de dados

Gerado automaticamente por `python -m etl.run_pipeline`.

## Checagens

| Checagem | Resultado | Detalhe |
|---|---|---|
| dim_cliente.sk_cliente único e não nulo | ✅ OK | 96.096 linhas |
| dim_produto.sk_produto único e não nulo | ✅ OK | 32.951 linhas |
| dim_vendedor.sk_vendedor único e não nulo | ✅ OK | 3.095 linhas |
| dim_calendario.sk_data único e não nulo | ✅ OK | 1.096 linhas |
| fato_vendas: 1 linha por (pedido, item) | ✅ OK | 0 duplicadas |
| fato_vendas.sk_cliente existe em dim_cliente | ✅ OK | 0 órfãs |
| fato_vendas.sk_produto existe em dim_produto | ✅ OK | 0 órfãs |
| fato_vendas.sk_vendedor existe em dim_vendedor | ✅ OK | 0 órfãs |
| fato_vendas.sk_data existe em dim_calendario | ✅ OK | 0 órfãs |
| valor_produto > 0 | ✅ OK | mín. R$ 0.85 |
| valor_frete >= 0 | ✅ OK | mín. R$ 0.00 |
| valor_total = produto + frete | ✅ OK |  |
| nota_avaliacao entre 1 e 5 | ✅ OK | 942 itens sem avaliação |
| dias_entrega não negativo | ✅ OK | 0 negativos |

## Tratamentos aplicados na limpeza

- clientes: 0 linhas totalmente duplicadas removidas
- pedidos: 0 linhas totalmente duplicadas removidas
- itens: 0 linhas totalmente duplicadas removidas
- pagamentos: 0 linhas totalmente duplicadas removidas
- avaliacoes: 0 linhas totalmente duplicadas removidas
- produtos: 0 linhas totalmente duplicadas removidas
- vendedores: 0 linhas totalmente duplicadas removidas
- avaliacoes: 551 avaliações extras do mesmo pedido descartadas (mantida a mais recente)
- produtos: 610 produtos sem categoria -> 'Sem Categoria'
- clientes: nomes de cidade padronizados (sem acento, formato Título): 4119 -> 4119 grafias distintas
- vendedores: nomes de cidade padronizados: 611 -> 606 grafias distintas

## Volume final do modelo

| Tabela | Linhas |
|---|---|
| dim_cliente | 96.096 |
| dim_produto | 32.951 |
| dim_vendedor | 3.095 |
| dim_calendario | 1.096 |
| fato_vendas | 112.650 |
