import subprocess
import socket
import threading
from typing import List, Tuple
from smb.SMBConnection import SMBConnection

# Cache estático de DNS para evitar consultas redundantes e sobrecarga do DNS Resolver local
_dns_lock = threading.Lock()
_dns_cache = {}


def resolver_ip(hostname: str) -> str:
    """
    Resolve o hostname de um computador para o respectivo IP e armazena em cache
    para evitar consultas DNS repetidas durante o fluxo paralelo (thread-safe).
    """
    with _dns_lock:
        if hostname in _dns_cache:
            return _dns_cache[hostname]
    try:
        ip = socket.gethostbyname(hostname)
        with _dns_lock:
            _dns_cache[hostname] = ip
        return ip
    except Exception:
        # Fallback seguro para o próprio nome caso não seja possível resolver
        return hostname



def executar_smb(
    computador: str,
    comando: str,
    usuario: str,
    senha: str,
    dominio: str,
    timeout: int = 10
) -> subprocess.CompletedProcess:
    """
    Executa um comando via smbclient (CLI) utilizando o compartilhamento C$.
    Prioridade 1 de comunicação. Força o uso do protocolo SMB3 e IP direto.
    """
    ip = resolver_ip(computador)
    cmd = [
        "smbclient",
        f"//{computador}/C$",
        "-I", ip,
        "-U", f"{dominio}/{usuario}%{senha}",
        "-m", "SMB3",
        "-t", str(timeout),
        "-c", comando
    ]

    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False
    )


def conectar_pysmb(
    computador: str,
    usuario: str,
    senha: str,
    dominio: str,
    timeout: int = 10
) -> SMBConnection:
    """
    Estabelece uma conexão SMB usando a biblioteca pysmb (Fallback).
    Negocia automaticamente o protocolo mais seguro (SMB2/SMB3) usando IP direto.
    Garante o fechamento de sockets em caso de falha de conexão para evitar vazamento de FDs.
    """
    ip = resolver_ip(computador)
    conn = SMBConnection(
        usuario,
        senha,
        "orbis-deploy",
        computador,
        domain=dominio,
        use_ntlm_v2=True,
        is_direct_tcp=True
    )
    try:
        if conn.connect(ip, 445, timeout=timeout):
            return conn
        # Se retornar False (erro de autenticação/conexão), fechamos explicitamente
        try:
            conn.close()
        except Exception:
            pass
        raise Exception(f"Não foi possível conectar via pysmb ao IP {ip} na porta 445.")
    except Exception as e:
        # Se ocorrer exceção de rede (timeout, connection refused), também fechamos explicitamente
        try:
            conn.close()
        except Exception:
            pass
        raise e


def existe(
    computador: str,
    caminho: str,
    usuario: str,
    senha: str,
    dominio: str
) -> bool:
    """
    Verifica se um arquivo ou diretório existe no compartilhamento C$.
    Tenta smbclient primeiro e pysmb como fallback.
    """
    try:
        caminho_normalizado = caminho.replace("/", "\\")
        res = executar_smb(computador, f'allinfo "{caminho_normalizado}"', usuario, senha, dominio)

        if res.returncode == 0:
            return True

        output = (res.stdout + res.stderr).lower()
        if "nt_status_object_name_not_found" in output or "nt_status_no_such_file" in output:
            return False

        return _existe_pysmb(computador, caminho, usuario, senha, dominio)
    except Exception:
        return _existe_pysmb(computador, caminho, usuario, senha, dominio)


def _existe_pysmb(
    computador: str,
    caminho: str,
    usuario: str,
    senha: str,
    dominio: str
) -> bool:
    conn = None
    try:
        conn = conectar_pysmb(computador, usuario, senha, dominio)
        caminho_normalizado = caminho.replace("\\", "/")
        if caminho_normalizado.startswith("/"):
            caminho_normalizado = caminho_normalizado[1:]
        conn.getAttributes("C$", caminho_normalizado)
        return True
    except Exception as e:
        msg_erro = str(e).lower()
        if "not found" in msg_erro or "failure" in msg_erro:
            return False
        raise e
    finally:
        if conn:
            conn.close()


def copiar_arquivo(
    computador: str,
    caminho_local: str,
    caminho_remoto: str,
    usuario: str,
    senha: str,
    dominio: str
) -> bool:
    """
    Copia um arquivo local (Linux) para um caminho remoto (Windows C$).
    Tenta smbclient primeiro e pysmb como fallback.
    """
    try:
        caminho_remoto_win = caminho_remoto.replace("/", "\\")
        comando = f'put "{caminho_local}" "{caminho_remoto_win}"'
        res = executar_smb(computador, comando, usuario, senha, dominio)

        if res.returncode == 0:
            return True

        raise Exception(res.stderr.strip())
    except Exception:
        return _copiar_pysmb(computador, caminho_local, caminho_remoto, usuario, senha, dominio)


def _copiar_pysmb(
    computador: str,
    caminho_local: str,
    caminho_remoto: str,
    usuario: str,
    senha: str,
    dominio: str
) -> bool:
    conn = None
    try:
        conn = conectar_pysmb(computador, usuario, senha, dominio)
        caminho_normalizado = caminho_remoto.replace("\\", "/")
        if caminho_normalizado.startswith("/"):
            caminho_normalizado = caminho_normalizado[1:]
        with open(caminho_local, "rb") as f:
            conn.storeFile("C$", caminho_normalizado, f)
        return True
    finally:
        if conn:
            conn.close()


def remover_arquivo(
    computador: str,
    caminho_remoto: str,
    usuario: str,
    senha: str,
    dominio: str
) -> bool:
    """
    Remove um arquivo remoto do compartilhamento C$.
    Tenta smbclient primeiro e pysmb como fallback.
    """
    try:
        caminho_remoto_win = caminho_remoto.replace("/", "\\")
        res = executar_smb(computador, f'del "{caminho_remoto_win}"', usuario, senha, dominio)

        if res.returncode == 0:
            return True
        raise Exception(res.stderr.strip())
    except Exception:
        return _remover_arquivo_pysmb(computador, caminho_remoto, usuario, senha, dominio)


def _remover_arquivo_pysmb(
    computador: str,
    caminho_remoto: str,
    usuario: str,
    senha: str,
    dominio: str
) -> bool:
    conn = None
    try:
        conn = conectar_pysmb(computador, usuario, senha, dominio)
        caminho_normalizado = caminho_remoto.replace("\\", "/")
        if caminho_normalizado.startswith("/"):
            caminho_normalizado = caminho_normalizado[1:]
        conn.deleteFiles("C$", caminho_normalizado)
        return True
    finally:
        if conn:
            conn.close()


def remover_diretorio_recursivo(
    computador: str,
    caminho_remoto: str,
    usuario: str,
    senha: str,
    dominio: str
) -> bool:
    """
    Remove um diretório de forma recursiva (incluindo todos os subdiretórios e arquivos).
    Usa a navegação estruturada do pysmb ou comandos smbclient para deleção robusta.
    """
    try:
        return _remover_diretorio_recursivo_pysmb(computador, caminho_remoto, usuario, senha, dominio)
    except Exception:
        caminho_remoto_win = caminho_remoto.replace("/", "\\")
        cmd = f'recurse ON; prompt OFF; mdel "{caminho_remoto_win}\\*"; rmdir "{caminho_remoto_win}"'
        res = executar_smb(computador, cmd, usuario, senha, dominio)
        if res.returncode == 0:
            return True
        raise Exception(f"Falha ao remover diretório recursivo {caminho_remoto}: {res.stderr.strip()}")


def _remover_diretorio_recursivo_pysmb(
    computador: str,
    caminho_remoto: str,
    usuario: str,
    senha: str,
    dominio: str
) -> bool:
    conn = None
    try:
        conn = conectar_pysmb(computador, usuario, senha, dominio)

        def _remover_recursivo(caminho_dir):
            caminho_normalizado = caminho_dir.replace("\\", "/")
            if caminho_normalizado.startswith("/"):
                caminho_normalizado = caminho_normalizado[1:]

            itens = conn.listPath("C$", caminho_normalizado)
            for item in itens:
                if item.filename in [".", ".."]:
                    continue
                sub_caminho = f"{caminho_normalizado}/{item.filename}"
                if item.isDirectory:
                    _remover_recursivo(sub_caminho)
                else:
                    conn.deleteFiles("C$", sub_caminho)
            conn.deleteDirectory("C$", caminho_normalizado)

        _remover_recursivo(caminho_remoto)
        return True
    finally:
        if conn:
            conn.close()


def limpar_temporarios_usuarios(
    computador: str,
    usuario: str,
    senha: str,
    dominio: str
) -> tuple:
    """
    Lista os perfis de usuários em C:\\Users e limpa o conteúdo de AppData\\Local\\Temp de cada um.
    Retorna uma tupla (itens_removidos, erros_bloqueados).
    """
    conn = None
    itens_removidos = 0
    erros_bloqueados = 0
    try:
        conn = conectar_pysmb(computador, usuario, senha, dominio)
        try:
            perfis = conn.listPath("C$", "Users")
        except Exception:
            return 0, 0

        ignorar_perfis = {
            ".", "..", "public", "público", "default", "default user",
            "all users", "desktop.ini", "systemprofile", "localservice",
            "networkservice", "wdagutilityaccount", "default.migrated"
        }

        for perfil in perfis:
            nome_perfil = perfil.filename
            if nome_perfil.lower() in ignorar_perfis or not perfil.isDirectory:
                continue

            temp_path = f"Users/{nome_perfil}/AppData/Local/Temp"
            try:
                itens_temp = conn.listPath("C$", temp_path)
            except Exception:
                continue

            for item in itens_temp:
                if item.filename in [".", ".."]:
                    continue
                item_caminho = f"{temp_path}/{item.filename}"
                try:
                    if item.isDirectory:
                        _remover_item_pysmb_conexao(conn, item_caminho)
                    else:
                        conn.deleteFiles("C$", item_caminho)
                    itens_removidos += 1
                except Exception:
                    erros_bloqueados += 1

    except Exception:
        pass
    finally:
        if conn:
            conn.close()

    return itens_removidos, erros_bloqueados


def _remover_item_pysmb_conexao(conn: SMBConnection, caminho_remoto: str):
    caminho_normalizado = caminho_remoto.replace("\\", "/")
    if caminho_normalizado.startswith("/"):
        caminho_normalizado = caminho_normalizado[1:]

    itens = conn.listPath("C$", caminho_normalizado)
    for item in itens:
        if item.filename in [".", ".."]:
            continue
        sub_caminho = f"{caminho_normalizado}/{item.filename}"
        if item.isDirectory:
            _remover_item_pysmb_conexao(conn, sub_caminho)
        else:
            conn.deleteFiles("C$", sub_caminho)
    conn.deleteDirectory("C$", caminho_normalizado)


def validar_credenciais_smb(
    computador: str,
    usuario: str,
    senha: str,
    dominio: str
) -> bool:
    """
    Tenta uma conexão SMB rápida de teste em uma estação online para validar credenciais.
    Retorna True se autenticado com sucesso.
    Retorna False se o domínio recusar as credenciais (Logon Failure / Access Denied).
    Lança exceção em caso de erros de rede (timeout, host inalcançável).
    """
    try:
        # Tenta conectar com um timeout curto de 2 segundos
        conn = conectar_pysmb(computador, usuario, senha, dominio, timeout=2)
        conn.close()
        return True
    except Exception as e:
        msg_erro = str(e).lower()
        # Indicadores clássicos de credenciais inválidas ou acesso negado no SMB
        if (
            "logon failure" in msg_erro or
            "access denied" in msg_erro or
            "authentication" in msg_erro or
            "invalid" in msg_erro or
            "nt_status_logon_failure" in msg_erro or
            "nt_status_access_denied" in msg_erro
        ):
            return False
        # Se for erro de rede (timeout, connection refused), propaga para tentarmos em outra máquina
        raise e


def verificar_se_diretorio(
    computador: str,
    caminho: str,
    usuario: str,
    senha: str,
    dominio: str
) -> bool:
    """
    Verifica se o caminho remoto corresponde a um diretório.
    Tenta pysmb primeiro e cai no fallback por smbclient se necessário.
    """
    conn = None
    try:
        conn = conectar_pysmb(computador, usuario, senha, dominio)
        caminho_normalizado = caminho.replace("\\", "/")
        if caminho_normalizado.startswith("/"):
            caminho_normalizado = caminho_normalizado[1:]
        attrs = conn.getAttributes("C$", caminho_normalizado)
        return attrs.isDirectory
    except Exception:
        # Fallback via smbclient
        caminho_win = caminho.replace("/", "\\")
        res = executar_smb(computador, f'allinfo "{caminho_win}"', usuario, senha, dominio)
        if res.returncode == 0 and "directory" in res.stdout.lower():
            return True
        # Dedução local se tudo falhar
        nome = caminho.replace("\\", "/").split("/")[-1]
        return "." not in nome
    finally:
        if conn:
            conn.close()