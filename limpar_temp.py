import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from config import (
    PROJETO,
    VERSAO,
    DOMINIO,
    MAX_THREADS,
    carregar_computadores
)
from lib.rede import ping
from lib.smb import limpar_temporarios_usuarios
from lib.credenciais import obter_credenciais, executar_pre_flight
from lib.auditoria import Auditoria


def limpar_computador_temp(
    computador: str,
    usuario: str,
    senha: str,
    auditor: Auditoria
) -> dict:
    """
    Executa a limpeza das pastas temporárias de perfis de usuários (AppData/Local/Temp) em uma estação.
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
        auditor.adicionar_detalhe(
            computador,
            objeto="AppData/Local/Temp",
            tipo="PASTA_TEMP",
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

    itens_removidos = 0
    erros_bloqueados = 0

    try:
        itens_removidos, erros_bloqueados = limpar_temporarios_usuarios(
            computador, usuario, senha, DOMINIO
        )
        status_final = "OK"
        mensagem_final = f"Limpos {itens_removidos} arquivos temporários de perfis de usuários (erros/bloqueados: {erros_bloqueados})"
        
        auditor.registrar_acao(
            computador,
            acao="LIMPAR_TEMPORARIOS",
            resultado="OK",
            mensagem=mensagem_final
        )
        auditor.adicionar_detalhe(
            computador,
            objeto="AppData/Local/Temp",
            tipo="PASTA_TEMP",
            resultado="LIMPA"
        )
    except Exception as e:
        status_final = "ERRO"
        mensagem_final = f"Falha ao limpar temporários de usuários: {e}"
        auditor.registrar_acao(
            computador,
            acao="LIMPAR_TEMPORARIOS",
            resultado="ERRO",
            mensagem=mensagem_final
        )
        auditor.adicionar_detalhe(
            computador,
            objeto="AppData/Local/Temp",
            tipo="PASTA_TEMP",
            resultado=f"FALHA: {e}"
        )

    auditor.adicionar_resumo(
        computador,
        status=status_final,
        itens_removidos=itens_removidos if status_final == "OK" else 0,
        itens_nao_encontrados=erros_bloqueados if status_final == "OK" else 0
    )

    return {
        "computador": computador,
        "status": status_final,
        "mensagem": mensagem_final
    }


def main():
    print(f"=== {PROJETO} v{VERSAO} - LIMPEZA DE PASTAS TEMPORÁRIAS ===")

    computadores = carregar_computadores()
    if not computadores:
        print("Erro: Nenhum computador encontrado na lista para limpeza de temporários!")
        sys.exit(1)

    print(f"Carregados {len(computadores)} computadores para limpeza de temporários.")

    usuario, senha = obter_credenciais()

    # Pre-flight Check centralizado
    executar_pre_flight(computadores, usuario, senha, DOMINIO)

    auditor = Auditoria(nome_processo="limpar_temp")
    print(f"Log de execução sendo salvo em: {auditor.arquivo_log}")

    resultados = []

    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        tarefas = {
            executor.submit(
                limpar_computador_temp,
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
                resultados.append(res)
            except Exception as e:
                msg_erro = f"Exceção não tratada na thread: {e}"
                auditor.registrar_acao(
                    pc,
                    acao="LIMPEZA_TEMP_GERAL",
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

    print("\n=== LIMPEZA DE PASTAS TEMPORÁRIAS CONCLUÍDA ===")
    print(f"Total de computadores processados: {len(resultados)}")
    print(f"Relatório Resumo: {arq_resumo}")
    print(f"Relatório Detalhado: {arq_detalhado}")
    print(f"Log detalhado em: {auditor.arquivo_log}")


if __name__ == "__main__":
    main()
