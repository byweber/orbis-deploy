from concurrent.futures import ThreadPoolExecutor, as_completed

from config import *
from lib.rede import ping
from lib.smb import executar_smb, existe_arquivo
from lib.relatorio import gerar_csv
from lib.auditoria import salvar_detalhado


ARQUIVOS = [
    "Users/Public/Desktop/SoulMV PEP.lnk",
    "Users/Public/Desktop/SoulMV.lnk",
    "Users/Public/Desktop/SPX Imagem.url",
    "Users/Public/Desktop/CIENTIFICA LAB.url",
    "Users/Public/Desktop/FORMULARIO LIMPEZA.url",
    "Users/Public/Desktop/SOLICITACAO DE TRANSPORTE.lnk",
    "Users/Public/Desktop/MV Soul TREINAMENTO.lnk",
    "Users/Public/Desktop/SoulMV PEP - TREINAMENTO.lnk",
    "Users/Public/Desktop/SoulMV SACR - TREINAMENTO.lnk",
    "Users/Public/Desktop/REDE.bat",
    "Users/Public/Desktop/exemplo.bat",
    "Users/Public/Desktop/Spark.lnk",
    "Users/Public/Desktop/NOTIFICACAO DE EVENTOS ADVERSOS.lnk",
    "Users/Public/Desktop/FORMULARIOS VIRADA DO SISTEMA.lnk",
    "Users/Public/Desktop/MODELO_AIH.pdf",
    "Windows/System32/INSTALACAO IMPRESSORAS.lnk"
]

PASTAS = [
    "weasis-portable",
    "Users/Public/Desktop/MV2000",
    "BMA",
    "instalacao_mv2000",
    "JAMS Informatica",
    "orant",
    "Recursos",
    "UTIL"
]

DETALHADO = []


def limpar(computador):

    computador = computador.strip()

    if not ping(computador):

        return (
            [computador, "OFFLINE", 0, 0, 0, 0],
            []
        )

    removidos = 0
    nao_encontrados = 0

    pastas_removidas = 0
    pastas_nao_encontradas = 0

    detalhes = []

    try:

        for arquivo in ARQUIVOS:

            existe = existe_arquivo(
                computador,
                arquivo,
                USUARIO,
                SENHA,
                DOMINIO
            )

            if existe:

                executar_smb(
                    computador,
                    f'del "{arquivo}"',
                    USUARIO,
                    SENHA,
                    DOMINIO
                )

                removidos += 1

                detalhes.append([
                    computador,
                    arquivo,
                    "ARQUIVO",
                    "REMOVIDO"
                ])

            else:

                nao_encontrados += 1

                detalhes.append([
                    computador,
                    arquivo,
                    "ARQUIVO",
                    "NAO_EXISTE"
                ])

        for pasta in PASTAS:

            existe = existe_arquivo(
                computador,
                pasta,
                USUARIO,
                SENHA,
                DOMINIO
            )

            if existe:

                pastas_removidas += 1

                detalhes.append([
                    computador,
                    pasta,
                    "PASTA",
                    "ENCONTRADA"
                ])

            else:

                pastas_nao_encontradas += 1

                detalhes.append([
                    computador,
                    pasta,
                    "PASTA",
                    "NAO_EXISTE"
                ])

        return (
            [
                computador,
                "OK",
                removidos,
                nao_encontrados,
                pastas_removidas,
                pastas_nao_encontradas
            ],
            detalhes
        )

    except Exception as erro:

        return (
            [
                computador,
                f"ERRO: {erro}",
                0,
                0,
                0,
                0
            ],
            []
        )


def main():

    with open(
        ARQUIVO_COMPUTADORES,
        encoding="utf-8"
    ) as f:

        computadores = [
            linha.strip()
            for linha in f
            if linha.strip()
        ]

    resumo = []
    detalhado = []

    with ThreadPoolExecutor(
        max_workers=MAX_THREADS
    ) as executor:

        tarefas = [
            executor.submit(
                limpar,
                pc
            )
            for pc in computadores
        ]

        contador = 0

        for tarefa in as_completed(tarefas):

            r, d = tarefa.result()

            contador += 1

            print(
                f"[{contador}/{len(computadores)}] "
                f"{r[0]} "
                f"{r[1]}"
            )

            resumo.append(r)
            detalhado.extend(d)

    arquivo_resumo = gerar_csv(
        resumo,
        "limpeza_resumo"
    )

    arquivo_detalhado = salvar_detalhado(
        detalhado
    )

    print()
    print("Resumo:", arquivo_resumo)
    print("Detalhado:", arquivo_detalhado)


if __name__ == "__main__":
    main()