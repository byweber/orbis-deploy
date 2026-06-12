import csv
from datetime import datetime


def salvar_detalhado(registros):

    arquivo = (
        f"relatorios/limpeza_detalhada_"
        f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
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

        writer.writerow([
            "Computador",
            "Objeto",
            "Tipo",
            "Status"
        ])

        writer.writerows(registros)

    return arquivo