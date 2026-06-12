import json
import socket
import sys
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from pypsrp.client import Client

from config import (
    PROJETO,
    VERSAO,
    DOMINIO,
    MAX_THREADS,
    ARQUIVO_COMPUTADORES,
    PASTA_RELATORIOS
)
from lib.rede import ping
from lib.credenciais import obter_credenciais
from lib.auditoria import Auditoria


def coletar_inventario(
    computador: str,
    usuario: str,
    senha: str,
    auditor: Auditoria
) -> dict:
    """
    Realiza a coleta de informações de inventário de uma estação Windows.
    Retorna o dicionário de status padrão.
    """
    computador = computador.strip()
    data_coleta = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Verifica conectividade básica
    if not ping(computador):
        auditor.registrar_acao(
            computador,
            acao="PING",
            resultado="OFFLINE",
            mensagem="Estação inalcançável via ping"
        )
        for prop in ["Hostname", "IP", "Sistema Operacional", "Espaço Livre C:", "Usuário Logado"]:
            auditor.adicionar_detalhe(
                computador,
                objeto=prop,
                tipo="INVENTARIO",
                resultado="OFFLINE"
            )
        auditor.adicionar_resumo(
            computador,
            status="OFFLINE",
            itens_removidos=0,
            itens_nao_encontrados=0
        )
        return {
            "status_operacao": {
                "computador": computador,
                "status": "OFFLINE",
                "mensagem": "Estação offline"
            },
            "dados": {
                "Computador": computador,
                "Status": "OFFLINE",
                "IP": "Inalcançável",
                "Sistema_Operacional": "N/A",
                "Espaco_Livre": "N/A",
                "Usuario_Logado": "N/A",
                "Data_Coleta": data_coleta
            }
        }

    auditor.registrar_acao(
        computador,
        acao="PING",
        resultado="OK",
        mensagem="Estação respondeu ao ping"
    )

    try:
        ip_resolvido = socket.gethostbyname(computador)
    except Exception:
        ip_resolvido = "Desconhecido"

    ps_script = """
    $ErrorActionPreference = 'Stop'
    try {
        $os = Get-CimInstance Win32_OperatingSystem -ErrorAction Stop
        $disk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'" -ErrorAction Stop
        $cs = Get-CimInstance Win32_ComputerSystem -ErrorAction Stop
        $ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' -and $_.InterfaceAlias -notlike '*Loopback*' -and $_.InterfaceAlias -notlike '*vEthernet*' }).IPAddress | Select-Object -First 1

        [PSCustomObject]@{
            Hostname = $os.CSName
            IP = if ($ip) { $ip } else { "Desconhecido" }
            OS = $os.Caption
            EspacoLivre = "$([math]::Round($disk.FreeSpace / 1GB, 2)) GB"
            UsuarioLogado = if ($cs.UserName) { $cs.UserName } else { "Sem usuário logado" }
        } | ConvertTo-Json
    } catch {
        Write-Error $_.Exception.Message
    }
    """

    dados_coletados = {
        "Computador": computador,
        "Status": "ONLINE",
        "IP": ip_resolvido,
        "Sistema_Operacional": "N/A (Erro WinRM)",
        "Espaco_Livre": "N/A (Erro WinRM)",
        "Usuario_Logado": "N/A (Erro WinRM)",
        "Data_Coleta": data_coleta
    }

    status_final = "OK"
    mensagem_final = "Inventário coletado via PowerShell"
    sucesso_winrm = False
    erro_msg = ""

    try:
        client = Client(
            computador,
            username=f"{DOMINIO}\\{usuario}",
            password=senha,
            ssl=False,
            auth="negotiate",
            connection_timeout=5
        )

        stdout, streams, had_errors = client.execute_ps(ps_script)

        if not had_errors and stdout:
            parsed = json.loads(stdout.strip())
            dados_coletados["Computador"] = parsed.get("Hostname", computador)
            dados_coletados["IP"] = parsed.get("IP", ip_resolvido)
            dados_coletados["Sistema_Operacional"] = parsed.get("OS", "Desconhecido")
            dados_coletados["Espaco_Livre"] = parsed.get("EspacoLivre", "Desconhecido")
            dados_coletados["Usuario_Logado"] = parsed.get("UsuarioLogado", "Desconhecido")
            sucesso_winrm = True
        else:
            msg_erro_ps = ""
            if streams.error:
                msg_erro_ps = " | ".join([str(e) for e in streams.error])
            raise Exception(f"PowerShell retornou erros: {msg_erro_ps}" if msg_erro_ps else "Erro na execução do script remetente")

    except Exception as e:
        erro_msg = str(e).strip()
        status_final = "ERRO"
        mensagem_final = f"Falha na coleta WinRM: {erro_msg}"

        auditor.registrar_acao(
            computador,
            acao="COLETAR_INFO",
            resultado="ERRO",
            mensagem=mensagem_final
        )

    for prop, chave in [
        ("Hostname", "Computador"),
        ("IP", "IP"),
        ("Sistema Operacional", "Sistema_Operacional"),
        ("Espaço Livre C:", "Espaco_Livre"),
        ("Usuário Logado", "Usuario_Logado")
    ]:
        val = dados_coletados[chave]
        res_detalhe = "COLETADO" if (sucesso_winrm or (prop in ["Hostname", "IP"] and val != "Desconhecido")) else "FALHA"

        auditor.adicionar_detalhe(
            computador=computador,
            objeto=prop,
            tipo="INVENTARIO",
            resultado=f"{res_detalhe} ({val})"
        )

    if sucesso_winrm:
        auditor.registrar_acao(
            computador,
            acao="COLETAR_INFO",
            resultado="OK",
            mensagem=f"Inventário coletado: IP={dados_coletados['IP']}, OS={dados_coletados['Sistema_Operacional']}"
        )
        status_final = "OK"
        mensagem_final = "Inventário coletado com sucesso"

    auditor.adicionar_resumo(
        computador,
        status=status_final,
        itens_removidos=0,
        itens_nao_encontrados=0
    )

    return {
        "status_operacao": {
            "computador": computador,
            "status": status_final,
            "mensagem": mensagem_final
        },
        "dados": dados_coletados
    }


def main():
    print(f"=== {PROJETO} v{VERSAO} - COLETA DE INVENTÁRIO ===")

    computadores_path = Path(ARQUIVO_COMPUTADORES)
    if not computadores_path.exists():
        print(f"Erro: Arquivo '{ARQUIVO_COMPUTADORES}' não encontrado!")
        sys.exit(1)

    with open(computadores_path, "r", encoding="utf-8") as f:
        computadores = [
            linha.strip()
            for linha in f
            if linha.strip() and not linha.strip().startswith("#")
        ]

    if not computadores:
        print("Nenhum computador encontrado na lista para inventário!")
        sys.exit(0)

    print(f"Carregados {len(computadores)} computadores para inventário.")

    usuario, senha = obter_credenciais()

    # Pre-flight Check: valida as credenciais no primeiro host online para evitar lockout no AD
    print("\nExecutando teste prévio de credenciais (Pre-flight Check)...")
    validado = False
    erro_autenticacao = False
    erro_detalhado = ""

    from lib.smb import validar_credenciais_smb

    for pc in computadores:
        if ping(pc):
            try:
                if validar_credenciais_smb(pc, usuario, senha, DOMINIO):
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

    auditor = Auditoria(nome_processo="inventario")
    print(f"Log de execução sendo salvo em: {auditor.arquivo_log}")

    resultados_operacao = []
    dados_inventario = []

    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        tarefas = {
            executor.submit(
                coletar_inventario,
                pc,
                usuario,
                senha,
                auditor
            ): pc
            for pc in computadores
        }

        for tarefa in as_completed(tarefas):
            pc = tarefas[tarefa]
            try:
                res = tarefa.result()
                resultados_operacao.append(res["status_operacao"])
                dados_inventario.append(res["dados"])
            except Exception as e:
                msg_erro = f"Exceção não tratada na thread: {e}"
                auditor.registrar_acao(
                    pc,
                    acao="INVENTARIO_GERAL",
                    resultado="ERRO",
                    mensagem=msg_erro
                )
                auditor.adicionar_resumo(
                    pc,
                    status="ERRO",
                    itens_removidos=0,
                    itens_nao_encontrados=0
                )
                resultados_operacao.append({
                    "computador": pc,
                    "status": "ERRO",
                    "mensagem": msg_erro
                })
                dados_inventario.append({
                    "Computador": pc,
                    "Status": "ERRO",
                    "IP": "Desconhecido",
                    "Sistema_Operacional": "N/A",
                    "Espaco_Livre": "N/A",
                    "Usuario_Logado": "N/A",
                    "Data_Coleta": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })

    arq_resumo, arq_detalhado = auditor.salvar_relatorios()

    import csv
    timestamp = auditor.timestamp
    arquivo_inventario = PASTA_RELATORIOS / f"inventario_geral_{timestamp}.csv"

    with open(arquivo_inventario, "w", newline="", encoding="utf-8-sig") as csvfile:
        writer = csv.writer(csvfile, delimiter=";")
        writer.writerow([
            "Computador",
            "Status",
            "IP",
            "Sistema_Operacional",
            "Espaco_Livre",
            "Usuario_Logado",
            "Data_Coleta"
        ])
        for dado in dados_inventario:
            writer.writerow([
                dado["Computador"],
                dado["Status"],
                dado["IP"],
                dado["Sistema_Operacional"],
                dado["Espaco_Livre"],
                dado["Usuario_Logado"],
                dado["Data_Coleta"]
            ])

    print("\n=== COLETA DE INVENTÁRIO CONCLUÍDA ===")
    print(f"Total de computadores processados: {len(resultados_operacao)}")
    print(f"Relatório Resumo: {arq_resumo}")
    print(f"Relatório Detalhado: {arq_detalhado}")
    print(f"Inventário Consolidado: {arquivo_inventario}")
    print(f"Log detalhado em: {auditor.arquivo_log}")


if __name__ == "__main__":
    main()