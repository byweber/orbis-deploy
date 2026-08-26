import subprocess
import socket
import ipaddress
from concurrent.futures import ThreadPoolExecutor, as_completed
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
    try:
        timeout_str = str(int(TIMEOUT_PING))
        resultado = subprocess.run(
            ["ping", "-c", "1", "-W", timeout_str, host],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return resultado.returncode == 0
    except (FileNotFoundError, Exception):
        # Fallback caso a ferramenta 'ping' (iputils-ping) não esteja instalada no SO
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(float(TIMEOUT_PING))
                if s.connect_ex((host, 445)) == 0:
                    return True
                if s.connect_ex((host, 5985)) == 0:
                    return True
        except Exception:
            pass
        return False


def testar_porta_smb(ip: str, timeout: float = 0.5) -> dict:
    """
    Tenta conectar à porta 445 (SMB) de um IP.
    Retorna dados do host se a porta estiver aberta.

    Args:
        ip (str): Endereço IP a testar.
        timeout (float): Timeout de conexão em segundos.

    Returns:
        dict: Dados do host ou None se offline/porta fechada.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            resultado = s.connect_ex((ip, 445))
            if resultado == 0:
                # Porta 445 aberta (Provável estação Windows)
                try:
                    hostname = socket.gethostbyaddr(ip)[0]
                    # Limpa o hostname caso venha com FQDN
                    if "." in hostname:
                        hostname = hostname.split(".")[0]
                except socket.herror:
                    hostname = "Não resolvido"
                return {
                    "ip": ip,
                    "hostname": hostname,
                    "status": "Online (SMB Ativo)"
                }
    except Exception:
        pass
    return None


def escanear_rede(cidr_ou_faixa: str, timeout: float = 0.5, max_workers: int = 50) -> list:
    """
    Escaneia uma faixa de IPs (CIDR ou Faixa com hífen) à procura de portas SMB abertas.

    Args:
        cidr_ou_faixa (str): Ex: "192.168.1.0/24" ou "192.168.1.1-192.168.1.50".
        timeout (float): Timeout de conexão para cada host.
        max_workers (int): Número de threads simultâneas.

    Returns:
        list: Lista de dicionários com os hosts encontrados.
    """
    ips = []
    try:
        # Caso CIDR (ex: 192.168.1.0/24)
        if "/" in cidr_ou_faixa:
            rede = ipaddress.ip_network(cidr_ou_faixa, strict=False)
            ips = [str(ip) for ip in rede.hosts()]
        # Caso Faixa de IPs (ex: 192.168.1.10-192.168.1.50)
        elif "-" in cidr_ou_faixa:
            partes = cidr_ou_faixa.split("-")
            ini = partes[0].strip()
            fim = partes[1].strip()
            
            # Se o segundo IP for apenas o último octeto (ex: 192.168.1.10-50)
            if "." not in fim:
                octetos = ini.split(".")
                fim = ".".join(octetos[:-1]) + "." + fim
                
            ini_ip = ipaddress.ip_address(ini)
            fim_ip = ipaddress.ip_address(fim)
            
            if ini_ip > fim_ip:
                raise ValueError(f"IP inicial ({ini}) maior que IP final ({fim}).")

            curr = ini_ip
            while curr <= fim_ip:
                ips.append(str(curr))
                curr += 1
        else:
            # IP único ou hostname único
            ips = [cidr_ou_faixa.strip()]
    except Exception as e:
        raise ValueError(f"Formato de faixa de IPs inválido: {e}")

    hosts_ativos = []
    if not ips:
        return hosts_ativos

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(testar_porta_smb, ip, timeout): ip for ip in ips}
        for fut in as_completed(futures):
            res = fut.result()
            if res:
                hosts_ativos.append(res)
                
    # Ordena pelo IP
    try:
        return sorted(hosts_ativos, key=lambda x: ipaddress.ip_address(x["ip"]))
    except Exception:
        return hosts_ativos