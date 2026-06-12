import subprocess


def executar_smb(
    computador,
    comando,
    usuario,
    senha,
    dominio
):

    cmd = [
        "smbclient",
        f"//{computador}/C$",
        "-U",
        f"{dominio}/{usuario}%{senha}",
        "-m",
        "SMB3",
        "-c",
        comando
    ]

    return subprocess.run(
        cmd,
        capture_output=True,
        text=True
    )


def existe(
    computador,
    caminho,
    usuario,
    senha,
    dominio
):

    resultado = executar_smb(
        computador,
        f'allinfo "{caminho}"',
        usuario,
        senha,
        dominio
    )

    return resultado.returncode == 0