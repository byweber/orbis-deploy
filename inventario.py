import csv
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import *
from lib.rede import ping
from lib.smb import executar_smb


def inventariar(computador):

    if not ping(computador):
        return [
            computador,
            "OFFLINE",
            "",
            "",
            ""
        ]

    try:

        resultado = executar_smb(
            computador,
            "dir",
            USUARIO,
            SENHA,
            DOMINIO
        )

        return [
            computador,
            "ONLINE",
            datetime.now().strftime(
                "%d/%m/%Y %H:%M"
            ),
            "OK",
            ""
        ]

    except Exception as erro:

        return [
            computador,
            "ERRO",
            "",
            "",
            str(erro)
        ]


def main():

    with open(
        ARQUIVO_COMPUTADORES
    ) as f:

        computadores = [
            linha.strip()
            for linha in f
            if linha.strip()
        ]

    resultados = []

    with ThreadPoolExecutor(
        max_workers=MAX_THREADS
    ) as executor:

        tarefas = [
            executor.submit(
                inventariar,
                pc
            )
            for pc in computadores
        ]

        for tarefa in as_completed(tarefas):

            resultados.append(
                tarefa.result()
            )

    arquivo = (
        f"inventario_"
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
            "Status",
            "Data",
            "Conexao",
            "Erro"
        ])

        writer.writerows(
            resultados
        )

    print(
        f"Inventário gerado: {arquivo}"
    )


if __name__ == "__main__":
    main()