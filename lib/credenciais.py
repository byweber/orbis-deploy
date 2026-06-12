import os
from pathlib import Path
from getpass import getpass
from typing import Tuple


def obter_credenciais() -> Tuple[str, str]:
    """
    Obtém as credenciais de domínio de forma segura.
    Tenta obter de variáveis de ambiente do sistema, de um arquivo .env
    na raiz do projeto, ou solicita via terminal interativo.

    Returns:
        Tuple[str, str]: Uma tupla contendo (usuario, senha).
    """
    usuario = os.getenv("ORBIS_USER")
    senha = os.getenv("ORBIS_PASSWORD")

    # Se não estiver definido no ambiente, tenta ler o arquivo .env
    if not usuario or not senha:
        env_path = Path(__file__).parent.parent / ".env"
        if env_path.exists():
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    for linha in f:
                        linha = linha.strip()
                        if not linha or linha.startswith("#"):
                            continue
                        if "=" in linha:
                            chave, valor = linha.split("=", 1)
                            chave = chave.strip()
                            valor = valor.strip().strip('"').strip("'")
                            if chave == "ORBIS_USER":
                                usuario = valor
                            elif chave == "ORBIS_PASSWORD":
                                senha = valor
            except Exception:
                # Falha silenciosa na leitura do .env para prosseguir
                pass

    # Se ainda assim não encontrar, solicita via terminal interativo
    if not usuario:
        usuario = input("Usuário do domínio: ").strip()
    if not senha:
        senha = getpass("Senha: ")

    return usuario, senha