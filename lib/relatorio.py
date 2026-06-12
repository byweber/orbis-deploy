import csv
from datetime import datetime
from config import PASTA_RELATORIOS


def gerar_csv(
    resultados,
    nome,
    cabecalho
):

    arquivo = (
        PASTA_RELATORIOS /
        f"{nome}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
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

        writer.writerows(
            resultados
        )

    return arquivo