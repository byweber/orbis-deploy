"""
lib/winrm.py
------------
Fábrica centralizada de conexões WinRM para o Orbis Deploy.

Encapsula a criação de instâncias pypsrp.Client com as configurações de
segurança definidas em config.py (WINRM_SSL, WINRM_PORT, WINRM_TIMEOUT),
eliminando código duplicado em app.py e inventario.py e tornando trivial
a migração futura para HTTPS/5986 via alteração de uma única constante.

Migração para TLS (HTTPS):
    1. Configure o certificado WinRM nas estações Windows (via GPO ou script).
    2. Ajuste em config.py: WINRM_SSL = True, WINRM_PORT = 5986.
    3. Nenhuma outra alteração de código é necessária.
"""

from pypsrp.client import Client

from config import DOMINIO, WINRM_PORT, WINRM_SSL, WINRM_TIMEOUT


def criar_client_winrm(
    computador: str,
    usuario: str,
    senha: str,
    dominio: str = DOMINIO,
) -> Client:
    """
    Cria e retorna uma instância configurada de pypsrp.Client.

    Todos os parâmetros de protocolo (SSL, porta, timeout) são lidos de
    config.py, garantindo que qualquer mudança de configuração se propague
    automaticamente para todo o sistema sem edição de múltiplos arquivos.

    Args:
        computador: Hostname ou IP da estação Windows destino.
        usuario: Nome de usuário do domínio (sem prefixo de domínio).
        senha: Senha do usuário.
        dominio: Domínio AD. Padrão: constante DOMINIO de config.py.

    Returns:
        Client: Instância pronta para uso com .execute_ps() ou .execute_cmd().

    Example:
        >>> client = criar_client_winrm("HSJ1008DW", "aoperador", "senha123")
        >>> stdout, _, had_errors = client.execute_ps("Get-Date | ConvertTo-Json")
    """
    return Client(
        computador,
        username=f"{dominio}\\{usuario}",
        password=senha,
        ssl=WINRM_SSL,
        port=WINRM_PORT,
        auth="negotiate",
        connection_timeout=WINRM_TIMEOUT,
    )
