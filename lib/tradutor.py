# -*- coding: utf-8 -*-
"""
Módulo Tradutor de Erros do Orbis Deploy.
Converte mensagens brutas de exceção de WinRM, SMB e rede em diagnósticos amigáveis.
"""

import re

# Mapeamento de termos comuns e mensagens de erro para diagnósticos amigáveis
MAPEAMENTO_ERROS = {
    # Erros de WinRM (pypsrp / wsman)
    r"Access is denied": "Acesso Negado: O usuário fornecido não possui privilégios de administrador local no host de destino.",
    r"Unauthorized": "Não Autorizado: Credenciais incorretas ou sem direitos de acesso remoto via WinRM.",
    r"Connection timed out": "Tempo Limite Excedido: O computador não respondeu na porta de rede. Provavelmente está desligado ou bloqueando conexões.",
    r"Connection refused": "Conexão Recusada: O serviço WinRM/SMB não está rodando no host ou o Firewall local está bloqueando a porta específica.",
    r"wsman": "Falha de WS-Management: O protocolo WinRM não está habilitado ou configurado para aceitar conexões remotas neste terminal.",
    
    # Erros de SMB / pysmb
    r"LOGON_FAILURE": "Falha de Logon: Usuário ou senha rejeitados pelo domínio do Active Directory.",
    r"STATUS_LOGON_FAILURE": "Falha de Logon: Usuário ou senha rejeitados pelo domínio do Active Directory.",
    r"ConnectionRefusedError": "Conexão Recusada: Porta 445 (SMB) fechada no host remoto.",
    r"No route to host": "Sem rota para o host: Estação fora da rede física ou sem comunicação de roteamento.",
    
    # Erros de DNS / Resolução de Nomes
    r"Temporary failure in name resolution": "Falha de DNS: Não foi possível resolver o hostname informado. Verifique se o nome está correto ou se há instabilidade no servidor DNS local.",
    r"Name or service not known": "Nome desconhecido: Hostname não cadastrado ou indisponível no servidor DNS do hospital."
}

def traduzir_erro(excecao: Exception) -> str:
    """
    Analisa a string de uma exceção e retorna um diagnóstico legível e amigável em português.
    Se nenhuma palavra-chave conhecida for localizada, retorna a string original formatada.
    """
    erro_str = str(excecao)
    
    for padrao, traducao in MAPEAMENTO_ERROS.items():
        if re.search(padrao, erro_str, re.IGNORECASE):
            return traducao
            
    return f"Erro bruto reportado: {erro_str}"
