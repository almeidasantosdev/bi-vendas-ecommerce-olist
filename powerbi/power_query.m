// =============================================================================
// Power Query (M) – importação do modelo estrela gerado pelo ETL em Python
// -----------------------------------------------------------------------------
// Como usar: no Power BI Desktop, Página Inicial > Transformar dados >
// Nova fonte > Consulta Nula > Editor Avançado. Cole cada bloco em uma
// consulta com o nome indicado no comentário (ex.: "fato_vendas").
// Os arquivos .parquet ficam em data/processed/ depois de rodar o ETL.
// =============================================================================


// ---- Consulta: PastaDados  (Gerenciar Parâmetros > Novo Parâmetro, tipo Texto)
// Ajuste para a pasta onde você clonou o repositório. Termine com "\".
"C:\portfolio\bi-vendas-ecommerce-olist\data\processed\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]


// ---- Consulta: fato_vendas
let
    Fonte = Parquet.Document(File.Contents(PastaDados & "fato_vendas.parquet")),
    Tipos = Table.TransformColumnTypes(Fonte, {
        {"id_pedido", type text}, {"item_pedido", Int64.Type},
        {"sk_data", Int64.Type}, {"sk_cliente", Int64.Type},
        {"sk_produto", Int64.Type}, {"sk_vendedor", Int64.Type},
        {"status_pedido", type text}, {"venda_valida", Int64.Type},
        {"tipo_pagamento", type text}, {"parcelas", Int64.Type},
        {"valor_produto", Currency.Type}, {"valor_frete", Currency.Type},
        {"valor_total", Currency.Type}, {"dias_entrega", Int64.Type},
        {"entregue_no_prazo", Int64.Type}, {"nota_avaliacao", Int64.Type}
    }),
    // Coluna de apoio para tooltips: pedido + item
    ChaveItem = Table.AddColumn(Tipos, "chave_item",
        each [id_pedido] & "-" & Text.From([item_pedido]), type text)
in
    ChaveItem


// ---- Consulta: dim_calendario
let
    Fonte = Parquet.Document(File.Contents(PastaDados & "dim_calendario.parquet")),
    Tipos = Table.TransformColumnTypes(Fonte, {
        {"sk_data", Int64.Type}, {"data", type date}, {"ano", Int64.Type},
        {"trimestre", type text}, {"mes_num", Int64.Type}, {"mes_nome", type text},
        {"mes_abrev", type text}, {"ano_mes", type text}, {"mes_ano", type text},
        {"ano_mes_num", Int64.Type}, {"dia", Int64.Type},
        {"dia_semana_num", Int64.Type}, {"dia_semana", type text},
        {"fim_de_semana", type logical}
    })
in
    Tipos


// ---- Consulta: dim_cliente
let
    Fonte = Parquet.Document(File.Contents(PastaDados & "dim_cliente.parquet")),
    Tipos = Table.TransformColumnTypes(Fonte, {
        {"sk_cliente", Int64.Type}, {"id_cliente", type text},
        {"cep_prefixo", type text}, {"cidade", type text},
        {"uf", type text}, {"regiao", type text}
    }),
    // Coluna para o visual de mapa reconhecer o estado corretamente
    Local = Table.AddColumn(Tipos, "uf_pais", each [uf] & ", Brasil", type text)
in
    Local


// ---- Consulta: dim_produto
let
    Fonte = Parquet.Document(File.Contents(PastaDados & "dim_produto.parquet")),
    Tipos = Table.TransformColumnTypes(Fonte, {
        {"sk_produto", Int64.Type}, {"id_produto", type text},
        {"categoria", type text}, {"categoria_original", type text},
        {"peso_g", type number}, {"volume_cm3", type number}, {"qtd_fotos", Int64.Type}
    })
in
    Tipos


// ---- Consulta: dim_vendedor
let
    Fonte = Parquet.Document(File.Contents(PastaDados & "dim_vendedor.parquet")),
    Tipos = Table.TransformColumnTypes(Fonte, {
        {"sk_vendedor", Int64.Type}, {"id_vendedor", type text},
        {"cep_prefixo", type text}, {"cidade", type text},
        {"uf", type text}, {"regiao", type text}
    })
in
    Tipos


// ---- Alternativa: ler os CSVs (separador ";" e vírgula decimal, padrão pt-BR)
// let
//     Fonte = Csv.Document(File.Contents(PastaDados & "fato_vendas.csv"),
//         [Delimiter = ";", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
//     Cabecalho = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
//     Tipos = Table.TransformColumnTypes(Cabecalho,
//         {{"valor_produto", Currency.Type}, {"valor_frete", Currency.Type}}, "pt-BR")
// in
//     Tipos
