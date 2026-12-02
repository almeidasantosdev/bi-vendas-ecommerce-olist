# Guia: montando o relatório no Power BI Desktop

Este guia monta o relatório a partir dos arquivos deste repositório. Tempo estimado:
2 a 3 horas. Requisitos: Windows com
[Power BI Desktop](https://www.microsoft.com/pt-br/power-platform/products/power-bi/desktop)
(gratuito) e Python 3.11+ para gerar os dados.

## 1. Gerar os dados

```powershell
git clone https://github.com/almeidasantosdev/bi-vendas-ecommerce-olist.git
cd bi-vendas-ecommerce-olist
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m etl.run_pipeline
```

Os arquivos `.parquet` já vêm no repositório em `data/processed/`. Rodar o pipeline
gera também os `.csv`.

## 2. Importar (Power Query)

1. Abra o Power BI Desktop > **Transformar dados**.
2. Crie o parâmetro `PastaDados` (Gerenciar parâmetros > Novo) apontando para a pasta
   `data\processed\` do repositório, terminando com `\`.
3. Para cada tabela, crie uma **Consulta Nula**, abra o **Editor Avançado** e cole o
   bloco correspondente de [`power_query.m`](power_query.m). Dê à consulta o mesmo
   nome do comentário (`fato_vendas`, `dim_calendario`, ...).
4. **Fechar e aplicar**.

## 3. Modelo

Siga [`modelo.md`](modelo.md): crie os 4 relacionamentos, marque `dim_calendario`
como tabela de datas e ajuste a classificação das colunas de mês.

## 4. Medidas

1. **Inserir dados** > crie uma tabela vazia chamada `Medidas`.
2. Crie cada medida de [`medidas.dax`](medidas.dax) nessa tabela.
3. Crie o parâmetro **Top N** (Modelagem > Novo parâmetro > Intervalo numérico, de 5
   a 20, incremento 1, padrão 10).
4. Formatos: `Receita`, `Frete`, `Ticket Médio` em moeda (R$); medidas `%` em
   porcentagem com 1 casa; `Nota Média` e `Dias Médios de Entrega` com 1 ou 2 casas.

## 5. Tema

Exibir > Temas > **Procurar temas** > selecione [`tema_portfolio.json`](tema_portfolio.json).
Tamanho da página: 16:9 (1280 x 720).

## 6. Páginas e visuais

A imagem [`docs/img/00_dashboard_mockup.png`](../docs/img/00_dashboard_mockup.png)
mostra o layout de referência da página 1.

### Página 1: Visão Geral

| Visual | Campos |
|---|---|
| 5 Cartões (ou cartão novo) | `Receita`, `Pedidos`, `Ticket Médio`, `% Entregas no Prazo`, `Nota Média`. Subtítulo do cartão de receita: `Variação YoY (texto)` |
| Gráfico de linhas e colunas | Eixo: `dim_calendario[mes_ano]`; colunas: `Pedidos`; linha: `Receita` e `Receita Média Móvel 3M` |
| Mapa preenchido (ou mapa de formas) | Local: `dim_cliente[uf]`; saturação de cor: `Receita` |
| Barras horizontais | Eixo: `dim_produto[categoria]`; valor: `Receita Top N Categorias`; dica de ferramenta: `% Participação` |
| Colunas | Eixo: `dim_cliente[regiao]`; valor: `Dias Médios de Entrega` |

Segmentações (slicers): `dim_calendario[ano]`, `dim_calendario[trimestre]`,
`dim_cliente[regiao]`, `fato_vendas[tipo_pagamento]` e o parâmetro `Top N`.

### Página 2: Produtos e Vendedores

- Matriz: linhas `dim_produto[categoria]`; valores `Receita`, `% Participação`,
  `Ranking Categoria`, `Itens Vendidos`, `Ticket Médio`, `Receita YoY %` com
  formatação condicional (ícones ou `Cor Variação`).
- Barras: Top 10 vendedores (`dim_vendedor[id_vendedor]` com filtro Top N = 10 por
  `Receita`) e `dim_vendedor[uf]` como legenda.
- Gráfico de dispersão: `Ticket Médio` x `Itens Vendidos` por categoria.

### Página 3: Tendência e Sazonalidade

- Linhas: `Receita` e `Receita Ano Anterior` por `mes_abrev` (legenda: ano).
- Colunas: `Receita MoM %` por `mes_ano`, com cor condicional positivo/negativo.
- Área: `Receita Acumulada` e `Receita YTD`.
- Colunas: `Pedidos` por `dim_calendario[dia_semana]` (classificar por `dia_semana_num`).

### Página 4: Logística e Satisfação

- Colunas: `Dias Médios de Entrega` e `% Entregas no Prazo` por `dim_cliente[regiao]`.
- Barras: `Nota Média` por `fato_vendas[entregue_no_prazo]` (renomeie 0/1 para
  "Atrasado"/"No prazo" com uma coluna condicional).
- Cartões: `% Frete sobre Receita`, `% Cancelamento`, `% Clientes Recorrentes`.
- Rosca: `Pedidos` por `fato_vendas[tipo_pagamento]`.

## 7. Conferir os números

Com o filtro de ano vazio, os valores devem bater com os do Python e do SQL:

| Medida | Valor esperado |
|---|---|
| Receita | R$ 13.494.400,74 |
| Pedidos | 98.199 |
| Ticket Médio | R$ 137,42 |
| % Entregas no Prazo | 93,2% |
| Nota Média | 4,12 |

## 8. Prints e publicação

1. Salve o arquivo como `powerbi/painel_vendas_olist.pbix` (opcional versionar; o
   arquivo tem cerca de 20 a 40 MB).
2. Tire um print de cada página (Arquivo > Exportar > PDF, ou Win + Shift + S) e
   salve em [`powerbi/prints/`](prints/) com os nomes
   `01_visao_geral.png`, `02_produtos_vendedores.png`, `03_tendencia.png`,
   `04_logistica.png`.
3. No `README.md`, troque a imagem do mockup pelos prints reais.
