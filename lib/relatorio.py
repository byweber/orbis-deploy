import csv
from datetime import datetime
from pathlib import Path
from config import PASTA_RELATORIOS


def gerar_relatorio_csv(
    registros: list,
    tipo_relatorio: str,
    nome_processo: str,
    timestamp: str,
    cabecalho: list
) -> Path:
    """
    Gera um relatório CSV na pasta de relatórios.

    Args:
        registros (list): Lista de linhas do CSV.
        tipo_relatorio (str): Tipo ("resumo" ou "detalhado").
        nome_processo (str): Nome do script ("deploy_atalhos", "limpeza", "inventario").
        timestamp (str): Timestamp do início do processo.
        cabecalho (list): Lista com cabeçalho das colunas.

    Returns:
        Path: O caminho para o arquivo gerado.
    """
    arquivo = (
        PASTA_RELATORIOS /
        f"{nome_processo}_{tipo_relatorio}_{timestamp}.csv"
    )

    with open(
        arquivo,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as csvfile:

        writer = csv.writer(
            csvfile,
            delimiter=";"
        )

        writer.writerow(cabecalho)
        writer.writerows(registros)

    return arquivo