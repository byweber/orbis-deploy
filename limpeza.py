import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from config import (
    PROJETO,
    VERSAO,
    DOMINIO,
    MAX_THREADS,
    ARQUIVO_COMPUTADORES,
    ITENS_LIMPEZA
)
from lib.rede import ping
from lib.smb import existe, remover_arquivo, remover_diretorio_recursivo, verificar_se_diretorio
from lib.credenciais import obter_credenciais
from lib.auditoria import Auditoria


def verificar_se_pasta_local(caminho: str) -> bool:
    """
    Deduz localmente se um caminho corresponde a uma pasta
    baseando-se na presença de pontos de extensão no último segmento.
    """
    nome = caminho.replace("\\", "/").split("/")[-1]
    return "." not in nome


def limpar_computador(
    computador: str,
    usuario: str,
    senha: str,
    auditor: Auditoria
) -> dict:
    """
    Executa o procedimento de limpeza de arquivos obsoletos e pastas em uma estação.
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
        for item in ITENS_LIMPEZA:
            tipo_item = "PASTA" if verificar_se_pasta_local(item) else "ARQUIVO"
            auditor.adicionar_detalhe(
                computador,
                objeto=item,
                tipo=tipo_item,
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
    itens_nao_encontrados = 0
    erros = []

    for item in ITENS_LIMPEZA:
        try:
            if existe(computador, item, usuario, senha, DOMINIO):
                # Determina dinamicamente se é diretório ou arquivo
                eh_dir = verificar_se_diretorio(computador, item, usuario, senha, DOMINIO)
                
                if eh_dir:
                    sucesso = remover_diretorio_recursivo(computador, item, usuario, senha, DOMINIO)
                    tipo_item = "PASTA"
                    acao_str = "REMOVER_PASTA"
                    msg_sucesso = f"Pasta '{item}' removida com sucesso"
                    resultado_detalhe = "REMOVIDA"
                else:
                    sucesso = remover_arquivo(computador, item, usuario, senha, DOMINIO)
                    tipo_item = "ARQUIVO"
                    acao_str = "REMOVER_ARQUIVO"
                    msg_sucesso = f"Arquivo '{item}' removido com sucesso"
                    resultado_detalhe = "REMOVIDO"

                if sucesso:
                    itens_removidos += 1
                    auditor.registrar_acao(
                        computador,
                        acao=acao_str,
                        resultado="OK",
                        mensagem=msg_sucesso
                    )
                    auditor.adicionar_detalhe(
                        computador,
                        objeto=item,
                        tipo=tipo_item,
                        resultado=resultado_detalhe
                    )
                else:
                    raise Exception(f"Falha ao executar a deleção de {tipo_item.lower()}")
            else:
                tipo_item = "PASTA" if verificar_se_pasta_local(item) else "ARQUIVO"
                itens_nao_encontrados += 1
                auditor.registrar_acao(
                    computador,
                    acao="VERIFICAR_ITEM",
                    resultado="OK",
                    mensagem=f"{tipo_item.capitalize()} '{item}' não existe"
                )
                auditor.adicionar_detalhe(
                    computador,
                    objeto=item,
                    tipo=tipo_item,
                    resultado="NAO_ENCONTRADA" if tipo_item == "PASTA" else "NAO_ENCONTRADO"
                )
        except Exception as e:
            msg_erro = str(e).strip()
            tipo_item = "PASTA" if verificar_se_pasta_local(item) else "ARQUIVO"
            erros.append(f"{tipo_item.capitalize()} {item}: {msg_erro}")
            auditor.registrar_acao(
                computador,
                acao="REMOVER_ITEM",
                resultado="ERRO",
                mensagem=f"Falha ao remover {tipo_item.lower()} '{item}': {msg_erro}"
            )
            auditor.adicionar_detalhe(
                computador,
                objeto=item,
                tipo=tipo_item,
                resultado=f"FALHA: {msg_erro}"
            )

    if erros:
        status_final = "ERRO"
        mensagem_final = f"Erros durante a limpeza: {'; '.join(erros)}"
    else:
        status_final = "OK"
        mensagem_final = f"Limpeza concluída ({itens_removidos} removidos, {itens_nao_encontrados} não encontrados)"

    auditor.adicionar_resumo(
        computador,
        status=status_final,
        itens_removidos=itens_removidos,
        itens_nao_encontrados=itens_nao_encontrados
    )

    return {
        "computador": computador,
        "status": status_final,
        "mensagem": mensagem_final
    }


def main():
    print(f"=== {PROJETO} v{VERSAO} - LIMPEZA DE ESTAÇÕES ===")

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
        print("Nenhum computador encontrado na lista para limpeza!")
        sys.exit(0)

    print(f"Carregados {len(computadores)} computadores para limpeza.")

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

    auditor = Auditoria(nome_processo="limpeza")
    print(f"Log de execução sendo salvo em: {auditor.arquivo_log}")

    resultados = []

    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        tarefas = {
            executor.submit(
                limpar_computador,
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
                    acao="LIMPEZA_GERAL",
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

    print("\n=== LIMPEZA DE ESTAÇÕES CONCLUÍDA ===")
    print(f"Total de computadores processados: {len(resultados)}")
    print(f"Relatório Resumo: {arq_resumo}")
    print(f"Relatório Detalhado: {arq_detalhado}")
    print(f"Log detalhado em: {auditor.arquivo_log}")


if __name__ == "__main__":
    main()