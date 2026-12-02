"""Gera as imagens do README (estilo painel de BI) a partir dos dados processados.

As imagens são geradas em Python (matplotlib) com os mesmos dados do modelo
estrela usado no Power BI. Os prints do relatório no Power BI Desktop ficam em
powerbi/prints/.

Uso:  python graficos/gerar_graficos.py   (depois de rodar o pipeline de ETL)
"""
import logging
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mtick  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

# Sem "Segoe UI" (fonte do Windows) o matplotlib usa Lato ou DejaVu Sans sem avisar.
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "data" / "processed"
SAIDA = RAIZ / "docs" / "img"
SAIDA.mkdir(parents=True, exist_ok=True)

# Paleta e fundo inspirados no tema padrão do Power BI
AZUL, AZUL_ESCURO, LARANJA, ROXO, ROSA, AMARELO = (
    "#118DFF", "#12239E", "#E66C37", "#6B007B", "#E044A7", "#D9B300")
CINZA_FUNDO, CINZA_TEXTO, CINZA_GRADE = "#F3F2F1", "#605E5C", "#E1DFDD"
COR_REGIAO = {"Sudeste": AZUL, "Sul": AZUL_ESCURO, "Nordeste": LARANJA,
              "Centro-Oeste": ROXO, "Norte": ROSA}
RODAPE = ("Gerado em Python (matplotlib) a partir dos dados do projeto • "
          "Fonte: Olist, dados públicos de e-commerce (2016–2018)")

plt.rcParams.update({
    "font.family": ["Segoe UI", "Lato", "DejaVu Sans"],
    "axes.edgecolor": CINZA_GRADE, "axes.labelcolor": CINZA_TEXTO,
    "xtick.color": CINZA_TEXTO, "ytick.color": CINZA_TEXTO,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 13, "axes.titlelocation": "left",
})


# ------------------------------------------------------------------ formatação
def brl(v: float, casas: int = 0) -> str:
    s = f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def brl_curto(v: float) -> str:
    if abs(v) >= 1e6:
        return f"R$ {v / 1e6:.2f} mi".replace(".", ",")
    if abs(v) >= 1e3:
        return f"R$ {v / 1e3:.0f} mil"
    return brl(v)


def num(v: float, casas: int = 0) -> str:
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(v: float, casas: int = 1) -> str:
    return f"{v * 100:.{casas}f}%".replace(".", ",")


# ------------------------------------------------------------------ dados
def carregar() -> dict:
    f = pd.read_parquet(DADOS / "fato_vendas.parquet")
    cal = pd.read_parquet(DADOS / "dim_calendario.parquet")
    cli = pd.read_parquet(DADOS / "dim_cliente.parquet")
    prod = pd.read_parquet(DADOS / "dim_produto.parquet")
    f = (f.merge(cal[["sk_data", "ano", "mes_num", "ano_mes", "mes_ano"]], on="sk_data")
          .merge(cli[["sk_cliente", "uf", "regiao"]], on="sk_cliente")
          .merge(prod[["sk_produto", "categoria"]], on="sk_produto"))
    v = f[f["venda_valida"] == 1]
    pedidos = f.drop_duplicates("id_pedido")
    pedidos_validos = v.drop_duplicates("id_pedido")

    # Meses completos (2016 e set/2018 têm poucos pedidos na base pública)
    mensal = (v[(v["ano_mes"] >= "2017-01") & (v["ano_mes"] <= "2018-08")]
              .groupby(["ano_mes", "mes_ano"], as_index=False)
              .agg(receita=("valor_produto", "sum"), pedidos=("id_pedido", "nunique")))

    jan_ago = v[v["mes_num"] <= 8].groupby("ano")["valor_produto"].sum()
    entregues = pedidos_validos.dropna(subset=["dias_entrega"])
    k = {
        "receita": v["valor_produto"].sum(),
        "frete": v["valor_frete"].sum(),
        "pedidos": v["id_pedido"].nunique(),
        "clientes": v["sk_cliente"].nunique(),
        "ticket": v["valor_produto"].sum() / v["id_pedido"].nunique(),
        "nota": pedidos_validos["nota_avaliacao"].mean(),
        "no_prazo": entregues["entregue_no_prazo"].mean(),
        "dias": entregues["dias_entrega"].mean(),
        "yoy_jan_ago": jan_ago[2018] / jan_ago[2017] - 1,
        "cancelados": f.loc[f["venda_valida"] == 0, "id_pedido"].nunique(),
    }
    cat = v.groupby("categoria")["valor_produto"].sum().sort_values(ascending=False)
    uf = (v.groupby(["uf", "regiao"], as_index=False)["valor_produto"].sum()
            .sort_values("valor_produto", ascending=False))
    regiao = (pedidos_validos.dropna(subset=["dias_entrega"]).groupby("regiao")
              .agg(dias=("dias_entrega", "mean"), no_prazo=("entregue_no_prazo", "mean")))
    frete_reg = v.groupby("regiao").apply(
        lambda x: x["valor_frete"].sum() / x["valor_produto"].sum(), include_groups=False)
    regiao["frete_pct"] = frete_reg
    nota_prazo = pedidos.dropna(subset=["entregue_no_prazo"]).groupby(
        "entregue_no_prazo")["nota_avaliacao"].mean()
    pagamento = pedidos_validos["tipo_pagamento"].value_counts(normalize=True)
    return dict(k=k, mensal=mensal, cat=cat, uf=uf, regiao=regiao,
                nota_prazo=nota_prazo, pagamento=pagamento)


# ------------------------------------------------------------------ componentes
def cartao(ax, titulo, valor, sub=None, cor=AZUL):
    ax.set_axis_off()
    ax.add_patch(FancyBboxPatch((0.02, 0.06), 0.96, 0.88, boxstyle="round,pad=0,rounding_size=0.04",
                                transform=ax.transAxes, facecolor="white", edgecolor=CINZA_GRADE))
    ax.add_patch(plt.Rectangle((0.02, 0.06), 0.018, 0.88, transform=ax.transAxes,
                               color=cor, lw=0))
    ax.text(0.5, 0.60, valor, ha="center", va="center", fontsize=22, weight="bold",
            color="#252423", transform=ax.transAxes)
    ax.text(0.5, 0.30, titulo, ha="center", va="center", fontsize=10.5,
            color=CINZA_TEXTO, transform=ax.transAxes)
    if sub:
        ax.text(0.5, 0.14, sub, ha="center", va="center", fontsize=8.5,
                color=cor, transform=ax.transAxes)


def painel(ax, titulo):
    ax.set_facecolor("white")
    ax.set_title(titulo, pad=10, color="#252423")
    ax.grid(axis="y", color=CINZA_GRADE, lw=0.8)
    ax.set_axisbelow(True)


def kpis(axs, k):
    itens = [
        ("Receita de produtos", brl_curto(k["receita"]),
         f"+{pct(k['yoy_jan_ago'], 0)} jan–ago 2018 vs 2017", AZUL),
        ("Pedidos", num(k["pedidos"]), f"{num(k['clientes'])} clientes", AZUL_ESCURO),
        ("Ticket médio", brl(k["ticket"], 2), "receita ÷ pedidos", LARANJA),
        ("Entregas no prazo", pct(k["no_prazo"]), f"média de {num(k['dias'], 1)} dias", ROXO),
        ("Nota média", num(k["nota"], 2), "avaliação de 1 a 5", ROSA),
    ]
    for ax, (t, v, s, c) in zip(axs, itens):
        cartao(ax, t, v, s, c)


def tendencia(ax, mensal, compacto=False):
    painel(ax, "Receita e pedidos por mês")
    x = range(len(mensal))
    ax2 = ax.twinx()
    ax2.bar(x, mensal["pedidos"], color=AZUL, alpha=0.18, width=0.7, label="Pedidos")
    ax2.set_ylim(0, mensal["pedidos"].max() * 3)
    ax2.set_yticks([])
    for s in ax2.spines.values():
        s.set_visible(False)
    ax.set_zorder(ax2.get_zorder() + 1)
    ax.patch.set_visible(False)
    ax.plot(x, mensal["receita"], color=AZUL_ESCURO, lw=2.6, marker="o", ms=4,
            label="Receita")
    imax = mensal["receita"].idxmax()
    ax.annotate(f"Pico: {mensal.loc[imax, 'mes_ano']}\n{brl_curto(mensal.loc[imax, 'receita'])}",
                (imax, mensal.loc[imax, "receita"]), xytext=(-70, 8),
                textcoords="offset points", fontsize=9, color=LARANJA, weight="bold",
                arrowprops=dict(arrowstyle="-", color=LARANJA))
    passo = 2 if compacto else 1
    ax.set_xticks(list(x)[::passo])
    ax.set_xticklabels(mensal["mes_ano"].tolist()[::passo], rotation=45, ha="right",
                       fontsize=8)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: brl_curto(v)))
    ax.set_ylim(0, mensal["receita"].max() * 1.18)
    l1, n1 = ax.get_legend_handles_labels()
    l2, n2 = ax2.get_legend_handles_labels()
    ax.legend(l1 + l2, n1 + n2, loc="upper left", frameon=False, fontsize=9)


def top_categorias(ax, cat, n=10):
    painel(ax, f"Top {n} categorias por receita")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=CINZA_GRADE, lw=0.8)
    top = cat.head(n)[::-1]
    total = cat.sum()
    cores = [AZUL] * (n - 1) + [AZUL_ESCURO]
    ax.barh(top.index, top.values, color=cores, height=0.65)
    for i, val in enumerate(top.values):
        ax.text(val, i, f"  {brl_curto(val)} ({pct(val / total)})", va="center",
                fontsize=8.5, color=CINZA_TEXTO)
    ax.set_xlim(0, top.max() * 1.45)
    ax.xaxis.set_major_locator(mtick.MaxNLocator(4))
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: brl_curto(v)))
    ax.tick_params(axis="y", labelsize=9)


# Posições aproximadas dos estados num "mapa em grade" (tile map) do Brasil
GRADE_UF = {
    "RR": (0, 2), "AP": (0, 4),
    "AM": (1, 1), "PA": (1, 3), "MA": (1, 4), "CE": (1, 5), "RN": (1, 6),
    "AC": (2, 0), "RO": (2, 1), "MT": (2, 2), "TO": (2, 3), "PI": (2, 4),
    "PE": (2, 5), "PB": (2, 6),
    "MS": (3, 2), "GO": (3, 3), "DF": (3, 4), "BA": (3, 5), "AL": (3, 6),
    "PR": (4, 2), "SP": (4, 3), "MG": (4, 4), "ES": (4, 5), "SE": (4, 6),
    "SC": (5, 2), "RJ": (5, 4), "RS": (6, 2),
}


def mapa_uf(ax, uf):
    ax.set_title("Receita por estado (mapa em grade)", pad=10, color="#252423")
    ax.set_axis_off()
    total = uf["valor_produto"].sum()
    share = uf.set_index("uf")["valor_produto"] / total
    cmap = matplotlib.colormaps["Blues"]
    vmax = share.max() ** 0.5
    for sigla, (lin, col) in GRADE_UF.items():
        s = share.get(sigla, 0)
        cor = cmap(0.15 + 0.85 * (s ** 0.5) / vmax)
        ax.add_patch(FancyBboxPatch((col + 0.05, -lin + 0.05), 0.9, 0.9,
                                    boxstyle="round,pad=0,rounding_size=0.12",
                                    facecolor=cor, edgecolor="white"))
        claro = (s ** 0.5) / vmax > 0.45
        ax.text(col + 0.5, -lin + 0.62, sigla, ha="center", va="center", fontsize=10,
                weight="bold", color="white" if claro else "#252423")
        ax.text(col + 0.5, -lin + 0.32, pct(s), ha="center", va="center", fontsize=7.5,
                color="white" if claro else CINZA_TEXTO)
    ax.set_xlim(-0.1, 7.1)
    ax.set_ylim(-6.1, 1.1)
    ax.set_aspect("equal")


def entrega_regiao(ax, regiao, compacto=False):
    painel(ax, "Entrega por região do cliente")
    ordem = regiao.sort_values("dias").index
    r = regiao.loc[ordem]
    ax.bar(r.index, r["dias"], color=[COR_REGIAO[i] for i in r.index], width=0.6)
    for i, (d, p, fr) in enumerate(zip(r["dias"], r["no_prazo"], r["frete_pct"])):
        rotulo = (f"{num(d, 1)} d" if compacto else
                  f"{num(d, 1)} dias\n{pct(p, 0)} no prazo\nfrete {pct(fr, 0)}")
        ax.text(i, d + 0.4, rotulo, ha="center", fontsize=8, color=CINZA_TEXTO)
    ax.set_ylim(0, r["dias"].max() * 1.5)
    ax.set_ylabel("Dias médios até a entrega")
    ax.tick_params(axis="x", labelsize=8 if compacto else 9)
    if compacto:
        ax.set_ylim(0, r["dias"].max() * 1.2)
        ax.set_ylabel("Dias médios")
        ax.set_xticks(range(len(r)))
        ax.set_xticklabels([i.replace("Centro-Oeste", "C.-Oeste") for i in r.index])


def nota_por_prazo(ax, nota_prazo):
    painel(ax, "Nota média: no prazo x atrasado")
    rot = ["Entregue com atraso", "Entregue no prazo"]
    vals = [nota_prazo.get(0), nota_prazo.get(1)]
    ax.bar(rot, vals, color=[LARANJA, AZUL], width=0.55)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.08, num(v, 2), ha="center", fontsize=13, weight="bold",
                color="#252423")
    ax.set_ylim(0, 5.3)


def rodape(fig, y=0.012):
    fig.text(0.5, y, RODAPE, ha="center", fontsize=8.5, color=CINZA_TEXTO, style="italic")


# ------------------------------------------------------------------ imagens
def salvar(fig, nome):
    fig.savefig(SAIDA / nome, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"  [img] docs/img/{nome}")


def main():
    d = carregar()
    k = d["k"]

    fig, axs = plt.subplots(1, 5, figsize=(16, 2.6), facecolor=CINZA_FUNDO)
    kpis(axs, k)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.12, wspace=0.08)
    rodape(fig, 0.02)
    salvar(fig, "01_kpis.png")

    fig, ax = plt.subplots(figsize=(12, 5.5), facecolor=CINZA_FUNDO)
    tendencia(ax, d["mensal"])
    fig.subplots_adjust(left=0.08, right=0.97, top=0.9, bottom=0.2)
    rodape(fig)
    salvar(fig, "02_tendencia_mensal.png")

    fig, ax = plt.subplots(figsize=(11, 6), facecolor=CINZA_FUNDO)
    top_categorias(ax, d["cat"])
    fig.subplots_adjust(left=0.2, right=0.97, top=0.9, bottom=0.1)
    rodape(fig)
    salvar(fig, "03_top_categorias.png")

    fig, ax = plt.subplots(figsize=(8, 7.5), facecolor=CINZA_FUNDO)
    mapa_uf(ax, d["uf"])
    fig.subplots_adjust(left=0.02, right=0.98, top=0.92, bottom=0.06)
    rodape(fig)
    salvar(fig, "04_mapa_receita_uf.png")

    fig, axs = plt.subplots(1, 2, figsize=(13, 5.5), facecolor=CINZA_FUNDO,
                            gridspec_kw={"width_ratios": [1.6, 1]})
    entrega_regiao(axs[0], d["regiao"])
    nota_por_prazo(axs[1], d["nota_prazo"])
    fig.subplots_adjust(left=0.07, right=0.98, top=0.88, bottom=0.12, wspace=0.25)
    rodape(fig)
    salvar(fig, "05_entrega_e_avaliacao.png")

    # ---------------- página completa (mockup 1600x900) ----------------
    fig = plt.figure(figsize=(16, 9), facecolor=CINZA_FUNDO)
    fig.add_artist(plt.Rectangle((0, 0.93), 1, 0.07, transform=fig.transFigure,
                                 color=AZUL_ESCURO, lw=0))
    fig.text(0.015, 0.963, "Painel de Vendas • E-commerce Brasil (Olist)", fontsize=19,
             weight="bold", color="white", va="center")
    fig.text(0.985, 0.963, "Período: jan/2017 – ago/2018  |  Vendas válidas (sem cancelados)",
             fontsize=10, color="white", va="center", ha="right")
    # Cartões de KPI na faixa superior
    larg = 0.188
    kpis([fig.add_axes([0.012 + i * (larg + 0.007), 0.775, larg, 0.14]) for i in range(5)], k)
    # Coluna esquerda: tendência e, embaixo, categorias + entregas
    tendencia(fig.add_axes([0.065, 0.44, 0.565, 0.28]), d["mensal"], compacto=True)
    top_categorias(fig.add_axes([0.13, 0.06, 0.27, 0.28]), d["cat"], n=8)
    entrega_regiao(fig.add_axes([0.455, 0.06, 0.175, 0.28]), d["regiao"], compacto=True)
    # Coluna direita: mapa em grade dos estados
    fundo = fig.add_axes([0.655, 0.04, 0.333, 0.715])
    fundo.set_axis_off()
    fundo.add_patch(FancyBboxPatch((0, 0), 1, 1, transform=fundo.transAxes,
                                   boxstyle="round,pad=0,rounding_size=0.02",
                                   facecolor="white", edgecolor=CINZA_GRADE))
    mapa_uf(fig.add_axes([0.665, 0.05, 0.315, 0.67]), d["uf"])
    rodape(fig, 0.008)
    salvar(fig, "00_dashboard_mockup.png")


if __name__ == "__main__":
    main()
