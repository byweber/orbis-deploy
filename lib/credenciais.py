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
                            valor = valor.strip()
                            if (valor.startswith('"') and valor.endswith('"')) or (valor.startswith("'") and valor.endswith("'")):
                                valor = valor[1:-1]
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


def executar_pre_flight(
    computadores: list[str],
    usuario: str,
    senha: str,
    dominio: str
) -> bool:
    """
    Executa a validação prévia de credenciais no primeiro host online para evitar lockout no AD.
    Se as credenciais forem recusadas pelo domínio, aborta o script imediatamente.
    Se não for possível testar por falta de computadores online, avisa o operador e solicita confirmação.
    """
    import sys
    from lib.rede import ping
    from lib.smb import validar_credenciais_smb

    print("\nExecutando teste prévio de credenciais (Pre-flight Check)...")
    validado = False
    erro_autenticacao = False
    erro_detalhado = ""

    for pc in computadores:
        if ping(pc):
            try:
                if validar_credenciais_smb(pc, usuario, senha, dominio):
                    validado = True
                    break
                else:
                    erro_autenticacao = True
                    break
            except Exception as e:
                erro_detalhado = str(e)
                continue

    if erro_autenticacao:
        print("\n[ERRO OPERACIONAL CRÍTICO] As credenciais informadas foram RECUSADAS pelo domínio!")
        print("Execução abortada imediatamente para evitar o bloqueio (Lockout) da conta no Active Directory.")
        sys.exit(1)

    if not validado and computadores:
        print(f"\n[AVISO] Não foi possível validar as credenciais em nenhuma estação ativa.")
        if erro_detalhado:
            print(f"Último erro de rede reportado: {erro_detalhado}")
        confirmacao = input("Deseja prosseguir com a execução paralela mesmo assim? (s/N): ").strip().lower()
        if confirmacao != 's':
            print("Execução cancelada pelo operador.")
            sys.exit(0)

    print("Credenciais validadas com sucesso. Iniciando processamento paralelo...\n")
    return True