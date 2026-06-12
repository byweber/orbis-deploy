from getpass import getpass


def obter_credenciais():

    usuario = input(
        "Usuário do domínio: "
    ).strip()

    senha = getpass(
        "Senha: "
    )

    return usuario, senha