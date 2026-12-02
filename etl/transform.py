"""Transformação: limpeza, padronização e montagem do modelo estrela."""
import unicodedata

import numpy as np
import pandas as pd

from etl.config import PAGAMENTO_PT, STATUS_INVALIDOS, STATUS_PT, UF_REGIAO

MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
         "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
MESES_LONGOS = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho",
                "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
DIAS_SEMANA = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]


# ---------------------------------------------------------------- utilitários
def remover_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto)
                   if not unicodedata.combining(c))


def normalizar_texto(serie: pd.Series) -> pd.Series:
    """Remove espaços extras, acentos e padroniza em 'Título' (ex.: 'sao paulo' -> 'Sao Paulo')."""
    return (serie.fillna("").str.strip().str.replace(r"\s+", " ", regex=True)
            .map(remover_acentos).str.title().replace("", pd.NA))


def para_data(df: pd.DataFrame, colunas: list[str]) -> pd.DataFrame:
    for c in colunas:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    return df


def para_numero(df: pd.DataFrame, colunas: list[str]) -> pd.DataFrame:
    for c in colunas:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


# ---------------------------------------------------------------- limpeza
def limpar(dfs: dict[str, pd.DataFrame], log: list[str]) -> dict[str, pd.DataFrame]:
    out = {}
    for nome, df in dfs.items():
        antes = len(df)
        df = df.drop_duplicates()
        log.append(f"{nome}: {antes - len(df)} linhas totalmente duplicadas removidas")
        out[nome] = df

    pedidos = para_data(out["pedidos"].copy(), [
        "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date"])
    out["pedidos"] = pedidos

    itens = para_numero(out["itens"].copy(), ["order_item_id", "price", "freight_value"])
    itens["order_item_id"] = itens["order_item_id"].astype("int64")
    out["itens"] = itens

    pag = para_numero(out["pagamentos"].copy(),
                      ["payment_sequential", "payment_installments", "payment_value"])
    out["pagamentos"] = pag

    av = out["avaliacoes"].copy()
    av = para_numero(av, ["review_score"])
    av = para_data(av, ["review_creation_date"])
    # Um pedido pode ter mais de uma avaliação: mantemos a mais recente.
    antes = len(av)
    av = (av.sort_values("review_creation_date")
            .drop_duplicates("order_id", keep="last"))
    log.append(f"avaliacoes: {antes - len(av)} avaliações extras do mesmo pedido descartadas "
               "(mantida a mais recente)")
    out["avaliacoes"] = av

    prod = out["produtos"].copy()
    nulos_cat = prod["product_category_name"].isna().sum()
    prod["product_category_name"] = prod["product_category_name"].fillna("sem_categoria")
    log.append(f"produtos: {nulos_cat} produtos sem categoria -> 'Sem Categoria'")
    prod = para_numero(prod, ["product_weight_g", "product_length_cm",
                              "product_height_cm", "product_width_cm", "product_photos_qty"])
    out["produtos"] = prod

    cli = out["clientes"].copy()
    antes_cid = cli["customer_city"].str.strip().str.lower().nunique()
    cli["customer_city"] = normalizar_texto(cli["customer_city"])
    log.append(f"clientes: nomes de cidade padronizados (sem acento, formato Título): "
               f"{antes_cid} -> {cli['customer_city'].nunique()} grafias distintas")
    cli["customer_state"] = cli["customer_state"].str.strip().str.upper()
    out["clientes"] = cli

    vend = out["vendedores"].copy()
    antes_cid = vend["seller_city"].str.strip().str.lower().nunique()
    vend["seller_city"] = normalizar_texto(vend["seller_city"])
    log.append(f"vendedores: nomes de cidade padronizados: "
               f"{antes_cid} -> {vend['seller_city'].nunique()} grafias distintas")
    vend["seller_state"] = vend["seller_state"].str.strip().str.upper()
    out["vendedores"] = vend
    return out


# ---------------------------------------------------------------- dimensões
def dim_calendario(inicio: str, fim: str) -> pd.DataFrame:
    datas = pd.date_range(inicio, fim, freq="D")
    cal = pd.DataFrame({"data": datas})
    cal["sk_data"] = cal["data"].dt.strftime("%Y%m%d").astype(int)
    cal["ano"] = cal["data"].dt.year
    cal["trimestre"] = "T" + cal["data"].dt.quarter.astype(str)
    cal["mes_num"] = cal["data"].dt.month
    cal["mes_nome"] = cal["mes_num"].map(lambda m: MESES_LONGOS[m - 1])
    cal["mes_abrev"] = cal["mes_num"].map(lambda m: MESES[m - 1])
    cal["ano_mes"] = cal["data"].dt.strftime("%Y-%m")
    cal["mes_ano"] = cal["mes_abrev"] + "/" + cal["ano"].astype(str)
    cal["ano_mes_num"] = cal["ano"] * 100 + cal["mes_num"]
    cal["dia"] = cal["data"].dt.day
    cal["dia_semana_num"] = cal["data"].dt.dayofweek + 1  # 1 = segunda
    cal["dia_semana"] = cal["data"].dt.dayofweek.map(lambda d: DIAS_SEMANA[d])
    cal["fim_de_semana"] = cal["dia_semana_num"] >= 6
    cal["data"] = cal["data"].dt.date
    return cal[["sk_data", "data", "ano", "trimestre", "mes_num", "mes_nome", "mes_abrev",
                "ano_mes", "mes_ano", "ano_mes_num", "dia", "dia_semana_num",
                "dia_semana", "fim_de_semana"]]


def dim_cliente(cli: pd.DataFrame) -> pd.DataFrame:
    # customer_id muda a cada pedido; customer_unique_id identifica a pessoa.
    d = (cli.sort_values("customer_id")
            .drop_duplicates("customer_unique_id", keep="last")
            .rename(columns={"customer_unique_id": "id_cliente",
                             "customer_city": "cidade", "customer_state": "uf",
                             "customer_zip_code_prefix": "cep_prefixo"}))
    d["regiao"] = d["uf"].map(UF_REGIAO)
    d = d[["id_cliente", "cep_prefixo", "cidade", "uf", "regiao"]].reset_index(drop=True)
    d.insert(0, "sk_cliente", np.arange(1, len(d) + 1))
    return d


def dim_produto(prod: pd.DataFrame) -> pd.DataFrame:
    d = prod.rename(columns={"product_id": "id_produto",
                             "product_category_name": "categoria_original",
                             "product_weight_g": "peso_g",
                             "product_photos_qty": "qtd_fotos"})
    d["categoria"] = normalizar_texto(d["categoria_original"].str.replace("_", " "))
    d["volume_cm3"] = (d["product_length_cm"] * d["product_height_cm"]
                       * d["product_width_cm"])
    d = d[["id_produto", "categoria", "categoria_original", "peso_g",
           "volume_cm3", "qtd_fotos"]].reset_index(drop=True)
    d.insert(0, "sk_produto", np.arange(1, len(d) + 1))
    return d


def dim_vendedor(vend: pd.DataFrame) -> pd.DataFrame:
    d = vend.rename(columns={"seller_id": "id_vendedor", "seller_city": "cidade",
                             "seller_state": "uf",
                             "seller_zip_code_prefix": "cep_prefixo"})
    d["regiao"] = d["uf"].map(UF_REGIAO)
    d = d[["id_vendedor", "cep_prefixo", "cidade", "uf", "regiao"]].reset_index(drop=True)
    d.insert(0, "sk_vendedor", np.arange(1, len(d) + 1))
    return d


# ---------------------------------------------------------------- fato
def fato_vendas(c: dict[str, pd.DataFrame], dims: dict[str, pd.DataFrame]) -> pd.DataFrame:
    ped = c["pedidos"].merge(c["clientes"][["customer_id", "customer_unique_id"]],
                             on="customer_id", how="left")

    # Forma de pagamento principal = a de maior valor no pedido.
    pag = c["pagamentos"]
    pag_principal = (pag.sort_values("payment_value", ascending=False)
                        .drop_duplicates("order_id")[["order_id", "payment_type"]])
    parcelas = pag.groupby("order_id", as_index=False)["payment_installments"].max()

    f = (c["itens"]
         .merge(ped, on="order_id", how="inner")
         .merge(pag_principal, on="order_id", how="left")
         .merge(parcelas, on="order_id", how="left")
         .merge(c["avaliacoes"][["order_id", "review_score"]], on="order_id", how="left"))

    f = (f.merge(dims["dim_cliente"][["sk_cliente", "id_cliente"]],
                 left_on="customer_unique_id", right_on="id_cliente", how="left")
          .merge(dims["dim_produto"][["sk_produto", "id_produto"]],
                 left_on="product_id", right_on="id_produto", how="left")
          .merge(dims["dim_vendedor"][["sk_vendedor", "id_vendedor"]],
                 left_on="seller_id", right_on="id_vendedor", how="left"))

    compra = f["order_purchase_timestamp"]
    entrega = f["order_delivered_customer_date"]
    previsto = f["order_estimated_delivery_date"]

    fato = pd.DataFrame({
        "id_pedido": f["order_id"],
        "item_pedido": f["order_item_id"],
        "sk_data": compra.dt.strftime("%Y%m%d").astype(int),
        "sk_cliente": f["sk_cliente"],
        "sk_produto": f["sk_produto"],
        "sk_vendedor": f["sk_vendedor"],
        "status_pedido": f["order_status"].map(STATUS_PT).fillna(f["order_status"]),
        "venda_valida": (~f["order_status"].isin(STATUS_INVALIDOS)).astype(int),
        "tipo_pagamento": f["payment_type"].map(PAGAMENTO_PT).fillna("Não informado"),
        "parcelas": f["payment_installments"].fillna(0).astype(int),
        "valor_produto": f["price"].round(2),
        "valor_frete": f["freight_value"].round(2),
        "valor_total": (f["price"] + f["freight_value"]).round(2),
        "dias_entrega": (entrega - compra).dt.days,
        "entregue_no_prazo": np.where(entrega.isna(), np.nan,
                                      (entrega.dt.normalize() <= previsto).astype(float)),
        "nota_avaliacao": f["review_score"],
    })
    fato["dias_entrega"] = fato["dias_entrega"].astype("Int64")
    fato["entregue_no_prazo"] = fato["entregue_no_prazo"].astype("Int64")
    fato["nota_avaliacao"] = fato["nota_avaliacao"].astype("Int64")
    return fato.sort_values(["sk_data", "id_pedido", "item_pedido"]).reset_index(drop=True)


def montar_modelo(c: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    dims = {
        "dim_cliente": dim_cliente(c["clientes"]),
        "dim_produto": dim_produto(c["produtos"]),
        "dim_vendedor": dim_vendedor(c["vendedores"]),
    }
    fato = fato_vendas(c, dims)
    data_min = pd.Timestamp(str(fato["sk_data"].min())).replace(month=1, day=1)
    data_max = pd.Timestamp(str(fato["sk_data"].max())).replace(month=12, day=31)
    dims["dim_calendario"] = dim_calendario(data_min, data_max)
    return {**dims, "fato_vendas": fato}
