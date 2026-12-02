"""Carga: exporta o modelo em Parquet/CSV e carrega em um banco SQL.

Por padrão carrega em SQLite (arquivo local). Para PostgreSQL ou SQL Server,
defina a variável de ambiente DATABASE_URL, por exemplo:
  postgresql+psycopg://usuario:senha@localhost:5432/olist
  mssql+pyodbc://usuario:senha@servidor/olist?driver=ODBC+Driver+18+for+SQL+Server
"""
import os

import pandas as pd
from sqlalchemy import create_engine

from etl.config import DIR_PROCESSED


def exportar_arquivos(modelo: dict[str, pd.DataFrame]) -> None:
    DIR_PROCESSED.mkdir(parents=True, exist_ok=True)
    for nome, df in modelo.items():
        df.to_parquet(DIR_PROCESSED / f"{nome}.parquet", index=False)
        # CSV com ';' e vírgula decimal = abre direto no Excel/Power BI em pt-BR
        df.to_csv(DIR_PROCESSED / f"{nome}.csv", index=False, sep=";",
                  decimal=",", encoding="utf-8-sig")
        print(f"  [export] {nome}: {len(df):,} linhas".replace(",", "."))


def carregar_banco(modelo: dict[str, pd.DataFrame]) -> str:
    url = os.environ.get("DATABASE_URL",
                         f"sqlite:///{DIR_PROCESSED / 'dw_olist.sqlite'}")
    engine = create_engine(url)
    schema = None if url.startswith("sqlite") else os.environ.get("DB_SCHEMA", "dw")
    if schema and engine.dialect.name == "postgresql":
        with engine.begin() as con:
            con.exec_driver_sql(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    # Dimensões primeiro, fato por último
    for nome in ["dim_calendario", "dim_cliente", "dim_produto", "dim_vendedor",
                 "fato_vendas"]:
        modelo[nome].to_sql(nome, engine, schema=schema, if_exists="replace",
                            index=False, chunksize=5000)
    destino = url.split("@")[-1] if "@" in url else url
    print(f"  [carga] {len(modelo)} tabelas carregadas em {destino}"
          + (f" (schema {schema})" if schema else ""))
    return destino
