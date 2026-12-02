# Painel de Vendas E-commerce Brasil: ETL em Python + Modelo Estrela + Power BI

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-ETL-150458?logo=pandas&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-DAX%20%7C%20Power%20Query-F2C811?logo=powerbi&logoColor=black)
![SQL](https://img.shields.io/badge/SQL-PostgreSQL%20%7C%20SQLite-4169E1?logo=postgresql&logoColor=white)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

Projeto de Business Intelligence de ponta a ponta com **dados públicos e reais** de um
marketplace brasileiro (Olist, cerca de 100 mil pedidos de 2016 a 2018): extração, limpeza
e modelagem dimensional em Python, carga em banco SQL e kit completo para o relatório
no Power BI (Power Query, medidas DAX, tema e guia de montagem).

![Mockup do painel](docs/img/00_dashboard_mockup.png)

> As imagens deste README foram **geradas em Python (matplotlib) a partir dos dados
> processados pelo próprio projeto**, no layout planejado para o relatório. Os prints
> do relatório no Power BI Desktop ficam em [`powerbi/prints/`](powerbi/prints/).

## O problema

A área comercial de um e-commerce precisa responder, num único painel:

- Quanto vendemos, para quantos clientes e com qual ticket médio? Estamos crescendo?
- Quais categorias e estados concentram a receita?
- A entrega está no prazo? O atraso afeta a satisfação do cliente?
- Onde o frete pesa mais?

## Stack

| Etapa | Ferramenta |
|---|---|
| Extração e transformação | Python 3, pandas, pyarrow |
| Qualidade de dados | checagens próprias em Python (chaves, integridade referencial, regras de negócio) |
| Armazenamento | Parquet/CSV e banco SQL via SQLAlchemy (SQLite por padrão; PostgreSQL e SQL Server por `DATABASE_URL`) |
| Visualização | Power BI (Power Query M, DAX, tema JSON) e matplotlib para as imagens do README |

## Arquitetura

```mermaid
flowchart LR
    A[(CSVs públicos<br/>Olist no GitHub)] -->|extract.py| B[data/raw]
    B -->|transform.py<br/>limpeza + padronização| C[Modelo estrela<br/>fato + 4 dimensões]
    C -->|quality.py<br/>14 checagens| D{Qualidade OK?}
    D -- não --> X[Interrompe a carga]
    D -- sim --> E[Parquet / CSV<br/>data/processed]
    D -- sim --> F[(SQLite / PostgreSQL<br/>/ SQL Server)]
    E -->|Power Query| G[Power BI<br/>DAX + tema]
    E -->|matplotlib| H[docs/img]
```

## Modelo de dados

Esquema estrela com grão de **1 linha por item de pedido**. Detalhes, relacionamentos e
decisões de modelagem em [`powerbi/modelo.md`](powerbi/modelo.md).

```mermaid
erDiagram
    dim_calendario ||--o{ fato_vendas : sk_data
    dim_cliente    ||--o{ fato_vendas : sk_cliente
    dim_produto    ||--o{ fato_vendas : sk_produto
    dim_vendedor   ||--o{ fato_vendas : sk_vendedor
```

| Tabela | Linhas |
|---|---|
| fato_vendas | 112.650 |
| dim_cliente | 96.096 |
| dim_produto | 32.951 |
| dim_vendedor | 3.095 |
| dim_calendario | 1.096 |

## Principais resultados

Números calculados pelo pipeline sobre as vendas válidas (sem pedidos cancelados ou
indisponíveis). Receita = valor dos produtos, sem frete.

![KPIs](docs/img/01_kpis.png)

- **R$ 13,49 milhões** em receita de produtos, **98.199 pedidos** de **94.983 clientes**,
  ticket médio de **R$ 137,42**. Frete somou mais R$ 2,25 milhões.
- **Crescimento de 138%**: de janeiro a agosto de 2018 a receita foi de R$ 7,34 mi,
  contra R$ 3,08 mi no mesmo período de 2017.
- **Black Friday**: novembro de 2017 foi o melhor mês da base (R$ 1,00 mi e 7.421
  pedidos), 52% acima de outubro. Só o dia 24/11/2017 teve 1.166 pedidos, o maior dia
  do período.

![Tendência mensal](docs/img/02_tendencia_mensal.png)

- **Concentração em poucas categorias**: das 74 categorias, as 10 maiores fazem 62,4% da
  receita. Lideram Beleza e Saúde (9,3%), Relógios e Presentes (8,9%) e Cama, Mesa e
  Banho (7,7%).

![Top categorias](docs/img/03_top_categorias.png)

- **Sudeste concentra 65,4% da receita**, só São Paulo responde por 38,3%. O Nordeste
  representa 11,4%.

![Mapa por UF](docs/img/04_mapa_receita_uf.png)

- **Logística regional**: o pedido chega em 10,3 dias, em média, no Sudeste e em 22,1 dias
  no Norte. No Nordeste o frete equivale a 21,8% do valor dos produtos (15,2% no Sudeste)
  e só 87,3% das entregas chegam no prazo, o pior índice entre as regiões.
- **Atraso derruba a satisfação**: pedidos entregues no prazo têm nota média 4,29;
  atrasados, **2,27**. No geral, 93,2% das entregas chegam no prazo e a nota média é 4,12.

![Entrega e avaliação](docs/img/05_entrega_e_avaliacao.png)

- **Pouca recompra**: só 3,0% dos clientes fizeram mais de um pedido no período, o que
  aponta espaço para ações de retenção.
- **Pagamento**: cartão de crédito em 75,5% dos pedidos e boleto em 19,9%.

## Como executar

Requisitos: Python 3.11 ou superior.

```bash
git clone https://github.com/almeidasantosdev/bi-vendas-ecommerce-olist.git
cd bi-vendas-ecommerce-olist
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m etl.run_pipeline       # baixa os dados, transforma, valida e carrega
python graficos/gerar_graficos.py  # gera as imagens em docs/img
```

O pipeline leva menos de 10 segundos, baixa cerca de 64 MB de CSVs para `data/raw/` e
grava o resultado em `data/processed/` (Parquet, CSV e um banco SQLite). Para carregar
em PostgreSQL ou SQL Server:

```bash
export DATABASE_URL="postgresql+psycopg://usuario:senha@localhost:5432/olist"
python -m etl.run_pipeline       # cria o schema "dw" com as 5 tabelas
```

O relatório de qualidade da última execução fica em
[`docs/relatorio_qualidade.md`](docs/relatorio_qualidade.md).

## Power BI

O arquivo `.pbix` é montado no Power BI Desktop seguindo o
[guia passo a passo](powerbi/GUIA.md). A pasta [`powerbi/`](powerbi/) traz:

- [`power_query.m`](powerbi/power_query.m): importação e tipagem das tabelas (Parquet ou CSV).
- [`medidas.dax`](powerbi/medidas.dax): 34 medidas, incluindo receita, ticket médio,
  YoY, MoM, YTD, total acumulado, média móvel de 3 meses, % de participação, ranking,
  Top N dinâmico, nota média e % de entregas no prazo calculadas no nível do pedido.
- [`tema_portfolio.json`](powerbi/tema_portfolio.json): tema de cores do relatório.
- [`modelo.md`](powerbi/modelo.md): relacionamentos e configurações do modelo.

## Estrutura de pastas

```
bi-vendas-ecommerce-olist/
├── etl/
│   ├── config.py           # caminhos, URL da fonte e mapeamentos
│   ├── extract.py          # download e leitura dos CSVs
│   ├── transform.py        # limpeza e montagem do modelo estrela
│   ├── quality.py          # checagens de qualidade de dados
│   ├── load.py             # exportação Parquet/CSV e carga em SQL
│   └── run_pipeline.py     # orquestra as etapas
├── data/
│   ├── raw/                # CSVs originais (baixados, fora do Git)
│   └── processed/          # modelo estrela em Parquet (versionado)
├── graficos/
│   └── gerar_graficos.py   # imagens estilo painel para o README
├── powerbi/
│   ├── GUIA.md             # passo a passo do relatório
│   ├── modelo.md           # modelo de dados e relacionamentos
│   ├── power_query.m
│   ├── medidas.dax
│   ├── tema_portfolio.json
│   └── prints/             # prints do relatório no Power BI
├── docs/
│   ├── img/                # imagens geradas
│   ├── dicionario_dados.md
│   └── relatorio_qualidade.md
├── requirements.txt
└── LICENSE
```

## Fonte dos dados

[Olist, work-at-olist-data](https://github.com/olist/work-at-olist-data): base pública
de pedidos de e-commerce publicada pelo próprio Olist, com dados reais anonimizados de
2016 a 2018. Licença **MIT**. O pipeline baixa os arquivos de um commit fixo
(`d9e4980`) para que os resultados sejam reproduzíveis. A mesma base também está no
[Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) sob licença
CC BY-NC-SA 4.0. Não há dados pessoais identificáveis: clientes e vendedores aparecem
apenas por códigos.

Observações sobre a base: 2016 e setembro de 2018 têm poucos pedidos, por isso os
gráficos de tendência usam janeiro de 2017 a agosto de 2018. 775 pedidos da base não
têm itens e ficam fora da fato.

## Projetos relacionados

Este repositório faz parte de um portfólio de dados:

- **[bi-vendas-ecommerce-olist](https://github.com/almeidasantosdev/bi-vendas-ecommerce-olist)**: ETL em Python, modelo estrela e Power BI (este repositório).
- **[sql-analise-vendas-ecommerce](https://github.com/almeidasantosdev/sql-analise-vendas-ecommerce)**: o mesmo modelo construído e analisado em SQL, com versões em T-SQL (SQL Server) e PostgreSQL.
- **[protheus-faturamento-sql](https://github.com/almeidasantosdev/protheus-faturamento-sql)**: relatórios de faturamento em T-SQL sobre tabelas no padrão do ERP TOTVS Protheus (dados fictícios).

## Autor

**Kleidson Almeida Santos**
[LinkedIn](https://www.linkedin.com/in/almeidasantosdev) · [GitHub](https://github.com/almeidasantosdev)

Licença [MIT](LICENSE).
