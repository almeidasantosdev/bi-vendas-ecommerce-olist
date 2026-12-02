"""Extração: baixa os CSVs públicos do Olist para data/raw (se ainda não existirem)."""
import hashlib
import urllib.request

import pandas as pd

from etl.config import ARQUIVOS, DIR_RAW, URL_BASE


def baixar_arquivos(forcar: bool = False) -> None:
    DIR_RAW.mkdir(parents=True, exist_ok=True)
    for nome, arquivo in ARQUIVOS.items():
        destino = DIR_RAW / arquivo
        if destino.exists() and not forcar:
            print(f"  [ok] {arquivo} já existe")
            continue
        url = f"{URL_BASE}/{arquivo}"
        print(f"  [download] {url}")
        urllib.request.urlretrieve(url, destino)
        sha = hashlib.sha256(destino.read_bytes()).hexdigest()[:12]
        print(f"     -> {destino.stat().st_size / 1e6:.1f} MB (sha256 {sha}…)")


def ler_arquivos() -> dict[str, pd.DataFrame]:
    """Lê todos os CSVs como texto; a tipagem é feita na etapa de transformação."""
    dfs = {}
    for nome, arquivo in ARQUIVOS.items():
        dfs[nome] = pd.read_csv(DIR_RAW / arquivo, dtype=str, encoding="utf-8")
        print(f"  [lido] {nome}: {len(dfs[nome]):,} linhas".replace(",", "."))
    return dfs
