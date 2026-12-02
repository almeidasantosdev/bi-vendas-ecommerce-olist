"""Checagens de qualidade de dados do modelo estrela.

Cada checagem devolve (nome, passou, detalhe). Se alguma checagem crítica falhar,
o pipeline é interrompido antes da carga.
"""
import pandas as pd


def checar(modelo: dict[str, pd.DataFrame]) -> list[tuple[str, bool, str]]:
    f = modelo["fato_vendas"]
    r = []

    def add(nome, ok, detalhe=""):
        r.append((nome, bool(ok), detalhe))

    # Chaves primárias únicas e não nulas nas dimensões
    for dim, pk in [("dim_cliente", "sk_cliente"), ("dim_produto", "sk_produto"),
                    ("dim_vendedor", "sk_vendedor"), ("dim_calendario", "sk_data")]:
        d = modelo[dim]
        add(f"{dim}.{pk} único e não nulo", d[pk].is_unique and d[pk].notna().all(),
            f"{len(d):,} linhas".replace(",", "."))

    # Granularidade do fato: 1 linha por item de pedido
    dup = f.duplicated(["id_pedido", "item_pedido"]).sum()
    add("fato_vendas: 1 linha por (pedido, item)", dup == 0, f"{dup} duplicadas")

    # Integridade referencial (nenhuma chave órfã)
    for fk, dim in [("sk_cliente", "dim_cliente"), ("sk_produto", "dim_produto"),
                    ("sk_vendedor", "dim_vendedor"), ("sk_data", "dim_calendario")]:
        orfas = (~f[fk].isin(modelo[dim][fk])).sum()
        add(f"fato_vendas.{fk} existe em {dim}", orfas == 0, f"{orfas} órfãs")

    # Regras de negócio
    add("valor_produto > 0", (f["valor_produto"] > 0).all(),
        f"mín. R$ {f['valor_produto'].min():.2f}")
    add("valor_frete >= 0", (f["valor_frete"] >= 0).all(),
        f"mín. R$ {f['valor_frete'].min():.2f}")
    add("valor_total = produto + frete",
        ((f["valor_total"] - f["valor_produto"] - f["valor_frete"]).abs() < 0.011).all())
    notas = f["nota_avaliacao"].dropna()
    add("nota_avaliacao entre 1 e 5", notas.between(1, 5).all(),
        f"{f['nota_avaliacao'].isna().sum()} itens sem avaliação")
    neg = (f["dias_entrega"].dropna() < 0).sum()
    add("dias_entrega não negativo", neg == 0, f"{neg} negativos")
    return r


def relatorio_markdown(resultados, log_limpeza, contagens) -> str:
    linhas = ["# Relatório de qualidade de dados", "",
              "Gerado automaticamente por `python -m etl.run_pipeline`.", "",
              "## Checagens", "", "| Checagem | Resultado | Detalhe |", "|---|---|---|"]
    for nome, ok, det in resultados:
        linhas.append(f"| {nome} | {'✅ OK' if ok else '❌ FALHOU'} | {det} |")
    linhas += ["", "## Tratamentos aplicados na limpeza", ""]
    linhas += [f"- {item}" for item in log_limpeza]
    linhas += ["", "## Volume final do modelo", "", "| Tabela | Linhas |", "|---|---|"]
    for tabela, n in contagens.items():
        linhas.append(f"| {tabela} | {n:,} |".replace(",", "."))
    return "\n".join(linhas) + "\n"
