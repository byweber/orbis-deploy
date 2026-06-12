import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from config import (
    PROJETO,
    VERSAO,
    DOMINIO,
    MAX_THREADS,
    ARQUIVO_COMPUTADORES,
    PASTA_ATALHOS,
    EXTENSOES_ATALHOS
)
from lib.rede import ping
from lib.smb import copiar_arquivo
from lib.credenciais import obter_credenciais
from lib.auditoria import Auditoria


def deploy_para_computador(
    computador: str,
    arquivos: list[str],
    usuario: str,
    senha: str,
    auditor: Auditoria
) -> dict:
    """
    Realiza a cópia de atalhos e arquivos configurados para uma máquina.
    Retorna o dicionário de status padrão do projeto.
    """
    computador = computador.strip()

    if not ping(computador):
        auditor.registrar_acao(
            computador,
            acao="PING",
            resultado="OFFLINE",
            mensagem="Estação inalcançável via ping"
        )
        for arq in arquivos:
            auditor.adicionar_detalhe(
                computador,
                objeto=arq,
                tipo="ATALHO",
                resultado="OFFLINE"
            )
        auditor.adicionar_resumo(
            computador,
            status="OFFLINE",
            itens_removidos=0,
            itens_nao_encontrados=0
        )
        return {
            "computador": computador,
            "status": "OFFLINE",
            "mensagem": "Estação offline ou inalcançável"
        }

    auditor.registrar_acao(
        computador,
        acao="PING",
        resultado="OK",
        mensagem="Estação respondeu ao ping"
    )

    erros = []
    itens_implantados = 0

    for arq in arquivos:
        caminho_local = PASTA_ATALHOS / arq
        caminho_remoto = f"Users/Public/Desktop/{arq}"

        try:
            sucesso = copiar_arquivo(
                computador=computador,
                caminho_local=str(caminho_local),
                caminho_remoto=caminho_remoto,
                usuario=usuario,
                senha=senha,
                dominio=DOMINIO
            )

            if sucesso:
                itens_implantados += 1
                auditor.registrar_acao(
                    computador,
                    acao="COPIAR_ATALHO",
                    resultado="OK",
                    mensagem=f"{arq} implantado com sucesso"
                )
                auditor.adicionar_detalhe(
                    computador,
                    objeto=arq,
                    tipo="ATALHO",
                    resultado="IMPLANTADO"
                )
            else:
                raise Exception("Falha desconhecida no envio do arquivo")
        except Exception as e:
            msg_erro = str(e).strip()
            erros.append(f"{arq}: {msg_erro}")
            auditor.registrar_acao(
                computador,
                acao="COPIAR_ATALHO",
                resultado="ERRO",
                mensagem=f"Falha ao implantar {arq}: {msg_erro}"
            )
            auditor.adicionar_detalhe(
                computador,
                objeto=arq,
                tipo="ATALHO",
                resultado=f"FALHA: {msg_erro}"
            )

    if erros:
        status_final = "ERRO"
        mensagem_final = f"Erros durante o deploy: {'; '.join(erros)}"
    else:
        status_final = "OK"
        mensagem_final = f"Deploy concluído com sucesso ({itens_implantados} atalhos)"

    auditor.adicionar_resumo(
        computador,
        status=status_final,
        itens_removidos=0,
        itens_nao_encontrados=0
    )

    return {
        "computador": computador,
        "status": status_final,
        "mensagem": mensagem_final
    }


def main():
    print(f"=== {PROJETO} v{VERSAO} - DEPLOY DE ATALHOS ===")

    if not PASTA_ATALHOS.exists():
        print(f"Erro: Pasta de atalhos '{PASTA_ATALHOS}' não encontrada!")
        sys.exit(1)

    arquivos = [
        arq for arq in os.listdir(PASTA_ATALHOS)
        if arq.lower().endswith(EXTENSOES_ATALHOS)
    ]

    if not arquivos:
        print("Nenhum arquivo (.url ou .lnk) encontrado na pasta de atalhos para implantar!")
        sys.exit(0)

    print(f"Atalhos a implantar: {arquivos}")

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
        print("Nenhum computador encontrado na lista para deploy!")
        sys.exit(0)

    print(f"Carregados {len(computadores)} computadores para deploy.")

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

    auditor = Auditoria(nome_processo="deploy_atalhos")
    print(f"Log de execução sendo salvo em: {auditor.arquivo_log}")

    resultados = []

    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        tarefas = {
            executor.submit(
                deploy_para_computador,
                pc,
                arquivos,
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
                resultados.append(res)
            except Exception as e:
                msg_erro = f"Exceção não tratada na thread: {e}"
                auditor.registrar_acao(
                    pc,
                    acao="DEPLOY_GERAL",
                    resultado="ERRO",
                    mensagem=msg_erro
                )
                auditor.adicionar_resumo(
                    pc,
                    status="ERRO",
                    itens_removidos=0,
                    itens_nao_encontrados=0
                )
                resultados.append({
                    "computador": pc,
                    "status": "ERRO",
                    "mensagem": msg_erro
                })

    arq_resumo, arq_detalhado = auditor.salvar_relatorios()

    print("\n=== DEPLOY DE ATALHOS CONCLUÍDO ===")
    print(f"Total de computadores processados: {len(resultados)}")
    print(f"Relatório Resumo: {arq_resumo}")
    print(f"Relatório Detalhado: {arq_detalhado}")
    print(f"Log detalhado em: {auditor.arquivo_log}")


if __name__ == "__main__":
    main()