import os
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import *
from lib.rede import ping
from lib.smb import executar_smb
from lib.relatorio import gerar_csv
from lib.credenciais import obter_credenciais

USUARIO, SENHA = obter_credenciais()

arquivos = [
    arquivo
    for arquivo in os.listdir(PASTA_ATALHOS)
    if arquivo.lower().endswith(
        (".url", ".lnk")
    )
]


def copiar(computador):

    if not ping(computador):
        return [computador, "OFFLINE"]

    try:

        for arquivo in arquivos:

            resultado = executar_smb(
                computador,
                f'cd "Users\\Public\\Desktop"; put "{PASTA_ATALHOS}/{arquivo}" "{arquivo}"',
                USUARIO,
                SENHA,
                DOMINIO
            )

            if resultado.returncode != 0:
                return [computador, "ERRO"]

        return [computador, "OK"]

    except Exception as erro:
        return [computador, str(erro)]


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
                copiar,
                pc
            )
            for pc in computadores
        ]

        for tarefa in as_completed(tarefas):

            retorno = tarefa.result()

            print(retorno)

            resultados.append(retorno)

    gerar_csv(
        resultados,
        nome,
        cabecalho
    )

    print(
        f"Relatório: {arquivo}"
    )


if __name__ == "__main__":
    main()