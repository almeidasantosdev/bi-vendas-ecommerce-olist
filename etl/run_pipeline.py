"""Executa o pipeline completo: extração -> limpeza -> modelo estrela -> qualidade -> carga.

Uso:  python -m etl.run_pipeline
"""
import sys
import time

from etl import extract, load, quality, transform
from etl.config import DIR_DOCS


def main() -> int:
    t0 = time.time()
    print("1/5 Extração")
    extract.baixar_arquivos()
    brutos = extract.ler_arquivos()

    print("2/5 Limpeza")
    log: list[str] = []
    limpos = transform.limpar(brutos, log)
    for item in log:
        print("  -", item)

    print("3/5 Modelo estrela")
    modelo = transform.montar_modelo(limpos)

    print("4/5 Qualidade de dados")
    resultados = quality.checar(modelo)
    for nome, ok, det in resultados:
        print(f"  [{'OK' if ok else 'FALHOU'}] {nome} {det}")
    contagens = {k: len(v) for k, v in modelo.items()}
    (DIR_DOCS / "relatorio_qualidade.md").write_text(
        quality.relatorio_markdown(resultados, log, contagens), encoding="utf-8")
    if not all(ok for _, ok, _ in resultados):
        print("Checagens de qualidade falharam. Carga interrompida.")
        return 1

    print("5/5 Exportação e carga")
    load.exportar_arquivos(modelo)
    load.carregar_banco(modelo)
    print(f"Concluído em {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
