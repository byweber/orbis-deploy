import subprocess
from config import TIMEOUT_PING


def ping(host: str) -> bool:
    """
    Verifica se o host responde a ping ICMP (1 pacote).
    Utiliza o timeout configurado em config.py.

    Args:
        host (str): Nome do computador ou endereço IP.

    Returns:
        bool: True se o host responder, False caso contrário.
    """
    timeout_str = str(int(TIMEOUT_PING))
    resultado = subprocess.run(
        ["ping", "-c", "1", "-W", timeout_str, host],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    return resultado.returncode == 0